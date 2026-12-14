# DSA Agent — Full Web Application

**Agentic AI for Algorithm Selection & Empirical Verification**

A production-ready web app that:
1. Lets users sign up / log in
2. Browses a live Codeforces problem catalog (balanced by DSA category)
3. Runs a Groq-powered agent that recommends an algorithm + complexity claim
4. Generates real Python code, benchmarks it at doubling sizes, and issues a falsifiable verdict (CONFIRMED / PLAUSIBLE / CONTRADICTED)
5. Tracks user history and LLM-only vs Agent accuracy

Stack: **FastAPI + React (Vite) + SQLite** (easy to switch to Postgres)

## Why this product (USP)

Most AI coding tools **recommend** algorithms. Almost none **verify** the complexity claim by running code.

| Without DSA Agent | With DSA Agent |
|-------------------|----------------|
| LLM says "use sorting, O(n log n)" | Same recommendation |
| You trust it | Agent writes Python, times n=500→4000 |
| Wrong claim → slow solution | **CONFIRMED / PLAUSIBLE / CONTRADICTED** |
| No accuracy tracking | LLM-only vs Agent accuracy on your history |

**Unique value:** empirical falsification of Big-O claims on real Codeforces problems, powered by Groq + sandboxed execution.

**Who it's for:** competitive programmers, students (viva/demo), interview prep.

---


---

## Project structure

```
dsa-agent/
├── backend/                 # FastAPI
│   ├── app/
│   │   ├── main.py
│   │   ├── agent.py         # Core research pipeline (your experiment logic)
│   │   ├── codeforces.py
│   │   ├── auth.py / models.py / schemas.py
│   │   └── routers/
│   ├── requirements.txt
│   └── .env.example
├── frontend/                # React + Vite
│   └── src/
└── README.md
```

---

## 1. Local development

### Prerequisites
- Python 3.10+
- Node.js 18+
- A free [Groq API key](https://console.groq.com)

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env
# Edit .env and set:
#   GROQ_API_KEY=gsk_...
#   SECRET_KEY=$(openssl rand -hex 32)

uvicorn app.main:app --reload --port 8000
```

API docs: http://localhost:8000/docs  
Health: http://localhost:8000/api/health

On first start the server fetches ~80 Codeforces problems (rating 800–1800) and caches them in SQLite.

### Frontend

```bash
cd frontend
npm install
# Optional: create .env
echo "VITE_API_URL=http://localhost:8000" > .env

npm run dev
```

Open http://localhost:5173 → Signup → pick a problem → Analyze.

---

## 2. How the agent works (one click)

1. **Recommend** – Groq returns primary + alternative algorithm with claimed Big-O  
2. **Generate** – LLM writes self-contained Python that times the algorithm for given `n`  
3. **Benchmark** – Server runs the code in a subprocess sandbox at n = 500, 1000, 2000, 4000  
4. **Fit** – Log-log regression → observed growth exponent  
5. **Verdict**  
   - Fastest implementation ≠ recommended → **CONTRADICTED**  
   - |observed − claimed| < 0.25 → **CONFIRMED**  
   - < 0.6 → **PLAUSIBLE**  
   - else → **CONTRADICTED** / **INCONCLUSIVE**

LLM-only baseline simply picks the lower claimed complexity; the agent uses empirical evidence.

---

## 3. Deployment (production)

### Option A — Render (backend) + Vercel (frontend)  [recommended free tier]

#### Backend on Render
1. Push this repo to GitHub.
2. Create a new **Web Service** on [render.com](https://render.com).
3. Settings:
   - Root directory: `backend`
   - Build command: `pip install -r requirements.txt`
   - Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`
   - Environment variables:
     ```
     GROQ_API_KEY=gsk_...
     SECRET_KEY=<long random string>
     CORS_ORIGINS=https://your-frontend.vercel.app
     DATABASE_URL=sqlite:///./dsa_agent.db   # or free Postgres from Render
     ```
4. Note the service URL, e.g. `https://dsa-agent-api.onrender.com`

#### Frontend on Vercel
1. Import the same GitHub repo in [vercel.com](https://vercel.com).
2. Root directory: `frontend`
3. Framework preset: Vite
4. Environment variable:
   ```
   VITE_API_URL=https://dsa-agent-api.onrender.com
   ```
5. Deploy. Update `CORS_ORIGINS` on Render to the Vercel domain and redeploy backend.

### Option B — Single Docker (optional)

```dockerfile
# backend/Dockerfile example
FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

### Option C — Railway / Fly.io
Same idea: set the env vars above and point the start command at uvicorn.

---

## 4. Security notes for production

- **Never** commit `.env` or real API keys.
- Change `SECRET_KEY`.
- Restrict `CORS_ORIGINS` to your real frontend domain(s).
- The code sandbox uses `subprocess` + timeout. For higher security consider:
  - RestrictedPython
  - nsjail / Firecracker micro-VMs
  - or the browser-side Pyodide approach from the original project guide
- SQLite is fine for demos; switch to Postgres (`DATABASE_URL=postgresql://...`) for multi-instance deploys.

---

## 5. API overview

| Method | Path | Description |
|--------|------|-------------|
| POST | `/api/auth/signup` | Create account |
| POST | `/api/auth/login/json` | Login → JWT |
| GET  | `/api/auth/me` | Current user |
| GET  | `/api/problems` | List / filter problems |
| POST | `/api/problems/sync` | Refresh from Codeforces |
| POST | `/api/analyses` | Start analysis (background) |
| GET  | `/api/analyses` | User history |
| GET  | `/api/analyses/stats` | LLM vs Agent accuracy |
| GET  | `/api/health` | Health check |

All analysis routes require `Authorization: Bearer <token>`.

---

## 6. Viva talking points

- Base paper showed LLMs are poorly calibrated on algorithm performance (15.9% accuracy).
- This system closes the loop with **empirical verification**.
- Frontend shows the full pipeline; history tracks the accuracy gain of the agent over LLM-only.
- Codeforces supplies real, diverse DSA problems; Groq keeps latency and cost low.

---

Built for the IGDTUW Minor Project — Agentic AI for Algorithm Selection & Empirical Verification.


---

## Google Sign-In setup (optional)

1. Go to [Google Cloud Console → Credentials](https://console.cloud.google.com/apis/credentials)
2. Create **OAuth 2.0 Client ID** → Application type: **Web application**
3. Authorized JavaScript origins:
   - `http://localhost:5173`
   - your production frontend URL
4. Copy the Client ID into:
   - `backend/.env` → `GOOGLE_CLIENT_ID=....apps.googleusercontent.com`
   - (optional) `frontend/.env` → `VITE_GOOGLE_CLIENT_ID=...` same value
5. Restart backend. Login / Signup pages will show **Continue with Google**.

Without `GOOGLE_CLIENT_ID`, email/password auth still works normally.
