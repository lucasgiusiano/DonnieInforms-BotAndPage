import { useState, useEffect } from "react";
import { getLeyesRecientes, getEstadisticas } from "../api";
import LeyCard from "../components/LeyCard";
import Footer from "../components/Footer";
import AdBanner from "../components/AdBanner";
import KofiWidget from "../components/KofiWidget";
import NewsletterSection from "../components/NewsletterSection";
import { useNavigate } from "react-router-dom";

// Cada cuántas leyes insertar un ad en mobile
const AD_EVERY_N = 3;

export default function Home() {
  const [leyes, setLeyes] = useState([]);
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    Promise.all([getLeyesRecientes(5), getEstadisticas()])
      .then(([l, s]) => {
        setLeyes(l);
        setStats(s);
      })
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  /**
   * Lista de leyes con ads intercalados cada AD_EVERY_N.
   * Los ads inline solo son visibles en mobile (.ad-mobile-only via CSS).
   */
  const renderLeyesConAds = () => {
    const items = [];
    leyes.forEach((ley, idx) => {
      items.push(<LeyCard key={ley.id} ley={ley} />);
      if ((idx + 1) % AD_EVERY_N === 0 && idx < leyes.length - 1) {
        items.push(
          <div key={`ad-inline-${idx}`} className="ad-mobile-only">
            <AdBanner slot="inline" />
          </div>,
        );
      }
    });
    return items;
  };

  return (
    <>
      <div className="desktop-layout">
        {/* MAIN CONTENT */}
        <main className="main">
          <div className="hero">
            <div
              style={{
                borderLeft: "4px solid var(--primary)",
                padding: "16px",
                marginBottom: "20px",
                backgroundColor: "rgba(0, 0, 0, 0.17)",
              }}
            >
              <h2 style={{ fontSize: "clamp(24px, 4vw, 42px)", lineHeight: "1.1" }}>"Mi autoridad emana de vosotros y ella cesa ante vuestra presencia soberana"</h2>
              <p
                style={{
                  fontSize: "12px",
                  fontWeight: "800",
                  letterSpacing: "2px",
                  textTransform: "uppercase",
                  marginTop: "10px",
                  opacity: "0.7",
                }}
              >
                — José Artigas
              </p>
            </div>

            <div
              style={{
                borderTop: "2px solid rgba(0,0,0,0.15)",
                paddingTop: "16px",
                display: "flex",
                flexDirection: "column",
                gap: "6px",
              }}
            >
              <p style={{ fontWeight: "700" }}>Las leyes cambian el país. Entenderlas cambia la democracia.</p>
              <p style={{ fontWeight: "500", opacity: "0.8" }}>DonnieInforms traduce la legislación uruguaya a lenguaje claro para que puedas juzgarla.</p>
            </div>
          </div>

          <h2 className="section-title">
            <span className="material-symbols-outlined">bolt</span>
            Últimas leyes aprobadas
          </h2>

          {loading ? (
            <div className="loading">
              <div className="loading-bar" />
              Cargando leyes...
            </div>
          ) : (
            <>
              {renderLeyesConAds()}
              <button className="btn-secondary" onClick={() => navigate("/leyes")}>
                <span className="material-symbols-outlined">expand_more</span>
                Ver todas las leyes
              </button>
              <NewsletterSection />
            </>
          )}
        </main>

        {/* SIDEBAR — solo visible en desktop via CSS */}
        <aside className="sidebar" style={{ display: "none" }}>
          {stats && (
            <div className="sidebar-card">
              <div className="sidebar-title">En números</div>
              <div className="sidebar-stat">
                <span className="sidebar-stat-label">Leyes analizadas</span>
                <span className="sidebar-stat-value">{stats.total_leyes}</span>
              </div>
              <div className="sidebar-stat">
                <span className="sidebar-stat-label">Este mes</span>
                <span className="sidebar-stat-value">{stats.leyes_este_mes}</span>
              </div>
              <div className="sidebar-stat">
                <span className="sidebar-stat-label">Cat. más activa</span>
                <span className="sidebar-stat-value" style={{ fontSize: "16px" }}>
                  {stats.categoria_mas_activa}
                </span>
              </div>
            </div>
          )}

          {/* Publicidad sidebar desktop */}
          <AdBanner slot="sidebar" />

          {stats && (
            <div className="sidebar-card">
              <div className="sidebar-title">Temas frecuentes</div>
              <div>
                {stats.etiquetas_frecuentes.map((item) => (
                  <span key={item.etiqueta} className="sidebar-tag">
                    {item.etiqueta}
                  </span>
                ))}
              </div>
            </div>
          )}

          {/* Ko-fi */}
          <KofiWidget />

          <div className="sidebar-card" style={{ background: "var(--primary)", color: "white" }}>
            <div style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "20px", letterSpacing: "1px", marginBottom: "8px", color: "var(--accent)" }}>Seguinos en X</div>
            <a
              href="https://x.com/donnieinforms"
              target="_blank"
              rel="noopener noreferrer"
              className="btn-primary"
              style={{ background: "var(--accent)", color: "var(--primary)", width: "100%", justifyContent: "center" }}
            >
              @donnieinforms
            </a>
          </div>
        </aside>
      </div>

      <Footer />
    </>
  );
}
