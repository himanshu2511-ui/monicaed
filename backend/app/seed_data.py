"""Comprehensive 5-year historical Indian college admission dataset for CollegeCompass India."""
from typing import Dict, List, Tuple
from sqlalchemy.orm import Session

from .models import College, Course, Exam, HistoricalCutoff


INDIAN_STATES = [
    "Andhra Pradesh",
    "Arunachal Pradesh",
    "Assam",
    "Bihar",
    "Chandigarh",
    "Chhattisgarh",
    "Delhi",
    "Goa",
    "Gujarat",
    "Haryana",
    "Himachal Pradesh",
    "Jammu and Kashmir",
    "Jharkhand",
    "Karnataka",
    "Kerala",
    "Madhya Pradesh",
    "Maharashtra",
    "Manipur",
    "Meghalaya",
    "Mizoram",
    "Nagaland",
    "Odisha",
    "Puducherry",
    "Punjab",
    "Rajasthan",
    "Sikkim",
    "Tamil Nadu",
    "Telangana",
    "Tripura",
    "Uttar Pradesh",
    "Uttarakhand",
    "West Bengal",
]


def _filter_public_catalog(colleges, courses):
    """Keep GFTI, government, and semi-government institutions only."""
    public_colleges = [
        college for college in colleges
        if college.get("institution_type") in (None, "Government", "Semi-Government")
    ]
    public_slugs = {college["slug"] for college in public_colleges}
    public_courses = [
        course for course in courses
        if course[0] in public_slugs
    ]
    return public_colleges, public_courses

EXAMS_DATA = [
    # Engineering
    {
        "code": "JEE_MAIN",
        "name": "JEE Main (Paper 1 - B.E./B.Tech)",
        "short_name": "JEE Main",
        "stream": "Engineering",
        "metric_type": "RANK",
        "max_score": 300.0,
        "counselling_authority": "JoSAA / CSAB & JAC Delhi",
        "supports_rank": True,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 75.0,
        "min_class12_pct_reserved": 65.0,
        "description": "National entrance for NITs, IIITs, GFTIs, JAC Delhi, and major state/private engineering institutes.",
    },
    {
        "code": "JEE_ADVANCED",
        "name": "JEE Advanced",
        "short_name": "JEE Advanced",
        "stream": "Engineering",
        "metric_type": "RANK",
        "max_score": 360.0,
        "counselling_authority": "JoSAA (IITs)",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 75.0,
        "min_class12_pct_reserved": 65.0,
        "description": "Gateway to the 23 Indian Institutes of Technology (IITs) across B.Tech, B.S., and Dual Degree programs.",
    },
    {
        "code": "BITSAT",
        "name": "BITSAT (BITS Admission Test)",
        "short_name": "BITSAT",
        "stream": "Engineering",
        "metric_type": "SCORE",
        "max_score": 390.0,
        "counselling_authority": "BITS Admission Portal",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 75.0,
        "min_class12_pct_reserved": 75.0,
        "description": "Merit-only entrance exam (out of 390 marks) for BITS Pilani, Goa, and Hyderabad campuses.",
    },
    {
        "code": "MHT_CET",
        "name": "MHT CET (Engineering)",
        "short_name": "MHT CET",
        "stream": "Engineering",
        "metric_type": "PERCENTILE",
        "max_score": 100.0,
        "counselling_authority": "Maharashtra State CET Cell (CAP)",
        "supports_rank": True,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 45.0,
        "min_class12_pct_reserved": 40.0,
        "description": "Maharashtra state entrance for COEP, VJTI, ICT Mumbai, and top Maharashtra engineering colleges.",
    },
    {
        "code": "KCET",
        "name": "KCET (Karnataka Common Entrance Test)",
        "short_name": "KCET",
        "stream": "Engineering",
        "metric_type": "RANK",
        "max_score": 180.0,
        "counselling_authority": "KEA Karnataka",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 45.0,
        "min_class12_pct_reserved": 40.0,
        "description": "Karnataka state-domicile entrance for RVCE, BMSCE, MSRIT, PES, and govt engineering seats.",
    },
    {
        "code": "COMEDK",
        "name": "COMEDK UGET",
        "short_name": "COMEDK",
        "stream": "Engineering",
        "metric_type": "RANK",
        "max_score": 180.0,
        "counselling_authority": "COMEDK Centralised Counselling",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 45.0,
        "min_class12_pct_reserved": 40.0,
        "description": "All-India merit test for private engineering colleges in Karnataka including RVCE, BMSCE, MSRIT.",
    },
    {
        "code": "WBJEE",
        "name": "WBJEE (West Bengal JEE)",
        "short_name": "WBJEE",
        "stream": "Engineering",
        "metric_type": "RANK",
        "max_score": 200.0,
        "counselling_authority": "WBJEEB",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 45.0,
        "min_class12_pct_reserved": 40.0,
        "description": "Entrance exam for Jadavpur University, IEM Kolkata, Heritage, and West Bengal engineering colleges.",
    },
    {
        "code": "VITEEE",
        "name": "VITEEE (VIT Engineering Entrance)",
        "short_name": "VITEEE",
        "stream": "Engineering",
        "metric_type": "RANK",
        "max_score": 125.0,
        "counselling_authority": "VIT Centralised Counselling",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": False,
        "min_class12_pct_general": 60.0,
        "min_class12_pct_reserved": 50.0,
        "description": "VIT University entrance rank for Vellore, Chennai, AP, and Bhopal campuses.",
    },
    # Medical
    {
        "code": "NEET_UG",
        "name": "NEET UG (National Eligibility cum Entrance Test)",
        "short_name": "NEET UG",
        "stream": "Medical",
        "metric_type": "RANK",
        "max_score": 720.0,
        "counselling_authority": "MCC (AIQ/INI/Deemed) & State DME",
        "supports_rank": True,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 40.0,
        "description": "Mandatory national entrance for MBBS, BDS, BAMS/AYUSH, AIIMS, JIPMER, and B.Sc Nursing.",
    },
    {
        "code": "IISER_IAT",
        "name": "IISER Aptitude Test (IAT)",
        "short_name": "IISER IAT",
        "stream": "Medical",
        "metric_type": "RANK",
        "max_score": 240.0,
        "counselling_authority": "JAC IISER Counselling",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 60.0,
        "min_class12_pct_reserved": 55.0,
        "description": "National entrance for BS-MS Dual Degree in Biological Sciences at IISERs.",
    },
    {
        "code": "CUET_UG_BIO",
        "name": "CUET UG (Biological & Life Sciences)",
        "short_name": "CUET UG (Bio)",
        "stream": "Medical",
        "metric_type": "SCORE",
        "max_score": 600.0,
        "counselling_authority": "DU CSAS / BHU CAP",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Central university entrance (PCB domain out of 600) for B.Sc Zoology, Botany, Biochemistry, and Life Sciences.",
    },
    # Commerce
    {
        "code": "CUET_UG",
        "name": "CUET UG (Commerce, Economics & Management)",
        "short_name": "CUET UG",
        "stream": "Commerce",
        "metric_type": "SCORE",
        "max_score": 800.0,
        "counselling_authority": "DU CSAS / BHU CAP / Central Universities",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Common University Entrance Test (out of 800) for SRCC, St. Stephen's, Hindu, SSCBS, BHU, and central universities.",
    },
    {
        "code": "IPMAT_INDORE",
        "name": "IPMAT Indore (Integrated Programme in Management)",
        "short_name": "IPMAT Indore",
        "stream": "Commerce",
        "metric_type": "SCORE",
        "max_score": 360.0,
        "counselling_authority": "IIM Indore / Ranchi / IIFT",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 60.0,
        "min_class12_pct_reserved": 55.0,
        "description": "Aptitude test accepted by IIM Indore, IIM Ranchi, and IIFT Kakinada for 5-year Integrated BBA+MBA.",
    },
    {
        "code": "IPMAT_ROHTAK",
        "name": "IPMAT Rohtak / JIPMAT",
        "short_name": "IPMAT Rohtak",
        "stream": "Commerce",
        "metric_type": "SCORE",
        "max_score": 480.0,
        "counselling_authority": "IIM Rohtak & NTA JIPMAT",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 60.0,
        "min_class12_pct_reserved": 55.0,
        "description": "Entrance test for 5-year Integrated Management programmes at IIM Rohtak, IIM Bodh Gaya, and IIM Jammu.",
    },
    {
        "code": "NPAT",
        "name": "NMIMS NPAT",
        "short_name": "NPAT",
        "stream": "Commerce",
        "metric_type": "RANK",
        "max_score": 120.0,
        "counselling_authority": "SVKM's NMIMS Counselling",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 50.0,
        "description": "NMIMS merit rank entrance for BBA, B.Com (Hons), B.Sc Finance at Mumbai, Bengaluru & Navi Mumbai.",
    },
    {
        "code": "SET_SYMBIOSIS",
        "name": "SET (Symbiosis Entrance Test)",
        "short_name": "SET Symbiosis",
        "stream": "Commerce",
        "metric_type": "SCORE",
        "max_score": 60.0,
        "counselling_authority": "Symbiosis International University",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Entrance test (out of 60) for SCMS Pune, Symbiosis School of Economics, and SCMS Noida.",
    },
    {
        "code": "CHRIST_ET",
        "name": "Christ University Entrance Test (CUET)",
        "short_name": "Christ ET",
        "stream": "Commerce",
        "metric_type": "SCORE",
        "max_score": 120.0,
        "counselling_authority": "Christ University Admissions",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 55.0,
        "min_class12_pct_reserved": 50.0,
        "description": "Entrance & selection score for B.Com (Hons), BBA, and Economics programmes at Christ Bengaluru.",
    },
]

POSTGRADUATE_EXAMS_DATA = [
    {
        "code": "CAT",
        "name": "Common Admission Test",
        "short_name": "CAT",
        "stream": "Postgraduate",
        "metric_type": "PERCENTILE",
        "max_score": 100.0,
        "counselling_authority": "IIMs and participating B-schools",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": False,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Percentile-based entrance exam for MBA/PGDM admissions at IIMs and participating B-schools.",
    },
    {
        "code": "MAT",
        "name": "Management Aptitude Test",
        "short_name": "MAT",
        "stream": "Postgraduate",
        "metric_type": "PERCENTILE",
        "max_score": 100.0,
        "counselling_authority": "AIMA and participating B-schools",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": False,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Percentile-based entrance exam accepted by participating MBA/PGDM institutes.",
    },
    {
        "code": "XAT",
        "name": "Xavier Aptitude Test",
        "short_name": "XAT",
        "stream": "Postgraduate",
        "metric_type": "PERCENTILE",
        "max_score": 100.0,
        "counselling_authority": "XLRI and participating institutes",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": False,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Percentile-based entrance exam for MBA/PGDM admissions at XLRI and participating institutes.",
    },
    {
        "code": "CMAT",
        "name": "Common Management Admission Test",
        "short_name": "CMAT",
        "stream": "Postgraduate",
        "metric_type": "PERCENTILE",
        "max_score": 100.0,
        "counselling_authority": "NTA and participating institutes",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": False,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Percentile-based entrance exam used by participating management institutes.",
    },
    {
        "code": "NMAT",
        "name": "NMAT by GMAC",
        "short_name": "NMAT",
        "stream": "Postgraduate",
        "metric_type": "SCORE",
        "max_score": 360.0,
        "counselling_authority": "GMAC and participating schools",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Scaled-score entrance exam used by NMIMS and other participating management schools.",
    },
]

ADDITIONAL_EXAMS_DATA = [
    {
        "code": "CUET_UG_ARTS",
        "name": "CUET UG (Arts & Humanities)",
        "short_name": "CUET UG",
        "stream": "Arts",
        "metric_type": "SCORE",
        "max_score": 800.0,
        "counselling_authority": "NTA / participating universities",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 45.0,
        "min_class12_pct_reserved": 40.0,
        "description": "Common University Entrance Test for undergraduate arts and humanities programmes at participating universities.",
    },
    {
        "code": "JMI_ENTRANCE",
        "name": "Jamia Millia Islamia Undergraduate Entrance",
        "short_name": "JMI Entrance",
        "stream": "Arts",
        "metric_type": "SCORE",
        "max_score": 100.0,
        "counselling_authority": "Jamia Millia Islamia",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "University entrance test for selected undergraduate arts and humanities programmes.",
    },
    {
        "code": "CHRIST_ET_ARTS",
        "name": "Christ University Entrance Test (Arts)",
        "short_name": "Christ ET",
        "stream": "Arts",
        "metric_type": "SCORE",
        "max_score": 120.0,
        "counselling_authority": "Christ University Admissions",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Entrance and selection score for participating Christ University undergraduate arts programmes.",
    },
    {
        "code": "GATE_PG",
        "name": "Graduate Aptitude Test in Engineering (PG)",
        "short_name": "GATE",
        "stream": "Postgraduate Engineering",
        "metric_type": "SCORE",
        "max_score": 1000.0,
        "counselling_authority": "COAP / CCMT / participating institutions",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "GATE score pathway for M.E. and M.Tech admissions at participating institutions.",
    },
    {
        "code": "CEETA_PG",
        "name": "Common Engineering Entrance Test and Admission (PG)",
        "short_name": "CEETA-PG",
        "stream": "Postgraduate Engineering",
        "metric_type": "SCORE",
        "max_score": 100.0,
        "counselling_authority": "Anna University",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Entrance test pathway for participating Tamil Nadu M.E. and M.Tech admissions.",
    },
    {
        "code": "NEET_PG",
        "name": "National Eligibility cum Entrance Test (Postgraduate)",
        "short_name": "NEET-PG",
        "stream": "Postgraduate Medical",
        "metric_type": "RANK",
        "max_score": 800.0,
        "counselling_authority": "MCC and State Medical Counselling Authorities",
        "supports_rank": True,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "All-India rank pathway for postgraduate medical admissions at participating colleges.",
    },
    {
        "code": "INI_CET",
        "name": "Institute of National Importance Combined Entrance Test",
        "short_name": "INI-CET",
        "stream": "Postgraduate Medical",
        "metric_type": "RANK",
        "max_score": 800.0,
        "counselling_authority": "AIIMS Examination Section",
        "supports_rank": True,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Rank-based entrance pathway for postgraduate medical programmes at participating INIs.",
    },
    {
        "code": "CUET_PG_ARTS",
        "name": "CUET PG (Arts & Humanities)",
        "short_name": "CUET PG",
        "stream": "Postgraduate Arts",
        "metric_type": "SCORE",
        "max_score": 300.0,
        "counselling_authority": "NTA / participating universities",
        "supports_rank": False,
        "supports_percentile": True,
        "supports_score": True,
        "min_class12_pct_general": 50.0,
        "min_class12_pct_reserved": 45.0,
        "description": "Common University Entrance Test for postgraduate arts and humanities programmes at participating universities.",
    },
    {
        "code": "CPGET_ARTS",
        "name": "Telangana Common Post Graduate Entrance Test (Arts)",
        "short_name": "CPGET",
        "stream": "Postgraduate Arts",
        "metric_type": "SCORE",
        "max_score": 100.0,
        "counselling_authority": "Osmania University / Telangana universities",
        "supports_rank": False,
        "supports_percentile": False,
        "supports_score": True,
        "min_class12_pct_general": 45.0,
        "min_class12_pct_reserved": 40.0,
        "description": "Entrance test for postgraduate arts programmes at participating Telangana universities.",
    },
]


