import { useState, useEffect } from "react";

const STORAGE_KEY = "donnie_cookie_consent";

export default function CookieBanner() {
  const [visible, setVisible] = useState(false);

  useEffect(() => {
    const saved = localStorage.getItem(STORAGE_KEY);
    if (!saved) setVisible(true);
  }, []);

  function accept() {
    localStorage.setItem(STORAGE_KEY, "accepted");
    setVisible(false);
  }

  function reject() {
    localStorage.setItem(STORAGE_KEY, "rejected");
    setVisible(false);
    // Deshabilitar anuncios personalizados si el usuario rechazó
    window["pa_disable_pub-7106411030268299"] = true;
  }

  if (!visible) return null;

  return (
    <div
      role="dialog"
      aria-label="Consentimiento de cookies"
      style={{
        position: "fixed",
        bottom: 0,
        left: 0,
        right: 0,
        zIndex: 9999,
        background: "var(--primary, #003366)",
        color: "#fff",
        padding: "16px 20px",
        display: "flex",
        alignItems: "center",
        justifyContent: "space-between",
        gap: "16px",
        flexWrap: "wrap",
        borderTop: "4px solid var(--accent, #FFD700)",
        boxShadow: "0 -4px 20px rgba(0,0,0,0.2)",
      }}
    >
      <p style={{ fontSize: "13px", lineHeight: "1.6", margin: 0, flex: 1, minWidth: "240px" }}>
        Este sitio utiliza cookies de terceros (Google AdSense) para mostrar publicidad.{" "}
        <a
          href="/privacidad"
          style={{ color: "var(--accent, #FFD700)", fontWeight: "700", textDecoration: "underline" }}
        >
          Más información
        </a>
        .
      </p>
      <div style={{ display: "flex", gap: "10px", flexShrink: 0 }}>
        <button
          onClick={reject}
          style={{
            background: "transparent",
            color: "#fff",
            border: "1px solid rgba(255,255,255,0.4)",
            padding: "8px 16px",
            fontSize: "13px",
            fontWeight: "700",
            cursor: "pointer",
          }}
        >
          Solo esenciales
        </button>
        <button
          onClick={accept}
          style={{
            background: "var(--accent, #FFD700)",
            color: "var(--primary, #003366)",
            border: "none",
            padding: "8px 20px",
            fontSize: "13px",
            fontWeight: "900",
            cursor: "pointer",
            letterSpacing: "0.5px",
          }}
        >
          Aceptar
        </button>
      </div>
    </div>
  );
}
