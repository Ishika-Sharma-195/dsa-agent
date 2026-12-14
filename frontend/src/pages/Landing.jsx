import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useAuth } from "../context/AuthContext";
import client from "../api/client";

export default function Landing() {
  const { user } = useAuth();
  const [stats, setStats] = useState(null);

  useEffect(() => {
    client
      .get("/api/public/stats")
      .then((r) => setStats(r.data))
      .catch(() => {});
  }, []);

  return (
    <div className="landing">
      <nav className="landing-nav">
        <div className="brand">
          <span className="logo">DSA</span>
          <span className="brand-text">Agent</span>
        </div>
        <div className="landing-nav-right">
          {user ? (
            <Link to="/dashboard" className="btn primary">
              Open dashboard
            </Link>
          ) : (
            <>
              <Link to="/login" className="btn ghost">
                Sign in
              </Link>
              <Link to="/signup" className="btn primary">
                Get started free
              </Link>
            </>
          )}
        </div>
      </nav>

      <section className="hero">
        <div className="hero-badge">Research-backed · Open for students & developers</div>
        <h1>
          Stop trusting LLM complexity claims.
          <span className="gradient"> Verify them.</span>
        </h1>
        <p className="hero-sub">
          LLMs recommend algorithms with confidence — but research shows they are often
          wrong about how fast the code will actually run. DSA Agent makes the model
          <strong> write real code, time it at doubling sizes, and face a verdict</strong>.
        </p>
        <div className="hero-cta">
          <Link to={user ? "/dashboard" : "/signup"} className="btn primary large">
            {user ? "Go to problems →" : "Try it free — no credit card"}
          </Link>
          <a href="#why" className="btn secondary large">
            Why this exists
          </a>
        </div>

        {stats && (
          <div className="hero-stats">
            <div>
              <div className="num">{stats.problems_available}+</div>
              <div className="lbl">Codeforces problems</div>
            </div>
            <div>
              <div className="num">{stats.total_analyses}</div>
              <div className="lbl">Analyses run</div>
            </div>
            <div>
              <div className="num">
                {stats.agent_accuracy > 0 ? `${stats.agent_accuracy}%` : "—"}
              </div>
              <div className="lbl">Agent accuracy</div>
            </div>
            <div>
              <div className="num">
                {stats.improvement_pp > 0 ? `+${stats.improvement_pp}pp` : "—"}
              </div>
              <div className="lbl">vs LLM-only</div>
            </div>
          </div>
        )}
      </section>

      <section className="usp-section" id="why">
        <h2>Why use DSA Agent?</h2>
        <p className="section-lead">
          ChatGPT can suggest “use a segment tree, O(n log n)”. It cannot prove it.
          We close that gap.
        </p>
        <div className="usp-grid">
          <div className="usp-card">
            <div className="usp-icon">①</div>
            <h3>Recommend</h3>
            <p>
              Groq LLM suggests a primary algorithm + alternative with claimed Big-O
              complexity — the same advice students get from AI tutors.
            </p>
          </div>
          <div className="usp-card">
            <div className="usp-icon">②</div>
            <h3>Generate & race</h3>
            <p>
              The agent writes real Python, runs it in a sandbox at n = 500 → 4000,
              and measures wall-clock time. No hand-waving.
            </p>
          </div>
          <div className="usp-card">
            <div className="usp-icon">③</div>
            <h3>Falsifiable verdict</h3>
            <p>
              Log-log fit vs claim → <strong>CONFIRMED</strong>, <strong>PLAUSIBLE</strong>,
              or <strong>CONTRADICTED</strong>. You see whether the AI was right.
            </p>
          </div>
          <div className="usp-card">
            <div className="usp-icon">④</div>
            <h3>LLM-only vs Agent</h3>
            <p>
              Side-by-side accuracy: pure complexity ranking vs empirical evidence.
              Track how much verification improves your picks.
            </p>
          </div>
        </div>
      </section>

      <section className="problem-section">
        <h2>The problem we solve</h2>
        <div className="problem-box">
          <div className="problem-stat">
            <span className="big">15.9%</span>
            <span>of LLM performance predictions contained the true value</span>
          </div>
          <div className="problem-stat">
            <span className="big">7 of 8</span>
            <span>frontier models scored worse than random guessing</span>
          </div>
          <p className="problem-note">
            Source: “Algorithmic blindness in large language models” (calibration study).
            The paper diagnosed the failure; this product is the fix for everyday DSA.
          </p>
        </div>
      </section>

      <section className="who-section">
        <h2>Built for</h2>
        <div className="who-grid">
          <div className="who-card">
            <h3>Competitive programmers</h3>
            <p>
              Before you commit to an approach on Codeforces, see whether the claimed
              complexity survives a real timing race.
            </p>
          </div>
          <div className="who-card">
            <h3>Students & viva prep</h3>
            <p>
              Demonstrate agentic AI, empirical methods, and calibration — not just
              another chatbot wrapper.
            </p>
          </div>
          <div className="who-card">
            <h3>Interview practice</h3>
            <p>
              When an interviewer (or an AI) claims “this is O(n log n)”, you can
              measure it and discuss the gap.
            </p>
          </div>
        </div>
      </section>

      <section className="final-cta">
        <h2>Run your first verification in under a minute</h2>
        <p>Sign up with email or Google. Pick a Codeforces problem. Click Analyze.</p>
        <Link to={user ? "/dashboard" : "/signup"} className="btn primary large">
          {user ? "Open dashboard" : "Create free account"}
        </Link>
      </section>

      <footer className="landing-footer">
        DSA Agent · Agentic AI for Algorithm Selection & Empirical Verification
      </footer>
    </div>
  );
}
