import os
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv

load_dotenv(override=True)

from app.database import init_db, SessionLocal
from app.routers import auth, problems, analyses
from app.codeforces import sync_problems
from app.models import Problem
from app.schemas import HealthOut, PublicStats
from app.models import User, Analysis


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    init_db()
    # Seed problems if empty
    db = SessionLocal()
    try:
        count = db.query(Problem).count()
        if count < 20:
            print("Seeding Codeforces problems (first run)...")
            try:
                added = sync_problems(db, max_total=80)
                print(f"Seeded {added} problems. Total now: {db.query(Problem).count()}")
            except Exception as e:
                print(f"Could not seed problems (offline?): {e}")
    finally:
        db.close()
    yield
    # Shutdown


app = FastAPI(
    title="DSA Agent API",
    description="Agentic AI for Algorithm Selection & Empirical Verification",
    version="1.0.0",
    lifespan=lifespan,
)

origins = os.getenv("CORS_ORIGINS", "http://localhost:5173,http://localhost:3000,http://127.0.0.1:5173").split(",")

app.add_middleware(
    CORSMiddleware,
    allow_origins=[o.strip() for o in origins if o.strip()],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(problems.router)
app.include_router(analyses.router)


@app.get("/api/health", response_model=HealthOut)
def health():
    db = SessionLocal()
    try:
        n = db.query(Problem).count()
    finally:
        db.close()
    groq_ok = "ok" if os.getenv("GROQ_API_KEY") else "missing"
    return HealthOut(
        status="ok",
        groq=groq_ok,
        problems_cached=n,
        message="DSA Agent backend is running",
    )




@app.get("/api/public/stats", response_model=PublicStats)
def public_stats():
    """Open stats for the landing page — no auth required."""
    db = SessionLocal()
    try:
        users = db.query(User).count()
        problems = db.query(Problem).count()
        rows = db.query(Analysis).filter(Analysis.status == "done").all()
        n = len(rows)
        if n == 0:
            return PublicStats(
                total_users=users,
                total_analyses=0,
                agent_accuracy=0.0,
                llm_only_accuracy=0.0,
                improvement_pp=0.0,
                problems_available=problems,
            )
        llm_c = sum(1 for r in rows if r.llm_only_correct)
        agent_c = sum(1 for r in rows if r.agent_correct)
        return PublicStats(
            total_users=users,
            total_analyses=n,
            agent_accuracy=round(agent_c / n * 100, 1),
            llm_only_accuracy=round(llm_c / n * 100, 1),
            improvement_pp=round((agent_c - llm_c) / n * 100, 1),
            problems_available=problems,
        )
    finally:
        db.close()

@app.get("/")
def root():
    return {
        "name": "DSA Agent API",
        "docs": "/docs",
        "health": "/api/health",
    }