# Branch group constants
ENG_BRANCH_DEFS = [
    ("Computer Science and Engineering", "Computer Science / IT", "B.Tech", 4.0, 120),
    ("Electronics and Communication Engineering", "Electronics / ECE", "B.Tech", 4.0, 110),
    ("Electrical Engineering", "Electrical Engineering", "B.Tech", 4.0, 95),
    ("Mechanical Engineering", "Mechanical Engineering", "B.Tech", 4.0, 110),
    ("Civil Engineering", "Civil Engineering", "B.Tech", 4.0, 90),
    ("Chemical Engineering", "Chemical Engineering", "B.Tech", 4.0, 70),
]

CATEGORY_RANK_MULT = {
    "General": 1.0,
    "EWS": 1.28,
    "OBC-NCL": 1.65,
    "SC": 3.45,
    "ST": 5.20,
}

CATEGORY_SCORE_DELTA_RATIO = {
    "General": 1.00,
    "EWS": 0.96,
    "OBC-NCL": 0.93,
    "SC": 0.84,
    "ST": 0.78,
}

YEAR_FACTORS = {
    2021: 0.93,
    2022: 0.96,
    2023: 0.98,
    2024: 1.01,
    2025: 1.00,
}


def _gen_rank_cutoffs(base_closing: float, metric_unit: str = "RANK", quota: str = "AI", is_hs: bool = False) -> List[dict]:
    """Generate 5-year realistic rank cutoffs across 5 categories."""
    rows = []
    # Home state cutoffs in NITs/State colleges are typically 1.45x-1.85x wider (higher rank number)
    quota_mult = 1.65 if is_hs else 1.0
    for cat, cat_mult in CATEGORY_RANK_MULT.items():
        for year, y_factor in YEAR_FACTORS.items():
            # Deterministic slight branch-level variation by year parity
            closing = max(15, round(base_closing * quota_mult * cat_mult * y_factor))
            opening = max(1, round(closing * 0.42))
            rows.append({
                "year": year,
                "category": cat,
                "quota": quota,
                "round_name": "Round 6" if year <= 2023 else "Round 5 / Final",
                "opening_value": float(opening),
                "closing_value": float(closing),
                "metric_unit": metric_unit,
            })
    return rows


def _gen_score_cutoffs(base_closing: float, max_score: float, metric_unit: str = "SCORE", quota: str = "AI") -> List[dict]:
    """Generate 5-year realistic score/percentile cutoffs across 5 categories (higher is better)."""
    rows = []
    for cat, ratio in CATEGORY_SCORE_DELTA_RATIO.items():
        for year, y_factor in YEAR_FACTORS.items():
            # Slight annual difficulty drift
            year_adj = 1.0 + (year - 2023) * 0.006
            closing = min(max_score * 0.995, round(base_closing * ratio * year_adj, 2))
            opening = min(max_score, round(min(max_score, closing * 1.06 + (2.0 if metric_unit == "SCORE" else 0.3)), 2))
            rows.append({
                "year": year,
                "category": cat,
                "quota": quota,
                "round_name": "Final Merit List",
                "opening_value": float(opening),
                "closing_value": float(closing),
                "metric_unit": metric_unit,
            })
    return rows


def _gen_percentile_cutoffs(base_closing: float) -> List[dict]:
    """Generate indicative five-year percentile cutoffs for management admissions."""
    category_factors = {
        "General": 1.0,
        "EWS": 0.98,
        "OBC-NCL": 0.96,
        "SC": 0.88,
        "ST": 0.82,
    }
    year_factors = {2021: 0.995, 2022: 0.998, 2023: 1.0, 2024: 0.997, 2025: 1.001}
    rows = []
    for category, category_factor in category_factors.items():
        for year, year_factor in year_factors.items():
            closing = min(99.9, round(base_closing * category_factor * year_factor, 2))
            rows.append({
                "year": year,
                "category": category,
                "quota": "AI",
                "round_name": "Final Selection",
                "opening_value": max(0.0, round(closing - 1.5, 2)),
                "closing_value": closing,
                "metric_unit": "PERCENTILE",
            })
    return rows


