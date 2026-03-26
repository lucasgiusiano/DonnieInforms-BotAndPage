import { useNavigate, useLocation } from "react-router-dom";

const TABS = [
  { path: "/", label: "Inicio", icon: "home" },
  { path: "/leyes", label: "Leyes", icon: "gavel" },
  { path: "/watch", label: "Estadísticas", icon: "monitoring" },
];

export default function BottomNav() {
  const navigate = useNavigate();
  const location = useLocation();

  return (
    <nav className="bottom-nav">
      {TABS.map((tab) => {
        const active = location.pathname === tab.path;
        return (
          <button key={tab.path} className={`nav-item ${active ? "active" : ""}`} onClick={() => navigate(tab.path)}>
            <span className="material-symbols-outlined">{tab.icon}</span>
            {tab.label}
          </button>
        );
      })}
    </nav>
  );
}
