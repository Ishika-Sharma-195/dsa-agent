import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useAuth } from "../context/AuthContext";

function formatError(err) {
  const d = err?.response?.data?.detail;
  if (!d) return err?.message || "Signup failed. Is the backend running on port 8000?";
  if (typeof d === "string") return d;
  if (Array.isArray(d)) return d.map((x) => x.msg || JSON.stringify(x)).join(". ");
  return String(d);
}

export default function Signup() {
  const [form, setForm] = useState({ email: "", username: "", password: "", full_name: "" });
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const { signup } = useAuth();
  const navigate = useNavigate();

  const handleChange = (e) => setForm((f) => ({ ...f, [e.target.name]: e.target.value }));

  const handleSubmit = async (e) => {
    e.preventDefault();
    setError("");
    if (form.password.length < 6) { setError("Password must be at least 6 characters"); return; }
    if (form.username.trim().length < 3) { setError("Username must be at least 3 characters"); return; }
    setBusy(true);
    try {
      await signup({ ...form, email: form.email.trim(), username: form.username.trim() });
      navigate("/dashboard");
    } catch (err) {
      setError(formatError(err));
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="auth-page">
      <div className="auth-card">
        <div className="auth-brand">
          <Link to="/" className="logo" style={{ textDecoration: "none" }}>DSA</Link>
          <h1>Create account</h1>
          <p>Register with email — takes under a minute</p>
        </div>
        <form onSubmit={handleSubmit}>
          {error && <div className="alert error">{error}</div>}
          <label>
            Full name (optional)
            <input name="full_name" value={form.full_name} onChange={handleChange} placeholder="Your name" />
          </label>
          <label>
            Username
            <input name="username" value={form.username} onChange={handleChange} required minLength={3} placeholder="jane_doe" />
          </label>
          <label>
            Email
            <input name="email" type="email" value={form.email} onChange={handleChange} required placeholder="you@example.com" />
          </label>
          <label>
            Password
            <input name="password" type="password" value={form.password} onChange={handleChange} required minLength={6} placeholder="At least 6 characters" />
          </label>
          <button type="submit" className="btn primary" disabled={busy}>
            {busy ? "Creating…" : "Create account"}
          </button>
        </form>
        <p className="auth-footer">
          Already have an account? <Link to="/login">Sign in</Link> · <Link to="/">Home</Link>
        </p>
      </div>
    </div>
  );
}