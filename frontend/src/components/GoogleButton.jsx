import { useEffect, useRef, useState } from "react";
import { useAuth } from "../context/AuthContext";
import { useNavigate } from "react-router-dom";
import client from "../api/client";

/**
 * Google Identity Services button.
 * Needs VITE_GOOGLE_CLIENT_ID (or backend /api/auth/google-client-id).
 */
export default function GoogleButton({ label = "Continue with Google" }) {
  const btnRef = useRef(null);
  const { loginWithGoogle } = useAuth();
  const navigate = useNavigate();
  const [error, setError] = useState("");
  const [ready, setReady] = useState(false);
  const [clientId, setClientId] = useState(
    import.meta.env.VITE_GOOGLE_CLIENT_ID || ""
  );

  useEffect(() => {
    let cancelled = false;
    async function load() {
      let cid = clientId;
      if (!cid) {
        try {
          const r = await client.get("/api/auth/google-client-id");
          cid = r.data?.client_id || "";
          if (!cancelled) setClientId(cid);
        } catch {
          /* offline */
        }
      }
      if (!cid || cancelled) return;

      // Load GIS script once
      if (!window.google?.accounts?.id) {
        await new Promise((resolve, reject) => {
          const s = document.createElement("script");
          s.src = "https://accounts.google.com/gsi/client";
          s.async = true;
          s.onload = resolve;
          s.onerror = reject;
          document.head.appendChild(s);
        });
      }
      if (cancelled) return;

      window.google.accounts.id.initialize({
        client_id: cid,
        callback: async (response) => {
          try {
            setError("");
            await loginWithGoogle(response.credential);
            navigate("/dashboard");
          } catch (e) {
            setError(e.response?.data?.detail || "Google sign-in failed");
          }
        },
      });

      if (btnRef.current) {
        btnRef.current.innerHTML = "";
        window.google.accounts.id.renderButton(btnRef.current, {
          theme: "filled_black",
          size: "large",
          width: 320,
          text: "continue_with",
          shape: "rectangular",
        });
      }
      setReady(true);
    }
    load().catch(() => setError("Could not load Google Sign-In"));
    return () => {
      cancelled = true;
    };
  }, [clientId]);

  if (!clientId && !ready) {
    return (
      <div className="google-fallback muted" style={{ fontSize: 13, textAlign: "center" }}>
        Google Sign-In available after you set GOOGLE_CLIENT_ID
      </div>
    );
  }

  return (
    <div className="google-wrap">
      <div ref={btnRef} className="google-btn-host" />
      {error && <div className="alert error" style={{ marginTop: 8 }}>{error}</div>}
    </div>
  );
}
