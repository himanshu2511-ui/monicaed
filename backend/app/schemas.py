from datetime import datetime
from typing import Any, Dict, List, Literal, Optional
from pydantic import AliasChoices, BaseModel, ConfigDict, Field


StreamType = Literal[
    "Engineering",
    "Medical",
    "Commerce",
    "Arts",
    "Postgraduate",
    "Postgraduate Engineering",
    "Postgraduate Medical",
    "Postgraduate Arts",
]
CategoryType = Literal["General", "OBC-NCL", "SC", "ST", "EWS"]
GenderType = Literal["Male", "Female"]


class ExamOut(BaseModel):
    id: int
    code: str
    name: str
    short_name: str
    stream: str
    metric_type: str
    max_score: Optional[float] = None
    counselling_authority: str
    supports_rank: bool
    supports_percentile: bool
    supports_score: bool
    min_class12_pct_general: float
    min_class12_pct_reserved: float
    description: str

    model_config = ConfigDict(from_attributes=True)


class ExamScoreInput(BaseModel):
    exam_code: str
    exam_year: int = Field(default=2025, ge=2020, le=2030)
    air_rank: Optional[float] = Field(default=None, gt=0)
    percentile: Optional[float] = Field(default=None, ge=0.0, le=100.0)
    score: Optional[float] = Field(default=None, ge=0.0)


class CollegePreferencesInput(BaseModel):
    institution_types: List[str] = Field(default_factory=lambda: ["Government", "Semi-Government"])
    institution_categories: List[str] = Field(default_factory=list)
    branches: List[str] = Field(default_factory=list)
    location_preference: Literal["All India", "Home State", "Selected States"] = "All India"
    selected_states: List[str] = Field(default_factory=list)
    preferred_college_ids: List[int] = Field(default_factory=list)
    show_all_matching: bool = False


class PredictionRequest(BaseModel):
    stream: StreamType
    category: CategoryType = "General"
    gender: GenderType = "Female"
    domicile_state: str
    qualification_percentage: float = Field(
        ge=0.0,
        le=100.0,
        validation_alias=AliasChoices("qualification_percentage", "class12_percentage"),
    )
    exam_records: List[ExamScoreInput] = Field(min_length=1)
    preferences: CollegePreferencesInput


class CutoffYearPoint(BaseModel):
    year: int
    opening_value: Optional[float] = None
    closing_value: float
    round_name: str


class PredictionItem(BaseModel):
    rank_order: int
    course_id: int
    college_id: int
    college_name: str
    college_short_name: str
    city: str
    state: str
    institution_type: str
    institution_category: str
    nirf_rank: Optional[int] = None
    accreditation: str
    annual_fee_inr: int
    median_package_lpa: Optional[float] = None
    branch_name: str
    branch_group: str
    degree: str
    duration_years: float
    intake: int
    exam_code: str
    exam_name: str
    counselling_body: str
    quota: str
    category: str
    metric_unit: str
    student_metric_value: float
    student_metric_display: str
    latest_closing_value: float
    five_year_avg_closing: float
    five_year_min_closing: float
    five_year_max_closing: float
    trend_direction: Literal["Rising Competition", "Stable", "Relaxing"]
    prediction_tier: Literal["High Chance", "Moderate Chance", "Reach", "Borderline"]
    probability_pct: int
    matches_college_preferences: bool
    eligibility_note: str
    cutoff_history: List[CutoffYearPoint]


class ExamPathwaySummary(BaseModel):
    exam_code: str
    exam_name: str
    counselling_authority: str
    metric_type: str
    student_metric_display: str
    eligible_qualification: bool
    eligible_class12: bool
    eligibility_message: str
    total_found: int
    tier_counts: Dict[str, int]


class PredictionResponse(BaseModel):
    session_id: str
    stream: str
    category: str
    gender: GenderType
    domicile_state: str
    qualification_label: str
    qualification_percentage: float
    class12_percentage: float
    total_results: int
    pathway_summaries: List[ExamPathwaySummary]
    ai_guidance_summary: List[str]
    results: List[PredictionItem]
    preferences_applied: CollegePreferencesInput


class EnquiryCreate(BaseModel):
    prediction_session_id: Optional[str] = None
    student_name: str = Field(min_length=2, max_length=120)
    phone: str = Field(min_length=7, max_length=30)
    email: str = Field(min_length=4, max_length=160)
    state: str
    stream: str
    target_exams: str = ""
    preferred_colleges_note: str = ""


class EnquiryOut(BaseModel):
    id: int
    created_at: datetime
    prediction_session_id: Optional[str] = None
    student_name: str
    phone: str
    email: str
    state: str
    stream: str
    target_exams: str
    preferred_colleges_note: str
    status: str
    counsellor_notes: str

    model_config = ConfigDict(from_attributes=True)


class EnquiryUpdate(BaseModel):
    status: Literal["New", "Contacted", "Session Scheduled", "Enrolled"]
    counsellor_notes: Optional[str] = None


class CollegeCreate(BaseModel):
    name: str
    short_name: str
    stream: StreamType
    institution_type: Literal["Government", "Semi-Government"]
    institution_category: str
    city: str
    state: str
    nirf_rank: Optional[int] = None
    established_year: Optional[int] = None
    accreditation: str = "NAAC A+"
    annual_fee_inr: int
    median_package_lpa: Optional[float] = None
    website: str = ""
    highlights: str = ""


class CutoffUpsert(BaseModel):
    course_id: int
    year: int = Field(ge=2020, le=2026)
    category: CategoryType
    quota: Literal["AI", "HS", "OS"]
    round_name: str = "Final Round"
    opening_value: Optional[float] = None
    closing_value: float
    metric_unit: Literal["RANK", "SCORE", "PERCENTILE"]
