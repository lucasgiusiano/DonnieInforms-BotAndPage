import { useState, useEffect, useRef } from "react";
import { useNavigate, useLocation } from "react-router-dom";

const MAIN_TABS = [
  { path: "/", label: "Inicio", icon: "home" },
  { path: "/leyes", label: "Leyes", icon: "gavel" },
  { path: "/proyectos", label: "Proyectos", icon: "pending_actions" },
  { path: "/estadisticas", label: "Stats", icon: "monitoring" },
];

const MORE_TABS = [
  { path: "/noticias", label: "Noticias", icon: "newspaper" },
  { path: "/legisladores", label: "Legisladores", icon: "groups" },
];

export default function BottomNav() {
  const navigate = useNavigate();
  const location = useLocation();
  const [moreOpen, setMoreOpen] = useState(false);
  const menuRef = useRef(null);

  // Cerrar el menú al tocar fuera
  useEffect(() => {
    function handleClickOutside(e) {
      if (menuRef.current && !menuRef.current.contains(e.target)) {
        setMoreOpen(false);
      }
    }
    if (moreOpen) document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, [moreOpen]);

  // Cerrar al navegar
  useEffect(() => { setMoreOpen(false); }, [location.pathname]);

  const isMoreActive = MORE_TABS.some(t => location.pathname === t.path);

  return (
    <nav className="bottom-nav">
      {MAIN_TABS.map((tab) => {
        const active = location.pathname === tab.path;
        return (
          <button
            key={tab.path}
            className={`nav-item ${active ? "active" : ""}`}
            onClick={() => navigate(tab.path)}
          >
            <span className="material-symbols-outlined">{tab.icon}</span>
            {tab.label}
          </button>
        );
      })}

      {/* Botón "Más" con dropdown */}
      <div ref={menuRef} style={{ position: "relative", flex: 1 }}>
        {/* Dropdown — aparece encima del nav */}
        {moreOpen && (
          <div style={{
            position: "absolute",
            bottom: "calc(100% + 4px)",
            right: 0,
            background: "var(--card-bg)",
            border: "2px solid var(--primary)",
            boxShadow: "var(--shadow)",
            minWidth: "160px",
            zIndex: 200,
          }}>
            {MORE_TABS.map(tab => (
              <button
                key={tab.path}
                onClick={() => navigate(tab.path)}
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "10px",
                  width: "100%",
                  padding: "12px 16px",
                  background: location.pathname === tab.path ? "var(--primary)" : "transparent",
                  color: location.pathname === tab.path ? "white" : "var(--text)",
                  border: "none",
                  borderBottom: "1px solid var(--border)",
                  cursor: "pointer",
                  fontSize: "13px",
                  fontWeight: "700",
                  fontFamily: "'Public Sans', sans-serif",
                  textTransform: "uppercase",
                  letterSpacing: "0.5px",
                  textAlign: "left",
                }}
              >
                <span className="material-symbols-outlined" style={{ fontSize: "20px" }}>{tab.icon}</span>
                {tab.label}
              </button>
            ))}
          </div>
        )}

        <button
          className={`nav-item ${isMoreActive || moreOpen ? "active" : ""}`}
          onClick={() => setMoreOpen(o => !o)}
          style={{ width: "100%", height: "100%" }}
        >
          <span className="material-symbols-outlined">
            {moreOpen ? "close" : "more_horiz"}
          </span>
          Más
        </button>
      </div>
    </nav>
  );
}
