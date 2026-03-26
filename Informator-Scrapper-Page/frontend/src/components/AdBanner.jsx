import { useEffect, useRef } from "react";

/**
 * AdBanner — Componente de Google AdSense
 *
 * CONFIGURACIÓN:
 *   1. Reemplazá YOUR_PUB_ID con tu Publisher ID (ca-pub-XXXXXXXXXX)
 *   2. Reemplazá los AD_SLOT_* con tus Ad Slot IDs de AdSense
 *   3. Agregá el script de AdSense en index.html (ver instrucciones al pie)
 *
 * SLOTS disponibles:
 *   "sidebar"  → 300x250 (sidebar desktop)
 *   "inline"   → 728x90 horizontal (entre leyes en mobile)
 */

const PUB_ID = import.meta.env.VITE_ADSENSE_PUB_ID;

const AD_SLOTS = {
  sidebar: import.meta.env.VITE_ADSENSE_SLOT_SIDEBAR,
  inline:  import.meta.env.VITE_ADSENSE_SLOT_INLINE,
};

const AD_CONFIG = {
  sidebar: {
    style: { display: "block" },
    adFormat: "auto",
    fullWidthResponsive: true,
  },
  inline: {
    style: { display: "block" },
    adFormat: "auto",
    fullWidthResponsive: true,
  },
};

export default function AdBanner({ slot = "sidebar", className = "" }) {
  const adRef = useRef(null);
  const pushed = useRef(false);

  useEffect(() => {
    // Solo pushear una vez por instancia
    if (pushed.current) return;
    pushed.current = true;

    try {
      if (typeof window !== "undefined" && window.adsbygoogle) {
        window.adsbygoogle.push({});
      }
    } catch (e) {
      // AdSense no cargado todavía — normal en desarrollo
    }
  }, []);

  const config = AD_CONFIG[slot] || AD_CONFIG.sidebar;

  return (
    <div
      className={`ad-banner ad-banner--${slot} ${className}`}
      ref={adRef}
      aria-label="Publicidad"
    >
      <ins
        className="adsbygoogle"
        style={config.style}
        data-ad-client={PUB_ID}
        data-ad-slot={AD_SLOTS[slot]}
        data-ad-format={config.adFormat}
        data-full-width-responsive={String(config.fullWidthResponsive)}
      />
    </div>
  );
}

/**
 * ─────────────────────────────────────────────────────
 * INSTRUCCIONES para activar AdSense en index.html:
 * ─────────────────────────────────────────────────────
 *
 * Agregá dentro del <head> de frontend/index.html:
 *
 *   <script
 *     async
 *     src="https://pagead2.googlesyndication.com/pagead/js/adsbygoogle.js?client=ca-pub-XXXXXXXXXX"
 *     crossorigin="anonymous"
 *   ></script>
 *
 * Reemplazá ca-pub-XXXXXXXXXX con tu Publisher ID real.
 * ─────────────────────────────────────────────────────
 */
