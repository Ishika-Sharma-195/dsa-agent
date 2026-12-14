from pydantic import BaseModel, EmailStr, Field
from typing import Optional, List, Any
from datetime import datetime


# ---------- Auth ----------
class UserCreate(BaseModel):
    email: EmailStr
    username: str = Field(..., min_length=3, max_length=50)
    password: str = Field(..., min_length=6)
    full_name: Optional[str] = None


class UserLogin(BaseModel):
    email: EmailStr
    password: str


class UserOut(BaseModel):
    id: int
    email: str
    username: str
    full_name: Optional[str]
    auth_provider: Optional[str] = "local"
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: UserOut


# ---------- Problems ----------
class ProblemOut(BaseModel):
    id: int
    contest_id: int
    index: str
    name: str
    rating: Optional[int]
    tags: List[str]
    category: Optional[str]
    problem_id: str
    url: Optional[str]

    class Config:
        from_attributes = True


class ProblemList(BaseModel):
    total: int
    items: List[ProblemOut]


# ---------- Analysis ----------
class AnalysisCreate(BaseModel):
    problem_db_id: int


class AnalysisOut(BaseModel):
    id: int
    user_id: int
    problem_id: int
    recommended_name: Optional[str]
    recommended_complexity: Optional[str]
    recommended_rationale: Optional[str]
    alternative_name: Optional[str]
    alternative_complexity: Optional[str]
    alternative_rationale: Optional[str]
    claimed_exp: Optional[float]
    observed_exp: Optional[float]
    fastest: Optional[str]
    verdict: Optional[str]
    llm_only_predicted: Optional[str]
    llm_only_correct: Optional[bool]
    agent_correct: Optional[bool]
    primary_times: Optional[List[float]]
    alt_times: Optional[List[float]]
    primary_error: Optional[str]
    alt_error: Optional[str]
    wall_seconds: Optional[float]
    status: str
    error_message: Optional[str]
    created_at: datetime
    completed_at: Optional[datetime]
    problem: Optional[ProblemOut] = None

    class Config:
        from_attributes = True


class AnalysisList(BaseModel):
    total: int
    items: List[AnalysisOut]


class StatsOut(BaseModel):
    total_analyses: int
    confirmed: int
    plausible: int
    contradicted: int
    inconclusive: int
    llm_only_accuracy: float
    agent_accuracy: float
    improvement_pp: float


class HealthOut(BaseModel):
    status: str
    groq: str
    problems_cached: int
    message: str

class GoogleLogin(BaseModel):
    credential: str  # Google ID token from GIS


class PublicStats(BaseModel):
    total_users: int
    total_analyses: int
    agent_accuracy: float
    llm_only_accuracy: float
    improvement_pp: float
    problems_available: int
