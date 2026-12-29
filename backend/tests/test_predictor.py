import pytest
from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_health_and_seeded_postgres():
    resp = client.get("/api/health")
    assert resp.status_code == 200
    data = resp.json()
    assert data["status"] == "ok"
    assert data["database"] == "postgresql"
    assert data["exams"] >= 15
    assert data["colleges"] >= 150
    assert data["historical_cutoffs"] >= 15000


def test_meta_contains_undergraduate_and_postgraduate_streams_and_defaults():
    resp = client.get("/api/meta")
    assert resp.status_code == 200
    meta = resp.json()
    assert set(meta["streams"].keys()) == {
        "Engineering",
        "Medical",
        "Commerce",
        "Arts",
        "Postgraduate",
        "Postgraduate Engineering",
        "Postgraduate Medical",
        "Postgraduate Arts",
    }
    postgraduate_exams = {exam["code"] for exam in meta["exams"] if exam["stream"] == "Postgraduate"}
    assert postgraduate_exams == {"CAT", "MAT", "XAT", "CMAT", "NMAT"}
    assert {exam["code"] for exam in meta["exams"] if exam["stream"] == "Arts"} == {
        "CUET_UG_ARTS",
        "JMI_ENTRANCE",
        "CHRIST_ET_ARTS",
    }
    eng = meta["streams"]["Engineering"]
    assert eng["default_institution_types"] == ["Government"]
    assert set(eng["default_institution_categories"]) == {
        "IITs",
        "NITs",
        "IIITs",
        "GFTIs",
        "State Government Colleges",
    }
    assert "Deemed Universities" not in eng["default_institution_categories"]
    assert "Any branch" in eng["default_branches"]