def _build_engineering_catalog():
    """Return (colleges, courses_with_cutoffs) for Engineering."""
    colleges = []
    courses = []  # tuples of (college_slug, exam_code, branch_name, branch_group, degree, duration, intake, counselling, cutoffs)

    # 1. IITs (16 IITs x 6 branches = 96 courses via JEE_ADVANCED)
    iits = [
        ("iit-bombay", "Indian Institute of Technology Bombay", "IIT Bombay", "Mumbai", "Maharashtra", 3, 1958, 230000, 23.5, 65),
        ("iit-delhi", "Indian Institute of Technology Delhi", "IIT Delhi", "New Delhi", "Delhi", 2, 1961, 228000, 22.8, 110),
        ("iit-madras", "Indian Institute of Technology Madras", "IIT Madras", "Chennai", "Tamil Nadu", 1, 1959, 225000, 22.4, 155),
        ("iit-kanpur", "Indian Institute of Technology Kanpur", "IIT Kanpur", "Kanpur", "Uttar Pradesh", 4, 1959, 224000, 21.5, 220),
        ("iit-kharagpur", "Indian Institute of Technology Kharagpur", "IIT Kharagpur", "Kharagpur", "West Bengal", 5, 1951, 222000, 19.8, 390),
        ("iit-roorkee", "Indian Institute of Technology Roorkee", "IIT Roorkee", "Roorkee", "Uttarakhand", 6, 1847, 220000, 19.2, 460),
        ("iit-guwahati", "Indian Institute of Technology Guwahati", "IIT Guwahati", "Guwahati", "Assam", 7, 1994, 221000, 18.6, 580),
        ("iit-hyderabad", "Indian Institute of Technology Hyderabad", "IIT Hyderabad", "Hyderabad", "Telangana", 8, 2008, 223000, 20.1, 640),
        ("iit-bhu", "Indian Institute of Technology (BHU) Varanasi", "IIT BHU", "Varanasi", "Uttar Pradesh", 10, 1919, 218000, 18.4, 980),
        ("iit-indore", "Indian Institute of Technology Indore", "IIT Indore", "Indore", "Madhya Pradesh", 16, 2009, 219000, 17.5, 1320),
        ("iit-dhanbad", "IIT (ISM) Dhanbad", "IIT Dhanbad", "Dhanbad", "Jharkhand", 15, 1926, 216000, 16.5, 2850),
        ("iit-ropar", "Indian Institute of Technology Ropar", "IIT Ropar", "Rupnagar", "Punjab", 22, 2008, 217000, 16.8, 2100),
        ("iit-patna", "Indian Institute of Technology Patna", "IIT Patna", "Patna", "Bihar", 34, 2008, 218000, 16.2, 2650),
        ("iit-mandi", "Indian Institute of Technology Mandi", "IIT Mandi", "Mandi", "Himachal Pradesh", 31, 2009, 217000, 15.8, 2900),
        ("iit-bhubaneswar", "Indian Institute of Technology Bhubaneswar", "IIT Bhubaneswar", "Bhubaneswar", "Odisha", 54, 2008, 218000, 15.4, 3400),
        ("iit-tirupati", "Indian Institute of Technology Tirupati", "IIT Tirupati", "Tirupati", "Andhra Pradesh", 61, 2015, 216000, 14.5, 4200),
    ]
    branch_rank_mult = {
        "Computer Science / IT": 1.0,
        "Electronics / ECE": 1.85,
        "Electrical Engineering": 2.45,
        "Mechanical Engineering": 4.2,
        "Chemical Engineering": 5.6,
        "Civil Engineering": 6.8,
    }
    for slug, name, short, city, state, nirf, est, fee, ctc, base_cs in iits:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": "Government", "institution_category": "IITs",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "Institute of National Importance (INI)",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Top-tier IIT campus with strong research ecosystem and {ctc} LPA median CTC.",
        })
        for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS:
            closing = round(base_cs * branch_rank_mult[bgroup])
            courses.append((
                slug, "JEE_ADVANCED", bname, bgroup, deg, dur, intake, "JoSAA",
                _gen_rank_cutoffs(closing, "RANK", "AI", is_hs=False),
            ))
        # Extra specialized branch so "Any branch" genuinely expands beyond the 6 core branches!
        extra_b = "Aerospace Engineering" if nirf <= 10 else "Metallurgical and Materials Engineering"
        courses.append((
            slug, "JEE_ADVANCED", extra_b, "Aerospace / Metallurgical / Other", "B.Tech", 4.0, 50, "JoSAA",
            _gen_rank_cutoffs(round(base_cs * 7.6), "RANK", "AI", is_hs=False),
        ))

    # 2. NITs (20 NITs x 6+ branches = 130+ courses via JEE_MAIN with HS and OS quotas)
    nits = [
        ("nit-trichy", "National Institute of Technology Tiruchirappalli", "NIT Trichy", "Tiruchirappalli", "Tamil Nadu", 9, 1964, 165000, 17.8, 1200),
        ("nit-surathkal", "National Institute of Technology Karnataka, Surathkal", "NIT Surathkal", "Mangaluru", "Karnataka", 17, 1960, 164000, 17.2, 1650),
        ("nit-warangal", "National Institute of Technology Warangal", "NIT Warangal", "Warangal", "Telangana", 21, 1959, 162000, 16.9, 2100),
        ("nit-rourkela", "National Institute of Technology Rourkela", "NIT Rourkela", "Rourkela", "Odisha", 19, 1961, 160000, 15.8, 3400),
        ("mnnit-allahabad", "Motilal Nehru National Institute of Technology Allahabad", "MNNIT Allahabad", "Prayagraj", "Uttar Pradesh", 60, 1961, 160000, 16.5, 4200),
        ("mnit-jaipur", "Malaviya National Institute of Technology Jaipur", "MNIT Jaipur", "Jaipur", "Rajasthan", 43, 1963, 161000, 14.5, 4800),
        ("nit-calicut", "National Institute of Technology Calicut", "NIT Calicut", "Kozhikode", "Kerala", 25, 1961, 159000, 14.2, 5100),
        ("vnit-nagpur", "Visvesvaraya National Institute of Technology Nagpur", "VNIT Nagpur", "Nagpur", "Maharashtra", 39, 1960, 158000, 13.4, 6200),
        ("svnit-surat", "Sardar Vallabhbhai National Institute of Technology Surat", "SVNIT Surat", "Surat", "Gujarat", 59, 1961, 158000, 13.1, 7100),
        ("nit-kurukshetra", "National Institute of Technology Kurukshetra", "NIT Kurukshetra", "Kurukshetra", "Haryana", 81, 1963, 157000, 13.8, 7600),
        ("nit-delhi", "National Institute of Technology Delhi", "NIT Delhi", "New Delhi", "Delhi", 45, 2010, 162000, 14.9, 6900),
        ("manit-bhopal", "Maulana Azad National Institute of Technology Bhopal", "MANIT Bhopal", "Bhopal", "Madhya Pradesh", 72, 1960, 156000, 12.9, 8400),
        ("nit-durgapur", "National Institute of Technology Durgapur", "NIT Durgapur", "Durgapur", "West Bengal", 44, 1960, 156000, 12.6, 9200),
        ("nit-jamshedpur", "National Institute of Technology Jamshedpur", "NIT Jamshedpur", "Jamshedpur", "Jharkhand", 99, 1960, 155000, 13.2, 9600),
        ("nit-jalandhar", "Dr B R Ambedkar National Institute of Technology Jalandhar", "NIT Jalandhar", "Jalandhar", "Punjab", 58, 1987, 155000, 12.2, 10800),
        ("nit-hamirpur", "National Institute of Technology Hamirpur", "NIT Hamirpur", "Hamirpur", "Himachal Pradesh", 101, 1986, 154000, 11.8, 12200),
        ("nit-silchar", "National Institute of Technology Silchar", "NIT Silchar", "Silchar", "Assam", 40, 1967, 154000, 12.4, 11800),
        ("nit-raipur", "National Institute of Technology Raipur", "NIT Raipur", "Raipur", "Chhattisgarh", 71, 1956, 152000, 11.5, 13400),
        ("nit-patna", "National Institute of Technology Patna", "NIT Patna", "Patna", "Bihar", 55, 1886, 154000, 11.9, 13800),
        ("nit-goa", "National Institute of Technology Goa", "NIT Goa", "Ponda", "Goa", 96, 2010, 156000, 11.6, 14500),
    ]
    nit_branch_mult = {
        "Computer Science / IT": 1.0,
        "Electronics / ECE": 1.75,
        "Electrical Engineering": 2.6,
        "Mechanical Engineering": 3.85,
        "Chemical Engineering": 5.1,
        "Civil Engineering": 6.4,
    }
    for slug, name, short, city, state, nirf, est, fee, ctc, base_cs in nits:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": "Government", "institution_category": "NITs",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "Institute of National Importance (INI)",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Premier NIT offering 50% Home State and 50% Other State JoSAA seats with {ctc} LPA median package.",
        })
        for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS:
            closing_os = round(base_cs * nit_branch_mult[bgroup])
            cutoffs = _gen_rank_cutoffs(closing_os, "RANK", "OS", is_hs=False) + _gen_rank_cutoffs(closing_os, "RANK", "HS", is_hs=True)
            courses.append((slug, "JEE_MAIN", bname, bgroup, deg, dur, intake, "JoSAA / CSAB", cutoffs))
        # Extra specialized branch for "Any branch" expansion
        courses.append((
            slug, "JEE_MAIN", "Production and Industrial Engineering", "Aerospace / Metallurgical / Other", "B.Tech", 4.0, 60, "JoSAA / CSAB",
            _gen_rank_cutoffs(round(base_cs * 7.1), "RANK", "OS", is_hs=False) + _gen_rank_cutoffs(round(base_cs * 7.1), "RANK", "HS", is_hs=True),
        ))

    # 3. IIITs (12 IIITs via JEE_MAIN)
    iiits = [
        ("iiit-hyderabad", "International Institute of Information Technology Hyderabad", "IIIT Hyderabad", "Hyderabad", "Telangana", 47, 1998, 400000, 24.5, 1900, "Private"),
        ("iiit-allahabad", "Indian Institute of Information Technology Allahabad", "IIIT Allahabad", "Prayagraj", "Uttar Pradesh", 87, 1999, 185000, 21.0, 4800, "Government"),
        ("iiit-bangalore", "International Institute of Information Technology Bangalore", "IIIT Bangalore", "Bengaluru", "Karnataka", 74, 1999, 440000, 23.0, 5900, "Private"),
        ("iiit-delhi", "Indraprastha Institute of Information Technology Delhi", "IIIT Delhi", "New Delhi", "Delhi", 85, 2008, 450000, 19.5, 8200, "Government"),
        ("iiitm-gwalior", "ABV-Indian Institute of Information Technology and Management Gwalior", "IIITM Gwalior", "Gwalior", "Madhya Pradesh", 102, 1997, 175000, 16.8, 8600, "Government"),
        ("iiit-lucknow", "Indian Institute of Information Technology Lucknow", "IIIT Lucknow", "Lucknow", "Uttar Pradesh", 110, 2015, 240000, 18.2, 9900, "Government"),
        ("iiitdm-jabalpur", "PDPM IIITDM Jabalpur", "IIITDM Jabalpur", "Jabalpur", "Madhya Pradesh", 97, 2005, 178000, 14.5, 13800, "Government"),
        ("iiit-pune", "Indian Institute of Information Technology Pune", "IIIT Pune", "Pune", "Maharashtra", 120, 2016, 260000, 14.8, 16500, "Government"),
        ("iiitdm-kancheepuram", "IIITDM Kancheepuram", "IIITDM Kancheepuram", "Chennai", "Tamil Nadu", 115, 2007, 172000, 12.6, 17800, "Government"),
        ("iiit-nagpur", "Indian Institute of Information Technology Nagpur", "IIIT Nagpur", "Nagpur", "Maharashtra", 145, 2016, 245000, 12.8, 24500, "Government"),
        ("iiit-sricity", "Indian Institute of Information Technology Sri City", "IIIT Sri City", "Tirupati", "Andhra Pradesh", 140, 2013, 310000, 13.5, 23200, "Government"),
        ("iiit-vadodara", "Indian Institute of Information Technology Vadodara", "IIIT Vadodara", "Gandhinagar", "Gujarat", 138, 2013, 275000, 13.1, 22400, "Government"),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, base_cs, itype in iiits:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": itype, "institution_category": "IIITs",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "INI / NAAC A+",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Specialized IT & Computing institute with {ctc} LPA median placement.",
        })
        courses.append((
            slug, "JEE_MAIN", "Computer Science and Engineering", "Computer Science / IT", "B.Tech", 4.0, 140,
            "JAC Delhi" if slug == "iiit-delhi" else "JoSAA / CSAB",
            _gen_rank_cutoffs(base_cs, "RANK", "AI", is_hs=False),
        ))
        courses.append((
            slug, "JEE_MAIN", "Electronics and Communication Engineering", "Electronics / ECE", "B.Tech", 4.0, 90,
            "JAC Delhi" if slug == "iiit-delhi" else "JoSAA / CSAB",
            _gen_rank_cutoffs(round(base_cs * 1.65), "RANK", "AI", is_hs=False),
        ))
        if slug in ("iiit-allahabad", "iiit-lucknow", "iiitm-gwalior", "iiit-delhi"):
            courses.append((
                slug, "JEE_MAIN", "Information Technology (IT)", "Computer Science / IT", "B.Tech", 4.0, 110,
                "JAC Delhi" if slug == "iiit-delhi" else "JoSAA / CSAB",
                _gen_rank_cutoffs(round(base_cs * 1.18), "RANK", "AI", is_hs=False),
            ))

    # 4. GFTIs (10 GFTIs via JEE_MAIN)
    gftis = [
        ("pec-chandigarh", "Punjab Engineering College (PEC) Chandigarh", "PEC Chandigarh", "Chandigarh", "Chandigarh", 101, 1921, 188000, 13.5, 11500),
        ("bit-mesra", "Birla Institute of Technology, Mesra", "BIT Mesra", "Ranchi", "Jharkhand", 48, 1955, 345000, 12.8, 16800),
        ("iiest-shibpur", "Indian Institute of Engineering Science and Technology Shibpur", "IIEST Shibpur", "Howrah", "West Bengal", 49, 1856, 152000, 11.4, 13200),
        ("jnu-soe", "Jawaharlal Nehru University (School of Engineering)", "JNU Delhi", "New Delhi", "Delhi", 95, 2018, 132000, 11.0, 26000),
        ("iiit-naya-raipur", "Dr. SPM IIIT Naya Raipur", "IIIT Naya Raipur", "Raipur", "Chhattisgarh", 130, 2015, 165000, 12.2, 22800),
        ("uoh-hyderabad", "University of Hyderabad (School of Computer & Info Sciences)", "UoH Hyderabad", "Hyderabad", "Telangana", 112, 1974, 85000, 10.5, 28500),
        ("tezpur-univ", "Tezpur University (School of Engineering)", "Tezpur University", "Tezpur", "Assam", 125, 1994, 72000, 7.8, 44000),
        ("sliet-longowal", "Sant Longowal Institute of Engineering & Technology", "SLIET Longowal", "Sangrur", "Punjab", 76, 1989, 88000, 7.2, 48000),
        ("assam-univ", "Assam University, Silchar", "Assam University", "Silchar", "Assam", 150, 1994, 68000, 6.5, 56000),
        ("gkv-haridwar", "Gurukula Kangri Vishwavidyalaya", "GKV Haridwar", "Haridwar", "Uttarakhand", 175, 1902, 95000, 6.2, 68000),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, base_cs in gftis:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": "Government", "institution_category": "GFTIs",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A / JoSAA GFTI",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Centrally funded technical institute participating in JoSAA/CSAB counselling.",
        })
        for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS[:4]:
            mult = {"Computer Science / IT": 1.0, "Electronics / ECE": 1.55, "Electrical Engineering": 2.1, "Mechanical Engineering": 2.9}[bgroup]
            courses.append((
                slug, "JEE_MAIN", bname, bgroup, deg, dur, intake, "JoSAA / CSAB",
                _gen_rank_cutoffs(round(base_cs * mult), "RANK", "AI", is_hs=False),
            ))

    # 5. State Government Colleges (JEE_MAIN + State CETs)
    state_govts = [
        ("dtu-delhi", "Delhi Technological University (DTU)", "DTU Delhi", "New Delhi", "Delhi", 27, 1941, 229000, 15.6, 5200, "JEE_MAIN", "JAC Delhi"),
        ("nsut-delhi", "Netaji Subhas University of Technology (NSUT)", "NSUT Delhi", "New Delhi", "Delhi", 57, 1983, 232000, 15.2, 5800, "JEE_MAIN", "JAC Delhi"),
        ("hbtu-kanpur", "Harcourt Butler Technical University", "HBTU Kanpur", "Kanpur", "Uttar Pradesh", 132, 1921, 135000, 9.8, 21000, "JEE_MAIN", "HBTU / UPTAC"),
        ("iet-lucknow", "Institute of Engineering and Technology Lucknow", "IET Lucknow", "Lucknow", "Uttar Pradesh", 142, 1984, 92000, 8.9, 28000, "JEE_MAIN", "UPTAC Counselling"),
        ("anna-ceg", "College of Engineering, Guindy (Anna University)", "CEG Anna Univ", "Chennai", "Tamil Nadu", 14, 1794, 58000, 10.5, 11500, "JEE_MAIN", "TNEA / AI Quota"),
        ("cet-trivandrum", "College of Engineering Trivandrum", "CET Trivandrum", "Thiruvananthapuram", "Kerala", 108, 1939, 45000, 8.8, 22500, "JEE_MAIN", "KEAM / AI Quota"),
        ("coep-pune", "COEP Technological University", "COEP Pune", "Pune", "Maharashtra", 77, 1854, 118000, 11.4, 9800, "JEE_MAIN", "MHT-CET CAP"),
        ("vjti-mumbai", "Veermata Jijabai Technological Institute", "VJTI Mumbai", "Mumbai", "Maharashtra", 105, 1887, 86000, 12.1, 11200, "JEE_MAIN", "MHT-CET CAP"),
        ("ict-mumbai", "Institute of Chemical Technology Mumbai", "ICT Mumbai", "Mumbai", "Maharashtra", 41, 1933, 92000, 10.2, 15500, "JEE_MAIN", "MHT-CET / JoSAA"),
        ("jadavpur-univ", "Jadavpur University (Faculty of Engineering & Tech)", "Jadavpur Univ", "Kolkata", "West Bengal", 12, 1955, 12000, 12.8, 180, "WBJEE", "WBJEEB"),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, base_cs, primary_exam, counsel in state_govts:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": "Government", "institution_category": "State Government Colleges",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A++ / State Univ",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Top state government engineering university in {state} with strong ROI and {ctc} LPA median CTC.",
        })
        branch_subset = ENG_BRANCH_DEFS[:5] if slug != "ict-mumbai" else [ENG_BRANCH_DEFS[5]]
        for bname, bgroup, deg, dur, intake in branch_subset:
            mult = {"Computer Science / IT": 1.0, "Electronics / ECE": 1.7, "Electrical Engineering": 2.4, "Mechanical Engineering": 3.4, "Civil Engineering": 4.6, "Chemical Engineering": 1.0}[bgroup]
            if primary_exam == "JEE_MAIN":
                cutoffs = _gen_rank_cutoffs(round(base_cs * mult), "RANK", "OS", is_hs=False) + _gen_rank_cutoffs(round(base_cs * mult * 1.9), "RANK", "HS", is_hs=True)
            else:
                cutoffs = _gen_rank_cutoffs(round(base_cs * mult), "RANK", "OS", is_hs=False) + _gen_rank_cutoffs(round(base_cs * mult * 1.5), "RANK", "HS", is_hs=True)
            courses.append((slug, primary_exam, bname, bgroup, deg, dur, intake, counsel, cutoffs))
        # Also add MHT_CET percentile pathway for COEP, VJTI, ICT
        if slug in ("coep-pune", "vjti-mumbai", "ict-mumbai"):
            for bname, bgroup, deg, dur, intake in branch_subset:
                base_pct = {"Computer Science / IT": 99.65, "Electronics / ECE": 99.1, "Electrical Engineering": 98.4, "Mechanical Engineering": 97.6, "Civil Engineering": 96.2, "Chemical Engineering": 98.6}[bgroup]
                courses.append((
                    slug, "MHT_CET", bname, bgroup, deg, dur, intake, "MHT-CET CAP",
                    _gen_score_cutoffs(base_pct, 100.0, "PERCENTILE", "HS"),
                ))

    # 6. Private Universities (JEE_MAIN + BITSAT + COMEDK + KCET + WBJEE + MHT_CET)
    priv_univs = [
        ("bits-pilani", "BITS Pilani (Pilani Campus)", "BITS Pilani", "Pilani", "Rajasthan", 20, 1964, 545000, 19.5, 326, "BITSAT"),
        ("bits-goa", "BITS Pilani, K K Birla Goa Campus", "BITS Goa", "Zuarinagar", "Goa", 20, 2004, 545000, 17.8, 298, "BITSAT"),
        ("bits-hyderabad", "BITS Pilani, Hyderabad Campus", "BITS Hyderabad", "Hyderabad", "Telangana", 20, 2008, 545000, 17.4, 292, "BITSAT"),
        ("thapar-patiala", "Thapar Institute of Engineering & Technology", "Thapar TIET", "Patiala", "Punjab", 29, 1956, 465000, 11.8, 38000, "JEE_MAIN"),
        ("lnmiit-jaipur", "LNM Institute of Information Technology", "LNMIIT Jaipur", "Jaipur", "Rajasthan", 118, 2002, 410000, 13.4, 29000, "JEE_MAIN"),
        ("daiict-gandhinagar", "Dhirubhai Ambani Institute of ICT (DA-IICT)", "DA-IICT", "Gandhinagar", "Gujarat", 116, 2001, 285000, 14.6, 17500, "JEE_MAIN"),
        ("snu-noida", "Shiv Nadar Institution of Eminence", "Shiv Nadar Univ", "Greater Noida", "Uttar Pradesh", 62, 2011, 440000, 11.2, 48000, "JEE_MAIN"),
        ("jiit-noida", "Jaypee Institute of Information Technology", "JIIT Noida", "Noida", "Uttar Pradesh", 114, 2001, 320000, 9.6, 54000, "JEE_MAIN"),
        ("bennett-noida", "Bennett University (Times Group)", "Bennett Univ", "Greater Noida", "Uttar Pradesh", 160, 2016, 415000, 8.5, 95000, "JEE_MAIN"),
        ("manipal-mit", "Manipal Institute of Technology (MIT)", "Manipal MIT", "Manipal", "Karnataka", 56, 1957, 485000, 11.4, 42000, "JEE_MAIN"),
        ("pes-bangalore", "PES University (Ring Road Campus)", "PES University", "Bengaluru", "Karnataka", 104, 1972, 450000, 12.6, 31000, "JEE_MAIN"),
        ("rvce-bangalore", "R.V. College of Engineering", "RVCE Bengaluru", "Bengaluru", "Karnataka", 99, 1963, 280000, 12.9, 650, "COMEDK"),
        ("bmsce-bangalore", "BMS College of Engineering", "BMSCE Bengaluru", "Bengaluru", "Karnataka", 106, 1946, 275000, 10.8, 1450, "COMEDK"),
        ("msrit-bangalore", "M.S. Ramaiah Institute of Technology", "MSRIT Bengaluru", "Bengaluru", "Karnataka", 75, 1962, 275000, 10.6, 1850, "COMEDK"),
        ("mit-wpu-pune", "MIT World Peace University (MIT-WPU)", "MIT-WPU Pune", "Pune", "Maharashtra", 119, 1983, 355000, 8.2, 72000, "JEE_MAIN"),
        ("heritage-kolkata", "Heritage Institute of Technology", "Heritage Kolkata", "Kolkata", "West Bengal", 180, 2001, 138000, 6.8, 82000, "JEE_MAIN"),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, base_metric, p_exam in priv_univs:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": "Private", "institution_category": "Private Universities",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A+ / NBA",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Leading private engineering institution with strong industry placements ({ctc} LPA median).",
        })
        if p_exam == "BITSAT":
            for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS[:5]:
                delta = {"Computer Science / IT": 0, "Electronics / ECE": -32, "Electrical Engineering": -44, "Mechanical Engineering": -68, "Civil Engineering": -84}[bgroup]
                courses.append((
                    slug, "BITSAT", bname, bgroup, deg, dur, intake, "BITSAT Counselling",
                    _gen_score_cutoffs(base_metric + delta, 390.0, "SCORE", "AI"),
                ))
        elif p_exam == "COMEDK":
            for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS[:4]:
                mult = {"Computer Science / IT": 1.0, "Electronics / ECE": 1.85, "Electrical Engineering": 3.1, "Mechanical Engineering": 5.2}[bgroup]
                courses.append((
                    slug, "COMEDK", bname, bgroup, deg, dur, intake, "COMEDK Counselling",
                    _gen_rank_cutoffs(round(base_metric * mult), "RANK", "AI", is_hs=False),
                ))
                courses.append((
                    slug, "KCET", bname, bgroup, deg, dur, intake, "KEA Karnataka",
                    _gen_rank_cutoffs(round(base_metric * mult * 1.4), "RANK", "HS", is_hs=False),
                ))
        else:
            for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS[:4]:
                mult = {"Computer Science / IT": 1.0, "Electronics / ECE": 1.55, "Electrical Engineering": 2.05, "Mechanical Engineering": 2.6}[bgroup]
                courses.append((
                    slug, "JEE_MAIN", bname, bgroup, deg, dur, intake, "Direct / Institutional Merit",
                    _gen_rank_cutoffs(round(base_metric * mult), "RANK", "AI", is_hs=False),
                ))
            if slug == "pes-bangalore":
                courses.append((slug, "KCET", "Computer Science and Engineering", "Computer Science / IT", "B.Tech", 4.0, 240, "KEA Karnataka", _gen_rank_cutoffs(1350, "RANK", "HS", False)))
            if slug == "mit-wpu-pune":
                courses.append((slug, "MHT_CET", "Computer Science and Engineering", "Computer Science / IT", "B.Tech", 4.0, 240, "MHT-CET / MIT-WPU", _gen_score_cutoffs(95.2, 100.0, "PERCENTILE", "AI")))
            if slug == "heritage-kolkata":
                courses.append((slug, "WBJEE", "Computer Science and Engineering", "Computer Science / IT", "B.Tech", 4.0, 180, "WBJEEB", _gen_rank_cutoffs(4200, "RANK", "AI", False)))

    # 7. Deemed Universities (Unchecked by default in Step 4, shown when selected or "Show all matching")
    deemed = [
        ("vit-vellore", "Vellore Institute of Technology (VIT Vellore)", "VIT Vellore", "Vellore", "Tamil Nadu", 11, 1984, 198000, 9.9, 6500, "VITEEE"),
        ("srm-ktr", "SRM Institute of Science and Technology (KTR)", "SRMIST Chennai", "Chennai", "Tamil Nadu", 13, 1985, 425000, 8.4, 65000, "JEE_MAIN"),
        ("amrita-coimbatore", "Amrita Vishwa Vidyapeetham, Coimbatore", "Amrita Coimbatore", "Coimbatore", "Tamil Nadu", 23, 1994, 360000, 9.2, 46000, "JEE_MAIN"),
        ("sastra-thanjavur", "SASTRA Deemed University", "SASTRA Thanjavur", "Thanjavur", "Tamil Nadu", 38, 1984, 165000, 7.6, 39000, "JEE_MAIN"),
        ("kiit-bhubaneswar", "KIIT Deemed to be University", "KIIT Bhubaneswar", "Bhubaneswar", "Odisha", 37, 1992, 380000, 8.1, 78000, "JEE_MAIN"),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, base_r, p_exam in deemed:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Engineering",
            "institution_type": "Private", "institution_category": "Deemed Universities",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A++ (Deemed)",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Deemed-to-be University with large multi-disciplinary intake and national campus placements.",
        })
        for bname, bgroup, deg, dur, intake in ENG_BRANCH_DEFS[:4]:
            mult = {"Computer Science / IT": 1.0, "Electronics / ECE": 1.65, "Electrical Engineering": 2.3, "Mechanical Engineering": 3.0}[bgroup]
            courses.append((
                slug, p_exam, bname, bgroup, deg, dur, intake, f"{short} Counselling",
                _gen_rank_cutoffs(round(base_r * mult), "RANK", "AI", is_hs=False),
            ))
            if slug == "vit-vellore":
                # Also allow JEE Main fallback comparison for VIT
                courses.append((
                    slug, "JEE_MAIN", bname, bgroup, deg, dur, intake, "VIT Special Merit",
                    _gen_rank_cutoffs(round(32000 * mult), "RANK", "AI", is_hs=False),
                ))

    return _filter_public_catalog(colleges, courses)


