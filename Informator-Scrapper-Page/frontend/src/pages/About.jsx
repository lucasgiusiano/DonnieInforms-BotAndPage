import Footer from "../components/Footer";
import { useNavigate } from "react-router-dom";

export default function About() {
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
            <div className="detail-category">El proyecto</div>
            <h1 className="detail-title">Sobre DonnieInforms</h1>
            <div className="detail-meta">
              <span>Medios independientes para mentes libres.</span>
            </div>
          </div>

          <div className="detail-body">

            {/* Quote box — igual al resumen_tweet de LeyDetail */}
            <div className="detail-tweet-label">Nuestra misión</div>
            <div className="detail-tweet-box">
              Las leyes cambian el país. Entenderlas cambia la democracia.
              DonnieInforms traduce la legislación uruguaya a lenguaje claro para que cualquier
              ciudadano pueda juzgarla — sin necesidad de ser abogado.
            </div>

            <Section title="Qué es DonnieInforms">
              <p className="detail-noticia">
                DonnieInforms es un portal uruguayo de información legislativa independiente.
                Cada vez que el Parlamento aprueba una ley, la analizamos, la traducimos a lenguaje
                claro y la publicamos para que cualquier ciudadano pueda entenderla y juzgarla.
              </p>
              <p className="detail-noticia">
                El nombre es un guiño irónico: "Donnie" evoca la política espectáculo.
                DonnieInforms existe para hacer exactamente lo contrario — informar con rigor,
                sin espectáculo, sin partido.
              </p>
            </Section>

            <Section title="Cómo funciona">
              <p className="detail-noticia">
                Nuestro sistema scrapeá automáticamente las leyes publicadas en{" "}
                <a href="https://parlamento.gub.uy" target="_blank" rel="noopener noreferrer"
                  style={{ color: "var(--primary)", fontWeight: "700" }}>parlamento.gub.uy
                </a>{" "}e{" "}
                <a href="https://impo.com.uy" target="_blank" rel="noopener noreferrer"
                  style={{ color: "var(--primary)", fontWeight: "700" }}>impo.com.uy
                </a>.
                Luego, un modelo de inteligencia artificial (LLaMA 3.3 70B) analiza el texto
                legal completo y genera un resumen para redes sociales, un análisis periodístico
                y una categorización temática.
              </p>
              <p className="detail-noticia">
                El resultado se publica automáticamente en este portal y en{" "}
                <a href="https://x.com/donnieinforms" target="_blank" rel="noopener noreferrer"
                  style={{ color: "var(--primary)", fontWeight: "700" }}>@donnieinforms
                </a>{" "}en X.
              </p>
            </Section>

            <Section title="Independencia y limitaciones">
              <p className="detail-noticia">
                DonnieInforms no está afiliado a ningún partido político, organización o medio
                de comunicación. No recibimos financiamiento público ni corporativo. El proyecto
                se sostiene a través de publicidad y donaciones voluntarias.
              </p>
              <p className="detail-noticia">
                Los análisis son generados por inteligencia artificial y pueden contener errores
                o imprecisiones. <strong>El contenido es informativo y no constituye asesoramiento
                legal.</strong> Los textos oficiales siempre están enlazados para que puedas
                consultarlos directamente.
              </p>
            </Section>

            <Section title="El proyecto" last>
              <p className="detail-noticia">
                DonnieInforms fue creado en Uruguay en 2025 como un experimento de periodismo
                automatizado al servicio de la ciudadanía. Creemos que la democracia funciona
                mejor cuando la gente entiende las leyes que la gobiernan.
              </p>
              <div style={{ display: "flex", gap: "12px", flexWrap: "wrap", marginTop: "20px" }}>
                <button className="btn-primary" onClick={() => navigate("/leyes")}>
                  <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>gavel</span>
                  Ver todas las leyes
                </button>
                <a
                  href="https://ko-fi.com/donnieinforms"
                  target="_blank"
                  rel="noopener noreferrer"
                  className="btn-primary"
                  style={{ textDecoration: "none", background: "#ff5e5b" }}
                >
                  <span className="material-symbols-outlined" style={{ fontSize: "16px" }}>volunteer_activism</span>
                  Apoyar el proyecto
                </a>
              </div>
            </Section>

          </div>

          {/* Quote footer */}
          <div style={{
            background: "var(--accent)",
            borderLeft: "6px solid var(--primary)",
            padding: "16px 20px",
            marginBottom: "16px",
          }}>
            <p style={{ fontSize: "15px", fontStyle: "italic", lineHeight: "1.7", color: "var(--primary)", fontWeight: "700" }}>
              "Whenever the people are well informed, they can be trusted with their own government."
            </p>
            <p style={{ fontSize: "11px", fontWeight: "900", letterSpacing: "2px", textTransform: "uppercase", color: "var(--primary)", marginTop: "8px", fontFamily: "'Bebas Neue', sans-serif", opacity: 0.7 }}>
              — Thomas Jefferson
            </p>
          </div>

        </div>
        </div>{/* detail-desktop */}
      </main>
      <Footer />
    </>
  );
}

function Section({ title, children, last = false }) {
  return (
    <div style={{
      marginBottom: last ? "0" : "24px",
      paddingBottom: last ? "0" : "24px",
      borderBottom: last ? "none" : "1px solid #f1f5f9",
    }}>
      <div className="detail-tweet-label" style={{ marginBottom: "10px" }}>{title}</div>
      {children}
    </div>
  );
}
