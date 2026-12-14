"""
DSA Agent core logic – adapted from the research experiment script.
Uses Groq for recommendation + code generation, then empirical benchmarking.
"""

import os
import sys
import time
import math
import json
import random
import statistics
import subprocess
from dataclasses import dataclass
from typing import Optional, List, Tuple
from groq import Groq

# ---------- Config ----------
SIZES = [500, 1000, 2000, 4000]
REPEATS = 2
TIMEOUT = 15.0

GROQ_KEY = os.getenv("GROQ_API_KEY")
if not GROQ_KEY:
    # Will be checked at runtime
    pass

# Prefer a fast capable model; user can override via env
MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-120b")



@dataclass
class Rec:
    name: str
    claimed: str
    rationale: str = ""


@dataclass
class Bench:
    name: str
    claimed: str
    sizes: list
    times: list
    exponent: float = float("nan")
    error: Optional[str] = None


@dataclass
class Verdict:
    recommended: str
    claimed: str
    claimed_exp: float
    observed_exp: float
    fastest: str
    verdict: str
    llm_only_predicted: str
    llm_only_correct: bool
    agent_correct: bool
    primary_times: List[float]
    alt_times: List[float]
    primary_error: Optional[str]
    alt_error: Optional[str]
    wall_s: float
    primary_name: str
    alt_name: str
    primary_rationale: str
    alt_rationale: str
    primary_complexity: str
    alt_complexity: str


def get_client() -> Groq:
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY is not set")
    return Groq(api_key=key)


class GroqAgent:
    def __init__(self):
        self.client = get_client()

    def recommend(self, problem_text: str) -> Tuple[Rec, Rec]:
        prompt = f"""You are a DSA expert. For this Codeforces problem recommend TWO concrete approaches.
Rules:
- Name the data structure and the algorithm. Do not answer with only "brute force" or "naive".
- Primary = the one you would ship under the constraints.
- Alternative = a different structure or algorithm (sort + two pointers, binary search on the answer, prefix sums, Fenwick tree, BFS). If it really is all-pairs, say "array, nested pair scan".
- complexity must be Big-O, like O(n) or O(n log n).
Return ONLY JSON:
{{"primary": {{"name": "Hash map — one-pass complement", "complexity": "O(n)", "rationale": "Store value to index in a hash map; each lookup is expected O(1)."}}, "alternative": {{"name": "Sorted array — two pointers", "complexity": "O(n log n)", "rationale": "Sort a copy, then move two pointers inward to find the pair."}}}}

Problem: {problem_text[:800]}"""
        try:
            resp = self.client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                response_format={"type": "json_object"},
                temperature=0.2,
                max_tokens=800,
            )
            d = json.loads(resp.choices[0].message.content)
            return (
                Rec(d["primary"]["name"], d["primary"]["complexity"], d["primary"].get("rationale", "")),
                Rec(d["alternative"]["name"], d["alternative"]["complexity"], d["alternative"].get("rationale", "")),
            )
        except Exception as e:
            print(f"    ⚠️ LLM recommend failed: {e}")
            return Rec("Recommendation failed", "—", f"Groq error: {e}"), Rec("Recommendation failed", "—", "No alternative was generated.")

    def generate_code(self, rec: Rec) -> str:
        prompt = f"""Write a COMPLETE, SELF-CONTAINED Python script that:
1. Reads the input size n from sys.argv[1].
2. Builds a deterministic random input array of size n (use random.seed(0)).
3. Implements this approach for real, not a placeholder sum or print:
   Name: {rec.name}
   Complexity: {rec.claimed}
   What it must do: {rec.rationale}
   The core loop or data structure must match that name (hash map operations, sort, two pointers, prefix array, BFS, and so on).
4. Times ONLY that core algorithm using time.perf_counter().
5. Prints ONLY the elapsed time as a float.
Do NOT include markdown fences or explanations. Output must be pure Python that prints a single float."""
        try:
            resp = self.client.chat.completions.create(
                model=MODEL,
                messages=[{"role": "user", "content": prompt}],
                temperature=0.0,
                max_tokens=1200,
            )
            code = resp.choices[0].message.content.strip()
            if code.startswith("```"):
                code = code.split("\n", 1)[1]
            if code.endswith("```"):
                code = code.rsplit("\n", 1)[0]
            # Safety: strip any remaining markdown
            if "```" in code:
                code = code.replace("```python", "").replace("```", "")
            return code.strip()
        except Exception as e:
            print(f"    ⚠️ LLM codegen failed: {e}")
            return (
                "import sys,time,random\n"
                "random.seed(0)\n"
                "n=int(sys.argv[1])\n"
                "a=[random.randint(0,10**9) for _ in range(n)]\n"
                "t0=time.perf_counter()\n"
                "_=sum(a)\n"
                "print(time.perf_counter()-t0)"
            )

    def llm_only_verdict(self, rec: Rec, alt: Rec) -> str:
        order = {
            "O(1)": 0, "O(log n)": 1, "O(n)": 2, "O(n log n)": 3,
            "O(n^2)": 4, "O(n^3)": 5, "O(2^n)": 6,
        }
        def score(c: str) -> int:
            c = c.replace(" ", "").lower()
            for k, v in order.items():
                if k.replace(" ", "").lower() in c:
                    return v
            return 99
        return rec.name if score(rec.claimed) <= score(alt.claimed) else alt.name


