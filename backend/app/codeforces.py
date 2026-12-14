"""
Fetch and cache Codeforces problems, balanced by category.
"""

import random
import requests
from typing import List, Dict, Optional
from sqlalchemy.orm import Session
from app.models import Problem

CATEGORY_MAP = {
    "data structures": ["data structures"],
    "dp": ["dp"],
    "graphs": ["graphs", "dfs and similar", "shortest paths"],
    "greedy": ["greedy"],
    "sortings": ["sortings"],
    "binary search": ["binary search"],
    "strings": ["strings"],
    "trees": ["trees"],
}

TARGET_PER_CATEGORY = 15  # enough for a rich catalog


def fetch_all_problems() -> List[dict]:
    resp = requests.get("https://codeforces.com/api/problemset.problems", timeout=30)
    data = resp.json()
    if data.get("status") != "OK":
        raise RuntimeError("Codeforces API failed")
    return data["result"]["problems"]


def build_problem_id(contest_id: int, index: str) -> str:
    return f"{contest_id}{index}"


def make_url(contest_id: int, index: str) -> str:
    return f"https://codeforces.com/problemset/problem/{contest_id}/{index}"


def get_category(tags: List[str]) -> Optional[str]:
    for cat, keywords in CATEGORY_MAP.items():
        if any(t in tags for t in keywords):
            return cat
    return None


def sync_problems(db: Session, max_total: int = 120) -> int:
    """Fetch live problems and upsert into DB. Returns number of new/updated rows."""
    all_problems = fetch_all_problems()
    random.seed(42)

    # Build balanced pools
    pools: Dict[str, list] = {cat: [] for cat in CATEGORY_MAP}
    for p in all_problems:
        tags = p.get("tags") or []
        rating = p.get("rating")
        if rating is None or not (800 <= rating <= 1800):
            continue
        cat = get_category(tags)
        if cat:
            pools[cat].append(p)

    for cat in pools:
        random.shuffle(pools[cat])

    selected = []
    seen = set()
    # Round-robin
    while len(selected) < max_total:
        added = False
        for cat in CATEGORY_MAP:
            pool = pools[cat]
            while pool:
                p = pool.pop()
                pid = (p.get("contestId"), p.get("index"))
                if pid in seen:
                    continue
                seen.add(pid)
                selected.append((cat, p))
                added = True
                break
            if len(selected) >= max_total:
                break
        if not added:
            break

    count = 0
    for cat, p in selected:
        contest_id = p["contestId"]
        index = p["index"]
        problem_id = build_problem_id(contest_id, index)
        existing = db.query(Problem).filter(Problem.problem_id == problem_id).first()
        if existing:
            existing.name = p.get("name", existing.name)
            existing.rating = p.get("rating")
            existing.tags = p.get("tags") or []
            existing.category = cat
            existing.url = make_url(contest_id, index)
        else:
            db.add(Problem(
                contest_id=contest_id,
                index=index,
                name=p.get("name", "Unknown"),
                rating=p.get("rating"),
                tags=p.get("tags") or [],
                category=cat,
                problem_id=problem_id,
                url=make_url(contest_id, index),
            ))
            count += 1
    db.commit()
    return count


def get_problem_text(problem: Problem) -> str:
    """Build a short textual description for the LLM (API has no full statement)."""
    tags = ", ".join(problem.tags or [])
    return (
        f"Problem: {problem.name}. "
        f"Codeforces ID: {problem.problem_id}. "
        f"Rating: {problem.rating}. "
        f"Tags: {tags}. "
        f"Category: {problem.category}."
    )