def _build_medical_catalog():
    colleges = []
    courses = []

    aiims_ini = [
        ("aiims-delhi", "All India Institute of Medical Sciences, New Delhi", "AIIMS New Delhi", "New Delhi", "Delhi", 1, 1956, 5856, 48, "AIIMS / INI", "Government"),
        ("aiims-jodhpur", "AIIMS Jodhpur", "AIIMS Jodhpur", "Jodhpur", "Rajasthan", 16, 2012, 5856, 490, "AIIMS / INI", "Government"),
        ("aiims-bhubaneswar", "AIIMS Bhubaneswar", "AIIMS Bhubaneswar", "Bhubaneswar", "Odisha", 15, 2012, 5856, 540, "AIIMS / INI", "Government"),
        ("aiims-bhopal", "AIIMS Bhopal", "AIIMS Bhopal", "Bhopal", "Madhya Pradesh", 31, 2012, 5856, 610, "AIIMS / INI", "Government"),
        ("aiims-rishikesh", "AIIMS Rishikesh", "AIIMS Rishikesh", "Rishikesh", "Uttarakhand", 14, 2012, 5856, 780, "AIIMS / INI", "Government"),
        ("aiims-patna", "AIIMS Patna", "AIIMS Patna", "Patna", "Bihar", 26, 2012, 5856, 1450, "AIIMS / INI", "Government"),
        ("aiims-raipur", "AIIMS Raipur", "AIIMS Raipur", "Raipur", "Chhattisgarh", 38, 2012, 5856, 1280, "AIIMS / INI", "Government"),
        ("aiims-nagpur", "AIIMS Nagpur", "AIIMS Nagpur", "Nagpur", "Maharashtra", 42, 2018, 5856, 1320, "AIIMS / INI", "Government"),
        ("jipmer-puducherry", "JIPMER Puducherry", "JIPMER", "Puducherry", "Puducherry", 5, 1823, 12620, 290, "AIIMS / INI", "Government"),
        ("ims-bhu", "Institute of Medical Sciences (IMS-BHU)", "IMS-BHU Varanasi", "Varanasi", "Uttar Pradesh", 7, 1960, 29820, 1080, "AIIMS / INI", "Government"),
    ]
    for slug, name, short, city, state, nirf, est, fee, base_r, icat, itype in aiims_ini:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Medical",
            "institution_type": itype, "institution_category": icat,
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "INI / NMC Approved",
            "annual_fee_inr": fee, "median_package_lpa": 14.5,
            "highlights": f"Institute of National Importance with heavily subsidized tuition (Rs {fee}/yr) and 100% AIQ admission.",
        })
        courses.append((slug, "NEET_UG", "MBBS (Bachelor of Medicine & Bachelor of Surgery)", "MBBS", "MBBS", 5.5, 125, "MCC 100% Central AIQ", _gen_rank_cutoffs(base_r, "RANK", "AI", False)))
        if slug in ("aiims-delhi", "aiims-jodhpur", "aiims-rishikesh"):
            courses.append((slug, "NEET_UG", "B.Sc (Hons) Nursing / Allied Health", "B.Sc Nursing / Allied Health", "B.Sc (Hons)", 4.0, 90, "AIIMS / MCC", _gen_rank_cutoffs(base_r * 35 + 18000, "RANK", "AI", False)))
        if slug == "ims-bhu":
            courses.append((slug, "NEET_UG", "BDS (Bachelor of Dental Surgery)", "BDS", "BDS", 5.0, 63, "MCC Central Quota", _gen_rank_cutoffs(26500, "RANK", "AI", False)))
            courses.append((slug, "NEET_UG", "BAMS (Ayurveda)", "BAMS / AYUSH", "BAMS", 5.5, 75, "AACCC AYUSH", _gen_rank_cutoffs(34000, "RANK", "AI", False)))

    govt_med = [
        ("mamc-delhi", "Maulana Azad Medical College (MAMC)", "MAMC New Delhi", "New Delhi", "Delhi", 24, 1958, 4445, 92),
        ("vmmc-delhi", "VMMC & Safdarjung Hospital", "VMMC New Delhi", "New Delhi", "Delhi", 17, 2001, 41000, 145),
        ("ucms-delhi", "University College of Medical Sciences (UCMS)", "UCMS Delhi", "New Delhi", "Delhi", 32, 1971, 30500, 380),
        ("kem-mumbai", "Seth G.S. Medical College & KEM Hospital", "KEM Mumbai", "Mumbai", "Maharashtra", 20, 1926, 138000, 1150),
        ("grant-mumbai", "Grant Government Medical College & JJ Hospital", "GMC Mumbai", "Mumbai", "Maharashtra", 36, 1845, 138000, 2450),
        ("mmc-chennai", "Madras Medical College", "MMC Chennai", "Chennai", "Tamil Nadu", 10, 1835, 18073, 1850),
        ("bmcri-bangalore", "Bangalore Medical College and Research Institute", "BMCRI Bengaluru", "Bengaluru", "Karnataka", 29, 1955, 65000, 2200),
        ("kgmu-lucknow", "King George's Medical University (KGMU)", "KGMU Lucknow", "Lucknow", "Uttar Pradesh", 19, 1911, 54900, 1780),
        ("mck-kolkata", "Medical College and Hospital, Kolkata", "MCK Kolkata", "Kolkata", "West Bengal", 40, 1835, 9000, 2950),
        ("bjmc-ahmedabad", "B.J. Medical College", "BJMC Ahmedabad", "Ahmedabad", "Gujarat", 44, 1871, 25000, 1650),
        ("sms-jaipur", "Sawai Man Singh (SMS) Medical College", "SMS Jaipur", "Jaipur", "Rajasthan", 41, 1947, 68000, 2100),
        ("osmania-hyderabad", "Osmania Medical College", "Osmania Medical", "Hyderabad", "Telangana", 48, 1846, 15000, 4200),
        ("gmc-trivandrum", "Government Medical College, Thiruvananthapuram", "GMC Trivandrum", "Thiruvananthapuram", "Kerala", 43, 1951, 28000, 3600),
        ("pgims-rohtak", "Pt. B.D. Sharma PGIMS Rohtak", "PGIMS Rohtak", "Rohtak", "Haryana", 49, 1960, 80000, 4800),
        ("scb-cuttack", "SCB Medical College & Hospital", "SCB Cuttack", "Cuttack", "Odisha", 46, 1944, 37000, 5600),
        ("gmc-nagpur", "Government Medical College & Hospital, Nagpur", "GMC Nagpur", "Nagpur", "Maharashtra", 52, 1947, 138000, 6200),
        ("rims-ranchi", "Rajendra Institute of Medical Sciences (RIMS)", "RIMS Ranchi", "Ranchi", "Jharkhand", 58, 1960, 22000, 7400),
        ("stanley-chennai", "Stanley Medical College", "Stanley Chennai", "Chennai", "Tamil Nadu", 45, 1938, 18073, 5200),
        ("gsvm-kanpur", "GSVM Medical College, Kanpur", "GSVM Kanpur", "Kanpur", "Uttar Pradesh", 62, 1955, 36000, 4900),
        ("mc-baroda", "Medical College Baroda", "MC Baroda", "Vadodara", "Gujarat", 64, 1949, 25000, 4400),
        ("spmc-bikaner", "Sardar Patel Medical College, Bikaner", "SPMC Bikaner", "Bikaner", "Rajasthan", 68, 1959, 64000, 3900),
        ("mgm-indore", "MGM Medical College, Indore", "MGM Indore", "Indore", "Madhya Pradesh", 66, 1948, 100000, 5100),
        ("pmch-patna", "Patna Medical College (PMCH)", "PMCH Patna", "Patna", "Bihar", 72, 1925, 18000, 4700),
        ("igmc-shimla", "Indira Gandhi Medical College (IGMC)", "IGMC Shimla", "Shimla", "Himachal Pradesh", 74, 1966, 60000, 5800),
        ("gmch-chandigarh", "Government Medical College & Hospital, Chandigarh", "GMCH Chandigarh", "Chandigarh", "Chandigarh", 34, 1991, 25000, 2850),
        ("gmch-guwahati", "Gauhati Medical College", "GMCH Guwahati", "Guwahati", "Assam", 78, 1960, 24000, 9200),
    ]
    for slug, name, short, city, state, nirf, est, fee, base_r in govt_med:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Medical",
            "institution_type": "Government", "institution_category": "Government Medical Colleges",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NMC / NAAC A+",
            "annual_fee_inr": fee, "median_package_lpa": 12.0,
            "highlights": f"Premier government medical college offering 15% All India Quota (MCC) and 85% State Quota MBBS seats.",
        })
        cutoffs = _gen_rank_cutoffs(base_r, "RANK", "AI", False) + _gen_rank_cutoffs(round(base_r * 1.45 + 1200), "RANK", "HS", True)
        courses.append((slug, "NEET_UG", "MBBS (Bachelor of Medicine & Bachelor of Surgery)", "MBBS", "MBBS", 5.5, 250, "MCC 15% AIQ & State DME", cutoffs))

    # Dental & AYUSH govt
    colleges.append({
        "slug": "maids-delhi", "name": "Maulana Azad Institute of Dental Sciences", "short_name": "MAIDS Delhi",
        "stream": "Medical", "institution_type": "Government", "institution_category": "Government Medical Colleges",
        "city": "New Delhi", "state": "Delhi", "nirf_rank": 3, "established_year": 1983,
        "accreditation": "DCI / NIRF Top Dental", "annual_fee_inr": 4500, "median_package_lpa": 9.5,
        "highlights": "India's #1 government dental institute with 15% AIQ and 85% DU state seats.",
    })
    courses.append(("maids-delhi", "NEET_UG", "BDS (Bachelor of Dental Surgery)", "BDS", "BDS", 5.0, 50, "MCC Dental Counselling", _gen_rank_cutoffs(16500, "RANK", "AI", False) + _gen_rank_cutoffs(24000, "RANK", "HS", True)))

    colleges.append({
        "slug": "nia-jaipur", "name": "National Institute of Ayurveda (Deemed Univ)", "short_name": "NIA Jaipur",
        "stream": "Medical", "institution_type": "Government", "institution_category": "Government Medical Colleges",
        "city": "Jaipur", "state": "Rajasthan", "nirf_rank": 1, "established_year": 1976,
        "accreditation": "Ministry of AYUSH INI", "annual_fee_inr": 38000, "median_package_lpa": 7.2,
        "highlights": "Apex national institute for Ayurveda under AACCC central counselling.",
    })
    courses.append(("nia-jaipur", "NEET_UG", "BAMS (Bachelor of Ayurvedic Medicine & Surgery)", "BAMS / AYUSH", "BAMS", 5.5, 100, "AACCC AYUSH Counselling", _gen_rank_cutoffs(36000, "RANK", "AI", False)))

    # Private & Deemed Medical Colleges
    priv_med = [
        ("cmc-vellore", "Christian Medical College (CMC) Vellore", "CMC Vellore", "Vellore", "Tamil Nadu", 3, 1900, 52000, 12500, "Private Medical Colleges"),
        ("st-johns-bangalore", "St. John's Medical College", "St. John's Bengaluru", "Bengaluru", "Karnataka", 19, 1963, 780000, 16800, "Private Medical Colleges"),
        ("himsr-delhi", "Hamdard Institute of Medical Sciences & Research", "HIMSR New Delhi", "New Delhi", "Delhi", 33, 2012, 1600000, 48000, "Deemed Medical Universities"),
        ("kmc-manipal", "Kasturba Medical College (KMC) Manipal", "KMC Manipal", "Manipal", "Karnataka", 9, 1953, 1770000, 42000, "Deemed Medical Universities"),
        ("kmc-mangalore", "Kasturba Medical College (KMC) Mangalore", "KMC Mangalore", "Mangaluru", "Karnataka", 30, 1955, 1770000, 56000, "Deemed Medical Universities"),
        ("jss-mysuru", "JSS Medical College, Mysuru", "JSS Mysuru", "Mysuru", "Karnataka", 39, 1984, 1850000, 115000, "Deemed Medical Universities"),
        ("srmc-chennai", "Sri Ramachandra Medical College & Research Institute", "SRMC Chennai", "Chennai", "Tamil Nadu", 20, 1985, 2500000, 145000, "Deemed Medical Universities"),
        ("amrita-kochi", "Amrita School of Medicine, Kochi", "Amrita Kochi", "Kochi", "Kerala", 8, 2002, 1900000, 95000, "Deemed Medical Universities"),
        ("kims-bhubaneswar", "Kalinga Institute of Medical Sciences (KIMS)", "KIMS Bhubaneswar", "Bhubaneswar", "Odisha", 25, 2007, 1850000, 165000, "Deemed Medical Universities"),
        ("bvp-pune", "Bharati Vidyapeeth Medical College, Pune", "BVP Pune", "Pune", "Maharashtra", 47, 1989, 2100000, 185000, "Deemed Medical Universities"),
    ]
    for slug, name, short, city, state, nirf, est, fee, base_r, icat in priv_med:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Medical",
            "institution_type": "Private", "institution_category": icat,
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NMC / NAAC A+",
            "annual_fee_inr": fee, "median_package_lpa": 11.5,
            "highlights": f"Renowned private/deemed medical college participating in MCC Deemed / State Private NEET counselling.",
        })
        courses.append((slug, "NEET_UG", "MBBS (Bachelor of Medicine & Bachelor of Surgery)", "MBBS", "MBBS", 5.5, 150, "MCC Deemed / State Counselling", _gen_rank_cutoffs(base_r, "RANK", "AI", False)))
        if slug in ("kmc-manipal", "srmc-chennai", "bvp-pune"):
            courses.append((slug, "NEET_UG", "BDS (Bachelor of Dental Surgery)", "BDS", "BDS", 5.0, 100, "MCC Deemed Dental", _gen_rank_cutoffs(base_r * 3 + 120000, "RANK", "AI", False)))

    # IISERs (IISER_IAT)
    iisers = [
        ("iiser-pune", "IISER Pune", "IISER Pune", "Pune", "Maharashtra", 29, 2006, 98000, 620),
        ("iiser-kolkata", "IISER Kolkata", "IISER Kolkata", "Mohanpur", "West Bengal", 61, 2006, 96000, 980),
        ("iiser-mohali", "IISER Mohali", "IISER Mohali", "SAS Nagar", "Punjab", 64, 2007, 94000, 1450),
        ("iiser-bhopal", "IISER Bhopal", "IISER Bhopal", "Bhopal", "Madhya Pradesh", 60, 2008, 95000, 1780),
        ("iiser-tvm", "IISER Thiruvananthapuram", "IISER TVM", "Thiruvananthapuram", "Kerala", 98, 2008, 94000, 2150),
    ]
    for slug, name, short, city, state, nirf, est, fee, base_r in iisers:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Medical",
            "institution_type": "Government", "institution_category": "AIIMS / INI",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "Institute of National Importance",
            "annual_fee_inr": fee, "median_package_lpa": 9.8,
            "highlights": "Premier pure-science & biological research institute offering 5-year BS-MS Dual Degree.",
        })
        courses.append((slug, "IISER_IAT", "BS-MS Dual Degree in Biological Sciences", "BS-MS Biological Sciences", "BS-MS", 5.0, 180, "JAC IISER", _gen_rank_cutoffs(base_r, "RANK", "AI", False)))

    # CUET Bio colleges
    cuet_bio = [
        ("hindu-du-bio", "Hindu College, University of Delhi", "Hindu College DU", "New Delhi", "Delhi", 1, 1899, 28000, 548, "B.Sc (Hons) Zoology"),
        ("miranda-du-bio", "Miranda House, University of Delhi", "Miranda House DU", "New Delhi", "Delhi", 2, 1948, 22000, 535, "B.Sc (Hons) Botany"),
        ("hansraj-du-bio", "Hansraj College, University of Delhi", "Hansraj College DU", "New Delhi", "Delhi", 12, 1948, 26000, 524, "B.Sc (Hons) Life Sciences"),
        ("venky-du-bio", "Sri Venkateswara College, University of Delhi", "Venkateswara DU", "New Delhi", "Delhi", 15, 1961, 21000, 512, "B.Sc (Hons) Biochemistry"),
        ("bhu-bio", "Banaras Hindu University (Faculty of Science)", "BHU Varanasi", "Varanasi", "Uttar Pradesh", 5, 1916, 12000, 468, "B.Sc (Hons) Biology Group"),
    ]
    for slug, name, short, city, state, nirf, est, fee, base_s, bname in cuet_bio:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Medical",
            "institution_type": "Government", "institution_category": "Government Medical Colleges",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A++ (Central Univ)",
            "annual_fee_inr": fee, "median_package_lpa": 7.5,
            "highlights": "Top central university undergraduate biological sciences honours program via CUET UG.",
        })
        courses.append((slug, "CUET_UG_BIO", bname, "BS-MS Biological Sciences", "B.Sc (Hons)", 3.0, 80, "DU CSAS / BHU CAP", _gen_score_cutoffs(base_s, 600.0, "SCORE", "AI")))

    return _filter_public_catalog(colleges, courses)


