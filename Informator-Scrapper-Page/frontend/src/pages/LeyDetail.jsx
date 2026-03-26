import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getLey } from "../api";
import Footer from "../components/Footer";

function formatDate(dateStr) {
  if (!dateStr) return "";
  const [year, month, day] = dateStr.split("T")[0].split("-");
  const d = new Date(Number(year), Number(month) - 1, Number(day));
  return d.toLocaleDateString("es-UY", { day: "numeric", month: "long", year: "numeric" });
}

function getCategoryClass(cat) {
  const map = {
    Economía: "economia",
    Social: "social",
    Política: "politica",
    Internacional: "internacional",
    Salud: "salud",
    Educación: "educacion",
    "Medio Ambiente": "medio-ambiente",
    Seguridad: "seguridad",
  };
  return map[cat] || "";
}

export default function LeyDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [ley, setLey] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getLey(Number(id))
      .then(setLey)
      .catch(() => navigate("/"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading)
    return (
      <main className="main">
        <div className="loading" style={{ paddingTop: "60px" }}>
          <div className="loading-bar" />
          Cargando ley...
        </div>
      </main>
    );

  if (!ley) return null;

  return (
    <>
      <main className="main">
        <div className="detail-desktop">
          <div style={{ paddingTop: "20px" }}>
            <button className="detail-back" onClick={() => navigate(-1)}>
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>
                arrow_back
              </span>
              Volver
            </button>

            {/* Header */}
            <div className="detail-header">
              <div className="detail-category">{ley.categoria}</div>
              <h1 className="detail-title">{ley.titulo}</h1>
              <div className="detail-meta">
                <span>
                  <span className="material-symbols-outlined" style={{ fontSize: "14px" }}>
                    calendar_today
                  </span>{" "}
                  Promulgada el {formatDate(ley.fecha)}
                </span>
                <span>Ley #{ley.id}</span>
              </div>
            </div>

            {/* Body */}
            <div className="detail-body">
              {/* Tweet box */}
              <div className="detail-tweet-label">
                <span className="material-symbols-outlined" style={{ fontSize: "14px", verticalAlign: "middle" }}>
                  format_quote
                </span>{" "}
                Resumen rápido
              </div>
              <div className="detail-tweet-box">{ley.resumen_tweet}</div>

              {/* Noticia larga */}
              {ley.resumen_noticia && (
                <>
                  <div className="detail-tweet-label" style={{ marginBottom: "12px" }}>
                    <span className="material-symbols-outlined" style={{ fontSize: "14px", verticalAlign: "middle" }}>
                      article
                    </span>{" "}
                    Análisis completo
                  </div>
                  {ley.resumen_noticia
                    .split("\n")
                    .filter((p) => p.trim())
                    .map((parrafo, i) => (
                      <p key={i} className="detail-noticia">
                        {parrafo}
                      </p>
                    ))}
                </>
              )}

              {/* Nota de control — solo se muestra si existe */}
              {ley.nota_control && (
                <div
                  style={{
                    background: "#fffbeb",
                    border: "2px solid #f59e0b",
                    padding: "14px 16px",
                    marginTop: "20px",
                    display: "flex",
                    gap: "10px",
                    alignItems: "flex-start",
                  }}
                >
                  <span className="material-symbols-outlined" style={{ fontSize: "20px", color: "#b45309", flexShrink: 0 }}>
                    warning
                  </span>
                  <div>
                    <div style={{ fontSize: "10px", fontWeight: "900", textTransform: "uppercase", letterSpacing: "2px", color: "#b45309", marginBottom: "4px" }}>Nota editorial</div>
                    <p style={{ fontSize: "13px", color: "#92400e", lineHeight: "1.6", fontWeight: "600" }}>{ley.nota_control}</p>
                  </div>
                </div>
              )}

              {/* Tags */}
              <div className="detail-tags">
                <span className={`badge ${getCategoryClass(ley.categoria)}`}>{ley.categoria}</span>
                {ley.etiquetas?.map((tag) => (
                  <span key={tag} className="tag">
                    {tag}
                  </span>
                ))}
              </div>

              {/* Link oficial */}
              {ley.url && (
                <a href={ley.url} target="_blank" rel="noopener noreferrer" className="detail-link">
                  <span className="material-symbols-outlined">open_in_new</span>
                  Ver texto oficial en IMPO
                </a>
              )}
            </div>

            {/* Share */}
            <div
              style={{
                background: "white",
                border: "2px solid var(--border)",
                boxShadow: "var(--shadow-sm)",
                padding: "16px 20px",
                display: "flex",
                alignItems: "center",
                justifyContent: "space-between",
                marginBottom: "16px",
              }}
            >
              <span style={{ fontSize: "13px", fontWeight: "700", textTransform: "uppercase", letterSpacing: "0.5px" }}>Compartir esta ley</span>
              <a
                href={`https://twitter.com/intent/tweet?text=${encodeURIComponent(ley.resumen_tweet)}&url=${encodeURIComponent(ley.url || window.location.href)}&via=donnieinforms`}
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary"
              >
                <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>
                  share
                </span>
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
