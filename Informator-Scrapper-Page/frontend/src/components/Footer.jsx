export default function Footer() {
  return (
    <footer className="footer">
      <div className="footer-logo">
        Donnie <span>Informs</span>
      </div>
      <p className="footer-quote">
        "Whenever the people are well informed, they can be trusted with their own government; that whenever things get so far wrong as to attract their notice, they may be relied on to set them to
        rights."
      </p>
      <p style={{ fontSize: "12px", color: "var(--accent)", fontFamily: "'Bebas Neue', sans-serif", letterSpacing: "2px", marginTop: "-8px", marginBottom: "16px" }}>— Thomas Jefferson</p>
      <div className="footer-links">
        <a href="/" className="footer-link">
          Leyes recientes
        </a>
        <a href="/leyes" className="footer-link">
          Archivo de leyes
        </a>
        <a href="/legisladores" className="footer-link">
          Legisladores
        </a>
        <a href="/proyectos" className="footer-link">
          Proyectos
        </a>
        <a href="/noticias" className="footer-link">
          Noticias
        </a>
        <a href="/estadisticas" className="footer-link">
          Estadísticas
        </a>
        <a href="/sobre-nosotros" className="footer-link">
          Sobre nosotros
        </a>
        <a href="/contacto" className="footer-link">
          Contacto
        </a>
        <a href="/privacidad" className="footer-link">
          Privacidad
        </a>
      </div>
      <a href="https://x.com/donnieinforms" target="_blank" rel="noopener noreferrer" className="footer-x">
        <span className="material-symbols-outlined">alternate_email</span>
        donnieinforms
      </a>
      <p className="footer-copy">© 2026 Donnie Informs. Medios independientes para mentes libres.</p>
    </footer>
  );
}
