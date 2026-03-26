/**
 * KofiWidget — Botón de Ko-fi para apoyar el proyecto
 *
 * CONFIGURACIÓN:
 *   Reemplazá TU_USUARIO con tu nombre de usuario en Ko-fi
 *   Ejemplo: si tu perfil es ko-fi.com/donnieinforms → "donnieinforms"
 */

const KOFI_USER = import.meta.env.VITE_KOFI_USER; // ← Reemplazá con tu usuario de Ko-fi

export default function KofiWidget({ compact = false }) {
  if (compact) {
    return (
      <a href={`https://ko-fi.com/${KOFI_USER}`} target="_blank" rel="noopener noreferrer" className="kofi-btn kofi-btn--compact" title="Apoyar el proyecto en Ko-fi">
        <img src="https://storage.ko-fi.com/cdn/cup-border.png" alt="Ko-fi" className="kofi-icon" />
        Apoyar
      </a>
    );
  }

  return (
    <div className="sidebar-card kofi-card">
      <div className="sidebar-title">☕ Apoyá el proyecto</div>
      <p className="kofi-desc">DonnieInforms es independiente y sin fines de lucro. Si te resulta útil, podés invitarnos un café.</p>
      <a href={`https://ko-fi.com/${KOFI_USER}`} target="_blank" rel="noopener noreferrer" className="kofi-btn">
        <img src="https://storage.ko-fi.com/cdn/cup-border.png" alt="Ko-fi" className="kofi-icon" />
        Invitarnos un café
      </a>
    </div>
  );
}