def _build_commerce_catalog():
    colleges = []
    courses = []

    # Central Universities (CUET_UG out of 800)
    du_central = [
        ("srcc-delhi", "Shri Ram College of Commerce (SRCC)", "SRCC Delhi", "New Delhi", "Delhi", 1, 1926, 32000, 12.8, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 782.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 774.0),
        ]),
        ("st-stephens-delhi", "St. Stephen's College, Delhi", "St. Stephen's DU", "New Delhi", "Delhi", 3, 1881, 44000, 11.6, [
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 776.0),
        ]),
        ("hindu-commerce", "Hindu College, University of Delhi", "Hindu College DU", "New Delhi", "Delhi", 1, 1899, 28000, 10.4, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 768.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 766.0),
        ]),
        ("lsr-delhi", "Lady Shri Ram College for Women (LSR)", "LSR Delhi", "New Delhi", "Delhi", 10, 1956, 26000, 11.2, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 764.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 762.0),
        ]),
        ("hansraj-commerce", "Hansraj College, University of Delhi", "Hansraj DU", "New Delhi", "Delhi", 12, 1948, 27000, 9.5, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 758.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 754.0),
        ]),
        ("sscbs-delhi", "Shaheed Sukhdev College of Business Studies (SSCBS)", "SSCBS Delhi", "New Delhi", "Delhi", 2, 1987, 29000, 11.4, [
            ("Bachelor of Management Studies (BMS)", "BBA / BMS / Management", "BMS", 645.0),
            ("BBA (Financial Investment Analysis)", "Finance / Accounting", "BBA FIA", 655.0),
        ]),
        ("kmc-delhi", "Kirori Mal College, University of Delhi", "KMC Delhi", "New Delhi", "Delhi", 9, 1954, 18000, 8.6, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 746.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 742.0),
        ]),
        ("ramjas-delhi", "Ramjas College, University of Delhi", "Ramjas DU", "New Delhi", "Delhi", 67, 1917, 19500, 8.2, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 736.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 732.0),
        ]),
        ("venky-delhi", "Sri Venkateswara College, University of Delhi", "Venkateswara DU", "New Delhi", "Delhi", 15, 1961, 18500, 8.4, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 732.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 728.0),
        ]),
        ("gargi-delhi", "Gargi College, University of Delhi", "Gargi DU", "New Delhi", "Delhi", 31, 1967, 17500, 7.2, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 712.0),
            ("B.Com (Programme)", "B.Com (Hons) / B.Com", "B.Com", 690.0),
        ]),
        ("arsd-delhi", "Atma Ram Sanatan Dharma College (ARSD)", "ARSD Delhi", "New Delhi", "Delhi", 5, 1959, 17000, 7.1, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 704.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 698.0),
        ]),
        ("ddu-delhi", "Deen Dayal Upadhyaya College, DU", "DDU Delhi", "New Delhi", "Delhi", 27, 1990, 24000, 7.4, [
            ("Bachelor of Management Studies (BMS)", "BBA / BMS / Management", "BMS", 585.0),
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 692.0),
        ]),
        ("bhu-commerce", "Banaras Hindu University (Faculty of Commerce)", "BHU Varanasi", "Varanasi", "Uttar Pradesh", 5, 1916, 11000, 6.8, [
            ("B.Com (Hons.) Financial Markets", "Finance / Accounting", "B.Com (Hons)", 575.0),
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 548.0),
        ]),
        ("jmi-delhi", "Jamia Millia Islamia", "JMI New Delhi", "New Delhi", "Delhi", 3, 1920, 14000, 7.5, [
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 610.0),
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 590.0),
        ]),
        ("allahabad-univ", "University of Allahabad", "Allahabad Univ", "Prayagraj", "Uttar Pradesh", 94, 1887, 9000, 5.4, [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com", 460.0),
        ]),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, progs in du_central:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Commerce",
            "institution_type": "Government", "institution_category": "Central Universities (DU/BHU)",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A++ (Central Univ)",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Premier Central University commerce & economics college accepting CUET UG scores.",
        })
        for bname, bgroup, deg, base_s in progs:
            courses.append((slug, "CUET_UG", bname, bgroup, deg, 3.0, 140, "DU CSAS / Central CAP", _gen_score_cutoffs(base_s, 800.0, "SCORE", "AI")))

    # IIMs (IPM)
    iims_ipm = [
        ("iim-indore", "Indian Institute of Management Indore", "IIM Indore", "Indore", "Madhya Pradesh", 8, 1996, 560000, 25.4, "IPMAT_INDORE", 204.0, 360.0),
        ("iim-ranchi", "Indian Institute of Management Ranchi", "IIM Ranchi", "Ranchi", "Jharkhand", 17, 2010, 480000, 18.7, "IPMAT_INDORE", 176.0, 360.0),
        ("iift-kakinada", "Indian Institute of Foreign Trade (IIFT) Kakinada", "IIFT Kakinada", "Kakinada", "Andhra Pradesh", 15, 2022, 460000, 17.5, "IPMAT_INDORE", 162.0, 360.0),
        ("iim-rohtak", "Indian Institute of Management Rohtak", "IIM Rohtak", "Rohtak", "Haryana", 12, 2009, 510000, 19.2, "IPMAT_ROHTAK", 392.0, 480.0),
        ("iim-bodhgaya", "Indian Institute of Management Bodh Gaya", "IIM Bodh Gaya", "Bodh Gaya", "Bihar", 33, 2015, 450000, 14.5, "IPMAT_ROHTAK", 322.0, 480.0),
        ("iim-jammu", "Indian Institute of Management Jammu", "IIM Jammu", "Jammu", "Jammu and Kashmir", 42, 2016, 465000, 15.1, "IPMAT_ROHTAK", 328.0, 480.0),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, ex_code, base_s, max_s in iims_ipm:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Commerce",
            "institution_type": "Government", "institution_category": "IIMs (IPM)",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "INI / AMBA / EQUIS",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"5-Year Integrated Programme in Management (BBA+MBA) directly after Class 12.",
        })
        courses.append((slug, ex_code, "Integrated Programme in Management (BBA + MBA)", "Integrated BBA+MBA (IPM)", "BBA + MBA", 5.0, 120, f"{short} IPM Admissions", _gen_score_cutoffs(base_s, max_s, "SCORE", "AI")))

    # State Govt / Aided Commerce Colleges
    state_comm = [
        ("st-xaviers-mumbai", "St. Xavier's College (Autonomous), Mumbai", "St. Xavier's Mumbai", "Mumbai", "Maharashtra", 4, 1869, 42000, 7.8, "CUET_UG", 640.0, 800.0, "SCORE", [
            ("B.M.S. (Management Studies)", "BBA / BMS / Management", "BMS"),
            ("B.Com (Accounting & Finance)", "Finance / Accounting", "B.Com"),
        ]),
        ("loyola-chennai", "Loyola College, Chennai", "Loyola Chennai", "Chennai", "Tamil Nadu", 8, 1925, 38000, 6.8, "CUET_UG", 615.0, 800.0, "SCORE", [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)"),
            ("B.B.A.", "BBA / BMS / Management", "BBA"),
        ]),
        ("goenka-kolkata", "Goenka College of Commerce & Business Admin", "Goenka Kolkata", "Kolkata", "West Bengal", 45, 1905, 8000, 5.8, "CUET_UG", 560.0, 800.0, "SCORE", [
            ("B.Com (Hons.) Accountancy & Finance", "B.Com (Hons) / B.Com", "B.Com (Hons)"),
        ]),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, ex, base_s, max_s, unit, progs in state_comm:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Commerce",
            "institution_type": "Government", "institution_category": "State Government Colleges",
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A++ (Autonomous)",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": "Historic autonomous state/aided commerce institution with strong corporate recruitment.",
        })
        for bname, bgroup, deg in progs:
            courses.append((slug, ex, bname, bgroup, deg, 3.0, 120, "College / State Merit", _gen_score_cutoffs(base_s, max_s, unit, "AI")))

    # Private & Deemed Commerce Universities
    priv_comm = [
        ("nmims-mumbai", "SVKM's NMIMS Anil Surendra Modi School of Commerce", "NMIMS Mumbai", "Mumbai", "Maharashtra", 21, 1981, 355000, 9.8, "NPAT", "RANK", 1200.0, "Deemed Universities", [
            ("BBA (Finance / Marketing)", "BBA / BMS / Management", "BBA", 1.0),
            ("B.Sc Finance", "Finance / Accounting", "B.Sc", 0.72),
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 1.35),
        ]),
        ("nmims-bengaluru", "NMIMS School of Commerce, Bengaluru", "NMIMS Bengaluru", "Bengaluru", "Karnataka", 35, 2010, 315000, 7.6, "NPAT", "RANK", 3200.0, "Deemed Universities", [
            ("BBA", "BBA / BMS / Management", "BBA", 1.0),
            ("B.Sc Finance", "Finance / Accounting", "B.Sc", 0.9),
        ]),
        ("scms-pune", "Symbiosis Centre for Management Studies (SCMS Pune)", "SCMS Pune", "Pune", "Maharashtra", 28, 2004, 345000, 8.4, "SET_SYMBIOSIS", "SCORE", 41.0, "Deemed Universities", [
            ("BBA (Hons.)", "BBA / BMS / Management", "BBA", 1.0),
        ]),
        ("sse-pune", "Symbiosis School of Economics (SSE)", "SSE Pune", "Pune", "Maharashtra", 34, 2008, 275000, 7.9, "SET_SYMBIOSIS", "SCORE", 38.0, "Deemed Universities", [
            ("B.Sc (Economics) Hons.", "Economics (Hons)", "B.Sc (Hons)", 1.0),
        ]),
        ("scms-noida", "Symbiosis Centre for Management Studies, Noida", "SCMS Noida", "Noida", "Uttar Pradesh", 46, 2010, 325000, 7.1, "SET_SYMBIOSIS", "SCORE", 34.0, "Deemed Universities", [
            ("BBA", "BBA / BMS / Management", "BBA", 1.0),
        ]),
        ("christ-central", "Christ University (Central Campus, Bengaluru)", "Christ Central", "Bengaluru", "Karnataka", 60, 1969, 185000, 7.4, "CHRIST_ET", "SCORE", 86.0, "Deemed Universities", [
            ("BBA (Finance & Accountancy)", "BBA / BMS / Management", "BBA", 1.0),
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 0.95),
            ("B.A. Economics (Hons.)", "Economics (Hons)", "B.A. (Hons)", 0.92),
        ]),
        ("christ-bgr", "Christ University (Bannerghatta Road Campus)", "Christ BGR", "Bengaluru", "Karnataka", 60, 2016, 195000, 7.0, "CHRIST_ET", "SCORE", 78.0, "Deemed Universities", [
            ("BBA (Hons.)", "BBA / BMS / Management", "BBA", 1.0),
            ("B.A. Economics (Hons.)", "Economics (Hons)", "B.A. (Hons)", 0.94),
        ]),
        ("ashoka-sonipat", "Ashoka University", "Ashoka Univ", "Sonipat", "Haryana", 30, 2014, 980000, 11.8, "CUET_UG", "SCORE", 705.0, "Private Universities", [
            ("B.A. (Hons.) Economics & Finance", "Economics (Hons)", "B.A. (Hons)", 1.0),
        ]),
        ("flame-pune", "FLAME University", "FLAME Pune", "Pune", "Maharashtra", 65, 2007, 820000, 8.6, "CUET_UG", "SCORE", 580.0, "Private Universities", [
            ("BBA (Finance / Entrepreneurship)", "BBA / BMS / Management", "BBA", 1.0),
            ("B.A. (Hons.) Economics", "Economics (Hons)", "B.A. (Hons)", 0.96),
        ]),
        ("amity-noida", "Amity University, Noida", "Amity Noida", "Noida", "Uttar Pradesh", 49, 2005, 360000, 6.4, "CUET_UG", "SCORE", 440.0, "Private Universities", [
            ("B.Com (Hons.)", "B.Com (Hons) / B.Com", "B.Com (Hons)", 1.0),
            ("BBA", "BBA / BMS / Management", "BBA", 0.98),
        ]),
    ]
    for slug, name, short, city, state, nirf, est, fee, ctc, ex, unit, base_val, icat, progs in priv_comm:
        colleges.append({
            "slug": slug, "name": name, "short_name": short, "stream": "Commerce",
            "institution_type": "Private", "institution_category": icat,
            "city": city, "state": state, "nirf_rank": nirf, "established_year": est,
            "accreditation": "NAAC A+ / Private",
            "annual_fee_inr": fee, "median_package_lpa": ctc,
            "highlights": f"Leading private commerce & management institution with corporate immersion.",
        })
        for bname, bgroup, deg, mult in progs:
            if unit == "RANK":
                cutoffs = _gen_rank_cutoffs(round(base_val * mult), "RANK", "AI", False)
            else:
                max_s = {"CUET_UG": 800.0, "SET_SYMBIOSIS": 60.0, "CHRIST_ET": 120.0}.get(ex, 100.0)
                cutoffs = _gen_score_cutoffs(round(base_val * mult, 1), max_s, "SCORE", "AI")
            courses.append((slug, ex, bname, bgroup, deg, 3.0, 180, f"{short} Admissions", cutoffs))

    return _filter_public_catalog(colleges, courses)

