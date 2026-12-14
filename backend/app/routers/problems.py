from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import Optional

from app.database import get_db
from app.models import Problem, User
from app.schemas import ProblemOut, ProblemList
from app.auth import get_current_active_user
from app.codeforces import sync_problems

router = APIRouter(prefix="/api/problems", tags=["problems"])


@router.get("", response_model=ProblemList)
def list_problems(
    category: Optional[str] = None,
    min_rating: Optional[int] = None,
    max_rating: Optional[int] = None,
    search: Optional[str] = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    q = db.query(Problem)
    if category:
        q = q.filter(Problem.category == category)
    if min_rating is not None:
        q = q.filter(Problem.rating >= min_rating)
    if max_rating is not None:
        q = q.filter(Problem.rating <= max_rating)
    if search:
        like = f"%{search}%"
        q = q.filter(
            (Problem.name.ilike(like)) | (Problem.problem_id.ilike(like))
        )
    total = q.count()
    items = q.order_by(Problem.rating.asc().nullslast(), Problem.name).offset(skip).limit(limit).all()
    return ProblemList(total=total, items=[ProblemOut.model_validate(p) for p in items])


@router.get("/categories")
def categories(db: Session = Depends(get_db), current_user: User = Depends(get_current_active_user)):
    rows = db.query(Problem.category).distinct().all()
    cats = sorted([r[0] for r in rows if r[0]])
    return {"categories": cats}


@router.get("/{problem_db_id}", response_model=ProblemOut)
def get_problem(
    problem_db_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    p = db.query(Problem).filter(Problem.id == problem_db_id).first()
    if not p:
        raise HTTPException(status_code=404, detail="Problem not found")
    return p


@router.post("/sync")
def sync(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_active_user),
):
    """Admin-style: refresh problem cache from Codeforces (any logged-in user for demo)."""
    try:
        added = sync_problems(db)
        total = db.query(Problem).count()
        return {"added": added, "total": total, "message": "Problems synced successfully"}
    except Exception as e:
        raise HTTPException(status_code=502, detail=f"Codeforces sync failed: {e}")