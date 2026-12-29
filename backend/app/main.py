import os
from pathlib import Path
from typing import List, Optional

from fastapi import Depends, FastAPI, HTTPException, Query, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy import func
from sqlalchemy.orm import Session, joinedload

from .database import Base, engine, get_db
from .exports import generate_excel_report, generate_pdf_report
from .models import (
    College,
    CounsellingEnquiry,
    Course,
    Exam,
    HistoricalCutoff,
    PredictionSession,
)
from .predictor import run_prediction
from .schemas import (
    CollegeCreate,
    CutoffUpsert,
    EnquiryCreate,
    EnquiryOut,
    EnquiryUpdate,
    ExamOut,
    PredictionRequest,
    PredictionResponse,
)
from .seed_data import INDIAN_STATES, seed_database

app = FastAPI(
    title="CollegeCompass India API",
    description="College prediction and admission guidance for undergraduate and postgraduate programmes in India",
    version="1.0.0",
)

frontend_origins = [
    origin.strip()
    for origin in os.getenv("FRONTEND_ORIGINS", "http://localhost:5174").split(",")
    if origin.strip()
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=frontend_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


STREAM_CONFIG = {
    "Engineering": {
        "label": "Pure Science (Engineering)",
        "subtitle": "B.Tech, B.E., and Integrated M.Tech across IITs, NITs, IIITs, GFTIs, and government institutions",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": [
            "IITs",
            "NITs",
            "IIITs",
            "GFTIs",
            "State Government Colleges",
        ],
        "default_institution_categories": [
            "IITs",
            "NITs",
            "IIITs",
            "GFTIs",
            "State Government Colleges",
        ],
        "branches": [
            "Computer Science / IT",
            "Electronics / ECE",
            "Electrical Engineering",
            "Mechanical Engineering",
            "Civil Engineering",
            "Chemical Engineering",
            "Any branch",
        ],
        "default_branches": [
            "Computer Science / IT",
            "Electronics / ECE",
            "Electrical Engineering",
            "Mechanical Engineering",
            "Civil Engineering",
            "Chemical Engineering",
            "Any branch",
        ],
    },
    "Medical": {
        "label": "Biological Science (Medical)",
        "subtitle": "MBBS, BDS, AYUSH, Nursing & BS-MS Biological Sciences across AIIMS and government medical colleges",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": [
            "AIIMS / INI",
            "Government Medical Colleges",
        ],
        "default_institution_categories": [
            "AIIMS / INI",
            "Government Medical Colleges",
        ],
        "branches": [
            "MBBS",
            "BDS",
            "BAMS / AYUSH",
            "B.Sc Nursing / Allied Health",
            "BS-MS Biological Sciences",
            "Any branch",
        ],
        "default_branches": [
            "MBBS",
            "BDS",
            "BAMS / AYUSH",
            "B.Sc Nursing / Allied Health",
            "BS-MS Biological Sciences",
            "Any branch",
        ],
    },
    "Commerce": {
        "label": "Commerce & Management",
        "subtitle": "B.Com (Hons), Economics (Hons), BMS, BBA & 5-Year IIM IPM across government universities and colleges",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": [
            "Central Universities (DU/BHU)",
            "IIMs (IPM)",
            "State Government Colleges",
        ],
        "default_institution_categories": [
            "Central Universities (DU/BHU)",
            "IIMs (IPM)",
            "State Government Colleges",
        ],
        "branches": [
            "B.Com (Hons) / B.Com",
            "BBA / BMS / Management",
            "Economics (Hons)",
            "Integrated BBA+MBA (IPM)",
            "Finance / Accounting",
            "Any branch",
        ],
        "default_branches": [
            "B.Com (Hons) / B.Com",
            "BBA / BMS / Management",
            "Economics (Hons)",
            "Integrated BBA+MBA (IPM)",
            "Finance / Accounting",
            "Any branch",
        ],
    },
    "Arts": {
        "label": "Arts & Humanities",
        "subtitle": "BA programmes across central and state universities",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": [
            "Central Universities",
            "State Universities",
        ],
        "default_institution_categories": [
            "Central Universities",
            "State Universities",
        ],
        "branches": [
            "English",
            "Psychology",
            "Political Science",
            "History",
            "Economics",
            "Any branch",
        ],
        "default_branches": [
            "English",
            "Psychology",
            "Political Science",
            "History",
            "Economics",
            "Any branch",
        ],
    },
    "Postgraduate": {
        "label": "Postgraduate Management",
        "subtitle": "MBA and PGDM admissions across IIMs and government university departments",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": [
            "IIMs",
            "University Departments",
        ],
        "default_institution_categories": [
            "IIMs",
            "University Departments",
        ],
        "branches": ["MBA / PGDM", "Any branch"],
        "default_branches": ["MBA / PGDM", "Any branch"],
    },
    "Postgraduate Engineering": {
        "label": "Postgraduate Engineering",
        "subtitle": "M.E. and M.Tech admissions through GATE and CEETA-PG",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": ["IITs", "NITs", "State Universities"],
        "default_institution_categories": ["IITs", "NITs", "State Universities"],
        "branches": ["Computer Science / IT", "Electrical Engineering", "Mechanical Engineering", "Civil Engineering", "Any branch"],
        "default_branches": ["Computer Science / IT", "Electrical Engineering", "Mechanical Engineering", "Civil Engineering", "Any branch"],
    },
    "Postgraduate Medical": {
        "label": "Postgraduate Medical",
        "subtitle": "MD, MS, and DNB admissions through NEET-PG and INI-CET",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": ["AIIMS / INI", "Government Medical Colleges"],
        "default_institution_categories": ["AIIMS / INI", "Government Medical Colleges"],
        "branches": ["MD / MS / DNB", "Any branch"],
        "default_branches": ["MD / MS / DNB", "Any branch"],
    },
    "Postgraduate Arts": {
        "label": "Postgraduate Arts & Humanities",
        "subtitle": "MA programmes through CUET-PG and CPGET",
        "institution_types": ["Government"],
        "default_institution_types": ["Government"],
        "institution_categories": ["Central Universities", "State Universities"],
        "default_institution_categories": ["Central Universities", "State Universities"],
        "branches": ["English", "History", "Political Science", "Psychology", "Any branch"],
        "default_branches": ["English", "History", "Political Science", "Psychology", "Any branch"],
    },
}


