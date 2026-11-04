import { useState, useEffect } from "react";
import { getProyectos } from "../api";
import Footer from "../components/Footer";
import { useNavigate } from "react-router-dom";

const ESTADOS = ["Todos", "Ingresado", "En comisión", "Aprobado en Senado", "Aprobado en Diputados", "Aprobado", "Promulgado", "Archivado"];

const ESTADO_COLORS = {
  "Ingresado":             { bg: "#e8f4f8", color: "#003366" },
  "En comisión":           { bg: "#fff3cd", color: "#856404" },
  "Aprobado en Senado":    { bg: "#cce5ff", color: "#004085" },
  "Aprobado en Diputados": { bg: "#d4edda", color: "#155724" },
  "Aprobado":              { bg: "#d4edda", color: "#155724" },
  "Promulgado":            { bg: "#003366", color: "#FFD700"  },
  "Archivado":             { bg: "#f8d7da", color: "#721c24" },
};

function formatDate(dateStr) {
  if (!dateStr) return "";
  const [year, month, day] = dateStr.split("T")[0].split("-");
  const d = new Date(Number(year), Number(month) - 1, Number(day));
  return d.toLocaleDateString("es-UY", { day: "numeric", month: "long", year: "numeric" });
}

export default function Proyectos() {
  const [proyectos, setProyectos] = useState([]);
  const [loading, setLoading]     = useState(true);
  const [estadoActivo, setEstadoActivo] = useState("Todos");
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    const estado = estadoActivo === "Todos" ? null : estadoActivo;
    getProyectos(estado, 100)
      .then(setProyectos)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [estadoActivo]);

  const Lista = () => (
    <>
      <p style={{ fontSize: "12px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "16px" }}>
        {proyectos.length} proyecto{proyectos.length !== 1 ? "s" : ""} encontrado{proyectos.length !== 1 ? "s" : ""}
      </p>
      {proyectos.length === 0 ? (
        <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
          <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>search_off</span>
          <p style={{ fontWeight: "700", fontSize: "14px", textTransform: "uppercase", letterSpacing: "1px" }}>
            No hay proyectos con ese estado
          </p>
        </div>
      ) : (
        proyectos.map((p) => <ProyectoRow key={p.id} proyecto={p} navigate={navigate} />)
      )}
    </>
  );

  return (
    <>
      {/* Mobile layout */}
      <main className="main laws-mobile" style={{ paddingTop: "20px" }}>
        <h2 className="section-title" style={{ display: "flex" }}>
          <span className="material-symbols-outlined">pending_actions</span>
          Proyectos en trámite
        </h2>
        <div className="filter-bar">
          {ESTADOS.map((e) => (
            <button key={e} className={`filter-btn ${estadoActivo === e ? "active" : ""}`} onClick={() => setEstadoActivo(e)}>
              {e}
            </button>
          ))}
        </div>
        {loading ? <div className="loading"><div className="loading-bar" />Cargando proyectos...</div> : <Lista />}
      </main>

      {/* Desktop layout */}
      <div className="laws-desktop-layout">
        <div className="laws-sidebar">
          <div className="laws-sidebar-title">Estado</div>
          <div className="laws-filter-vertical">
            {ESTADOS.map((e) => (
              <button key={e} className={`filter-btn ${estadoActivo === e ? "active" : ""}`} onClick={() => setEstadoActivo(e)}>
                {e}
              </button>
            ))}
          </div>
        </div>

        <div style={{ paddingTop: "32px" }}>
          <h2 className="section-title">
            <span className="material-symbols-outlined">pending_actions</span>
            Proyectos en trámite
          </h2>
          <p style={{ fontSize: "14px", color: "var(--text-muted)", marginBottom: "20px", fontWeight: "600" }}>
            Proyectos de ley ingresados al Parlamento y su estado actual de tramitación.
          </p>
          {loading ? <div className="loading"><div className="loading-bar" />Cargando proyectos...</div> : <Lista />}
        </div>
      </div>

      <Footer />
    </>
  );
}

function ProyectoRow({ proyecto, navigate }) {
  const colors = ESTADO_COLORS[proyecto.estado] || ESTADO_COLORS["Ingresado"];
  const tieneResumen = !!proyecto.resumen_tweet;

  return (
    <div
      className="law-row"
      onClick={() => navigate(`/proyecto/${proyecto.id}`)}
      style={{ cursor: "pointer" }}
    >
      <div className="law-row-header">
        <span style={{
          background: colors.bg, color: colors.color,
          fontFamily: "'Bebas Neue', sans-serif", fontSize: "13px",
          letterSpacing: "1px", padding: "3px 10px", flexShrink: 0,
          fontWeight: "700", border: `1px solid ${colors.color}30`,
        }}>
          {proyecto.estado}
        </span>
        <h3 className="law-title" style={{ fontSize: "15px" }}>{proyecto.titulo}</h3>
      </div>
      {proyecto.resumen_tweet && (
        <p className="law-summary">{proyecto.resumen_tweet}</p>
      )}
      <div className="law-footer">
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          {proyecto.camara_origen && <span className="tag">{proyecto.camara_origen}</span>}
          {tieneResumen && <span className="tag" style={{ background: "var(--accent)", color: "var(--primary)" }}>Analizado</span>}
        </div>
        <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
          {proyecto.fecha_ingreso && (
            <span className="card-date">Ingresado: {formatDate(proyecto.fecha_ingreso)}</span>
          )}
          <span className="material-symbols-outlined" style={{ fontSize: "16px", color: "var(--text-muted)" }}>chevron_right</span>
        </div>
      </div>
    </div>
  );
}
