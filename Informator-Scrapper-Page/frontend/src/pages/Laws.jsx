import { useState, useEffect } from "react";
import { getLeyes } from "../api";
import Footer from "../components/Footer";
import AdBanner from "../components/AdBanner";
import { useNavigate, useSearchParams } from "react-router-dom";

const AD_EVERY_N = 5; // insertar ad cada 5 leyes

const CATEGORIAS = ["Todas", "Economía", "Social", "Política", "Internacional", "Salud", "Educación", "Medio Ambiente", "Seguridad"];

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

export default function Laws() {
  const [leyes, setLeyes] = useState([]);
  const [loading, setLoading] = useState(true);
  const [categoriaActiva, setCategoriaActiva] = useState("Todas");
  const [searchParams] = useSearchParams();
  const navigate = useNavigate();

  const searchTerm = searchParams.get("q") || "";

  useEffect(() => {
    setLoading(true);
    const cat = categoriaActiva === "Todas" ? null : categoriaActiva;
    getLeyes(200, 0, cat)
      .then(setLeyes)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [categoriaActiva]);

  const leyesFiltradas = searchTerm
    ? leyes.filter(
        (ley) =>
          ley.titulo?.toLowerCase().includes(searchTerm.toLowerCase()) ||
          ley.resumen_tweet?.toLowerCase().includes(searchTerm.toLowerCase()) ||
          ley.etiquetas?.some((tag) => tag.toLowerCase().includes(searchTerm.toLowerCase())),
      )
    : leyes;

  const LeyList = () => {
    const items = [];
    leyesFiltradas.forEach((ley, idx) => {
      items.push(
        <div key={ley.id} className="law-row" onClick={() => navigate(`/ley/${ley.id}`)}>
          <div className="law-row-header">
            <span className="law-number">#{ley.id}</span>
            <h3 className="law-title">{ley.titulo}</h3>
          </div>
          <p className="law-summary">{ley.resumen_tweet}</p>
          <div className="law-footer">
            <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
              <span className={`badge ${getCategoryClass(ley.categoria)}`}>{ley.categoria}</span>
              {ley.etiquetas?.slice(0, 2).map((tag) => (
                <span key={tag} className="tag">
                  {tag}
                </span>
              ))}
            </div>
            <span className="card-date">{formatDate(ley.fecha)}</span>
          </div>
        </div>
      );
      // Ad cada AD_EVERY_N leyes, en mobile y desktop
      if ((idx + 1) % AD_EVERY_N === 0 && idx < leyesFiltradas.length - 1) {
        items.push(
          <AdBanner key={`ad-${idx}`} slot="inline" />
        );
      }
    });

    return (
      <>
        <p style={{ fontSize: "12px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "16px" }}>
          {searchTerm
            ? `${leyesFiltradas.length} resultado${leyesFiltradas.length !== 1 ? "s" : ""} para "${searchTerm}"`
            : `${leyesFiltradas.length} leyes encontradas`}
        </p>
        {leyesFiltradas.length === 0 && (
          <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
            <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>
              search_off
            </span>
            <p style={{ fontWeight: "700", fontSize: "14px", textTransform: "uppercase", letterSpacing: "1px" }}>
              No se encontraron leyes para "{searchTerm}"
            </p>
          </div>
        )}
        {items}
      </>
    );
  };

  return (
    <>
      {/* Mobile layout */}
      <main className="main laws-mobile" style={{ paddingTop: "20px" }}>
        <h2 className="section-title" style={{ display: "flex" }}>
          <span className="material-symbols-outlined">gavel</span>
          Archivo de Leyes
        </h2>
        <div className="filter-bar">
          {CATEGORIAS.map((cat) => (
            <button key={cat} className={`filter-btn ${categoriaActiva === cat ? "active" : ""}`} onClick={() => setCategoriaActiva(cat)}>
              {cat}
            </button>
          ))}
        </div>
        {loading ? (
          <div className="loading">
            <div className="loading-bar" />
            Cargando leyes...
          </div>
        ) : (
          <LeyList />
        )}
      </main>

      {/* Desktop layout */}
      <div className="laws-desktop-layout">
        <div className="laws-sidebar">
          <div className="laws-sidebar-title">Categorías</div>
          <div className="laws-filter-vertical">
            {CATEGORIAS.map((cat) => (
              <button key={cat} className={`filter-btn ${categoriaActiva === cat ? "active" : ""}`} onClick={() => setCategoriaActiva(cat)}>
                {cat}
              </button>
            ))}
          </div>
        </div>

        <div style={{ paddingTop: "32px" }}>
          <h2 className="section-title">
            <span className="material-symbols-outlined">gavel</span>
            Archivo de Leyes
          </h2>
          {loading ? (
            <div className="loading">
              <div className="loading-bar" />
              Cargando leyes...
            </div>
          ) : (
            <LeyList />
          )}
        </div>
      </div>

      <Footer />
    </>
  );
}
