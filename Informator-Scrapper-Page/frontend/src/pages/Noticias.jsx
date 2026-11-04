import { useState, useEffect } from "react";
import { getNoticias } from "../api";
import Footer from "../components/Footer";

const CATEGORIAS = ["Todas", "Política", "Economía", "Social", "Internacional", "Salud", "Educación", "Medio Ambiente", "Seguridad"];

function getCategoryClass(cat) {
  const map = {
    Economía: "economia", Social: "social", Política: "politica",
    Internacional: "internacional", Salud: "salud", Educación: "educacion",
    "Medio Ambiente": "medio-ambiente", Seguridad: "seguridad",
  };
  return map[cat] || "";
}

function formatDate(dateStr) {
  if (!dateStr) return "";
  const [year, month, day] = dateStr.split("T")[0].split("-");
  const d = new Date(Number(year), Number(month) - 1, Number(day));
  return d.toLocaleDateString("es-UY", { day: "numeric", month: "long", year: "numeric" });
}

export default function Noticias() {
  const [noticias, setNoticias]               = useState([]);
  const [loading, setLoading]                 = useState(true);
  const [categoriaActiva, setCategoriaActiva] = useState("Todas");

  useEffect(() => {
    setLoading(true);
    const cat = categoriaActiva === "Todas" ? null : categoriaActiva;
    getNoticias(50, 0, cat)
      .then(setNoticias)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [categoriaActiva]);

  const Lista = () => (
    <>
      <p style={{ fontSize: "12px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "16px" }}>
        {noticias.length} noticia{noticias.length !== 1 ? "s" : ""} encontrada{noticias.length !== 1 ? "s" : ""}
      </p>
      {noticias.length === 0 ? (
        <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
          <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>newspaper</span>
          <p style={{ fontWeight: "700", fontSize: "14px", textTransform: "uppercase", letterSpacing: "1px" }}>
            No hay noticias disponibles aún
          </p>
          <p style={{ fontSize: "13px", marginTop: "8px" }}>El scraper corre diariamente a las 6AM.</p>
        </div>
      ) : (
        noticias.map((n) => <NoticiaRow key={n.id} noticia={n} />)
      )}
    </>
  );

  return (
    <>
      {/* Mobile layout */}
      <main className="main laws-mobile" style={{ paddingTop: "20px" }}>
        <h2 className="section-title" style={{ display: "flex" }}>
          <span className="material-symbols-outlined">newspaper</span>
          Noticias del Parlamento
        </h2>
        <div className="filter-bar">
          {CATEGORIAS.map((cat) => (
            <button key={cat} className={`filter-btn ${categoriaActiva === cat ? "active" : ""}`} onClick={() => setCategoriaActiva(cat)}>
              {cat}
            </button>
          ))}
        </div>
        {loading ? <div className="loading"><div className="loading-bar" />Cargando noticias...</div> : <Lista />}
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
            <span className="material-symbols-outlined">newspaper</span>
            Noticias del Parlamento
          </h2>
          <p style={{ fontSize: "14px", color: "var(--text-muted)", marginBottom: "20px", fontWeight: "600" }}>
            Últimas novedades del Parlamento uruguayo, resumidas en lenguaje claro.
          </p>
          {loading ? <div className="loading"><div className="loading-bar" />Cargando noticias...</div> : <Lista />}
        </div>
      </div>

      <Footer />
    </>
  );
}

function NoticiaRow({ noticia }) {
  return (
    <div
      className="law-row"
      onClick={() => window.open(noticia.url_original, "_blank")}
      style={{ cursor: "pointer" }}
    >
      <div className="law-row-header">
        <h3 className="law-title">{noticia.titulo}</h3>
      </div>
      {noticia.resumen && <p className="law-summary">{noticia.resumen}</p>}
      <div className="law-footer">
        <div style={{ display: "flex", gap: "8px", flexWrap: "wrap" }}>
          {noticia.categoria && (
            <span className={`badge ${getCategoryClass(noticia.categoria)}`}>{noticia.categoria}</span>
          )}
        </div>
        <div style={{ display: "flex", gap: "12px", alignItems: "center" }}>
          {noticia.fecha && <span className="card-date">{formatDate(noticia.fecha)}</span>}
          <span className="material-symbols-outlined" style={{ fontSize: "16px", color: "var(--text-muted)" }}>open_in_new</span>
        </div>
      </div>
    </div>
  );
}
