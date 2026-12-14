import { useEffect, useState, useRef } from "react";
import { useParams, Link } from "react-router-dom";
import { getProblem, createAnalysis, getAnalysis } from "../api/client";

const SIZES = [500, 1000, 2000, 4000];

export default function ProblemDetail() {
  const { id } = useParams();
  const [problem, setProblem] = useState(null);
  const [analysis, setAnalysis] = useState(null);
  const [loading, setLoading] = useState(true);
  const [running, setRunning] = useState(false);
  const [error, setError] = useState("");
  const pollRef = useRef(null);

  useEffect(() => {
    getProblem(id)
      .then((r) => setProblem(r.data))
      .catch((e) => setError(e.response?.data?.detail || "Failed to load"))
      .finally(() => setLoading(false));
    return () => {
      if (pollRef.current) clearInterval(pollRef.current);
    };
  }, [id]);

  const startAnalysis = async () => {
    setError("");
    setRunning(true);
    setAnalysis(null);
    try {
      const { data } = await createAnalysis(Number(id));
      setAnalysis(data);
      if (data.status === "done") {
        setRunning(false);
        return;
      }
      // Poll until done
      pollRef.current = setInterval(async () => {
        try {
          const res = await getAnalysis(data.id);
          setAnalysis(res.data);
          if (res.data.status === "done" || res.data.status === "failed") {
            clearInterval(pollRef.current);
            setRunning(false);
          }
        } catch {
          clearInterval(pollRef.current);
          setRunning(false);
        }
      }, 2000);
    } catch (e) {
      setError(e.response?.data?.detail || "Could not start analysis");
      setRunning(false);
    }
  };

  if (loading) return <div className="page loading">Loading…</div>;
  if (!problem) return <div className="page empty">{error || "Not found"}</div>;

  return (
    <div className="page">
      <Link to="/dashboard" className="back-link">
        ← Back to dashboard
      </Link>

      <header className="page-header">
        <div>
          <div className="problem-meta">
            <span className="problem-id">{problem.problem_id}</span>
            {problem.rating && <span className="rating">{problem.rating}</span>}
            {problem.category && <span className="category">{problem.category}</span>}
          </div>
          <h1>{problem.name}</h1>
          <div className="tags" style={{ marginTop: 8 }}>
            {(problem.tags || []).map((t) => (
              <span key={t} className="tag">
                {t}
              </span>
            ))}
          </div>
          {problem.url && (
            <a
              href={problem.url}
              target="_blank"
              rel="noreferrer"
              className="external-link"
            >
              Open on Codeforces ↗
            </a>
          )}
        </div>
        <button
          className="btn primary large"
          onClick={startAnalysis}
          disabled={running}
        >
          {running ? "Running agent…" : analysis?.status === "done" ? "Re-run analysis" : "Analyze with agent"}
        </button>
      </header>

      {error && <div className="alert error">{error}</div>}

      {analysis && (
        <div className="analysis-panel">
          <div className="status-bar">
            Status:{" "}
            <strong className={`status-${analysis.status}`}>
              {analysis.status}
            </strong>
            {analysis.wall_seconds != null && (
              <span className="muted"> · {analysis.wall_seconds.toFixed(1)}s wall time</span>
            )}
          </div>

          {analysis.status === "running" || analysis.status === "pending" ? (
            <div className="progress-steps">
              <div className="step active">1. LLM recommends primary + alternative</div>
              <div className="step active">2. Generates Python implementations</div>
              <div className="step active">3. Benchmarks at n = 500 → 4000</div>
              <div className="step">4. Fits exponent & issues verdict</div>
            </div>
          ) : null}

          {analysis.status === "failed" && (
            <div className="alert error">
              Failed: {analysis.error_message || "Unknown error"}
            </div>
          )}

          {analysis.status === "done" && (
            <>
              <div className="verdict-banner" data-verdict={analysis.verdict}>
                <span className="verdict-label">Verdict</span>
                <span className="verdict-value">{analysis.verdict}</span>
              </div>

              <div className="rec-grid">
                <div className="rec-card primary">
                  <h3>Primary recommendation</h3>
                  <div className="rec-name">{analysis.recommended_name}</div>
                  <div className="rec-complexity">{analysis.recommended_complexity}</div>
                  <p className="rationale">{analysis.recommended_rationale}</p>
                  {analysis.primary_error ? (
                    <div className="alert error small">Run failed: {analysis.primary_error}</div>
                  ) : (
                    <TimingTable times={analysis.primary_times} />
                  )}
                </div>
                <div className="rec-card alt">
                  <h3>Alternative</h3>
                  <div className="rec-name">{analysis.alternative_name}</div>
                  <div className="rec-complexity">{analysis.alternative_complexity}</div>
                  <p className="rationale">{analysis.alternative_rationale}</p>
                  {analysis.alt_error ? (
                    <div className="alert error small">Run failed: {analysis.alt_error}</div>
                  ) : (
                    <TimingTable times={analysis.alt_times} />
                  )}
                </div>
              </div>

              <div className="metrics-row">
                <div className="metric">
                  <span className="label">Claimed exponent</span>
                  <span className="value">{fmt(analysis.claimed_exp)}</span>
                </div>
                <div className="metric">
                  <span className="label">Observed exponent</span>
                  <span className="value">{fmt(analysis.observed_exp)}</span>
                </div>
                <div className="metric">
                  <span className="label">Fastest measured</span>
                  <span className="value">{analysis.fastest || "—"}</span>
                </div>
                <div className="metric">
                  <span className="label">LLM-only prediction</span>
                  <span className="value">{analysis.llm_only_predicted}</span>
                </div>
                <div className="metric">
                  <span className="label">LLM correct?</span>
                  <span className="value">{analysis.llm_only_correct ? "Yes" : "No"}</span>
                </div>
                <div className="metric">
                  <span className="label">Agent correct?</span>
                  <span className="value">{analysis.agent_correct ? "Yes" : "No"}</span>
                </div>
              </div>
            </>
          )}
        </div>
      )}
    </div>
  );
}

function TimingTable({ times }) {
  if (!times || !times.length) return null;
  return (
    <table className="timing-table">
      <thead>
        <tr>
          {SIZES.slice(0, times.length).map((n) => (
            <th key={n}>n={n}</th>
          ))}
        </tr>
      </thead>
      <tbody>
        <tr>
          {times.map((t, i) => (
            <td key={i}>{t != null ? t.toFixed(5) + "s" : "—"}</td>
          ))}
        </tr>
      </tbody>
    </table>
  );
}

function fmt(v) {
  if (v == null || Number.isNaN(v)) return "—";
  return v.toFixed(2);
}