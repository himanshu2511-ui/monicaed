"""Two-stage, multi-exam admission prediction engine backed by 5-year PostgreSQL cutoffs."""
import uuid
from collections import defaultdict
from typing import Dict, List, Optional, Tuple
from sqlalchemy.orm import Session, joinedload

from .models import College, Course, Exam, HistoricalCutoff, PredictionSession
from .schemas import (
    CutoffYearPoint,
    ExamPathwaySummary,
    ExamScoreInput,
    PredictionItem,
    PredictionRequest,
    PredictionResponse,
)


def _estimate_rank_from_percentile(exam_code: str, percentile: float) -> float:
    """Convert percentile to approximate All India Rank when rank is omitted."""
    pct = max(0.01, min(99.999, percentile))
    if exam_code == "JEE_MAIN":
        total_candidates = 1_450_000.0
        return max(1.0, round(((100.0 - pct) / 100.0) * total_candidates))
    if exam_code == "NEET_UG":
        total_candidates = 2_350_000.0
        return max(1.0, round(((100.0 - pct) / 100.0) * total_candidates))
    return max(1.0, round(((100.0 - pct) / 100.0) * 250_000.0))


def _estimate_metric_from_score(exam: Exam, score_val: float) -> Tuple[float, str]:
    """Normalize student input into the exam's native cutoff metric (RANK, SCORE, or PERCENTILE)."""
    code = exam.code
    if exam.metric_type == "SCORE":
        return float(score_val), f"{score_val:g} / {int(exam.max_score or 100)} Score"
    if exam.metric_type == "PERCENTILE":
        return float(score_val), f"{score_val:.2f} %ile"

    # RANK-based exams
    if code == "JEE_MAIN":
        # Rough realistic score-to-percentile-to-rank mapping out of 300
        s = max(0.0, min(300.0, score_val))
        if s >= 250:
            pct = 99.9 + (s - 250) * 0.0018
        elif s >= 190:
            pct = 99.0 + ((s - 190) / 60.0) * 0.9
        elif s >= 130:
            pct = 95.0 + ((s - 130) / 60.0) * 4.0
        elif s >= 85:
            pct = 86.0 + ((s - 85) / 45.0) * 9.0
        else:
            pct = max(20.0, (s / 85.0) * 86.0)
        est_rank = _estimate_rank_from_percentile("JEE_MAIN", pct)
        return est_rank, f"~{int(est_rank):,} Est. AIR (from {s:g}/300 marks)"

    if code == "NEET_UG":
        s = max(0.0, min(720.0, score_val))
        if s >= 705:
            est_rank = max(1, round((720 - s) * 80 + 15))
        elif s >= 660:
            est_rank = round(1200 + (705 - s) * 420)
        elif s >= 600:
            est_rank = round(20100 + (660 - s) * 1050)
        elif s >= 500:
            est_rank = round(83100 + (600 - s) * 1350)
        else:
            est_rank = round(218100 + (500 - s) * 2800)
        return float(est_rank), f"~{int(est_rank):,} Est. AIR (from {int(s)}/720 marks)"

    # Generic fallback for score-to-rank
    max_s = exam.max_score or 200.0
    ratio = max(0.05, min(0.999, score_val / max_s))
    est_rank = max(10.0, round((1.0 - ratio) * 80_000.0))
    return est_rank, f"~{int(est_rank):,} Est. Rank (from {score_val:g}/{int(max_s)})"


