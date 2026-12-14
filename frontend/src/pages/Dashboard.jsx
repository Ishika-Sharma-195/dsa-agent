import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { listProblems, getCategories, getStats, syncProblems } from "../api/client";
import { useAuth } from "../context/AuthContext";

const VERDICT_COLORS = {
  CONFIRMED: "#16a34a",
  PLAUSIBLE: "#ca8a04",
  CONTRADICTED: "#dc2626",
  INCONCLUSIVE: "#6b7280",
};

export default function Dashboard() {
  const { user } = useAuth();
  const [problems, setProblems] = useState([]);
  const [total, setTotal] = useState(0);
  const [categories, setCategories] = useState([]);
  const [stats, setStats] = useState(null);
  const [filters, setFilters] = useState({
    category: "",
    search: "",
    min_rating: "",
    max_rating: "",
  });
  const [loading, setLoading] = useState(true);
  const [syncing, setSyncing] = useState(false);

  const load = async () => {
    setLoading(true);
    try {
      const params = { limit: 30 };
      if (filters.category) params.category = filters.category;
      if (filters.search) params.search = filters.search;
      if (filters.min_rating) params.min_rating = Number(filters.min_rating);
      if (filters.max_rating) params.max_rating = Number(filters.max_rating);

      const [probRes, catRes, statsRes] = await Promise.all([
        listProblems(params),
        getCategories(),
        getStats(),
      ]);
      setProblems(probRes.data.items);
      setTotal(probRes.data.total);
      setCategories(catRes.data.categories || []);
      setStats(statsRes.data);
    } catch (e) {
      console.error(e);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    load();
  }, [filters.category]);

  const handleSync = async () => {
    setSyncing(true);
    try {
      await syncProblems();
      await load();
    } catch (e) {
      alert(e.response?.data?.detail || "Sync failed");
    } finally {
      setSyncing(false);
    }
  };

  return (
    <div className="page">
      <div className="usp-strip">
        <strong>USP:</strong> ChatGPT can claim O(n log n). We run the code, fit the
        growth curve, and return CONFIRMED / PLAUSIBLE / CONTRADICTED — so you
        never ship a slow approach on faith.
      </div>
      <header className="page-header">
        <div>
          <h1>Dashboard</h1>
          <p className="muted">
            Welcome, {user?.full_name || user?.username}. Pick a problem and let
            the agent recommend + verify.
          </p>
        </div>
        <div className="header-actions">
          <Link to="/history" className="btn secondary">
            My history
          </Link>
          <button className="btn ghost" onClick={handleSync} disabled={syncing}>
            {syncing ? "Syncing…" : "Refresh problems"}
          </button>
        </div>
      </header>

      {stats && stats.total_analyses > 0 && (
        <div className="stats-grid">
          <div className="stat-card">
            <div className="stat-value">{stats.total_analyses}</div>
            <div className="stat-label">Analyses</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">{stats.llm_only_accuracy}%</div>
            <div className="stat-label">LLM-only accuracy</div>
          </div>
          <div className="stat-card highlight">
            <div className="stat-value">{stats.agent_accuracy}%</div>
            <div className="stat-label">Agent accuracy</div>
          </div>
          <div className="stat-card">
            <div className="stat-value">+{stats.improvement_pp} pp</div>
            <div className="stat-label">Improvement</div>
          </div>
        </div>
      )}

      <div className="filters">
        <select
          value={filters.category}
          onChange={(e) => setFilters((f) => ({ ...f, category: e.target.value }))}
        >
          <option value="">All categories</option>
          {categories.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
        <input
          type="search"
          placeholder="Search by name or ID…"
          value={filters.search}
          onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
          onKeyDown={(e) => e.key === "Enter" && load()}
        />
        <input
          type="number"
          placeholder="Min rating"
          value={filters.min_rating}
          onChange={(e) => setFilters((f) => ({ ...f, min_rating: e.target.value }))}
          style={{ width: 110 }}
        />
        <input
          type="number"
          placeholder="Max rating"
          value={filters.max_rating}
          onChange={(e) => setFilters((f) => ({ ...f, max_rating: e.target.value }))}
          style={{ width: 110 }}
        />
        <button className="btn secondary" onClick={load}>
          Apply
        </button>
      </div>

      <p className="muted" style={{ marginBottom: 12 }}>
        Showing {problems.length} of {total} problems
      </p>

      {loading ? (
        <div className="loading">Loading problems…</div>
      ) : problems.length === 0 ? (
        <div className="empty">
          No problems found. Click “Refresh problems” to fetch from Codeforces.
        </div>
      ) : (
        <div className="problem-grid">
          {problems.map((p) => (
            <Link key={p.id} to={`/problems/${p.id}`} className="problem-card">
              <div className="problem-top">
                <span className="problem-id">{p.problem_id}</span>
                {p.rating && <span className="rating">{p.rating}</span>}
              </div>
              <h3>{p.name}</h3>
              <div className="tags">
                {(p.tags || []).slice(0, 4).map((t) => (
                  <span key={t} className="tag">
                    {t}
                  </span>
                ))}
              </div>
              {p.category && <div className="category">{p.category}</div>}
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}