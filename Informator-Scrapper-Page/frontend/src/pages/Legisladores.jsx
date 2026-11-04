import { useState, useEffect } from "react";
import { getLegisladores } from "../api";
import Footer from "../components/Footer";
import { useNavigate } from "react-router-dom";

const CAMARAS = ["Todas", "senador", "representante"];
const CAMARA_LABEL = { senador: "Senado", representante: "Diputados" };

export default function Legisladores() {
  const [legisladores, setLegisladores] = useState([]);
  const [loading, setLoading]           = useState(true);
  const [camaraActiva, setCamaraActiva] = useState("Todas");
  const [busqueda, setBusqueda]         = useState("");
  const navigate = useNavigate();

  useEffect(() => {
    setLoading(true);
    const camara = camaraActiva === "Todas" ? null : camaraActiva;
    getLegisladores(camara)
      .then(setLegisladores)
      .catch(console.error)
      .finally(() => setLoading(false));
  }, [camaraActiva]);

  const filtrados = busqueda
    ? legisladores.filter(
        (l) =>
          l.nombre?.toLowerCase().includes(busqueda.toLowerCase()) ||
          l.partido?.toLowerCase().includes(busqueda.toLowerCase()) ||
          l.departamento?.toLowerCase().includes(busqueda.toLowerCase())
      )
    : legisladores;

  const senadores = filtrados.filter((l) => l.camara === "senador");
  const diputados = filtrados.filter((l) => l.camara === "representante");

  const Lista = () => (
    <>
      <p style={{ fontSize: "12px", fontWeight: "700", color: "var(--text-muted)", textTransform: "uppercase", letterSpacing: "1px", marginBottom: "16px" }}>
        {filtrados.length} legislador{filtrados.length !== 1 ? "es" : ""} encontrado{filtrados.length !== 1 ? "s" : ""}
      </p>

      {(camaraActiva === "Todas" || camaraActiva === "senador") && senadores.length > 0 && (
        <GrupoLegisladores titulo="Senado" legisladores={senadores} navigate={navigate} />
      )}
      {(camaraActiva === "Todas" || camaraActiva === "representante") && diputados.length > 0 && (
        <GrupoLegisladores titulo="Cámara de Representantes" legisladores={diputados} navigate={navigate} />
      )}
      {filtrados.length === 0 && (
        <div style={{ textAlign: "center", padding: "40px 20px", color: "var(--text-muted)" }}>
          <span className="material-symbols-outlined" style={{ fontSize: "48px", display: "block", marginBottom: "12px" }}>search_off</span>
          <p style={{ fontWeight: "700", fontSize: "14px", textTransform: "uppercase", letterSpacing: "1px" }}>
            No se encontraron legisladores
          </p>
        </div>
      )}
    </>
  );

  return (
    <>
      {/* Mobile layout */}
      <main className="main laws-mobile" style={{ paddingTop: "20px" }}>
        <h2 className="section-title" style={{ display: "flex" }}>
          <span className="material-symbols-outlined">groups</span>
          Legisladores
        </h2>
        <input
          type="text"
          placeholder="Buscar por nombre, partido o departamento..."
          value={busqueda}
          onChange={(e) => setBusqueda(e.target.value)}
          style={{
            border: "2px solid var(--border)", padding: "10px 14px",
            fontSize: "14px", fontFamily: "'Public Sans', sans-serif",
            fontWeight: "600", background: "var(--card-bg)", color: "var(--text)",
            outline: "none", width: "100%", marginBottom: "12px",
          }}
        />
        <div className="filter-bar">
          {CAMARAS.map((c) => (
            <button key={c} className={`filter-btn ${camaraActiva === c ? "active" : ""}`} onClick={() => setCamaraActiva(c)}>
              {c === "Todas" ? "Todas" : CAMARA_LABEL[c]}
            </button>
          ))}
        </div>
        {loading ? <div className="loading"><div className="loading-bar" />Cargando legisladores...</div> : <Lista />}
      </main>

      {/* Desktop layout */}
      <div className="laws-desktop-layout">
        <div className="laws-sidebar">
          <div className="laws-sidebar-title">Cámara</div>
          <div className="laws-filter-vertical">
            {CAMARAS.map((c) => (
              <button key={c} className={`filter-btn ${camaraActiva === c ? "active" : ""}`} onClick={() => setCamaraActiva(c)}>
                {c === "Todas" ? "Todas" : CAMARA_LABEL[c]}
              </button>
            ))}
          </div>
        </div>

        <div style={{ paddingTop: "32px" }}>
          <h2 className="section-title">
            <span className="material-symbols-outlined">groups</span>
            Legisladores
          </h2>
          <input
            type="text"
            placeholder="Buscar por nombre, partido o departamento..."
            value={busqueda}
            onChange={(e) => setBusqueda(e.target.value)}
            style={{
              border: "2px solid var(--border)", padding: "10px 14px",
              fontSize: "14px", fontFamily: "'Public Sans', sans-serif",
              fontWeight: "600", background: "var(--card-bg)", color: "var(--text)",
              outline: "none", width: "100%", marginBottom: "20px",
            }}
          />
          {loading ? <div className="loading"><div className="loading-bar" />Cargando legisladores...</div> : <Lista />}
        </div>
      </div>

      <Footer />
    </>
  );
}

function GrupoLegisladores({ titulo, legisladores, navigate }) {
  return (
    <div style={{ marginBottom: "32px" }}>
      <div className="detail-tweet-label" style={{ marginBottom: "16px" }}>
        {titulo} — {legisladores.length} integrantes
      </div>
      <div style={{ display: "grid", gridTemplateColumns: "repeat(auto-fill, minmax(150px, 1fr))", gap: "12px" }}>
        {legisladores.map((leg) => (
          <LegisladorCard key={leg.id} leg={leg} navigate={navigate} />
        ))}
      </div>
    </div>
  );
}

function LegisladorCard({ leg, navigate }) {
  const initials = leg.nombre.split(" ").filter(Boolean).slice(0, 2).map((n) => n[0]).join("");

  return (
    <div
      onClick={() => navigate(`/legislador/${leg.id}`)}
      className="law-row"
      style={{ cursor: "pointer", textAlign: "center", padding: "16px 12px" }}
    >
      {leg.foto_url ? (
        <img
          src={leg.foto_url} alt={leg.nombre}
          style={{ width: "60px", height: "60px", objectFit: "cover", borderRadius: "50%", border: "3px solid var(--primary)", marginBottom: "10px", display: "block", margin: "0 auto 10px" }}
          onError={(e) => { e.target.style.display = "none"; }}
        />
      ) : (
        <div style={{
          width: "60px", height: "60px", borderRadius: "50%",
          background: "var(--primary)", color: "var(--accent)",
          display: "flex", alignItems: "center", justifyContent: "center",
          fontFamily: "'Bebas Neue', sans-serif", fontSize: "20px",
          margin: "0 auto 10px", border: "3px solid var(--primary)",
        }}>
          {initials}
        </div>
      )}
      <p style={{ fontSize: "13px", fontWeight: "800", color: "var(--text)", lineHeight: "1.3", marginBottom: "4px" }}>
        {leg.nombre}
      </p>
      {leg.partido && (
        <p style={{ fontSize: "11px", color: "var(--text-muted)", fontWeight: "600" }}>{leg.partido}</p>
      )}
      {leg.departamento && (
        <p style={{ fontSize: "11px", color: "var(--text-muted)", fontWeight: "600" }}>{leg.departamento}</p>
      )}
    </div>
  );
}