def resolve_student_metric(exam: Exam, rec: ExamScoreInput) -> Tuple[float, str]:
    """Resolve the student's performance into the exam's canonical cutoff comparison unit."""
    if exam.metric_type == "RANK":
        if rec.air_rank is not None:
            return float(rec.air_rank), f"AIR {int(rec.air_rank):,}"
        if rec.percentile is not None:
            est = _estimate_rank_from_percentile(exam.code, rec.percentile)
            return est, f"~{int(est):,} Est. AIR ({rec.percentile:.2f}%ile)"
        if rec.score is not None:
            return _estimate_metric_from_score(exam, rec.score)
        raise ValueError(f"Please enter All India Rank, Percentile, or Score for {exam.short_name}.")

    if exam.metric_type == "PERCENTILE":
        if rec.percentile is not None:
            return float(rec.percentile), f"{rec.percentile:.2f} %ile"
        if rec.score is not None:
            max_s = exam.max_score or 100.0
            pct = min(99.99, (rec.score / max_s) * 100.0)
            return pct, f"~{pct:.2f} %ile (from {rec.score:g})"
        if rec.air_rank is not None:
            pct = max(40.0, 100.0 - (rec.air_rank / 3500.0))
            return pct, f"~{pct:.2f} %ile (from Rank {int(rec.air_rank):,})"
        raise ValueError(f"Please enter Percentile or Score for {exam.short_name}.")

    # SCORE metric_type
    if rec.score is not None:
        return float(rec.score), f"{rec.score:g} / {int(exam.max_score or 100)}"
    if rec.percentile is not None and exam.max_score:
        est_score = round((rec.percentile / 100.0) * exam.max_score, 1)
        return est_score, f"~{est_score:g} / {int(exam.max_score)} (from {rec.percentile:.1f}%ile)"
    if rec.air_rank is not None and exam.max_score:
        est_score = round(max(0.2, 1.0 - min(0.8, rec.air_rank / 50000.0)) * exam.max_score, 1)
        return est_score, f"~{est_score:g} / {int(exam.max_score)} (from Rank {int(rec.air_rank):,})"
    raise ValueError(f"Please enter Score for {exam.short_name}.")


def _evaluate_tier(
    metric_unit: str,
    student_val: float,
    weighted_closing: float,
    max_score: Optional[float],
) -> Optional[Tuple[str, int]]:
    """Return (prediction_tier, probability_pct) or None if well outside realistic range."""
    if weighted_closing <= 0:
        return None

    if metric_unit == "RANK":
        ratio = student_val / weighted_closing
        if ratio <= 0.65:
            prob = min(97, int(92 + (0.65 - ratio) * 8))
            return "High Chance", prob
        if ratio <= 0.85:
            prob = int(82 + (0.85 - ratio) / 0.20 * 10)
            return "High Chance", prob
        if ratio <= 1.03:
            prob = int(60 + (1.03 - ratio) / 0.18 * 21)
            return "Moderate Chance", prob
        if ratio <= 1.24:
            prob = int(32 + (1.24 - ratio) / 0.21 * 27)
            return "Reach", prob
        if ratio <= 1.55:
            prob = int(12 + (1.55 - ratio) / 0.31 * 19)
            return "Borderline", prob
        return None

    if metric_unit == "PERCENTILE":
        diff = student_val - weighted_closing
        if diff >= 1.2:
            return "High Chance", min(97, int(88 + min(9, diff * 1.5)))
        if diff >= -0.3:
            return "Moderate Chance", int(66 + ((diff + 0.3) / 1.5) * 20)
        if diff >= -2.5:
            return "Reach", int(34 + ((diff + 2.5) / 2.2) * 30)
        if diff >= -5.0:
            return "Borderline", int(14 + ((diff + 5.0) / 2.5) * 18)
        return None

    # SCORE (higher is better)
    scale = max_score or max(100.0, weighted_closing * 1.25)
    rel_diff = (student_val - weighted_closing) / scale
    if rel_diff >= 0.04:
        return "High Chance", min(97, int(86 + min(11, rel_diff * 100)))
    if rel_diff >= -0.015:
        return "Moderate Chance", int(62 + ((rel_diff + 0.015) / 0.055) * 22)
    if rel_diff >= -0.075:
        return "Reach", int(32 + ((rel_diff + 0.075) / 0.06) * 28)
    if rel_diff >= -0.14:
        return "Borderline", int(12 + ((rel_diff + 0.14) / 0.065) * 18)
    return None


def _compute_trend(metric_unit: str, history: List[HistoricalCutoff]) -> str:
    if len(history) < 2:
        return "Stable"
    ordered = sorted(history, key=lambda h: h.year)
    oldest = ordered[0].closing_value
    newest = ordered[-1].closing_value
    if oldest <= 0:
        return "Stable"
    change_ratio = (newest - oldest) / oldest
    if metric_unit == "RANK":
        # Lower rank = stricter
        if change_ratio <= -0.04:
            return "Rising Competition"
        if change_ratio >= 0.04:
            return "Relaxing"
        return "Stable"
    # Higher score/percentile = stricter
    if change_ratio >= 0.015:
        return "Rising Competition"
    if change_ratio <= -0.015:
        return "Relaxing"
    return "Stable"


