import { useState } from "react";

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL || "http://informator-backend:8000";

export default function NewsletterSection() {
  const [email, setEmail]   = useState("");
  const [status, setStatus] = useState(null); // null | "loading" | "ok" | "error"
  const [msg, setMsg]       = useState("");

  const handleSubmit = async (e) => {
    e.preventDefault();
    if (!email.trim()) return;
    setStatus("loading");
    try {
      const res = await fetch(
        `${BACKEND_URL}/api/newsletter/subscribe?email=${encodeURIComponent(email)}`,
        { method: "POST" }
      );
      const data = await res.json();
      if (res.ok) {
        setStatus("ok");
        setMsg(data.message || "¡Suscripción exitosa!");
        setEmail("");
      } else {
        setStatus("error");
        setMsg(data.detail || "Error al suscribir. Intentá de nuevo.");
      }
    } catch {
      setStatus("error");
      setMsg("Error de conexión. Intentá de nuevo.");
    }
  };

  return (
    <div
      style={{
        background: "var(--primary)",
        padding: "32px 24px",
        margin: "24px 0",
        borderLeft: "6px solid var(--accent)",
        boxShadow: "var(--shadow)",
      }}
    >
      {/* Header */}
      <div style={{ marginBottom: "20px" }}>
        <div
          style={{
            fontSize: "10px",
            fontWeight: "900",
            letterSpacing: "3px",
            textTransform: "uppercase",
            color: "var(--accent)",
            fontFamily: "'Bebas Neue', sans-serif",
            marginBottom: "8px",
          }}
        >
          ✉ Newsletter semanal
        </div>
        <h2
          style={{
            fontFamily: "'Bebas Neue', sans-serif",
            fontSize: "clamp(22px, 4vw, 28px)",
            color: "white",
            letterSpacing: "1px",
            lineHeight: "1.1",
            marginBottom: "10px",
          }}
        >
          Las leyes de la semana, en tu bandeja de entrada
        </h2>
        <p style={{ fontSize: "13px", color: "rgba(255,255,255,0.75)", lineHeight: "1.6", fontWeight: "600" }}>
          Cada lunes recibís un resumen de todas las leyes aprobadas esa semana.
          Sin spam, sin partidos. Solo información.
        </p>
      </div>

      {/* Form */}
      {status !== "ok" ? (
        <form
          onSubmit={handleSubmit}
          style={{ display: "flex", gap: "0", flexWrap: "wrap" }}
        >
          <input
            type="email"
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="tu@email.com"
            required
            style={{
              flex: "1",
              minWidth: "200px",
              padding: "12px 16px",
              background: "rgba(255,255,255,0.1)",
              border: "2px solid rgba(255,255,255,0.2)",
              borderRight: "none",
              color: "white",
              fontSize: "14px",
              fontFamily: "'Public Sans', sans-serif",
              fontWeight: "600",
              outline: "none",
            }}
            onFocus={(e) => (e.target.style.borderColor = "var(--accent)")}
            onBlur={(e) => (e.target.style.borderColor = "rgba(255,255,255,0.2)")}
          />
          <button
            type="submit"
            disabled={status === "loading"}
            style={{
              background: "var(--accent)",
              color: "var(--primary)",
              border: "2px solid var(--accent)",
              padding: "12px 20px",
              fontFamily: "'Public Sans', sans-serif",
              fontSize: "12px",
              fontWeight: "900",
              textTransform: "uppercase",
              letterSpacing: "1px",
              cursor: status === "loading" ? "not-allowed" : "pointer",
              opacity: status === "loading" ? 0.7 : 1,
              whiteSpace: "nowrap",
              transition: "all 0.15s",
            }}
          >
            {status === "loading" ? "..." : "Suscribirme →"}
          </button>
        </form>
      ) : (
        <div
          style={{
            background: "rgba(255,255,255,0.1)",
            border: "2px solid var(--accent)",
            padding: "14px 16px",
            display: "flex",
            alignItems: "center",
            gap: "10px",
          }}
        >
          <span className="material-symbols-outlined" style={{ color: "var(--accent)", fontSize: "20px" }}>
            check_circle
          </span>
          <p style={{ color: "white", fontWeight: "700", fontSize: "14px" }}>{msg}</p>
        </div>
      )}

      {status === "error" && (
        <p style={{ color: "#fca5a5", fontSize: "12px", marginTop: "8px", fontWeight: "700" }}>
          ⚠ {msg}
        </p>
      )}

      <p style={{ fontSize: "11px", color: "rgba(255,255,255,0.4)", marginTop: "12px", fontWeight: "600" }}>
        Podés desuscribirte en cualquier momento desde el email.
      </p>
    </div>
  );
}
