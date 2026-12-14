from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, Text, ForeignKey, JSON
from sqlalchemy.orm import relationship
from datetime import datetime
from app.database import Base


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String(255), unique=True, index=True, nullable=False)
    username = Column(String(100), unique=True, index=True, nullable=False)
    hashed_password = Column(String(255), nullable=True)  # null for Google-only users
    full_name = Column(String(200), nullable=True)
    google_id = Column(String(100), unique=True, nullable=True, index=True)
    auth_provider = Column(String(20), default="local")  # local | google
    avatar_url = Column(String(500), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    analyses = relationship("Analysis", back_populates="user")


class Problem(Base):
    """Cached Codeforces problems"""
    __tablename__ = "problems"

    id = Column(Integer, primary_key=True, index=True)
    contest_id = Column(Integer, nullable=False)
    index = Column(String(10), nullable=False)
    name = Column(String(300), nullable=False)
    rating = Column(Integer, nullable=True)
    tags = Column(JSON, default=list)
    category = Column(String(50), nullable=True)  # our mapped category
    problem_id = Column(String(30), unique=True, index=True)  # e.g. "1380C"
    url = Column(String(300), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    analyses = relationship("Analysis", back_populates="problem")


class Analysis(Base):
    __tablename__ = "analyses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    problem_id = Column(Integer, ForeignKey("problems.id"), nullable=False)

    # Recommendation
    recommended_name = Column(String(200))
    recommended_complexity = Column(String(50))
    recommended_rationale = Column(Text)
    alternative_name = Column(String(200))
    alternative_complexity = Column(String(50))
    alternative_rationale = Column(Text)

    # Empirical results
    claimed_exp = Column(Float, nullable=True)
    observed_exp = Column(Float, nullable=True)
    fastest = Column(String(200), nullable=True)
    verdict = Column(String(30))  # CONFIRMED / PLAUSIBLE / CONTRADICTED / INCONCLUSIVE
    llm_only_predicted = Column(String(200))
    llm_only_correct = Column(Boolean, default=False)
    agent_correct = Column(Boolean, default=False)

    # Timings (JSON list)
    primary_times = Column(JSON, nullable=True)   # [t500, t1000, t2000, t4000]
    alt_times = Column(JSON, nullable=True)
    primary_error = Column(Text, nullable=True)
    alt_error = Column(Text, nullable=True)

    wall_seconds = Column(Float, nullable=True)
    status = Column(String(30), default="pending")  # pending / running / done / failed
    error_message = Column(Text, nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow)
    completed_at = Column(DateTime, nullable=True)

    user = relationship("User", back_populates="analyses")
    problem = relationship("Problem", back_populates="analyses")