def _matches_preferences(course: Course, college: College, prefs, domicile_state: str) -> bool:
    if prefs.institution_types and college.institution_type not in prefs.institution_types:
        return False
    if prefs.institution_categories and college.institution_category not in prefs.institution_categories:
        return False

    # Any branch / Any course expands to all available branches
    normalized_branches = [b.strip() for b in prefs.branches if b.strip()]
    has_any_branch = any(b.lower() in ("any branch", "any course") for b in normalized_branches)
    if normalized_branches and not has_any_branch:
        if course.branch_group not in normalized_branches:
            return False

    if prefs.location_preference == "Home State":
        if college.state.lower() != domicile_state.lower():
            return False
    elif prefs.location_preference == "Selected States" and prefs.selected_states:
        allowed = {s.lower() for s in prefs.selected_states}
        if college.state.lower() not in allowed:
            return False

    if prefs.preferred_college_ids:
        if college.id not in prefs.preferred_college_ids:
            return False

    return True


def run_prediction(db: Session, payload: PredictionRequest) -> PredictionResponse:
    """Execute the 7-step prediction engine and persist a prediction session."""
    exam_codes = [rec.exam_code for rec in payload.exam_records]
    exams = db.query(Exam).filter(Exam.code.in_(exam_codes)).all()
    exam_by_code = {e.code: e for e in exams}

    if not exam_by_code:
        raise ValueError("No valid examinations were selected.")

    is_reserved = payload.category != "General"
    prefs = payload.preferences
    is_postgraduate = payload.stream.startswith("Postgraduate")
    qualification_name = "bachelor's degree" if is_postgraduate else "Class 12"
    qualification_label = "Bachelor's degree percentage" if is_postgraduate else "Class 12 percentage"

    pathway_summaries: List[ExamPathwaySummary] = []
    candidates_by_exam: Dict[str, List[Tuple[float, PredictionItem]]] = {}

    for rec in payload.exam_records:
        exam = exam_by_code.get(rec.exam_code)
        if not exam:
            continue
        if exam.stream != payload.stream:
            continue

        student_val, student_display = resolve_student_metric(exam, rec)
        min_qualification = exam.min_class12_pct_reserved if is_reserved else exam.min_class12_pct_general
        eligible_qualification = payload.qualification_percentage >= min_qualification
        if eligible_qualification:
            elig_msg = f"Meets {qualification_name} minimum ({min_qualification:g}% required for {payload.category})."
        else:
            elig_msg = (
                f"Advisory: {exam.short_name} / {exam.counselling_authority} typically requires "
                f"{min_qualification:g}% in your {qualification_name} for {payload.category} "
                f"(entered: {payload.qualification_percentage:g}%)."
            )

        courses = (
            db.query(Course)
            .options(joinedload(Course.college), joinedload(Course.cutoffs))
            .filter(Course.exam_id == exam.id)
            .all()
        )

        exam_items: List[Tuple[float, PredictionItem]] = []
        seen_keys = set()
        tier_counts = {"High Chance": 0, "Moderate Chance": 0, "Reach": 0, "Borderline": 0}

        for course in courses:
            college = course.college
            dedup_key = (college.id, exam.id, course.branch_name)
            if dedup_key in seen_keys:
                continue

            pref_match = _matches_preferences(course, college, prefs, payload.domicile_state)
            if not pref_match and not prefs.show_all_matching:
                continue

            # Select applicable quota cutoffs for student's category + domicile
            cat_cutoffs = [c for c in course.cutoffs if c.category == payload.category]
            if not cat_cutoffs:
                cat_cutoffs = [c for c in course.cutoffs if c.category == "General"]
            if not cat_cutoffs:
                continue

            available_quotas = {c.quota for c in cat_cutoffs}
            is_home = college.state.lower() == payload.domicile_state.lower()
            if is_home and "HS" in available_quotas:
                chosen_quota = "HS"
            elif "OS" in available_quotas and not is_home:
                chosen_quota = "OS"
            elif "AI" in available_quotas:
                chosen_quota = "AI"
            elif "HS" in available_quotas:
                chosen_quota = "HS"
            else:
                chosen_quota = next(iter(available_quotas))

            history = sorted(
                [c for c in cat_cutoffs if c.quota == chosen_quota],
                key=lambda x: x.year,
            )
            if not history:
                continue

            # 5-year weighted closing (more weight on recent years 2024-2025)
            weights = {2021: 0.12, 2022: 0.15, 2023: 0.18, 2024: 0.25, 2025: 0.30}
            w_sum = sum(weights.get(h.year, 0.2) for h in history)
            weighted_closing = sum(h.closing_value * weights.get(h.year, 0.2) for h in history) / w_sum

            closing_vals = [h.closing_value for h in history]
            latest_closing = history[-1].closing_value
            five_yr_avg = sum(closing_vals) / len(closing_vals)
            metric_unit = history[-1].metric_unit

            tier_res = _evaluate_tier(metric_unit, student_val, weighted_closing, exam.max_score)
            if tier_res is None:
                continue

            tier, prob = tier_res
            seen_keys.add(dedup_key)
            tier_counts[tier] += 1

            trend = _compute_trend(metric_unit, history)
            quota_label = {
                "AI": "All India (AI)",
                "HS": f"Home State ({college.state})",
                "OS": "Other State (OS)",
            }.get(chosen_quota, chosen_quota)

            if not eligible_qualification:
                note = f"{qualification_name} < {min_qualification:g}% threshold — verify institution requirements."
            elif chosen_quota == "HS" and is_home:
                note = f"Home State domicile advantage applied ({college.state})."
            elif chosen_quota == "HS" and not is_home:
                note = f"Primarily {college.state} domicile quota; verify OS seat availability."
            else:
                note = f"Eligible under {payload.category} • {quota_label}."

            # Composite ranking score (lower sort key = higher rank in list)
            tier_priority = {
                "High Chance": 0,
                "Moderate Chance": 1,
                "Reach": 2,
                "Borderline": 3,
            }[tier]
            # Within High/Moderate, prioritize stronger colleges (lower NIRF rank / tighter cutoffs)
            # while placing preference-matching colleges first when show_all_matching is on.
            pref_penalty = 0 if pref_match else 10000
            nirf_val = college.nirf_rank if college.nirf_rank is not None else 180
            # Rank strongest institutions first; use college median package as the
            # next quality signal, then admission tier and probability as tie-breakers.
            tier_bucket = 0 if tier in ("High Chance", "Moderate Chance") else (1 if tier == "Reach" else 2)
            sort_score = (
                pref_penalty
                + nirf_val * 1000
                - (college.median_package_lpa or 0) * 10
                + tier_bucket * 2
                + tier_priority * 0.1
                - prob * 0.001
            )

            item = PredictionItem(
                rank_order=0,
                course_id=course.id,
                college_id=college.id,
                college_name=college.name,
                college_short_name=college.short_name,
                city=college.city,
                state=college.state,
                institution_type=college.institution_type,
                institution_category=college.institution_category,
                nirf_rank=college.nirf_rank,
                accreditation=college.accreditation,
                annual_fee_inr=college.annual_fee_inr,
                median_package_lpa=college.median_package_lpa,
                branch_name=course.branch_name,
                branch_group=course.branch_group,
                degree=course.degree,
                duration_years=course.duration_years,
                intake=course.intake,
                exam_code=exam.code,
                exam_name=exam.short_name,
                counselling_body=course.counselling_body,
                quota=quota_label,
                category=payload.category,
                metric_unit=metric_unit,
                student_metric_value=round(student_val, 2),
                student_metric_display=student_display,
                latest_closing_value=round(latest_closing, 2),
                five_year_avg_closing=round(five_yr_avg, 2),
                five_year_min_closing=round(min(closing_vals), 2),
                five_year_max_closing=round(max(closing_vals), 2),
                trend_direction=trend,
                prediction_tier=tier,
                probability_pct=prob,
                matches_college_preferences=pref_match,
                eligibility_note=note,
                cutoff_history=[
                    CutoffYearPoint(
                        year=h.year,
                        opening_value=h.opening_value,
                        closing_value=h.closing_value,
                        round_name=h.round_name,
                    )
                    for h in history
                ],
            )
            exam_items.append((sort_score, item))

        exam_items.sort(key=lambda pair: pair[0])
        candidates_by_exam[exam.code] = exam_items
        pathway_summaries.append(
            ExamPathwaySummary(
                exam_code=exam.code,
                exam_name=exam.short_name,
                counselling_authority=exam.counselling_authority,
                metric_type=exam.metric_type,
                student_metric_display=student_display,
                eligible_qualification=eligible_qualification,
                eligible_class12=eligible_qualification,
                eligibility_message=elig_msg,
                total_found=len(exam_items),
                tier_counts=tier_counts,
            )
        )

    # Combine up to 100 results cleanly across selected exam pathways without mixing cutoffs
    combined: List[PredictionItem] = []
    if len(candidates_by_exam) == 1:
        only_items = next(iter(candidates_by_exam.values()), [])
        combined = [item for _, item in only_items[:100]]
    elif len(candidates_by_exam) > 1:
        # Allocate balanced representation up to 100 while preserving within-exam sort order
        queues = {code: [item for _, item in items] for code, items in candidates_by_exam.items()}
        idx_map = {code: 0 for code in queues}
        active_codes = [c for c in exam_codes if queues.get(c)]
        while len(combined) < 100 and active_codes:
            next_active = []
            for code in active_codes:
                if len(combined) >= 100:
                    break
                i = idx_map[code]
                if i < len(queues[code]):
                    combined.append(queues[code][i])
                    idx_map[code] = i + 1
                if idx_map[code] < len(queues[code]):
                    next_active.append(code)
            active_codes = next_active

    for idx, item in enumerate(combined, start=1):
        item.rank_order = idx

    # Recompute pathway summary counts reflected in returned top 100 or total eligible
    guidance = _generate_ai_guidance(payload, pathway_summaries, combined)

    session_id = str(uuid.uuid4())
    response = PredictionResponse(
        session_id=session_id,
        stream=payload.stream,
        category=payload.category,
        gender=payload.gender,
        domicile_state=payload.domicile_state,
        qualification_label=qualification_label,
        qualification_percentage=payload.qualification_percentage,
        class12_percentage=payload.qualification_percentage,
        total_results=len(combined),
        pathway_summaries=pathway_summaries,
        ai_guidance_summary=guidance,
        results=combined,
        preferences_applied=prefs,
    )

    session_row = PredictionSession(
        id=session_id,
        stream=payload.stream,
        student_profile_json={
            "category": payload.category,
            "gender": payload.gender,
            "domicile_state": payload.domicile_state,
            "qualification_label": qualification_label,
            "qualification_percentage": payload.qualification_percentage,
            "class12_percentage": payload.qualification_percentage,
            "exam_records": [r.model_dump() for r in payload.exam_records],
        },
        preferences_json=prefs.model_dump(),
        results_json=response.model_dump(),
        total_results=len(combined),
    )
    db.add(session_row)
    db.commit()
    return response