@pytest.mark.parametrize(
    ("exam_code", "metric_key", "metric_value", "expected_unit", "has_public_matches"),
    [
        ("CAT", "percentile", 95.0, "PERCENTILE", True),
        ("MAT", "percentile", 80.0, "PERCENTILE", False),
        ("XAT", "percentile", 90.0, "PERCENTILE", False),
        ("CMAT", "percentile", 85.0, "PERCENTILE", False),
        ("NMAT", "score", 250.0, "SCORE", False),
    ],
)
def test_postgraduate_exam_prediction_returns_only_public_management_colleges(
    exam_code, metric_key, metric_value, expected_unit, has_public_matches
):
    response = client.post(
        "/api/predict",
        json={
            "stream": "Postgraduate",
            "category": "General",
            "gender": "Female",
            "domicile_state": "Jharkhand",
            "qualification_percentage": 70.0,
            "exam_records": [{"exam_code": exam_code, "exam_year": 2025, metric_key: metric_value}],
            "preferences": {
                "institution_types": ["Government"],
                "institution_categories": [],
                "branches": ["MBA / PGDM"],
                "location_preference": "All India",
                "selected_states": [],
                "preferred_college_ids": [],
                "show_all_matching": False,
            },
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["qualification_label"] == "Bachelor's degree percentage"
    assert data["qualification_percentage"] == 70.0
    assert (data["total_results"] > 0) is has_public_matches
    assert all(result["exam_code"] == exam_code for result in data["results"])
    assert all(result["degree"] == "MBA / PGDM" for result in data["results"])
    assert all(result["metric_unit"] == expected_unit for result in data["results"])
    assert all(result["institution_type"] == "Government" for result in data["results"])
    if exam_code == "CAT":
        assert any("IIM" in result["college_short_name"] for result in data["results"])


@pytest.mark.parametrize(
    ("stream", "exam_code", "metric_key", "metric_value", "expected_unit", "degrees"),
    [
        ("Arts", "CUET_UG_ARTS", "score", 700.0, "SCORE", ("B.A. (Hons.)",)),
        ("Arts", "JMI_ENTRANCE", "score", 85.0, "SCORE", ("B.A. (Hons.)",)),
        ("Postgraduate Engineering", "GATE_PG", "score", 750.0, "SCORE", ("M.Tech", "M.E.")),
        ("Postgraduate Engineering", "CEETA_PG", "score", 75.0, "SCORE", ("M.E.",)),
        ("Postgraduate Medical", "NEET_PG", "air_rank", 10000.0, "RANK", ("MD / MS",)),
        ("Postgraduate Medical", "INI_CET", "air_rank", 300.0, "RANK", ("MD / MS", "MD")),
        ("Postgraduate Arts", "CUET_PG_ARTS", "score", 230.0, "SCORE", ("M.A.",)),
        ("Postgraduate Arts", "CPGET_ARTS", "score", 78.0, "SCORE", ("M.A.",)),
    ],
)
def test_arts_and_postgraduate_disciplines_return_matching_colleges(
    stream, exam_code, metric_key, metric_value, expected_unit, degrees
):
    response = client.post(
        "/api/predict",
        json={
            "stream": stream,
            "category": "General",
            "gender": "Female",
            "domicile_state": "Jharkhand",
            "qualification_percentage": 70.0,
            "exam_records": [{"exam_code": exam_code, "exam_year": 2025, metric_key: metric_value}],
            "preferences": {
                "institution_types": ["Government"],
                "institution_categories": [],
                "branches": [],
                "location_preference": "All India",
                "selected_states": [],
                "preferred_college_ids": [],
                "show_all_matching": False,
            },
        },
    )
    assert response.status_code == 200
    data = response.json()
    assert data["stream"] == stream
    assert data["qualification_label"] == ("Bachelor's degree percentage" if stream.startswith("Postgraduate") else "Class 12 percentage")
    assert data["total_results"] > 0
    assert all(result["exam_code"] == exam_code for result in data["results"])
    assert {result["degree"] for result in data["results"]}.issubset(set(degrees))
    assert all(result["metric_unit"] == expected_unit for result in data["results"])


def test_jee_main_top_100_no_duplicates_and_any_branch_expands():
    payload = {
        "stream": "Engineering",
        "category": "General",
        "domicile_state": "Maharashtra",
        "class12_percentage": 90.0,
        "exam_records": [
            {"exam_code": "JEE_MAIN", "exam_year": 2025, "air_rank": 15000}
        ],
        "preferences": {
            "institution_types": ["Government"],
            "institution_categories": [
                "IITs", "NITs", "IIITs", "GFTIs", "State Government Colleges"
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
            "location_preference": "All India",
            "selected_states": [],
            "preferred_college_ids": [],
            "show_all_matching": False,
        },
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    assert 40 <= data["total_results"] <= 100
    # Ensure no duplicate college-course-exam entries
    keys = [(r["college_id"], r["exam_code"], r["branch_name"]) for r in data["results"]]
    assert len(keys) == len(set(keys))
    # Ensure Home State quota applied for Maharashtra colleges (e.g., VNIT Nagpur / COEP Pune)
    mh_rows = [r for r in data["results"] if r["state"] == "Maharashtra"]
    assert any("Home State (Maharashtra)" in r["quota"] for r in mh_rows)
    # Ensure Any branch expands to include non-core branches like Production & Industrial Engineering
    assert any(r["branch_group"] == "Aerospace / Metallurgical / Other" for r in data["results"])
    # Ensure Deemed Universities excluded by default
    assert all(r["institution_category"] != "Deemed Universities" for r in data["results"])

    # Verify PDF and Excel exports work for this session
    sid = data["session_id"]
    pdf_resp = client.get(f"/api/predictions/{sid}/export/pdf")
    assert pdf_resp.status_code == 200
    assert pdf_resp.content[:4] == b"%PDF"

    xlsx_resp = client.get(f"/api/predictions/{sid}/export/excel")
    assert xlsx_resp.status_code == 200
    assert xlsx_resp.content[:2] == b"PK"


def test_multi_exam_pathway_and_show_all_matching():
    payload = {
        "stream": "Engineering",
        "category": "OBC-NCL",
        "domicile_state": "Karnataka",
        "class12_percentage": 88.0,
        "exam_records": [
            {"exam_code": "JEE_MAIN", "exam_year": 2025, "air_rank": 18000},
            {"exam_code": "BITSAT", "exam_year": 2025, "score": 285},
        ],
        "preferences": {
            "institution_types": ["Government"],
            "institution_categories": ["NITs"],
            "branches": ["Computer Science / IT"],
            "location_preference": "Home State",
            "selected_states": [],
            "preferred_college_ids": [],
            "show_all_matching": True,
        },
    }
    resp = client.post("/api/predict", json=payload)
    assert resp.status_code == 200
    data = resp.json()
    exam_codes_seen = {r["exam_code"] for r in data["results"]}
    assert exam_codes_seen == {"JEE_MAIN"}
    # Check cutoff systems are kept distinct per row
    for r in data["results"]:
        if r["exam_code"] == "BITSAT":
            assert r["metric_unit"] == "SCORE"
        if r["exam_code"] == "JEE_MAIN":
            assert r["metric_unit"] == "RANK"


def test_medical_and_commerce_streams_and_enquiry():
    med = client.post(
        "/api/predict",
        json={
            "stream": "Medical",
            "category": "General",
            "domicile_state": "Delhi",
            "class12_percentage": 92.0,
            "exam_records": [{"exam_code": "NEET_UG", "exam_year": 2025, "air_rank": 4200}],
            "preferences": {
                "institution_types": ["Government"],
                "institution_categories": ["AIIMS / INI", "Government Medical Colleges"],
                "branches": ["MBBS"],
                "location_preference": "All India",
                "selected_states": [],
                "preferred_college_ids": [],
                "show_all_matching": False,
            },
        },
    )
    assert med.status_code == 200
    assert med.json()["total_results"] > 10

    com = client.post(
        "/api/predict",
        json={
            "stream": "Commerce",
            "category": "General",
            "domicile_state": "Uttar Pradesh",
            "class12_percentage": 91.0,
            "exam_records": [
                {"exam_code": "CUET_UG", "exam_year": 2025, "score": 730},
                {"exam_code": "IPMAT_INDORE", "exam_year": 2025, "score": 182},
            ],
            "preferences": {
                "institution_types": ["Government"],
                "institution_categories": ["Central Universities (DU/BHU)", "IIMs (IPM)"],
                "branches": ["Any branch"],
                "location_preference": "All India",
                "selected_states": [],
                "preferred_college_ids": [],
                "show_all_matching": False,
            },
        },
    )
    assert com.status_code == 200
    com_data = com.json()
    assert com_data["total_results"] >= 10

    enq = client.post(
        "/api/enquiries",
        json={
            "prediction_session_id": com_data["session_id"],
            "student_name": "Ananya Verma",
            "phone": "+91 9876543210",
            "email": "ananya@example.com",
            "state": "Uttar Pradesh",
            "stream": "Commerce",
            "target_exams": "CUET UG, IPMAT Indore",
            "preferred_colleges_note": "Target DU North Campus & IIM Ranchi",
        },
    )
    assert enq.status_code == 200
    assert enq.json()["status"] == "New"