@app.on_event("startup")
def on_startup():
    Base.metadata.create_all(bind=engine)
    db = next(get_db())
    try:
        seed_database(db, force=False)
    finally:
        db.close()


@app.get("/api/health")
def health(db: Session = Depends(get_db)):
    exam_count = db.query(func.count(Exam.id)).scalar()
    college_count = db.query(func.count(College.id)).scalar()
    cutoff_count = db.query(func.count(HistoricalCutoff.id)).scalar()
    return {
        "status": "ok",
        "database": "postgresql",
        "exams": exam_count,
        "colleges": college_count,
        "historical_cutoffs": cutoff_count,
    }


@app.get("/api/meta")
def get_metadata(db: Session = Depends(get_db)):
    exams = db.query(Exam).order_by(Exam.id).all()
    return {
        "streams": STREAM_CONFIG,
        "states": INDIAN_STATES,
        "categories": ["General", "OBC-NCL", "EWS", "SC", "ST"],
        "exams": [ExamOut.model_validate(e).model_dump() for e in exams],
    }


@app.get("/api/colleges")
def list_matching_colleges(
    stream: Optional[str] = None,
    exam_codes: Optional[str] = Query(default=None, description="Comma-separated exam codes"),
    institution_types: Optional[str] = Query(default=None),
    institution_categories: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    """Return colleges relevant to selected stream and examination(s) for Step 4 selection."""
    query = db.query(College).options(joinedload(College.courses).joinedload(Course.exam))
    if stream:
        query = query.filter(College.stream == stream)
    if institution_types:
        types_list = [t.strip() for t in institution_types.split(",") if t.strip()]
        if types_list:
            query = query.filter(College.institution_type.in_(types_list))
    if institution_categories:
        cats_list = [c.strip() for c in institution_categories.split(",") if c.strip()]
        if cats_list:
            query = query.filter(College.institution_category.in_(cats_list))

    colleges = query.order_by(College.nirf_rank.asc().nulls_last(), College.name.asc()).all()
    allowed_exams = {c.strip() for c in exam_codes.split(",") if c.strip()} if exam_codes else None

    result = []
    for col in colleges:
        relevant_courses = [
            c for c in col.courses
            if allowed_exams is None or c.exam.code in allowed_exams
        ]
        if not relevant_courses:
            continue
        exam_tags = sorted({c.exam.short_name for c in relevant_courses})
        branch_groups = sorted({c.branch_group for c in relevant_courses})
        result.append({
            "id": col.id,
            "name": col.name,
            "short_name": col.short_name,
            "city": col.city,
            "state": col.state,
            "stream": col.stream,
            "institution_type": col.institution_type,
            "institution_category": col.institution_category,
            "nirf_rank": col.nirf_rank,
            "annual_fee_inr": col.annual_fee_inr,
            "median_package_lpa": col.median_package_lpa,
            "exam_tags": exam_tags,
            "branch_groups": branch_groups,
            "course_count": len(relevant_courses),
        })
    return {"total": len(result), "colleges": result}


@app.post("/api/predict", response_model=PredictionResponse)
def predict_colleges(payload: PredictionRequest, db: Session = Depends(get_db)):
    try:
        return run_prediction(db, payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@app.get("/api/predictions/{session_id}")
def get_prediction_session(session_id: str, db: Session = Depends(get_db)):
    row = db.query(PredictionSession).filter(PredictionSession.id == session_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Prediction session not found.")
    return row.results_json


@app.get("/api/predictions/{session_id}/export/excel")
def export_excel(session_id: str, db: Session = Depends(get_db)):
    row = db.query(PredictionSession).filter(PredictionSession.id == session_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Prediction session not found.")
    data = generate_excel_report(row.results_json)
    return Response(
        content=data,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={
            "Content-Disposition": f'attachment; filename="CollegeCompass_Predictions_{session_id[:8]}.xlsx"'
        },
    )


@app.get("/api/predictions/{session_id}/export/pdf")
def export_pdf(session_id: str, db: Session = Depends(get_db)):
    row = db.query(PredictionSession).filter(PredictionSession.id == session_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Prediction session not found.")
    data = generate_pdf_report(row.results_json)
    return Response(
        content=data,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="CollegeCompass_Report_{session_id[:8]}.pdf"'
        },
    )


@app.post("/api/enquiries", response_model=EnquiryOut)
def submit_enquiry(payload: EnquiryCreate, db: Session = Depends(get_db)):
    row = CounsellingEnquiry(
        prediction_session_id=payload.prediction_session_id,
        student_name=payload.student_name.strip(),
        phone=payload.phone.strip(),
        email=payload.email.strip(),
        state=payload.state.strip(),
        stream=payload.stream.strip(),
        target_exams=payload.target_exams.strip(),
        preferred_colleges_note=payload.preferred_colleges_note.strip(),
    )
    db.add(row)
    db.commit()
    db.refresh(row)
    return row


# --- Admin Endpoints ---

@app.get("/api/admin/overview")
def admin_overview(db: Session = Depends(get_db)):
    return {
        "total_colleges": db.query(func.count(College.id)).scalar(),
        "total_courses": db.query(func.count(Course.id)).scalar(),
        "total_cutoffs": db.query(func.count(HistoricalCutoff.id)).scalar(),
        "total_predictions": db.query(func.count(PredictionSession.id)).scalar(),
        "total_enquiries": db.query(func.count(CounsellingEnquiry.id)).scalar(),
        "new_enquiries": db.query(func.count(CounsellingEnquiry.id)).filter(CounsellingEnquiry.status == "New").scalar(),
    }


@app.get("/api/admin/colleges")
def admin_list_colleges(
    stream: Optional[str] = None,
    q: Optional[str] = None,
    db: Session = Depends(get_db),
):
    query = db.query(College).options(joinedload(College.courses))
    if stream:
        query = query.filter(College.stream == stream)
    if q:
        like = f"%{q.strip()}%"
        query = query.filter((College.name.ilike(like)) | (College.city.ilike(like)) | (College.state.ilike(like)))
    colleges = query.order_by(College.stream, College.nirf_rank.asc().nulls_last(), College.name).all()
    return [
        {
            "id": c.id,
            "slug": c.slug,
            "name": c.name,
            "short_name": c.short_name,
            "stream": c.stream,
            "institution_type": c.institution_type,
            "institution_category": c.institution_category,
            "city": c.city,
            "state": c.state,
            "nirf_rank": c.nirf_rank,
            "annual_fee_inr": c.annual_fee_inr,
            "median_package_lpa": c.median_package_lpa,
            "course_count": len(c.courses),
        }
        for c in colleges
    ]


@app.post("/api/admin/colleges")
def admin_create_college(payload: CollegeCreate, db: Session = Depends(get_db)):
    slug = payload.short_name.lower().replace(" ", "-") + "-" + str(db.query(func.count(College.id)).scalar() + 1)
    obj = College(slug=slug, **payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.delete("/api/admin/colleges/{college_id}")
def admin_delete_college(college_id: int, db: Session = Depends(get_db)):
    obj = db.query(College).filter(College.id == college_id).first()
    if not obj:
        raise HTTPException(status_code=404, detail="College not found.")
    db.delete(obj)
    db.commit()
    return {"deleted": True, "id": college_id}


@app.get("/api/admin/courses")
def admin_list_courses(
    stream: Optional[str] = None,
    college_id: Optional[int] = None,
    limit: int = 80,
    db: Session = Depends(get_db),
):
    query = (
        db.query(Course)
        .join(College)
        .join(Exam)
        .options(joinedload(Course.college), joinedload(Course.exam), joinedload(Course.cutoffs))
    )
    if stream:
        query = query.filter(College.stream == stream)
    if college_id:
        query = query.filter(Course.college_id == college_id)
    rows = query.order_by(College.nirf_rank.asc().nulls_last(), Course.id.asc()).limit(limit).all()
    out = []
    for r in rows:
        gen_2025 = next((c.closing_value for c in r.cutoffs if c.category == "General" and c.year == 2025), None)
        out.append({
            "id": r.id,
            "college_id": r.college_id,
            "college_name": r.college.short_name,
            "stream": r.college.stream,
            "exam_code": r.exam.code,
            "exam_name": r.exam.short_name,
            "branch_name": r.branch_name,
            "branch_group": r.branch_group,
            "degree": r.degree,
            "counselling_body": r.counselling_body,
            "cutoff_count": len(r.cutoffs),
            "general_2025_closing": gen_2025,
            "metric_type": r.exam.metric_type,
        })
    return out


@app.post("/api/admin/cutoffs")
def admin_upsert_cutoff(payload: CutoffUpsert, db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.id == payload.course_id).first()
    if not course:
        raise HTTPException(status_code=404, detail="Course not found.")
    existing = (
        db.query(HistoricalCutoff)
        .filter(
            HistoricalCutoff.course_id == payload.course_id,
            HistoricalCutoff.year == payload.year,
            HistoricalCutoff.category == payload.category,
            HistoricalCutoff.quota == payload.quota,
        )
        .first()
    )
    if existing:
        existing.closing_value = payload.closing_value
        existing.opening_value = payload.opening_value
        existing.round_name = payload.round_name
        existing.metric_unit = payload.metric_unit
        db.commit()
        db.refresh(existing)
        return existing

    obj = HistoricalCutoff(**payload.model_dump())
    db.add(obj)
    db.commit()
    db.refresh(obj)
    return obj


@app.get("/api/admin/enquiries", response_model=List[EnquiryOut])
def admin_list_enquiries(db: Session = Depends(get_db)):
    return db.query(CounsellingEnquiry).order_by(CounsellingEnquiry.created_at.desc()).all()


@app.patch("/api/admin/enquiries/{enquiry_id}", response_model=EnquiryOut)
def admin_update_enquiry(enquiry_id: int, payload: EnquiryUpdate, db: Session = Depends(get_db)):
    row = db.query(CounsellingEnquiry).filter(CounsellingEnquiry.id == enquiry_id).first()
    if not row:
        raise HTTPException(status_code=404, detail="Enquiry not found.")
    row.status = payload.status
    if payload.counsellor_notes is not None:
        row.counsellor_notes = payload.counsellor_notes
    db.commit()
    db.refresh(row)
    return row


# Serve built React SPA if frontend/dist exists
FRONTEND_DIST = Path(__file__).resolve().parent.parent.parent / "dist"
if FRONTEND_DIST.exists():
    assets_dir = FRONTEND_DIST / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}")
    def serve_spa(full_path: str):
        if full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found")
        target = FRONTEND_DIST / full_path
        if full_path and target.exists() and target.is_file():
            return FileResponse(str(target))
        return FileResponse(str(FRONTEND_DIST / "index.html"))