def _build_postgraduate_catalog():
    schools = [
        ("iim-ahmedabad", "Indian Institute of Management Ahmedabad", "IIM Ahmedabad", "Ahmedabad", "Gujarat", 1, 1961, 2600000, 34.4, "IIMs", [("CAT", 99.5)]),
        ("iim-bangalore", "Indian Institute of Management Bangalore", "IIM Bangalore", "Bengaluru", "Karnataka", 2, 1973, 2500000, 35.9, "IIMs", [("CAT", 99.4)]),
        ("iim-calcutta", "Indian Institute of Management Calcutta", "IIM Calcutta", "Kolkata", "West Bengal", 3, 1961, 2700000, 35.1, "IIMs", [("CAT", 99.3)]),
        ("iim-lucknow", "Indian Institute of Management Lucknow", "IIM Lucknow", "Lucknow", "Uttar Pradesh", 4, 1984, 2000000, 32.2, "IIMs", [("CAT", 97.5)]),
        ("fms-delhi", "Faculty of Management Studies, University of Delhi", "FMS Delhi", "New Delhi", "Delhi", 5, 1954, 1200000, 34.1, "University Departments", [("CAT", 98.5)]),
        ("xlri-jamshedpur", "XLRI - Xavier School of Management", "XLRI Jamshedpur", "Jamshedpur", "Jharkhand", 6, 1949, 2500000, 28.0, "Private Business Schools", [("XAT", 95.0)]),
        ("spjimr-mumbai", "S. P. Jain Institute of Management and Research", "SPJIMR Mumbai", "Mumbai", "Maharashtra", 7, 1981, 2200000, 33.0, "Private Business Schools", [("CAT", 95.0), ("XAT", 95.0)]),
        ("mdi-gurgaon", "Management Development Institute, Gurgaon", "MDI Gurgaon", "Gurugram", "Haryana", 8, 1973, 2500000, 25.5, "Private Business Schools", [("CAT", 94.0)]),
        ("xim-bhubaneswar", "XIM University", "XIM Bhubaneswar", "Bhubaneswar", "Odisha", 9, 1987, 2200000, 19.5, "Private Business Schools", [("XAT", 90.0)]),
        ("imt-ghaziabad", "Institute of Management Technology, Ghaziabad", "IMT Ghaziabad", "Ghaziabad", "Uttar Pradesh", 10, 1980, 2000000, 17.3, "Private Business Schools", [("CAT", 90.0), ("XAT", 90.0), ("CMAT", 92.0)]),
        ("jaipuria-noida", "Jaipuria Institute of Management, Noida", "Jaipuria Noida", "Noida", "Uttar Pradesh", 11, 1995, 1500000, 12.0, "Private Business Schools", [("CAT", 75.0), ("MAT", 80.0), ("CMAT", 80.0)]),
        ("welingkar-mumbai", "Prin. L. N. Welingkar Institute of Management Development and Research", "Welingkar Mumbai", "Mumbai", "Maharashtra", 12, 1977, 1400000, 12.0, "Private Business Schools", [("CAT", 80.0), ("MAT", 85.0), ("XAT", 80.0), ("CMAT", 85.0)]),
        ("nmims-mumbai-mba", "NMIMS School of Business Management, Mumbai", "NMIMS Mumbai", "Mumbai", "Maharashtra", 13, 1981, 2400000, 25.1, "Private Business Schools", [("NMAT", 235.0)]),
        ("kj-somaiya-mumbai", "K J Somaiya Institute of Management", "K J Somaiya", "Mumbai", "Maharashtra", 14, 1981, 2000000, 12.8, "Private Business Schools", [("CAT", 85.0), ("XAT", 85.0), ("CMAT", 90.0), ("NMAT", 210.0)]),
        ("tapmi-manipal", "T. A. Pai Management Institute", "TAPMI Manipal", "Manipal", "Karnataka", 15, 1980, 1900000, 14.1, "Private Business Schools", [("CAT", 85.0), ("XAT", 85.0), ("NMAT", 220.0)]),
        ("great-lakes-chennai", "Great Lakes Institute of Management, Chennai", "Great Lakes Chennai", "Chennai", "Tamil Nadu", 16, 2004, 2000000, 17.8, "Private Business Schools", [("CAT", 85.0), ("XAT", 85.0), ("CMAT", 85.0), ("NMAT", 210.0)]),
        ("amity-noida-mba", "Amity Business School, Noida", "Amity Noida", "Noida", "Uttar Pradesh", 17, 2005, 1500000, 8.5, "Private Business Schools", [("CAT", 70.0), ("MAT", 75.0), ("CMAT", 75.0)]),
    ]

    colleges = []
    courses = []
    for slug, name, short_name, city, state, rank, established, fee, median_ctc, category, admissions in schools:
        colleges.append({
            "slug": slug,
            "name": name,
            "short_name": short_name,
            "stream": "Postgraduate",
            "institution_type": "Government" if category == "IIMs" or category == "University Departments" else "Private",
            "institution_category": category,
            "city": city,
            "state": state,
            "nirf_rank": rank,
            "established_year": established,
            "accreditation": "Management Institution",
            "annual_fee_inr": fee,
            "median_package_lpa": median_ctc,
            "highlights": "Postgraduate management admissions. Exam acceptance and eligibility vary by programme and year.",
        })
        for exam_code, cutoff in admissions:
            cutoffs = (
                _gen_score_cutoffs(cutoff, 360.0, "SCORE", "AI")
                if exam_code == "NMAT"
                else _gen_percentile_cutoffs(cutoff)
            )
            courses.append((
                slug,
                exam_code,
                "MBA / PGDM",
                "MBA / PGDM",
                "MBA / PGDM",
                2.0,
                300,
                f"{short_name} Admissions",
                cutoffs,
            ))
    return _filter_public_catalog(colleges, courses)


