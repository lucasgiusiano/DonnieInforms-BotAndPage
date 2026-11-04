import { useState, useEffect } from "react";
import { useParams, useNavigate } from "react-router-dom";
import { getLegislador } from "../api";
import Footer from "../components/Footer";

export default function LegisladorDetail() {
  const { id } = useParams();
  const navigate = useNavigate();
  const [leg, setLeg]       = useState(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    getLegislador(id)  // id es el serial de la DB, el backend busca por id O parlamento_id
      .then(setLeg)
      .catch(() => navigate("/legisladores"))
      .finally(() => setLoading(false));
  }, [id]);

  if (loading)
    return (
      <main className="main">
        <div className="loading" style={{ paddingTop: "60px" }}>
          <div className="loading-bar" />
          Cargando legislador...
        </div>
      </main>
    );

  if (!leg) return null;

  const initials = leg.nombre
    .split(" ")
    .filter(Boolean)
    .slice(0, 2)
    .map((n) => n[0])
    .join("");

  const camara_label = leg.camara === "senador" ? "Senado" : "Cámara de Representantes";

  return (
    <>
      <main className="main">
        <div className="detail-desktop" style={{ paddingTop: "20px" }}>
          <button className="detail-back" onClick={() => navigate(-1)}>
            <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>arrow_back</span>
            Volver
          </button>

          {/* Header */}
          <div className="detail-header" style={{ display: "flex", alignItems: "center", gap: "20px", flexWrap: "wrap" }}>
            {leg.foto_url ? (
              <img
                src={leg.foto_url}
                alt={leg.nombre}
                style={{ width: "80px", height: "80px", objectFit: "cover", borderRadius: "50%", border: "3px solid var(--accent)", flexShrink: 0 }}
                onError={(e) => { e.target.style.display = "none"; }}
              />
            ) : (
              <div style={{
                width: "80px", height: "80px", borderRadius: "50%",
                background: "rgba(255,255,255,0.1)", color: "var(--accent)",
                display: "flex", alignItems: "center", justifyContent: "center",
                fontFamily: "'Bebas Neue', sans-serif", fontSize: "28px",
                flexShrink: 0, border: "3px solid var(--accent)",
              }}>
                {initials}
              </div>
            )}
            <div>
              <div className="detail-category">{camara_label}</div>
              <h1 className="detail-title" style={{ fontSize: "clamp(22px, 4vw, 32px)" }}>{leg.nombre}</h1>
              <div className="detail-meta">
                {leg.partido && <span>{leg.partido}</span>}
                {leg.departamento && <span>{leg.departamento}</span>}
              </div>
            </div>
          </div>

          {/* Body */}
          <div className="detail-body">
            <div className="detail-tweet-label" style={{ marginBottom: "12px" }}>Información</div>

            <div style={{ display: "grid", gridTemplateColumns: "1fr 1fr", gap: "16px", marginBottom: "20px" }}>
              <InfoItem icon="account_balance" label="Cámara" value={camara_label} />
              {leg.partido && <InfoItem icon="flag" label="Partido" value={leg.partido} />}
              {leg.departamento && <InfoItem icon="location_on" label="Departamento" value={leg.departamento} />}
            </div>

            {leg.perfil_url && (
              <a
                href={leg.perfil_url}
                target="_blank"
                rel="noopener noreferrer"
                className="detail-link"
              >
                <span className="material-symbols-outlined">open_in_new</span>
                Ver perfil oficial en el Parlamento
              </a>
            )}
          </div>
        </div>
      </main>
      <Footer />
    </>
  );
}

function InfoItem({ icon, label, value }) {
  return (
    <div style={{ display: "flex", gap: "10px", alignItems: "flex-start" }}>
      <span className="material-symbols-outlined" style={{ fontSize: "18px", color: "var(--primary)", flexShrink: 0 }}>
        {icon}
      </span>
      <div>
        <div style={{ fontSize: "10px", fontWeight: "900", textTransform: "uppercase", letterSpacing: "1px", color: "var(--text-muted)", marginBottom: "2px" }}>
          {label}
        </div>
        <div style={{ fontSize: "14px", fontWeight: "700", color: "var(--text)" }}>{value}</div>
      </div>
    </div>
  );
}
