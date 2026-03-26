import { useState, useEffect } from "react";
import { getEstadisticas } from "../api";
import Footer from "../components/Footer";

export default function Watch() {
  const [stats, setStats] = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getEstadisticas()
      .then(setStats)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, []);

  if (loading)
    return (
      <main className="main">
        <div className="loading" style={{ paddingTop: "60px" }}>
          <div className="loading-bar" />
          Cargando estadísticas...
        </div>
      </main>
    );

  const maxCat = Math.max(...stats.por_categoria.map((c) => c.cantidad));
  const maxMes = Math.max(...stats.por_mes.map((m) => m.cantidad));

  return (
    <>
      <main className="watch-container">
        <div style={{ paddingTop: "20px" }}>
          <h2 className="section-title">
            <span className="material-symbols-outlined">monitoring</span>
            El Watchdog en Números
          </h2>

          {/* KPI cards */}
          <div className="stats-grid">
            <div className="stat-card">
              <div className="stat-number">{stats.total_leyes}</div>
              <div className="stat-label">Leyes analizadas</div>
            </div>
            <div className="stat-card">
              <div className="stat-number accent">{stats.leyes_este_mes}</div>
              <div className="stat-label">Este mes</div>
            </div>
            <div className="stat-card" style={{ gridColumn: "span 2" }}>
              <div style={{ fontSize: "13px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "6px" }}>Categoría más activa</div>
              <div style={{ fontFamily: "'Bebas Neue', sans-serif", fontSize: "32px", color: "var(--primary)" }}>{stats.categoria_mas_activa}</div>
            </div>
          </div>

          {/* Por categoría */}
          <div className="chart-container">
            <div className="chart-title">
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>
                bar_chart
              </span>
              Leyes por categoría
            </div>
            {stats.por_categoria.map((cat) => (
              <div key={cat.categoria} className="category-bar">
                <span className="category-bar-label">{cat.categoria}</span>
                <div className="category-bar-track">
                  <div className="category-bar-fill" style={{ width: `${(cat.cantidad / maxCat) * 100}%` }} />
                </div>
                <span className="category-bar-count">{cat.cantidad}</span>
              </div>
            ))}
          </div>

          {/* Por mes */}
          <div className="chart-container">
            <div className="chart-title">
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>
                calendar_month
              </span>
              Actividad mensual
            </div>
            {stats.por_mes.map((mes) => (
              <div key={mes.mes} className="category-bar">
                <span className="category-bar-label">{mes.mes}</span>
                <div className="category-bar-track">
                  <div
                    className="category-bar-fill"
                    style={{
                      width: `${(mes.cantidad / maxMes) * 100}%`,
                      background: "#b45309",
                    }}
                  />
                </div>
                <span className="category-bar-count">{mes.cantidad}</span>
              </div>
            ))}
          </div>

          {/* Tags frecuentes */}
          <div className="chart-container">
            <div className="chart-title">
              <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>
                label
              </span>
              Temas más legislados
            </div>
            <div className="tags-cloud">
              {stats.etiquetas_frecuentes.map((item, i) => (
                <span key={item.etiqueta} className={`tag-cloud-item ${i < 3 ? "lg" : i > 6 ? "sm" : ""}`}>
                  {item.etiqueta} ({item.cantidad})
                </span>
              ))}
            </div>
          </div>

          {/* Disclaimer */}
          <div
            style={{
              background: "#fff7ed",
              border: "2px solid #fed7aa",
              padding: "14px 16px",
              fontSize: "12px",
              color: "#92400e",
              fontWeight: "600",
              lineHeight: "1.6",
            }}
          >
            <span className="material-symbols-outlined" style={{ fontSize: "16px", verticalAlign: "middle", marginRight: "6px" }}>
              info
            </span>
            Los datos reflejan las leyes analizadas por Informator desde el inicio del sistema. Las categorías son asignadas automáticamente por IA.
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}
