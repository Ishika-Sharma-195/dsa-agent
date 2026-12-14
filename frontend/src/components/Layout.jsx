import { Link, Outlet, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

export default function Layout() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const handleLogout = () => {
    logout();
    navigate("/login");
  };

  return (
    <div className="app-shell">
      <nav className="topnav">
        <Link to="/dashboard" className="brand">
          <span className="logo">DSA</span>
          <span className="brand-text">Agent</span>
        </Link>
        <div className="nav-links">
          <Link to="/dashboard">Problems</Link>
          <Link to="/history">History</Link>
        </div>
        <div className="nav-right">
          <span className="user-chip">{user?.username}</span>
          <button className="btn ghost small" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </nav>
      <main className="main">
        <Outlet />
      </main>
      <footer className="footer">
        DSA Agent · Agentic AI for Algorithm Selection & Empirical Verification
      </footer>
    </div>
  );
}