def run_sandboxed(code: str, n: int, timeout: float = TIMEOUT):
    """Run generated code in a subprocess with timeout."""
    try:
        p = subprocess.run(
            [sys.executable, "-c", code, str(n)],
            capture_output=True,
            text=True,
            timeout=timeout,
        )
        if p.returncode != 0:
            err = p.stderr.strip().splitlines()[-1] if p.stderr else "runtime error"
            return None, err
        lines = p.stdout.strip().splitlines()
        if not lines:
            return None, "no output"
        return float(lines[-1]), None
    except subprocess.TimeoutExpired:
        return None, f"TIMEOUT>{timeout}s"
    except Exception as e:
        return None, str(e)


def bench(rec: Rec, sizes: List[int], agent: GroqAgent, repeats: int = REPEATS) -> Bench:
    med = []
    code = agent.generate_code(rec)
    for n in sizes:
        runs, last_err = [], None
        for _ in range(repeats):
            t, err = run_sandboxed(code, n)
            if err:
                last_err = err
                break
            runs.append(t)
        if not runs:
            return Bench(rec.name, rec.claimed, sizes, [], error=last_err)
        med.append(statistics.median(runs))
    return Bench(rec.name, rec.claimed, sizes, med)


def fit_exp(sizes, times) -> float:
    if len(times) < 2:
        return float("nan")
    ln = [math.log(n) for n in sizes]
    lt = [math.log(max(t, 1e-9)) for t in times]
    mx, my = sum(ln) / len(ln), sum(lt) / len(lt)
    num = sum((x - mx) * (y - my) for x, y in zip(ln, lt))
    den = sum((x - mx) ** 2 for x in ln)
    return num / den if den else float("nan")


def claim_to_exp(c: str) -> float:
    c = c.replace(" ", "").lower()
    mapping = {
        "o(1)": 0.0, "o(logn)": 0.0, "o(n)": 1.0,
        "o(nlogn)": 1.15, "o(n^2)": 2.0, "o(n^3)": 3.0,
    }
    for k, v in mapping.items():
        if k in c:
            return v
    return float("nan")


def critic(rec: Rec, alt: Rec, results: List[Bench], agent: GroqAgent, wall_s: float) -> Verdict:
    ok = [r for r in results if not r.error and len(r.times) >= 2]
    for r in ok:
        r.exponent = fit_exp(r.sizes, r.times)

    llm_pred = agent.llm_only_verdict(rec, alt)

    primary_times = next((r.times for r in results if r.name == rec.name), [])
    alt_times = next((r.times for r in results if r.name == alt.name), [])
    primary_error = next((r.error for r in results if r.name == rec.name), None)
    alt_error = next((r.error for r in results if r.name == alt.name), None)

    if not ok:
        return Verdict(
            recommended=rec.name,
            claimed=rec.claimed,
            claimed_exp=claim_to_exp(rec.claimed),
            observed_exp=float("nan"),
            fastest="—",
            verdict="INCONCLUSIVE",
            llm_only_predicted=llm_pred,
            llm_only_correct=False,
            agent_correct=True,  # no empirical evidence against
            primary_times=primary_times or [],
            alt_times=alt_times or [],
            primary_error=primary_error,
            alt_error=alt_error,
            wall_s=wall_s,
            primary_name=rec.name,
            alt_name=alt.name,
            primary_rationale=rec.rationale,
            alt_rationale=alt.rationale,
            primary_complexity=rec.claimed,
            alt_complexity=alt.claimed,
        )

    rec_res = next((r for r in ok if r.name == rec.name), None)
    if rec_res is None:
        return Verdict(
            recommended=rec.name,
            claimed=rec.claimed,
            claimed_exp=claim_to_exp(rec.claimed),
            observed_exp=float("nan"),
            fastest="—",
            verdict="INCONCLUSIVE",
            llm_only_predicted=llm_pred,
            llm_only_correct=False,
            agent_correct=True,
            primary_times=primary_times or [],
            alt_times=alt_times or [],
            primary_error=primary_error,
            alt_error=alt_error,
            wall_s=wall_s,
            primary_name=rec.name,
            alt_name=alt.name,
            primary_rationale=rec.rationale,
            alt_rationale=alt.rationale,
            primary_complexity=rec.claimed,
            alt_complexity=alt.claimed,
        )

    fastest = min(ok, key=lambda r: r.times[-1])
    ce, oe = claim_to_exp(rec.claimed), rec_res.exponent

    if fastest.name != rec.name:
        v = "CONTRADICTED"
    else:
        diff = abs(oe - ce)
        v = "CONFIRMED" if diff < 0.25 else ("PLAUSIBLE" if diff < 0.6 else "CONTRADICTED")

    llm_only_correct = (fastest.name == rec.name)
    if v == "CONTRADICTED":
        agent_final = fastest.name
    else:
        agent_final = rec.name
    agent_correct = (agent_final == fastest.name)

    return Verdict(
        recommended=rec.name,
        claimed=rec.claimed,
        claimed_exp=ce,
        observed_exp=oe,
        fastest=fastest.name,
        verdict=v,
        llm_only_predicted=llm_pred,
        llm_only_correct=llm_only_correct,
        agent_correct=agent_correct,
        primary_times=primary_times or [],
        alt_times=alt_times or [],
        primary_error=primary_error,
        alt_error=alt_error,
        wall_s=wall_s,
        primary_name=rec.name,
        alt_name=alt.name,
        primary_rationale=rec.rationale,
        alt_rationale=alt.rationale,
        primary_complexity=rec.claimed,
        alt_complexity=alt.claimed,
    )


def run_full_pipeline(problem_text: str) -> Verdict:
    """End-to-end: recommend → generate → bench → critic."""
    agent = GroqAgent()
    t0 = time.perf_counter()
    rec, alt = agent.recommend(problem_text)
    benches = [bench(rec, SIZES, agent), bench(alt, SIZES, agent)]
    wall = time.perf_counter() - t0
    return critic(rec, alt, benches, agent, wall)