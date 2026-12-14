from fastapi import APIRouter, Depends, HTTPException, BackgroundTasks
from sqlalchemy.orm import Session
from datetime import datetime
from typing import Optional

from app.database import get_db, SessionLocal
from app.models import Analysis, Problem, User
from app.schemas import AnalysisCreate, AnalysisOut, AnalysisList, StatsOut
from app.auth import get_current_active_user
from app.codeforces import get_problem_text
from app.agent import run_full_pipeline

router = APIRouter(prefix="/api/analyses", tags=["analyses"])


def _run_analysis_task(analysis_id: int):
    """Background worker: execute the full agent pipeline."""
    db = SessionLocal()
    try:
        analysis = db.query(Analysis).filter(Analysis.id == analysis_id).first()
        if not analysis:
            return
        problem = db.query(Problem).filter(Problem.id == analysis.problem_id).first()
        if not problem:
            analysis.status = "failed"
            analysis.error_message = "Problem not found"
            db.commit()
            return

        analysis.status = "running"
        db.commit()

        text = get_problem_text(problem)
        try:
            verdict = run_full_pipeline(text)
            analysis.recommended_name = verdict.primary_name
            analysis.recommended_complexity = verdict.primary_complexity
            analysis.recommended_rationale = verdict.primary_rationale
            analysis.alternative_name = verdict.alt_name
            analysis.alternative_complexity = verdict.alt_complexity
            analysis.alternative_rationale = verdict.alt_rationale
            analysis.claimed_exp = verdict.claimed_exp
            analysis.observed_exp = verdict.observed_exp if verdict.observed_exp == verdict.observed_exp else None
            analysis.fastest = verdict.fastest
            analysis.verdict = verdict.verdict
            analysis.llm_only_predicted = verdict.llm_only_predicted
            analysis.llm_only_correct = verdict.llm_only_correct
            analysis.agent_correct = verdict.agent_correct
            analysis.primary_times = verdict.primary_times
            analysis.alt_times = verdict.alt_times
            analysis.primary_error = verdict.primary_error
            analysis.alt_error = verdict.alt_error
            analysis.wall_seconds = verdict.wall_s
            analysis.status = "done"
            analysis.completed_at = datetime.utcnow()
        except Exception as e:
            analysis.status = "failed"
            analysis.error_message = str(e)[:500]
            analysis.completed_at = datetime.utcnow()
        db.commit()
    finally:
        db.close()


@router.post("", response_model=AnalysisOut, status_code=201)
def create_analysis(
    payload: AnalysisCreate,
    background_tasks: BackgroundTasks,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    problem = db.query(Problem).filter(Problem.id == payload.problem_db_id).first()
    if not problem:
        raise HTTPException(status_code=404, detail="Problem not found")

    # Reuse recent successful analysis for same user+problem (save quota)
    existing = (
        db.query(Analysis)
        .filter(
            Analysis.user_id == current_user.id,
            Analysis.problem_id == problem.id,
            Analysis.status == "done",
        )
        .order_by(Analysis.created_at.desc())
        .first()
    )
    if existing and existing.created_at and (datetime.utcnow() - existing.created_at).total_seconds() < 3600 * 24:
        return AnalysisOut.model_validate(existing)

    analysis = Analysis(
        user_id=current_user.id,
        problem_id=problem.id,
        status="pending",
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    background_tasks.add_task(_run_analysis_task, analysis.id)
    return AnalysisOut.model_validate(analysis)


@router.get("", response_model=AnalysisList)
def list_my_analyses(
    skip: int = 0,
    limit: int = 20,
    status: Optional[str] = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Analysis).filter(Analysis.user_id == current_user.id)
    if status:
        q = q.filter(Analysis.status == status)
    total = q.count()
    items = (
        q.order_by(Analysis.created_at.desc())
        .offset(skip)
        .limit(limit)
        .all()
    )
    # Attach problem for convenience
    result = []
    for a in items:
        out = AnalysisOut.model_validate(a)
        if a.problem:
            from app.schemas import ProblemOut
            out.problem = ProblemOut.model_validate(a.problem)
        result.append(out)
    return AnalysisList(total=total, items=result)


@router.get("/stats", response_model=StatsOut)
def my_stats(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    rows = db.query(Analysis).filter(
        Analysis.user_id == current_user.id,
        Analysis.status == "done",
    ).all()
    n = len(rows)
    if n == 0:
        return StatsOut(
            total_analyses=0,
            confirmed=0,
            plausible=0,
            contradicted=0,
            inconclusive=0,
            llm_only_accuracy=0.0,
            agent_accuracy=0.0,
            improvement_pp=0.0,
        )
    confirmed = sum(1 for r in rows if r.verdict == "CONFIRMED")
    plausible = sum(1 for r in rows if r.verdict == "PLAUSIBLE")
    contradicted = sum(1 for r in rows if r.verdict == "CONTRADICTED")
    inconclusive = sum(1 for r in rows if r.verdict == "INCONCLUSIVE")
    llm_c = sum(1 for r in rows if r.llm_only_correct)
    agent_c = sum(1 for r in rows if r.agent_correct)
    return StatsOut(
        total_analyses=n,
        confirmed=confirmed,
        plausible=plausible,
        contradicted=contradicted,
        inconclusive=inconclusive,
        llm_only_accuracy=round(llm_c / n * 100, 1),
        agent_accuracy=round(agent_c / n * 100, 1),
        improvement_pp=round((agent_c - llm_c) / n * 100, 1),
    )


@router.get("/{analysis_id}", response_model=AnalysisOut)
def get_analysis(
    analysis_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    a = db.query(Analysis).filter(Analysis.id == analysis_id).first()
    if not a or a.user_id != current_user.id:
        raise HTTPException(status_code=404, detail="Analysis not found")
    out = AnalysisOut.model_validate(a)
    if a.problem:
        from app.schemas import ProblemOut
        out.problem = ProblemOut.model_validate(a.problem)
    return out