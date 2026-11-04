import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getProyecto } from "../api";
import Footer from "../components/Footer";
import AdBanner from "../components/AdBanner";

function formatDate(dateStr) {
  if (!dateStr) return "";
  const [year, month, day] = dateStr.split("T")[0].split("-");
  const d = new Date(Number(year), Number(month) - 1, Number(day));
  return d.toLocaleDateString("es-UY", { day: "numeric", month: "long", year: "numeric" });
}

const ESTADO_COLORS = {
  "Ingresado":             { bg: "#e8f4f8", color: "#003366" },
  "En comisión":           { bg: "#fff3cd", color: "#856404" },
  "Aprobado en Senado":    { bg: "#cce5ff", color: "#004085" },
  "Aprobado en Diputados": { bg: "#d4edda", color: "#155724" },
  "Aprobado":              { bg: "#d4edda", color: "#155724" },
  "Promulgado":            { bg: "#003366", color: "#FFD700"  },
  "Archivado":             { bg: "#f8d7da", color: "#721c24" },
};

export default function ProyectoDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [proyecto, setProyecto] = useState(null);
  const [loading, setLoading]   = useState(true);

  useEffect(() => {
    getProyecto(Number(id))
      .then(setProyecto)
      .catch(() => navigate("/proyectos"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading)
    return (
      <main className="main">
        <div className="loading" style={{ paddingTop: "60px" }}>
          <div className="loading-bar" />
          Cargando proyecto...
        </div>
      </main>
    );

  if (!proyecto) return null;

  const colors = ESTADO_COLORS[proyecto.estado] || ESTADO_COLORS["Ingresado"];
  const shareText = encodeURIComponent(proyecto.resumen_tweet || proyecto.titulo);
  const shareUrl  = encodeURIComponent(window.location.href);

  return (
    <>
      <main className="main">
        <div className="detail-desktop">
          <div style={{ paddingTop: "20px" }}>
            <button className="detail-back" onClick={() => navigate(-1)}>
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>arrow_back</span>
              Volver
            </button>

            {/* Header */}
            <div className="detail-header">
              <div style={{ display: "flex", gap: "8px", alignItems: "center", flexWrap: "wrap", marginBottom: "12px" }}>
                <span style={{
                  background: colors.bg, color: colors.color,
                  fontFamily: "'Bebas Neue', sans-serif", fontSize: "14px",
                  letterSpacing: "1px", padding: "4px 12px", fontWeight: "700",
                }}>
                  {proyecto.estado}
                </span>
                {proyecto.camara_origen && (
                  <span className="tag">{proyecto.camara_origen}</span>
                )}
              </div>
              <h1 className="detail-title">{proyecto.titulo}</h1>
              <div className="detail-meta">
                {proyecto.fecha_ingreso && (
                  <span>
                    <span className="material-symbols-outlined" style={{ fontSize: "14px" }}>calendar_today</span>
                    {" "}Ingresado el {formatDate(proyecto.fecha_ingreso)}
                  </span>
                )}
                {proyecto.asunto_id && <span>Asunto #{proyecto.asunto_id}</span>}
              </div>
            </div>

            {/* Body */}
            <div className="detail-body">

              {/* Resumen rápido */}
              {proyecto.resumen_tweet && (
                <>
                  <div className="detail-tweet-label">
                    <span className="material-symbols-outlined" style={{ fontSize: "14px", verticalAlign: "middle" }}>format_quote</span>
                    {" "}Resumen rápido
                  </div>
                  <div className="detail-tweet-box">{proyecto.resumen_tweet}</div>
                </>
              )}

              {/* Ad inline */}
              <AdBanner slot="inline" style={{ margin: "20px 0" }} />

              {/* Análisis completo */}
              {proyecto.resumen_largo && (
                <>
                  <div className="detail-tweet-label" style={{ marginBottom: "12px" }}>
                    <span className="material-symbols-outlined" style={{ fontSize: "14px", verticalAlign: "middle" }}>article</span>
                    {" "}Análisis completo
                  </div>
                  {proyecto.resumen_largo
                    .split("\n")
                    .filter((p) => p.trim())
                    .map((parrafo, i) => (
                      <p key={i} className="detail-noticia">{parrafo}</p>
                    ))}
                </>
              )}

              {/* Sin resumen aún */}
              {!proyecto.resumen_tweet && !proyecto.resumen_largo && (
                <div style={{
                  background: "var(--card-bg)", border: "2px solid var(--border)",
                  padding: "24px", textAlign: "center", color: "var(--text-muted)",
                  marginBottom: "16px",
                }}>
                  <span className="material-symbols-outlined" style={{ fontSize: "36px", display: "block", marginBottom: "8px" }}>
                    hourglass_empty
                  </span>
                  <p style={{ fontWeight: "700", fontSize: "14px", textTransform: "uppercase", letterSpacing: "1px" }}>
                    Análisis pendiente
                  </p>
                  <p style={{ fontSize: "13px", marginTop: "6px" }}>
                    El resumen de este proyecto está siendo generado. Volvé en unas horas.
                  </p>
                </div>
              )}

              {/* Iniciantes */}
              {proyecto.iniciantes && (
                <div style={{
                  background: "var(--card-bg)", border: "2px solid var(--border)",
                  padding: "14px 16px", marginTop: "20px",
                  display: "flex", gap: "10px", alignItems: "flex-start",
                }}>
                  <span className="material-symbols-outlined" style={{ fontSize: "20px", color: "var(--primary)", flexShrink: 0 }}>groups</span>
                  <div>
                    <div style={{ fontSize: "10px", fontWeight: "900", textTransform: "uppercase", letterSpacing: "2px", color: "var(--text-muted)", marginBottom: "4px" }}>
                      Presentado por
                    </div>
                    <p style={{ fontSize: "13px", color: "var(--text)", lineHeight: "1.6", fontWeight: "600" }}>
                      {proyecto.iniciantes}
                    </p>
                  </div>
                </div>
              )}

              {/* Estado del trámite */}
              <div style={{
                background: colors.bg, border: `2px solid ${colors.color}40`,
                padding: "14px 16px", marginTop: "16px",
                display: "flex", gap: "10px", alignItems: "center",
              }}>
                <span className="material-symbols-outlined" style={{ fontSize: "20px", color: colors.color, flexShrink: 0 }}>
                  pending_actions
                </span>
                <div>
                  <div style={{ fontSize: "10px", fontWeight: "900", textTransform: "uppercase", letterSpacing: "2px", color: colors.color, marginBottom: "2px" }}>
                    Estado actual del trámite
                  </div>
                  <p style={{ fontSize: "14px", color: colors.color, fontWeight: "800" }}>{proyecto.estado}</p>
                </div>
              </div>

              {/* Link al parlamento */}
              {proyecto.url_parlamento && (
                <a href={proyecto.url_parlamento} target="_blank" rel="noopener noreferrer" className="detail-link" style={{ marginTop: "16px" }}>
                  <span className="material-symbols-outlined">open_in_new</span>
                  Ver ficha oficial en el Parlamento
                </a>
              )}

              {/* Ad inline 2 */}
              <AdBanner slot="inline" style={{ margin: "20px 0" }} />
            </div>

            {/* Share */}
            <div style={{
              background: "white", border: "2px solid var(--border)",
              boxShadow: "var(--shadow-sm)", padding: "16px 20px",
              display: "flex", alignItems: "center", justifyContent: "space-between",
              marginBottom: "16px",
            }}>
              <span style={{ fontSize: "13px", fontWeight: "700", textTransform: "uppercase", letterSpacing: "0.5px" }}>
                Compartir este proyecto
              </span>
              <a
                href={`https://twitter.com/intent/tweet?text=${shareText}&url=${shareUrl}&via=donnieinforms`}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary"
              >
                <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>share</span>
                Tuitear
              </a>
            </div>
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}
