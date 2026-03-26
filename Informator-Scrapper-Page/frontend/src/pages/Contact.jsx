import Footer from "../components/Footer";
import { useNavigate } from "react-router-dom";

export default function Contact() {
  const navigate = useNavigate();

  return (
    <>
      <main className="main">
        <div className="detail-desktop"><div style={{ paddingTop: "20px" }}>

          <button className="detail-back" onClick={() => navigate(-1)}>
            <span className="material-symbols-outlined" style={{ fontSize: "18px" }}>arrow_back</span>
            Volver
          </button>

          <div className="detail-header">
            <div className="detail-category">Comunicación</div>
            <h1 className="detail-title">Contacto</h1>
            <div className="detail-meta">
              <span>¿Errores, sugerencias o querés apoyar el proyecto?</span>
            </div>
          </div>

          <div className="detail-body">

            <ContactRow icon="alternate_email" title="X (Twitter)">
              <p className="detail-noticia">
                La forma más rápida de contactarnos. Respondemos menciones y mensajes directos.
              </p>
              <a
                href="https://x.com/donnieinforms"
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary"
                style={{ marginTop: "14px", display: "inline-flex", textDecoration: "none" }}
              >
                <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>open_in_new</span>
                @donnieinforms en X
              </a>
            </ContactRow>

            <ContactRow icon="coffee" title="Ko-fi — Apoyar el proyecto">
              <p className="detail-noticia">
                Si querés apoyar económicamente o dejarnos un mensaje, podés hacerlo desde Ko-fi.
                DonnieInforms es independiente y sin fines de lucro.
              </p>
              <a
                href="https://ko-fi.com/donnieinforms"
                target="_blank"
                rel="noopener noreferrer"
                className="btn-primary"
                style={{ marginTop: "14px", display: "inline-flex", textDecoration: "none", background: "#ff5e5b" }}
              >
                <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>volunteer_activism</span>
                Visitarnos en Ko-fi
              </a>
            </ContactRow>

            <ContactRow icon="gavel" title="Errores o imprecisiones" last>
              <p className="detail-noticia">
                Si detectás un error en el resumen o análisis de una ley, escribinos mencionando
                el número de ley y el problema encontrado. Lo revisamos y corregimos a la brevedad.
              </p>
            </ContactRow>

          </div>

          {/* Nota legal */}
          <div style={{
            background: "var(--card-bg)",
            border: "2px solid var(--border)",
            boxShadow: "var(--shadow-sm)",
            padding: "16px 20px",
            display: "flex",
            gap: "12px",
            alignItems: "flex-start",
          }}>
            <span className="material-symbols-outlined" style={{ fontSize: "20px", color: "var(--text-muted)", flexShrink: 0 }}>
              info
            </span>
            <p style={{ fontSize: "13px", color: "var(--text-muted)", lineHeight: "1.7", fontWeight: "600" }}>
              DonnieInforms no brinda asesoramiento legal. Para consultas jurídicas, consultá a un profesional habilitado.
            </p>
          </div>

        </div>
        </div>{/* detail-desktop */}
      </main>
      <Footer />
    </>
  );
}

function ContactRow({ icon, title, children, last = false }) {
  return (
    <div style={{
      marginBottom: last ? "0" : "24px",
      paddingBottom: last ? "0" : "24px",
      borderBottom: last ? "none" : "1px solid #f1f5f9",
    }}>
      <div style={{ display: "flex", alignItems: "center", gap: "8px", marginBottom: "10px" }}>
        <span className="material-symbols-outlined" style={{ fontSize: "18px", color: "var(--accent)", background: "var(--primary)", padding: "4px", borderRadius: "2px" }}>
          {icon}
        </span>
        <div className="detail-tweet-label">{title}</div>
      </div>
      {children}
    </div>
  );
}