def _generate_ai_guidance(
    payload: PredictionRequest,
    pathways: List[ExamPathwaySummary],
    results: List[PredictionItem],
) -> List[str]:
    notes: List[str] = []
    if not results:
        notes.append(
            "No colleges matched the current strict filter thresholds. Enable 'Show all matching colleges' in Step 4 or include additional institution categories (such as Deemed Universities or State Colleges) to uncover viable backup pathways."
        )
        return notes

    high_cnt = sum(1 for r in results if r.prediction_tier == "High Chance")
    mod_cnt = sum(1 for r in results if r.prediction_tier == "Moderate Chance")
    reach_cnt = sum(1 for r in results if r.prediction_tier == "Reach")

    notes.append(
        f"Across {len(pathways)} exam pathway(s), CollegeCompass identified {len(results)} ranked options: {high_cnt} High Chance (Safe), {mod_cnt} Moderate (Target), and {reach_cnt} Reach/Ambitious choices based on 5-year (2021–2025) closing trends."
    )

    hs_matches = [r for r in results if f"Home State ({payload.domicile_state})" in r.quota]
    if hs_matches:
        top_hs = hs_matches[0]
        notes.append(
            f"Domicile Advantage ({payload.domicile_state}): Home State quota boosts your competitiveness at {top_hs.college_short_name} ({top_hs.branch_name}, {top_hs.prediction_tier})."
        )

    for pw in pathways:
        if not pw.eligible_qualification:
            notes.append(f"Eligibility Alert ({pw.exam_name}): {pw.eligibility_message}")

    if len(pathways) > 1:
        best_by_exam = []
        for pw in pathways:
            ex_rows = [r for r in results if r.exam_code == pw.exam_code]
            if ex_rows:
                best_by_exam.append(f"{pw.exam_name}: {ex_rows[0].college_short_name} ({ex_rows[0].branch_name})")
        if best_by_exam:
            notes.append("Multi-Exam Pathway Strategy — Top anchor options without mixing cutoffs: " + " | ".join(best_by_exam) + ".")

    top_safe = next((r for r in results if r.prediction_tier in ("High Chance", "Moderate Chance")), results[0])
    notes.append(
        f"Counselling Choice-Filling Tip: Lock aspirational 'Reach' choices above {top_safe.college_short_name} ({top_safe.branch_name}) and anchor your preference list with at least 8–10 'High Chance' options."
    )
    return notes
