import Footer from "../components/Footer";
import { useNavigate } from "react-router-dom";

export default function Privacy() {
  const navigate = useNavigate();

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

            <div className="detail-header">
              <div className="detail-category">Legal</div>
              <h1 className="detail-title">Política de Privacidad</h1>
              <div className="detail-meta">
                <span>
                  <span className="material-symbols-outlined" style={{ fontSize: "14px" }}>
                    calendar_today
                  </span>{" "}
                  Última actualización: marzo 2026
                </span>
              </div>
            </div>

            <div className="detail-body">
              <Section title="1. Quiénes somos">
                <p>
                  DonnieInforms (<strong>donnieinforms.com.uy</strong>) es un portal de información independiente que resume y analiza leyes aprobadas por el Parlamento de Uruguay, con el objetivo de
                  acercar la legislación al ciudadano común en lenguaje claro y accesible.
                </p>
              </Section>

              <Section title="2. Qué información recopilamos">
                <p>
                  DonnieInforms <strong>no recopila datos personales</strong> de sus visitantes de forma directa. No tenemos formularios de registro, ni cuentas de usuario, ni almacenamos información
                  identificable de quienes navegan el sitio.
                </p>
                <p style={{ marginTop: "12px" }}>
                  Sin embargo, los servicios de terceros que utilizamos pueden recopilar datos automáticamente, incluyendo dirección IP, tipo de navegador, páginas visitadas y tiempo de navegación.
                  Estos servicios son:
                </p>
                <ul style={{ marginTop: "12px", paddingLeft: "20px", lineHeight: "2.2" }}>
                  <li>
                    <strong>Google AdSense:</strong> servicio de publicidad de Google que puede usar cookies para mostrar anuncios relevantes.
                  </li>
                  <li>
                    <strong>Ko-fi:</strong> plataforma de donaciones voluntarias, usada únicamente si el visitante elige apoyar el proyecto.
                  </li>
                </ul>
              </Section>

              <Section title="3. Uso de cookies">
                <p>
                  El sitio puede usar cookies de terceros a través de Google AdSense para personalizar los anuncios mostrados. Estas cookies son gestionadas por Google y están sujetas a su{" "}
                  <a href="https://policies.google.com/privacy" target="_blank" rel="noopener noreferrer" style={{ color: "var(--primary)", fontWeight: "700" }}>
                    Política de Privacidad
                  </a>
                  .
                </p>
                <p style={{ marginTop: "12px" }}>
                  Podés desactivar la publicidad personalizada en{" "}
                  <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener noreferrer" style={{ color: "var(--primary)", fontWeight: "700" }}>
                    Configuración de anuncios de Google
                  </a>
                  .
                </p>
              </Section>

              <Section title="4. Contenido del sitio">
                <p>
                  El contenido publicado en DonnieInforms es generado mediante inteligencia artificial a partir de textos legales oficiales obtenidos de <strong>parlamento.gub.uy</strong> e{" "}
                  <strong>impo.com.uy</strong>. Los textos originales son de dominio público.
                </p>
                <p style={{ marginTop: "12px" }}>
                  Los resúmenes son de carácter informativo y periodístico. <strong>No constituyen asesoramiento legal.</strong> Para consultas jurídicas recomendamos acudir a un profesional
                  habilitado.
                </p>
              </Section>

              <Section title="5. Links externos">
                <p>
                  El sitio puede incluir enlaces a fuentes externas como IMPO o el Parlamento uruguayo. DonnieInforms no es responsable del contenido ni las políticas de privacidad de sitios de
                  terceros.
                </p>
              </Section>

              <Section title="6. Cambios a esta política">
                <p>Podemos actualizar esta política en cualquier momento. Los cambios serán publicados en esta misma página con la fecha de última actualización.</p>
              </Section>

              <Section title="7. Contacto" last>
                <p>
                  Si tenés preguntas sobre esta política, podés escribirnos a través de nuestra{" "}
                  <a href="/contacto" style={{ color: "var(--primary)", fontWeight: "700" }}>
                    página de contacto
                  </a>
                  .
                </p>
              </Section>
            </div>
          </div>
        </div>
        {/* detail-desktop */}
      </main>
      <Footer />
    </>
  );
}

function Section({ title, children, last = false }) {
  return (
    <div
      style={{
        marginBottom: last ? "0" : "24px",
        paddingBottom: last ? "0" : "24px",
        borderBottom: last ? "none" : "1px solid #f1f5f9",
      }}
    >
      <div className="detail-tweet-label" style={{ marginBottom: "10px" }}>
        {title}
      </div>
      <div style={{ fontSize: "14px", lineHeight: "1.8", color: "var(--text)" }}>{children}</div>
    </div>
  );
}