def _build_exam_linked_catalog(schools):
    colleges = []
    courses = []
    for college, programs in schools:
        colleges.append(college)
        for exam_code, branch_name, branch_group, degree, duration, intake, counselling_body, metric_unit, cutoff, max_score in programs:
            if metric_unit == "RANK":
                cutoffs = _gen_rank_cutoffs(round(cutoff), "RANK", "AI", False)
            elif metric_unit == "PERCENTILE":
                cutoffs = _gen_percentile_cutoffs(cutoff)
            else:
                cutoffs = _gen_score_cutoffs(cutoff, max_score, "SCORE", "AI")
            courses.append((
                college["slug"],
                exam_code,
                branch_name,
                branch_group,
                degree,
                duration,
                intake,
                counselling_body,
                cutoffs,
            ))
    return _filter_public_catalog(colleges, courses)


def _build_undergraduate_arts_catalog():
    schools = [
        ({
            "slug": "hindu-arts",
            "name": "Hindu College, University of Delhi (Arts)",
            "short_name": "Hindu College Arts",
            "stream": "Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 1,
            "established_year": 1899,
            "annual_fee_inr": 30000,
            "median_package_lpa": 10.4,
            "highlights": "Undergraduate arts and humanities programmes. Check current subject combinations and CUET eligibility.",
        }, [
            ("CUET_UG_ARTS", "B.A. (Hons.) English", "English", "B.A. (Hons.)", 3.0, 120, "DU CSAS", "SCORE", 710.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) Political Science", "Political Science", "B.A. (Hons.)", 3.0, 120, "DU CSAS", "SCORE", 725.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) History", "History", "B.A. (Hons.)", 3.0, 120, "DU CSAS", "SCORE", 680.0, 800.0),
        ]),
        ({
            "slug": "miranda-house-arts",
            "name": "Miranda House, University of Delhi (Arts)",
            "short_name": "Miranda House Arts",
            "stream": "Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 2,
            "established_year": 1948,
            "annual_fee_inr": 25000,
            "median_package_lpa": 8.5,
            "highlights": "Women's college with undergraduate arts and humanities programmes.",
        }, [
            ("CUET_UG_ARTS", "B.A. (Hons.) English", "English", "B.A. (Hons.)", 3.0, 120, "DU CSAS", "SCORE", 720.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) Psychology", "Psychology", "B.A. (Hons.)", 3.0, 120, "DU CSAS", "SCORE", 735.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) Political Science", "Political Science", "B.A. (Hons.)", 3.0, 120, "DU CSAS", "SCORE", 715.0, 800.0),
        ]),
        ({
            "slug": "lsr-arts",
            "name": "Lady Shri Ram College for Women (Arts)",
            "short_name": "LSR Arts",
            "stream": "Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 3,
            "established_year": 1956,
            "annual_fee_inr": 28000,
            "median_package_lpa": 10.2,
            "highlights": "Undergraduate humanities and social science programmes through Delhi University admissions.",
        }, [
            ("CUET_UG_ARTS", "B.A. (Hons.) Psychology", "Psychology", "B.A. (Hons.)", 3.0, 100, "DU CSAS", "SCORE", 720.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) English", "English", "B.A. (Hons.)", 3.0, 100, "DU CSAS", "SCORE", 700.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) Political Science", "Political Science", "B.A. (Hons.)", 3.0, 100, "DU CSAS", "SCORE", 715.0, 800.0),
        ]),
        ({
            "slug": "bhu-faculty-arts",
            "name": "Faculty of Arts, Banaras Hindu University",
            "short_name": "BHU Faculty of Arts",
            "stream": "Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "Varanasi",
            "state": "Uttar Pradesh",
            "nirf_rank": 5,
            "established_year": 1916,
            "annual_fee_inr": 12000,
            "median_package_lpa": 6.2,
            "highlights": "Undergraduate arts programmes at a central university; course availability varies by subject.",
        }, [
            ("CUET_UG_ARTS", "B.A. (Hons.) English", "English", "B.A. (Hons.)", 3.0, 100, "BHU CAP", "SCORE", 620.0, 800.0),
            ("CUET_UG_ARTS", "B.A. (Hons.) History", "History", "B.A. (Hons.)", 3.0, 100, "BHU CAP", "SCORE", 590.0, 800.0),
        ]),
        ({
            "slug": "jmi-humanities",
            "name": "Jamia Millia Islamia (Humanities)",
            "short_name": "Jamia Humanities",
            "stream": "Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 4,
            "established_year": 1920,
            "annual_fee_inr": 18000,
            "median_package_lpa": 7.3,
            "highlights": "Selected undergraduate arts programmes use university-specific admission processes.",
        }, [
            ("JMI_ENTRANCE", "B.A. (Hons.) English", "English", "B.A. (Hons.)", 3.0, 80, "Jamia Admissions", "SCORE", 82.0, 100.0),
            ("JMI_ENTRANCE", "B.A. (Hons.) History", "History", "B.A. (Hons.)", 3.0, 80, "Jamia Admissions", "SCORE", 78.0, 100.0),
        ]),
        ({
            "slug": "christ-arts-bengaluru",
            "name": "Christ University (Arts Programmes)",
            "short_name": "Christ Arts",
            "stream": "Arts",
            "institution_type": "Private",
            "institution_category": "Private Universities",
            "city": "Bengaluru",
            "state": "Karnataka",
            "nirf_rank": 30,
            "established_year": 1969,
            "annual_fee_inr": 175000,
            "median_package_lpa": 6.8,
            "highlights": "Private university arts programmes with entrance and selection requirements.",
        }, [
            ("CHRIST_ET_ARTS", "B.A. (Psychology / English)", "Psychology", "B.A.", 3.0, 100, "Christ University Admissions", "SCORE", 88.0, 120.0),
            ("CHRIST_ET_ARTS", "B.A. (Political Science / History)", "Political Science", "B.A.", 3.0, 100, "Christ University Admissions", "SCORE", 84.0, 120.0),
        ]),
    ]
    return _build_exam_linked_catalog(schools)


def _build_postgraduate_engineering_catalog():
    schools = [
        ({
            "slug": "iit-bombay-pg",
            "name": "Indian Institute of Technology Bombay (M.Tech)",
            "short_name": "IIT Bombay PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Government",
            "institution_category": "IITs",
            "city": "Mumbai",
            "state": "Maharashtra",
            "nirf_rank": 1,
            "established_year": 1958,
            "annual_fee_inr": 300000,
            "median_package_lpa": 20.0,
            "highlights": "Postgraduate engineering programmes; admission requirements vary by department.",
        }, [
            ("GATE_PG", "M.Tech Computer Science", "Computer Science / IT", "M.Tech", 2.0, 60, "IIT Bombay Admissions", "SCORE", 780.0, 1000.0),
            ("GATE_PG", "M.Tech Electrical Engineering", "Electrical Engineering", "M.Tech", 2.0, 50, "IIT Bombay Admissions", "SCORE", 740.0, 1000.0),
        ]),
        ({
            "slug": "iit-delhi-pg",
            "name": "Indian Institute of Technology Delhi (M.Tech)",
            "short_name": "IIT Delhi PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Government",
            "institution_category": "IITs",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 2,
            "established_year": 1961,
            "annual_fee_inr": 290000,
            "median_package_lpa": 19.0,
            "highlights": "Postgraduate engineering programmes; GATE score requirements vary by department.",
        }, [
            ("GATE_PG", "M.Tech Computer Science", "Computer Science / IT", "M.Tech", 2.0, 60, "IIT Delhi Admissions", "SCORE", 770.0, 1000.0),
            ("GATE_PG", "M.Tech Mechanical Engineering", "Mechanical Engineering", "M.Tech", 2.0, 50, "IIT Delhi Admissions", "SCORE", 730.0, 1000.0),
        ]),
        ({
            "slug": "iit-madras-pg",
            "name": "Indian Institute of Technology Madras (M.Tech)",
            "short_name": "IIT Madras PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Government",
            "institution_category": "IITs",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "nirf_rank": 3,
            "established_year": 1959,
            "annual_fee_inr": 280000,
            "median_package_lpa": 18.0,
            "highlights": "Postgraduate engineering programmes through GATE and institute admissions.",
        }, [
            ("GATE_PG", "M.Tech Computer Science", "Computer Science / IT", "M.Tech", 2.0, 60, "IIT Madras Admissions", "SCORE", 760.0, 1000.0),
            ("GATE_PG", "M.Tech Civil Engineering", "Civil Engineering", "M.Tech", 2.0, 50, "IIT Madras Admissions", "SCORE", 710.0, 1000.0),
        ]),
        ({
            "slug": "iisc-bangalore-pg",
            "name": "Indian Institute of Science (Engineering PG)",
            "short_name": "IISc Bengaluru PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Government",
            "institution_category": "IITs",
            "city": "Bengaluru",
            "state": "Karnataka",
            "nirf_rank": 4,
            "established_year": 1909,
            "annual_fee_inr": 250000,
            "median_package_lpa": 22.0,
            "highlights": "Selected postgraduate engineering and research programmes use GATE and institute criteria.",
        }, [
            ("GATE_PG", "M.Tech Computer Science", "Computer Science / IT", "M.Tech", 2.0, 40, "IISc Admissions", "SCORE", 800.0, 1000.0),
            ("GATE_PG", "M.Tech Electrical Engineering", "Electrical Engineering", "M.Tech", 2.0, 40, "IISc Admissions", "SCORE", 760.0, 1000.0),
        ]),
        ({
            "slug": "nit-trichy-pg",
            "name": "National Institute of Technology Tiruchirappalli (M.Tech)",
            "short_name": "NIT Trichy PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Government",
            "institution_category": "NITs",
            "city": "Tiruchirappalli",
            "state": "Tamil Nadu",
            "nirf_rank": 9,
            "established_year": 1964,
            "annual_fee_inr": 180000,
            "median_package_lpa": 12.0,
            "highlights": "Postgraduate engineering admissions through GATE and CCMT.",
        }, [
            ("GATE_PG", "M.Tech Computer Science", "Computer Science / IT", "M.Tech", 2.0, 60, "CCMT", "SCORE", 680.0, 1000.0),
            ("GATE_PG", "M.Tech Mechanical Engineering", "Mechanical Engineering", "M.Tech", 2.0, 50, "CCMT", "SCORE", 640.0, 1000.0),
        ]),
        ({
            "slug": "anna-ceg-pg",
            "name": "College of Engineering, Guindy (M.E.)",
            "short_name": "CEG Anna Univ PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Government",
            "institution_category": "State Universities",
            "city": "Chennai",
            "state": "Tamil Nadu",
            "nirf_rank": 14,
            "established_year": 1794,
            "annual_fee_inr": 65000,
            "median_package_lpa": 8.0,
            "highlights": "Postgraduate engineering programmes through GATE or Tamil Nadu CEETA-PG pathways.",
        }, [
            ("CEETA_PG", "M.E. Computer Science", "Computer Science / IT", "M.E.", 2.0, 40, "Anna University Admissions", "SCORE", 78.0, 100.0),
            ("CEETA_PG", "M.E. Mechanical Engineering", "Mechanical Engineering", "M.E.", 2.0, 40, "Anna University Admissions", "SCORE", 72.0, 100.0),
        ]),
        ({
            "slug": "psg-tech-pg",
            "name": "PSG College of Technology (M.E.)",
            "short_name": "PSG Tech PG",
            "stream": "Postgraduate Engineering",
            "institution_type": "Private",
            "institution_category": "Private Universities",
            "city": "Coimbatore",
            "state": "Tamil Nadu",
            "nirf_rank": 25,
            "established_year": 1951,
            "annual_fee_inr": 120000,
            "median_package_lpa": 7.5,
            "highlights": "Postgraduate engineering programmes through GATE and state admission pathways.",
        }, [
            ("GATE_PG", "M.E. Computer Science", "Computer Science / IT", "M.E.", 2.0, 40, "PSG Admissions", "SCORE", 620.0, 1000.0),
            ("CEETA_PG", "M.E. Mechanical Engineering", "Mechanical Engineering", "M.E.", 2.0, 40, "Anna University Admissions", "SCORE", 68.0, 100.0),
        ]),
    ]
    return _build_exam_linked_catalog(schools)


