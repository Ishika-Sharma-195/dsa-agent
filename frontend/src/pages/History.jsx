import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listAnalyses } from "../api/client";

export default function History() {
  const [items, setItems] = useState([]);
  const [total, setTotal] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    listAnalyses({ limit: 50 })
      .then((r) => {
        setItems(r.data.items);
        setTotal(r.data.total);
      })
      .finally(() => setLoading(false));
  }, []);

  return (
    <div className="page">
      <header className="page-header">
        <div>
          <h1>My analysis history</h1>
          <p className="muted">{total} analyses total</p>
        </div>
        <Link to="/dashboard" className="btn secondary">
          Back to dashboard
        </Link>
      </header>

      {loading ? (
        <div className="loading">Loading…</div>
      ) : items.length === 0 ? (
        <div className="empty">No analyses yet. Go pick a problem!</div>
      ) : (
        <div className="history-table-wrap">
          <table className="history-table">
            <thead>
              <tr>
                <th>When</th>
                <th>Problem</th>
                <th>Recommended</th>
                <th>Verdict</th>
                <th>LLM✓</th>
                <th>Agent✓</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              {items.map((a) => (
                <tr key={a.id}>
                  <td className="muted">
                    {new Date(a.created_at).toLocaleString()}
                  </td>
                  <td>
                    {a.problem ? (
                      <>
                        <span className="problem-id">{a.problem.problem_id}</span>
                        <div className="small">{a.problem.name}</div>
                      </>
                    ) : (
                      `#${a.problem_id}`
                    )}
                  </td>
                  <td>
                    {a.recommended_name || "—"}
                    <div className="small muted">{a.recommended_complexity}</div>
                  </td>
                  <td>
                    <span className={`badge verdict-${a.verdict}`}>
                      {a.verdict || a.status}
                    </span>
                  </td>
                  <td>{a.llm_only_correct ? "✓" : a.status === "done" ? "✗" : "—"}</td>
                  <td>{a.agent_correct ? "✓" : a.status === "done" ? "✗" : "—"}</td>
                  <td>
                    {a.problem && (
                      <Link to={`/problems/${a.problem.id}`} className="link">
                        View
                      </Link>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}