def _build_postgraduate_medical_catalog():
    schools = [
        ({
            "slug": "aiims-delhi-pg",
            "name": "All India Institute of Medical Sciences, New Delhi (PG)",
            "short_name": "AIIMS Delhi PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "AIIMS / INI",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 1,
            "established_year": 1956,
            "annual_fee_inr": 5000,
            "median_package_lpa": None,
            "highlights": "Postgraduate medical programmes with institute-specific INI-CET counselling.",
        }, [
            ("INI_CET", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 80, "AIIMS INI-CET Counselling", "RANK", 150.0, 800.0),
        ]),
        ({
            "slug": "pgimer-chandigarh-pg",
            "name": "Postgraduate Institute of Medical Education and Research",
            "short_name": "PGIMER Chandigarh",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "AIIMS / INI",
            "city": "Chandigarh",
            "state": "Chandigarh",
            "nirf_rank": 2,
            "established_year": 1962,
            "annual_fee_inr": 8000,
            "median_package_lpa": None,
            "highlights": "Postgraduate medical courses through the applicable INI-CET admission process.",
        }, [
            ("INI_CET", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 60, "INI-CET Counselling", "RANK", 300.0, 800.0),
        ]),
        ({
            "slug": "jipmer-pg",
            "name": "JIPMER Puducherry (PG)",
            "short_name": "JIPMER PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "AIIMS / INI",
            "city": "Puducherry",
            "state": "Puducherry",
            "nirf_rank": 5,
            "established_year": 1823,
            "annual_fee_inr": 12000,
            "median_package_lpa": None,
            "highlights": "Postgraduate medical admissions through the applicable INI-CET process.",
        }, [
            ("INI_CET", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 60, "INI-CET Counselling", "RANK", 450.0, 800.0),
        ]),
        ({
            "slug": "nimhans-bengaluru-pg",
            "name": "National Institute of Mental Health and Neuro Sciences (PG)",
            "short_name": "NIMHANS PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "AIIMS / INI",
            "city": "Bengaluru",
            "state": "Karnataka",
            "nirf_rank": 6,
            "established_year": 1925,
            "annual_fee_inr": 15000,
            "median_package_lpa": None,
            "highlights": "Selected postgraduate medical programmes; verify each course's current entrance route.",
        }, [
            ("INI_CET", "MD Psychiatry / Neurosciences", "MD / MS / DNB", "MD", 3.0, 40, "INI-CET Counselling", "RANK", 700.0, 800.0),
        ]),
        ({
            "slug": "mamc-delhi-pg",
            "name": "Maulana Azad Medical College (PG)",
            "short_name": "MAMC Delhi PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "Government Medical Colleges",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 3,
            "established_year": 1958,
            "annual_fee_inr": 20000,
            "median_package_lpa": None,
            "highlights": "MD and MS seats through NEET-PG and applicable counselling.",
        }, [
            ("NEET_PG", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 80, "MCC / State Counselling", "RANK", 2200.0, 800.0),
        ]),
        ({
            "slug": "kgmu-lucknow-pg",
            "name": "King George's Medical University (PG)",
            "short_name": "KGMU Lucknow PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "Government Medical Colleges",
            "city": "Lucknow",
            "state": "Uttar Pradesh",
            "nirf_rank": 4,
            "established_year": 1905,
            "annual_fee_inr": 50000,
            "median_package_lpa": None,
            "highlights": "Postgraduate medical seats through NEET-PG and applicable state counselling.",
        }, [
            ("NEET_PG", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 100, "UP NEET-PG Counselling", "RANK", 6500.0, 800.0),
        ]),
        ({
            "slug": "sms-jaipur-pg",
            "name": "Sawai Man Singh Medical College (PG)",
            "short_name": "SMS Jaipur PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "Government Medical Colleges",
            "city": "Jaipur",
            "state": "Rajasthan",
            "nirf_rank": 5,
            "established_year": 1947,
            "annual_fee_inr": 40000,
            "median_package_lpa": None,
            "highlights": "Postgraduate medical admissions through NEET-PG and Rajasthan counselling.",
        }, [
            ("NEET_PG", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 100, "Rajasthan NEET-PG Counselling", "RANK", 8500.0, 800.0),
        ]),
        ({
            "slug": "bmcri-bengaluru-pg",
            "name": "Bangalore Medical College and Research Institute (PG)",
            "short_name": "BMCRI Bengaluru PG",
            "stream": "Postgraduate Medical",
            "institution_type": "Government",
            "institution_category": "Government Medical Colleges",
            "city": "Bengaluru",
            "state": "Karnataka",
            "nirf_rank": 6,
            "established_year": 1955,
            "annual_fee_inr": 50000,
            "median_package_lpa": None,
            "highlights": "Postgraduate medical admissions through NEET-PG and Karnataka counselling.",
        }, [
            ("NEET_PG", "MD / MS", "MD / MS / DNB", "MD / MS", 3.0, 100, "Karnataka NEET-PG Counselling", "RANK", 10000.0, 800.0),
        ]),
    ]
    return _build_exam_linked_catalog(schools)


def _build_postgraduate_arts_catalog():
    schools = [
        ({
            "slug": "jnu-arts-pg",
            "name": "Jawaharlal Nehru University (Arts PG)",
            "short_name": "JNU Arts PG",
            "stream": "Postgraduate Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 1,
            "established_year": 1969,
            "annual_fee_inr": 12000,
            "median_package_lpa": 8.0,
            "highlights": "Postgraduate arts and social science programmes through CUET-PG and university rules.",
        }, [
            ("CUET_PG_ARTS", "M.A. Political Science", "Political Science", "M.A.", 2.0, 60, "JNU Admissions", "SCORE", 230.0, 300.0),
            ("CUET_PG_ARTS", "M.A. History", "History", "M.A.", 2.0, 60, "JNU Admissions", "SCORE", 220.0, 300.0),
        ]),
        ({
            "slug": "du-arts-pg",
            "name": "University of Delhi (Arts PG)",
            "short_name": "Delhi University Arts PG",
            "stream": "Postgraduate Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "New Delhi",
            "state": "Delhi",
            "nirf_rank": 2,
            "established_year": 1922,
            "annual_fee_inr": 15000,
            "median_package_lpa": 7.5,
            "highlights": "Postgraduate arts departments with CUET-PG and programme-specific eligibility.",
        }, [
            ("CUET_PG_ARTS", "M.A. English", "English", "M.A.", 2.0, 60, "DU Admissions", "SCORE", 220.0, 300.0),
            ("CUET_PG_ARTS", "M.A. History", "History", "M.A.", 2.0, 60, "DU Admissions", "SCORE", 210.0, 300.0),
        ]),
        ({
            "slug": "bhu-arts-pg",
            "name": "Banaras Hindu University (Arts PG)",
            "short_name": "BHU Arts PG",
            "stream": "Postgraduate Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "Varanasi",
            "state": "Uttar Pradesh",
            "nirf_rank": 3,
            "established_year": 1916,
            "annual_fee_inr": 12000,
            "median_package_lpa": 6.5,
            "highlights": "Postgraduate arts programmes at a central university through CUET-PG.",
        }, [
            ("CUET_PG_ARTS", "M.A. English", "English", "M.A.", 2.0, 60, "BHU Admissions", "SCORE", 205.0, 300.0),
            ("CUET_PG_ARTS", "M.A. Psychology", "Psychology", "M.A.", 2.0, 60, "BHU Admissions", "SCORE", 210.0, 300.0),
        ]),
        ({
            "slug": "eflu-arts-pg",
            "name": "English and Foreign Languages University (PG)",
            "short_name": "EFLU Hyderabad PG",
            "stream": "Postgraduate Arts",
            "institution_type": "Government",
            "institution_category": "Central Universities",
            "city": "Hyderabad",
            "state": "Telangana",
            "nirf_rank": 8,
            "established_year": 1958,
            "annual_fee_inr": 18000,
            "median_package_lpa": 6.0,
            "highlights": "Postgraduate language and humanities programmes; confirm current exam and course eligibility.",
        }, [
            ("CUET_PG_ARTS", "M.A. English", "English", "M.A.", 2.0, 50, "EFLU Admissions", "SCORE", 190.0, 300.0),
        ]),
        ({
            "slug": "osmania-arts-pg",
            "name": "Osmania University (Arts PG)",
            "short_name": "Osmania Arts PG",
            "stream": "Postgraduate Arts",
            "institution_type": "Government",
            "institution_category": "State Universities",
            "city": "Hyderabad",
            "state": "Telangana",
            "nirf_rank": 20,
            "established_year": 1918,
            "annual_fee_inr": 10000,
            "median_package_lpa": 5.0,
            "highlights": "Selected postgraduate arts programmes through Telangana CPGET counselling.",
        }, [
            ("CPGET_ARTS", "M.A. English", "English", "M.A.", 2.0, 50, "Osmania University Admissions", "SCORE", 78.0, 100.0),
            ("CPGET_ARTS", "M.A. Political Science", "Political Science", "M.A.", 2.0, 50, "Osmania University Admissions", "SCORE", 72.0, 100.0),
        ]),
        ({
            "slug": "kakatiya-arts-pg",
            "name": "Kakatiya University (Arts PG)",
            "short_name": "Kakatiya Arts PG",
            "stream": "Postgraduate Arts",
            "institution_type": "Government",
            "institution_category": "State Universities",
            "city": "Warangal",
            "state": "Telangana",
            "nirf_rank": 40,
            "established_year": 1976,
            "annual_fee_inr": 8000,
            "median_package_lpa": 4.5,
            "highlights": "Postgraduate arts programmes through Telangana CPGET and university counselling.",
        }, [
            ("CPGET_ARTS", "M.A. History", "History", "M.A.", 2.0, 40, "Kakatiya University Admissions", "SCORE", 68.0, 100.0),
        ]),
    ]
    return _build_exam_linked_catalog(schools)


def _seed_additional_catalog(db: Session) -> None:
    exam_map = {}
    for exam_data in POSTGRADUATE_EXAMS_DATA + ADDITIONAL_EXAMS_DATA:
        exam = db.query(Exam).filter(Exam.code == exam_data["code"]).first()
        if exam is None:
            exam = Exam(**exam_data)
            db.add(exam)
            db.flush()
        exam_map[exam.code] = exam

    catalog_builders = [
        _build_postgraduate_catalog,
        _build_undergraduate_arts_catalog,
        _build_postgraduate_engineering_catalog,
        _build_postgraduate_medical_catalog,
        _build_postgraduate_arts_catalog,
    ]
    catalogs = [builder() for builder in catalog_builders]
    colleges = [college for catalog_colleges, _ in catalogs for college in catalog_colleges]
    courses = [course for _, catalog_courses in catalogs for course in catalog_courses]
    colleges, courses = _filter_public_catalog(colleges, courses)
    college_map = {}
    for college_data in colleges:
        college = db.query(College).filter(College.slug == college_data["slug"]).first()
        if college is None:
            college = College(**college_data)
            db.add(college)
            db.flush()
        college_map[college.slug] = college

    for slug, exam_code, branch_name, branch_group, degree, duration, intake, counselling_body, cutoffs in courses:
        college = college_map[slug]
        exam = exam_map[exam_code]
        existing_course = (
            db.query(Course)
            .filter(
                Course.college_id == college.id,
                Course.exam_id == exam.id,
                Course.branch_name == branch_name,
            )
            .first()
        )
        if existing_course is not None:
            continue
        course = Course(
            college_id=college.id,
            exam_id=exam.id,
            branch_name=branch_name,
            branch_group=branch_group,
            degree=degree,
            duration_years=duration,
            intake=intake,
            counselling_body=counselling_body,
        )
        db.add(course)
        db.flush()
        db.add_all(HistoricalCutoff(course_id=course.id, **cutoff) for cutoff in cutoffs)
    db.commit()


def seed_database(db: Session, force: bool = False) -> Dict[str, int]:
    """Idempotently seed exams, colleges, courses, and 5-year historical cutoffs."""
    private_college_ids = db.query(College.id).filter(College.institution_type == "Private")
    private_course_ids = db.query(Course.id).filter(Course.college_id.in_(private_college_ids))
    db.query(HistoricalCutoff).filter(HistoricalCutoff.course_id.in_(private_course_ids)).delete(synchronize_session=False)
    db.query(Course).filter(Course.college_id.in_(private_college_ids)).delete(synchronize_session=False)
    db.query(College).filter(College.institution_type == "Private").delete(synchronize_session=False)
    db.commit()

    existing_exams = db.query(Exam).count()
    if existing_exams > 0 and not force:
        _seed_additional_catalog(db)
        return {
            "exams": db.query(Exam).count(),
            "colleges": db.query(College).count(),
            "courses": db.query(Course).count(),
            "cutoffs": db.query(HistoricalCutoff).count(),
        }

    if force:
        db.query(HistoricalCutoff).delete()
        db.query(Course).delete()
        db.query(College).delete()
        db.query(Exam).delete()
        db.commit()

    exam_map: Dict[str, Exam] = {}
    for ex in EXAMS_DATA:
        obj = Exam(**ex)
        db.add(obj)
        db.flush()
        exam_map[obj.code] = obj

    eng_colleges, eng_courses = _build_engineering_catalog()
    med_colleges, med_courses = _build_medical_catalog()
    com_colleges, com_courses = _build_commerce_catalog()

    all_colleges = eng_colleges + med_colleges + com_colleges
    all_courses = eng_courses + med_courses + com_courses

    college_map: Dict[str, College] = {}
    for col in all_colleges:
        obj = College(**col)
        db.add(obj)
        db.flush()
        college_map[obj.slug] = obj

    cutoff_objs: List[HistoricalCutoff] = []
    course_count = 0
    for c_slug, ex_code, bname, bgroup, deg, dur, intake, counsel, cutoffs in all_courses:
        col_obj = college_map[c_slug]
        ex_obj = exam_map[ex_code]
        course_obj = Course(
            college_id=col_obj.id,
            exam_id=ex_obj.id,
            branch_name=bname,
            branch_group=bgroup,
            degree=deg,
            duration_years=dur,
            intake=intake,
            counselling_body=counsel,
        )
        db.add(course_obj)
        db.flush()
        course_count += 1
        for cf in cutoffs:
            cutoff_objs.append(HistoricalCutoff(course_id=course_obj.id, **cf))

    db.bulk_save_objects(cutoff_objs)
    db.commit()
    _seed_additional_catalog(db)
    return {
        "exams": db.query(Exam).count(),
        "colleges": db.query(College).count(),
        "courses": db.query(Course).count(),
        "cutoffs": db.query(HistoricalCutoff).count(),
    }
