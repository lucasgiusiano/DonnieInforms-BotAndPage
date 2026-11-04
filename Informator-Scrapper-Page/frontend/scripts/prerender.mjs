#!/usr/bin/env node
/**
 * prerender.mjs — Genera HTML estático para cada página de DonnieInforms.
 *
 * Corre al iniciar el contenedor (antes de nginx) y crea archivos
 * dist/ley/1/index.html, dist/leyes/index.html, etc.
 *
 * nginx sirve estos archivos automáticamente por:
 *   try_files $uri $uri/ /index.html
 * → /leyes → busca /leyes/ → sirve /leyes/index.html ✓
 *
 * Google ve HTML con contenido real.
 * Los usuarios reales reciben el mismo HTML y React hidrata encima.
 *
 * Páginas generadas:
 *   / (index.html)                — Home con últimas leyes
 *   /leyes/index.html             — Listado de leyes
 *   /proyectos/index.html         — Listado de proyectos
 *   /noticias/index.html          — Listado de noticias
 *   /legisladores/index.html      — Listado de legisladores
 *   /sobre-nosotros/index.html    — Página estática
 *   /privacidad/index.html        — Política de privacidad
 *   /contacto/index.html          — Contacto
 *   /ley/:id/index.html           — Detalle de ley
 *   /proyecto/:id/index.html      — Detalle de proyecto
 *   /legislador/:id/index.html    — Detalle de legislador
 */

import fs from "fs";
import path from "path";
import { fileURLToPath } from "url";

const __dirname = path.dirname(fileURLToPath(import.meta.url));
const DIST      = "/usr/share/nginx/html";
const API_URL   = process.env.BACKEND_URL
  ? `http://${process.env.BACKEND_URL}:8000`
  : "http://localhost:8000";

console.log(`[prerender] API: ${API_URL}`);
console.log(`[prerender] DIST: ${DIST}`);

// ─── Helpers ──────────────────────────────────────────────

function escape(str) {
  if (!str) return "";
  return String(str)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function formatDate(dateStr) {
  if (!dateStr) return "";
  try {
    const [year, month, day] = dateStr.split("T")[0].split("-");
    const d = new Date(Number(year), Number(month) - 1, Number(day));
    return d.toLocaleDateString("es-UY", {
      day: "numeric", month: "long", year: "numeric",
    });
  } catch { return ""; }
}

async function apiFetch(endpoint) {
  try {
    const res = await fetch(`${API_URL}${endpoint}`);
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.json();
  } catch (e) {
    console.warn(`[prerender] No se pudo obtener ${endpoint}: ${e.message}`);
    return [];
  }
}

function readBaseHtml() {
  const indexPath = path.join(DIST, "index.html");
  if (!fs.existsSync(indexPath)) {
    console.error(`[prerender] No existe ${indexPath}`);
    process.exit(1);
  }
  return fs.readFileSync(indexPath, "utf-8");
}

function writePage(distPath, html) {
  fs.mkdirSync(path.dirname(distPath), { recursive: true });
  fs.writeFileSync(distPath, html, "utf-8");
}

/**
 * Inyecta título, meta description y contenido visible en el index.html base.
 * React hidrata el #root cuando el JS carga.
 * Los crawlers sin JS ven el contenido inline.
 */
function buildPage(base, { title, description, content }) {
  let html = base;

  html = html.replace(
    /<title>.*?<\/title>/,
    `<title>${escape(title)} | DonnieInforms</title>`
  );

  const metaDesc = `<meta name="description" content="${escape(description).slice(0, 160)}">`;
  html = html.replace("</head>", `  ${metaDesc}\n</head>`);

  html = html.replace(
    '<div id="root"></div>',
    `<div id="root">${content}</div>`
  );

  return html;
}

// ─── Estilos compartidos inline ───────────────────────────

const SHARED_STYLES = `
  font-family: 'Inter', 'Segoe UI', sans-serif;
  max-width: 860px;
  margin: 0 auto;
  padding: 20px 16px 40px;
  color: #1a1a2e;
  background: #fff;
`;

const CARD_STYLE = `
  border: 1px solid #e2e8f0;
  border-radius: 4px;
  padding: 16px;
  margin-bottom: 16px;
  background: #fff;
`;

const BADGE_STYLE = `
  display: inline-block;
  background: #003366;
  color: #FFD700;
  font-size: 11px;
  font-weight: 700;
  padding: 2px 8px;
  letter-spacing: 1px;
  text-transform: uppercase;
  margin-bottom: 8px;
`;

const NAV_STYLE = `
  font-size: 13px;
  margin-bottom: 20px;
  color: #64748b;
`;

// ─── Generadores: páginas de detalle ──────────────────────

async function generarLeyes(base) {
  const leyes = await apiFetch("/api/leyes?limite=2000");
  let ok = 0;
  for (const ley of leyes) {
    const title       = ley.titulo || `Ley #${ley.id}`;
    const description = ley.resumen_tweet || "";
    const fecha       = formatDate(ley.fecha);
    const tags        = (ley.etiquetas || []).map(t => `<span style="background:#f1f5f9;padding:2px 8px;font-size:12px;margin-right:4px">${escape(t)}</span>`).join("");
    const content = `
      <div style="${SHARED_STYLES}">
        <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a> / <a href="/leyes" style="color:#003366">Leyes</a></nav>
        ${ley.categoria ? `<span style="${BADGE_STYLE}">${escape(ley.categoria)}</span>` : ""}
        <h1 style="font-size:clamp(20px,4vw,28px);font-weight:900;line-height:1.2;margin:8px 0">${escape(title)}</h1>
        ${fecha ? `<p style="color:#64748b;font-size:13px;margin-bottom:16px">Promulgada el ${fecha}</p>` : ""}
        ${ley.resumen_tweet ? `<blockquote style="border-left:4px solid #003366;background:#f8fafc;padding:12px 16px;font-weight:700;font-size:15px;margin:0 0 20px"><p>${escape(ley.resumen_tweet)}</p></blockquote>` : ""}
        ${ley.resumen_noticia
          ? `<div style="margin-bottom:20px">${ley.resumen_noticia.split("\n").filter(Boolean).map(p => `<p style="line-height:1.8;margin-bottom:12px;font-size:15px">${escape(p)}</p>`).join("")}</div>`
          : ""}
        ${tags ? `<div style="margin-bottom:20px">${tags}</div>` : ""}
        ${ley.url ? `<a href="${escape(ley.url)}" rel="noopener noreferrer" style="color:#003366;font-weight:700">Ver texto oficial en IMPO →</a>` : ""}
      </div>`;

    writePage(
      path.join(DIST, "ley", String(ley.id), "index.html"),
      buildPage(base, { title, description, content })
    );
    ok++;
  }
  console.log(`[prerender] Leyes detalle: ${ok} páginas generadas`);
}

async function generarProyectos(base) {
  const proyectos = await apiFetch("/api/proyectos?limite=2000");
  let ok = 0;
  for (const p of proyectos) {
    const title       = p.titulo || `Proyecto #${p.id}`;
    const description = p.resumen_tweet || p.titulo || "";
    const fecha       = formatDate(p.fecha_ingreso);
    const content = `
      <div style="${SHARED_STYLES}">
        <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a> / <a href="/proyectos" style="color:#003366">Proyectos</a></nav>
        ${p.estado ? `<span style="${BADGE_STYLE}">${escape(p.estado)}</span>` : ""}
        <h1 style="font-size:clamp(20px,4vw,28px);font-weight:900;line-height:1.2;margin:8px 0">${escape(title)}</h1>
        ${fecha ? `<p style="color:#64748b;font-size:13px;margin-bottom:16px">Ingresado: ${fecha}</p>` : ""}
        ${p.resumen_tweet ? `<blockquote style="border-left:4px solid #003366;background:#f8fafc;padding:12px 16px;font-weight:700;font-size:15px;margin:0 0 20px"><p>${escape(p.resumen_tweet)}</p></blockquote>` : ""}
        ${p.resumen_largo
          ? `<div style="margin-bottom:20px">${p.resumen_largo.split("\n").filter(Boolean).map(par => `<p style="line-height:1.8;margin-bottom:12px;font-size:15px">${escape(par)}</p>`).join("")}</div>`
          : ""}
        ${p.iniciantes ? `<p style="font-size:13px;color:#64748b;margin-bottom:16px">Presentado por: ${escape(p.iniciantes)}</p>` : ""}
        ${p.url_parlamento ? `<a href="${escape(p.url_parlamento)}" rel="noopener noreferrer" style="color:#003366;font-weight:700">Ver en el Parlamento →</a>` : ""}
      </div>`;

    writePage(
      path.join(DIST, "proyecto", String(p.id), "index.html"),
      buildPage(base, { title, description, content })
    );
    ok++;
  }
  console.log(`[prerender] Proyectos detalle: ${ok} páginas generadas`);
}

async function generarLegisladores(base) {
  const legisladores = await apiFetch("/api/legisladores");
  let ok = 0;
  for (const leg of legisladores) {
    const title       = leg.nombre || `Legislador #${leg.id}`;
    const camara      = leg.camara === "senador" ? "Senado" : "Cámara de Representantes";
    const description = `${leg.nombre} — ${leg.partido || ""} — ${camara}`.trim();
    const content = `
      <div style="${SHARED_STYLES}">
        <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a> / <a href="/legisladores" style="color:#003366">Legisladores</a></nav>
        <span style="${BADGE_STYLE}">${escape(camara)}</span>
        <h1 style="font-size:clamp(20px,4vw,28px);font-weight:900;line-height:1.2;margin:8px 0">${escape(title)}</h1>
        ${leg.partido ? `<p style="font-size:15px;margin-bottom:8px"><strong>Partido:</strong> ${escape(leg.partido)}</p>` : ""}
        ${leg.departamento ? `<p style="font-size:15px;margin-bottom:8px"><strong>Departamento:</strong> ${escape(leg.departamento)}</p>` : ""}
        ${leg.perfil_url ? `<a href="${escape(leg.perfil_url)}" rel="noopener noreferrer" style="color:#003366;font-weight:700">Ver perfil oficial →</a>` : ""}
      </div>`;

    writePage(
      path.join(DIST, "legislador", String(leg.id), "index.html"),
      buildPage(base, { title, description, content })
    );
    ok++;
  }
  console.log(`[prerender] Legisladores detalle: ${ok} páginas generadas`);
}

// ─── Generadores: páginas de listado ──────────────────────

async function generarHome(base) {
  const leyes = await apiFetch("/api/leyes/recientes");
  const stats = await apiFetch("/api/estadisticas");

  const leyCards = (Array.isArray(leyes) ? leyes : []).map(ley => `
    <article style="${CARD_STYLE}">
      ${ley.categoria ? `<span style="${BADGE_STYLE}">${escape(ley.categoria)}</span>` : ""}
      <h2 style="font-size:17px;font-weight:800;margin:6px 0 8px;line-height:1.3">
        <a href="/ley/${ley.id}" style="color:#1a1a2e;text-decoration:none">${escape(ley.titulo || "")}</a>
      </h2>
      <p style="font-size:14px;line-height:1.6;color:#475569;margin-bottom:8px">${escape(ley.resumen_tweet || "")}</p>
      ${ley.fecha ? `<small style="color:#94a3b8">${formatDate(ley.fecha)}</small>` : ""}
    </article>`).join("");

  const statsHtml = stats && !Array.isArray(stats) ? `
    <div style="background:#003366;color:#fff;padding:20px;margin-bottom:24px;border-radius:4px">
      <h2 style="color:#FFD700;font-size:16px;font-weight:900;text-transform:uppercase;letter-spacing:2px;margin-bottom:12px">En números</h2>
      <p style="font-size:14px;margin-bottom:6px">Leyes analizadas: <strong>${stats.total_leyes || 0}</strong></p>
      <p style="font-size:14px;margin-bottom:6px">Este mes: <strong>${stats.leyes_este_mes || 0}</strong></p>
      ${stats.categoria_mas_activa ? `<p style="font-size:14px">Categoría más activa: <strong>${escape(stats.categoria_mas_activa)}</strong></p>` : ""}
    </div>` : "";

  const content = `
    <div style="${SHARED_STYLES}">
      <div style="border-left:4px solid #003366;padding:16px;margin-bottom:24px;background:#f8fafc">
        <h1 style="font-size:clamp(16px,3vw,22px);font-weight:800;line-height:1.3;margin-bottom:8px">
          Las leyes cambian el país. Entenderlas cambia la democracia.
        </h1>
        <p style="font-size:14px;color:#475569;line-height:1.6">
          DonnieInforms traduce la legislación uruguaya a lenguaje claro para que cualquier
          ciudadano pueda entenderla y juzgarla — sin necesidad de ser abogado.
        </p>
      </div>
      ${statsHtml}
      <h2 style="font-size:18px;font-weight:900;text-transform:uppercase;letter-spacing:1px;margin-bottom:16px;border-bottom:2px solid #003366;padding-bottom:8px">
        Últimas leyes aprobadas
      </h2>
      ${leyCards}
      <div style="text-align:center;margin-top:24px">
        <a href="/leyes" style="display:inline-block;background:#003366;color:#FFD700;font-weight:700;padding:12px 24px;text-decoration:none;font-size:14px">
          Ver todas las leyes →
        </a>
      </div>
      <nav style="margin-top:32px;padding-top:20px;border-top:1px solid #e2e8f0;display:flex;gap:20px;flex-wrap:wrap;font-size:14px">
        <a href="/leyes" style="color:#003366;font-weight:700">Leyes</a>
        <a href="/proyectos" style="color:#003366;font-weight:700">Proyectos</a>
        <a href="/noticias" style="color:#003366;font-weight:700">Noticias</a>
        <a href="/legisladores" style="color:#003366;font-weight:700">Legisladores</a>
        <a href="/sobre-nosotros" style="color:#003366;font-weight:700">Sobre nosotros</a>
      </nav>
    </div>`;

  // Sobreescribimos el index.html base con contenido de home
  writePage(
    path.join(DIST, "index.html"),
    buildPage(base, {
      title: "Portal de legislación uruguaya",
      description: "DonnieInforms analiza y resume las leyes del Parlamento uruguayo en lenguaje claro. Seguí la legislación que afecta tu vida cotidiana.",
      content,
    })
  );
  console.log("[prerender] Home: página generada");
}

async function generarListadoLeyes(base) {
  const leyes = await apiFetch("/api/leyes?limite=200");

  const leyCards = (Array.isArray(leyes) ? leyes : []).map(ley => `
    <article style="${CARD_STYLE}" itemscope itemtype="https://schema.org/Legislation">
      ${ley.categoria ? `<span style="${BADGE_STYLE}" itemprop="legislationIdentifier">${escape(ley.categoria)}</span>` : ""}
      <h2 style="font-size:17px;font-weight:800;margin:6px 0 8px;line-height:1.3" itemprop="name">
        <a href="/ley/${ley.id}" style="color:#1a1a2e;text-decoration:none">${escape(ley.titulo || "")}</a>
      </h2>
      <p style="font-size:14px;line-height:1.6;color:#475569;margin-bottom:8px" itemprop="description">${escape(ley.resumen_tweet || "")}</p>
      ${ley.fecha ? `<small style="color:#94a3b8" itemprop="dateCreated">${formatDate(ley.fecha)}</small>` : ""}
    </article>`).join("");

  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin-bottom:8px">Leyes aprobadas</h1>
      <p style="font-size:14px;color:#475569;margin-bottom:24px;line-height:1.6">
        Todas las leyes aprobadas por el Parlamento uruguayo, resumidas en lenguaje claro.
        Analizamos qué cambia, a quién afecta y qué dice la oposición.
      </p>
      ${leyCards}
    </div>`;

  writePage(
    path.join(DIST, "leyes", "index.html"),
    buildPage(base, {
      title: "Leyes aprobadas por el Parlamento uruguayo",
      description: "Todas las leyes aprobadas por el Parlamento uruguayo resumidas en lenguaje claro. Análisis crítico e independiente de la legislación uruguaya.",
      content,
    })
  );
  console.log(`[prerender] Leyes listado: ${(leyes || []).length} leyes generadas`);
}

async function generarListadoProyectos(base) {
  const proyectos = await apiFetch("/api/proyectos?limite=200");

  const cards = (Array.isArray(proyectos) ? proyectos : []).map(p => `
    <article style="${CARD_STYLE}">
      ${p.estado ? `<span style="${BADGE_STYLE}">${escape(p.estado)}</span>` : ""}
      <h2 style="font-size:17px;font-weight:800;margin:6px 0 8px;line-height:1.3">
        <a href="/proyecto/${p.id}" style="color:#1a1a2e;text-decoration:none">${escape(p.titulo || "")}</a>
      </h2>
      ${p.resumen_tweet ? `<p style="font-size:14px;line-height:1.6;color:#475569;margin-bottom:8px">${escape(p.resumen_tweet)}</p>` : ""}
      ${p.fecha_ingreso ? `<small style="color:#94a3b8">Ingresado: ${formatDate(p.fecha_ingreso)}</small>` : ""}
    </article>`).join("");

  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin-bottom:8px">Proyectos de ley</h1>
      <p style="font-size:14px;color:#475569;margin-bottom:24px;line-height:1.6">
        Proyectos de ley ingresados al Parlamento uruguayo. Seguí su tramitación y
        entendé qué proponen antes de que se conviertan en ley.
      </p>
      ${cards}
    </div>`;

  writePage(
    path.join(DIST, "proyectos", "index.html"),
    buildPage(base, {
      title: "Proyectos de ley en el Parlamento uruguayo",
      description: "Proyectos de ley ingresados al Parlamento uruguayo. Análisis y seguimiento de la tramitación legislativa en Uruguay.",
      content,
    })
  );
  console.log(`[prerender] Proyectos listado: ${(proyectos || []).length} proyectos generados`);
}

async function generarListadoNoticias(base) {
  const noticias = await apiFetch("/api/noticias");

  const cards = (Array.isArray(noticias) ? noticias : []).map(n => `
    <article style="${CARD_STYLE}" itemscope itemtype="https://schema.org/NewsArticle">
      <h2 style="font-size:17px;font-weight:800;margin:0 0 8px;line-height:1.3" itemprop="headline">
        ${escape(n.titulo || "")}
      </h2>
      ${n.descripcion ? `<p style="font-size:14px;line-height:1.6;color:#475569;margin-bottom:8px" itemprop="description">${escape(n.descripcion)}</p>` : ""}
      <div style="display:flex;gap:16px;align-items:center;flex-wrap:wrap">
        ${n.fecha ? `<small style="color:#94a3b8">${formatDate(n.fecha)}</small>` : ""}
        ${n.url ? `<a href="${escape(n.url)}" rel="noopener noreferrer" style="font-size:13px;color:#003366;font-weight:700">Ver en el Parlamento →</a>` : ""}
      </div>
    </article>`).join("");

  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin-bottom:8px">Noticias del Parlamento</h1>
      <p style="font-size:14px;color:#475569;margin-bottom:24px;line-height:1.6">
        Últimas noticias y comunicados oficiales del Parlamento uruguayo.
      </p>
      ${cards}
    </div>`;

  writePage(
    path.join(DIST, "noticias", "index.html"),
    buildPage(base, {
      title: "Noticias del Parlamento uruguayo",
      description: "Últimas noticias y comunicados del Parlamento uruguayo. Información oficial actualizada sobre el proceso legislativo uruguayo.",
      content,
    })
  );
  console.log(`[prerender] Noticias listado: ${(noticias || []).length} noticias generadas`);
}

async function generarListadoLegisladores(base) {
  const legisladores = await apiFetch("/api/legisladores");

  const senadores = (Array.isArray(legisladores) ? legisladores : []).filter(l => l.camara === "senador");
  const diputados = (Array.isArray(legisladores) ? legisladores : []).filter(l => l.camara !== "senador");

  const renderGrupo = (lista) => lista.map(leg => `
    <article style="border:1px solid #e2e8f0;padding:12px;margin-bottom:10px;background:#fff">
      <h2 style="font-size:15px;font-weight:800;margin:0 0 4px">
        <a href="/legislador/${leg.id}" style="color:#1a1a2e;text-decoration:none">${escape(leg.nombre || "")}</a>
      </h2>
      <p style="font-size:13px;color:#64748b;margin:0">
        ${leg.partido ? escape(leg.partido) : ""}
        ${leg.departamento ? ` · ${escape(leg.departamento)}` : ""}
      </p>
    </article>`).join("");

  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin-bottom:8px">Legisladores uruguayos</h1>
      <p style="font-size:14px;color:#475569;margin-bottom:24px;line-height:1.6">
        Directorio de senadores y diputados del Parlamento uruguayo. Conocé a tus representantes,
        su partido político y su departamento.
      </p>
      ${senadores.length > 0 ? `
        <h2 style="font-size:18px;font-weight:900;margin-bottom:12px;border-bottom:2px solid #003366;padding-bottom:6px">Senado — ${senadores.length} senadores</h2>
        ${renderGrupo(senadores)}` : ""}
      ${diputados.length > 0 ? `
        <h2 style="font-size:18px;font-weight:900;margin:24px 0 12px;border-bottom:2px solid #003366;padding-bottom:6px">Cámara de Representantes — ${diputados.length} diputados</h2>
        ${renderGrupo(diputados)}` : ""}
    </div>`;

  writePage(
    path.join(DIST, "legisladores", "index.html"),
    buildPage(base, {
      title: "Legisladores del Parlamento uruguayo",
      description: "Directorio completo de senadores y diputados del Parlamento uruguayo, con partido político y departamento.",
      content,
    })
  );
  console.log(`[prerender] Legisladores listado: ${(legisladores || []).length} legisladores`);
}

// ─── Generadores: páginas estáticas ───────────────────────

function generarSobreNosotros(base) {
  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <span style="${BADGE_STYLE}">El proyecto</span>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin:8px 0 20px">Sobre DonnieInforms</h1>

      <blockquote style="border-left:4px solid #003366;background:#f8fafc;padding:14px 18px;font-weight:700;font-size:15px;margin:0 0 28px;line-height:1.6">
        Las leyes cambian el país. Entenderlas cambia la democracia.
        DonnieInforms traduce la legislación uruguaya a lenguaje claro para que cualquier
        ciudadano pueda juzgarla — sin necesidad de ser abogado.
      </blockquote>

      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:16px;font-weight:900;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">Qué es DonnieInforms</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:10px">
          DonnieInforms es un portal uruguayo de información legislativa independiente.
          Cada vez que el Parlamento aprueba una ley, la analizamos, la traducimos a lenguaje
          claro y la publicamos para que cualquier ciudadano pueda entenderla y juzgarla.
        </p>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          El nombre es un guiño irónico: "Donnie" evoca la política espectáculo.
          DonnieInforms existe para hacer exactamente lo contrario — informar con rigor,
          sin espectáculo, sin partido.
        </p>
      </section>

      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:16px;font-weight:900;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">Cómo funciona</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:10px">
          Nuestro sistema scrapeá automáticamente las leyes publicadas en
          <a href="https://parlamento.gub.uy" target="_blank" rel="noopener noreferrer" style="color:#003366;font-weight:700">parlamento.gub.uy</a>
          e <a href="https://impo.com.uy" target="_blank" rel="noopener noreferrer" style="color:#003366;font-weight:700">impo.com.uy</a>.
        </p>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Un modelo de inteligencia artificial (LLaMA 3.3 70B) analiza el texto legal completo y genera
          un resumen para redes sociales, un análisis periodístico y una categorización temática.
          El resultado se publica automáticamente en este portal y en
          <a href="https://x.com/donnieinforms" target="_blank" rel="noopener noreferrer" style="color:#003366;font-weight:700">@donnieinforms</a> en X.
        </p>
      </section>

      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:16px;font-weight:900;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">Independencia y limitaciones</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:10px">
          DonnieInforms no está afiliado a ningún partido político, organización o medio
          de comunicación. No recibimos financiamiento público ni corporativo. El proyecto
          se sostiene a través de publicidad y donaciones voluntarias.
        </p>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Los análisis son generados por inteligencia artificial y pueden contener errores
          o imprecisiones. <strong>El contenido es informativo y no constituye asesoramiento legal.</strong>
          Los textos oficiales siempre están enlazados para que puedas consultarlos directamente.
        </p>
      </section>

      <section>
        <h2 style="font-size:16px;font-weight:900;text-transform:uppercase;letter-spacing:1px;margin-bottom:12px">El proyecto</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          DonnieInforms fue creado en Uruguay en 2025 como un experimento de periodismo
          automatizado al servicio de la ciudadanía. Creemos que la democracia funciona
          mejor cuando la gente entiende las leyes que la gobiernan.
        </p>
      </section>
    </div>`;

  writePage(
    path.join(DIST, "sobre-nosotros", "index.html"),
    buildPage(base, {
      title: "Sobre nosotros",
      description: "DonnieInforms es un portal uruguayo de información legislativa independiente. Traducimos la legislación del Parlamento a lenguaje claro para todos los ciudadanos.",
      content,
    })
  );
  console.log("[prerender] Sobre nosotros: página generada");
}

function generarPrivacidad(base) {
  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <span style="${BADGE_STYLE}">Legal</span>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin:8px 0 6px">Política de Privacidad</h1>
      <p style="font-size:13px;color:#94a3b8;margin-bottom:28px">Última actualización: marzo 2026</p>

      <section style="margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">1. Quiénes somos</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          DonnieInforms (<strong>donnieinforms.com.uy</strong>) es un portal de información independiente que resume
          y analiza leyes aprobadas por el Parlamento de Uruguay, con el objetivo de acercar la legislación
          al ciudadano común en lenguaje claro y accesible.
        </p>
      </section>

      <section style="margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">2. Qué información recopilamos</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:10px">
          DonnieInforms <strong>no recopila datos personales</strong> de sus visitantes de forma directa.
          No tenemos formularios de registro, ni cuentas de usuario, ni almacenamos información
          identificable de quienes navegan el sitio.
        </p>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:8px">
          Sin embargo, los servicios de terceros que utilizamos pueden recopilar datos automáticamente:
        </p>
        <ul style="padding-left:20px;font-size:14px;line-height:2;color:#374151">
          <li><strong>Google AdSense:</strong> puede usar cookies para mostrar anuncios relevantes.</li>
          <li><strong>Ko-fi:</strong> plataforma de donaciones voluntarias, usada solo si el visitante elige apoyar el proyecto.</li>
        </ul>
      </section>

      <section style="margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">3. Uso de cookies</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          El sitio puede usar cookies de terceros a través de Google AdSense para personalizar los anuncios.
          Podés desactivar la publicidad personalizada en
          <a href="https://www.google.com/settings/ads" target="_blank" rel="noopener noreferrer" style="color:#003366;font-weight:700">Configuración de anuncios de Google</a>.
        </p>
      </section>

      <section style="margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">4. Contenido del sitio</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          El contenido publicado en DonnieInforms es generado mediante inteligencia artificial a partir de
          textos legales oficiales obtenidos de <strong>parlamento.gub.uy</strong> e <strong>impo.com.uy</strong>.
          Los textos originales son de dominio público. Los resúmenes son de carácter informativo y periodístico.
          <strong>No constituyen asesoramiento legal.</strong>
        </p>
      </section>

      <section style="margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">5. Links externos</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          El sitio puede incluir enlaces a fuentes externas como IMPO o el Parlamento uruguayo.
          DonnieInforms no es responsable del contenido ni las políticas de privacidad de sitios de terceros.
        </p>
      </section>

      <section style="margin-bottom:20px;padding-bottom:20px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">6. Cambios a esta política</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Podemos actualizar esta política en cualquier momento. Los cambios serán publicados en esta misma página.
        </p>
      </section>

      <section>
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">7. Contacto</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Si tenés preguntas sobre esta política, podés escribirnos a través de nuestra
          <a href="/contacto" style="color:#003366;font-weight:700">página de contacto</a>.
        </p>
      </section>
    </div>`;

  writePage(
    path.join(DIST, "privacidad", "index.html"),
    buildPage(base, {
      title: "Política de Privacidad",
      description: "Política de privacidad de DonnieInforms. Información sobre el uso de datos, cookies y publicidad en donnieinforms.com.uy.",
      content,
    })
  );
  console.log("[prerender] Privacidad: página generada");
}

function generarContacto(base) {
  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <span style="${BADGE_STYLE}">Comunicación</span>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin:8px 0 6px">Contacto</h1>
      <p style="font-size:14px;color:#475569;margin-bottom:28px">¿Errores, sugerencias o querés apoyar el proyecto?</p>

      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">X (Twitter)</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:12px">
          La forma más rápida de contactarnos. Respondemos menciones y mensajes directos.
        </p>
        <a href="https://x.com/donnieinforms" target="_blank" rel="noopener noreferrer"
          style="display:inline-block;background:#003366;color:#FFD700;font-weight:700;padding:10px 20px;text-decoration:none;font-size:14px">
          @donnieinforms en X →
        </a>
      </section>

      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">Ko-fi — Apoyar el proyecto</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151;margin-bottom:12px">
          Si querés apoyar económicamente o dejarnos un mensaje, podés hacerlo desde Ko-fi.
          DonnieInforms es independiente y sin fines de lucro.
        </p>
        <a href="https://ko-fi.com/donnieinforms" target="_blank" rel="noopener noreferrer"
          style="display:inline-block;background:#ff5e5b;color:#fff;font-weight:700;padding:10px 20px;text-decoration:none;font-size:14px">
          Visitarnos en Ko-fi →
        </a>
      </section>

      <section>
        <h2 style="font-size:15px;font-weight:800;margin-bottom:10px">Errores o imprecisiones</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Si detectás un error en el resumen o análisis de una ley, escribinos mencionando
          el número de ley y el problema encontrado. Lo revisamos y corregimos a la brevedad.
        </p>
      </section>

      <div style="background:#f8fafc;border:1px solid #e2e8f0;padding:16px;margin-top:28px">
        <p style="font-size:13px;color:#64748b;line-height:1.7;margin:0">
          <strong>Nota:</strong> DonnieInforms no brinda asesoramiento legal.
          Para consultas jurídicas, consultá a un profesional habilitado.
        </p>
      </div>
    </div>`;

  writePage(
    path.join(DIST, "contacto", "index.html"),
    buildPage(base, {
      title: "Contacto",
      description: "Contactá a DonnieInforms por errores, sugerencias o para apoyar el proyecto. Estamos en X como @donnieinforms.",
      content,
    })
  );
  console.log("[prerender] Contacto: página generada");
}

function generarEstadisticas(base) {
  const content = `
    <div style="${SHARED_STYLES}">
      <nav style="${NAV_STYLE}"><a href="/" style="color:#003366">← DonnieInforms</a></nav>
      <span style="${BADGE_STYLE}">Datos abiertos</span>
      <h1 style="font-size:clamp(22px,4vw,32px);font-weight:900;margin:8px 0 6px">Estadísticas</h1>
      <p style="font-size:14px;color:#475569;margin-bottom:28px">
        Estadísticas del portal, presupuesto nacional, compras del Estado e intendencias.
        Datos oficiales de OPP y ARCE.
      </p>
 
      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:16px;font-weight:800;margin-bottom:10px">Presupuesto Nacional</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Crédito asignado y ejecutado por cada organismo del Estado uruguayo.
          Fuente: Portal de Transparencia Presupuestaria — OPP.
        </p>
      </section>
 
      <section style="margin-bottom:24px;padding-bottom:24px;border-bottom:1px solid #f1f5f9">
        <h2 style="font-size:16px;font-weight:800;margin-bottom:10px">Compras del Estado</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Licitaciones públicas, licitaciones abreviadas y compras directas adjudicadas.
          Fuente: ARCE — Agencia Reguladora de Compras Estatales.
        </p>
      </section>
 
      <section>
        <h2 style="font-size:16px;font-weight:800;margin-bottom:10px">Gobiernos Departamentales</h2>
        <p style="font-size:14px;line-height:1.8;color:#374151">
          Egresos ejecutados por los 19 gobiernos departamentales de Uruguay.
          Fuente: OPP — catalogodatos.gub.uy.
        </p>
      </section>
    </div>`;
 
  writePage(
    path.join(DIST, "estadisticas", "index.html"),
    buildPage(base, {
      title: "Estadísticas",
      description: "Estadísticas del portal DonnieInforms. Presupuesto nacional por ministerio, compras del Estado uruguayo e intendencias departamentales. Datos abiertos de OPP y ARCE.",
      content,
    })
  );
  console.log("[prerender] Estadísticas: página generada");
}

// ─── Main ─────────────────────────────────────────────────

async function main() {
  console.log("[prerender] Iniciando generación de páginas estáticas...");

  // Leer el base ANTES de modificar index.html
  const base = readBaseHtml();

  // Páginas de detalle (paralelo)
  await Promise.all([
    generarLeyes(base),
    generarProyectos(base),
    generarLegisladores(base),
  ]);

  // Páginas de listado (paralelo)
  await Promise.all([
    generarHome(base),
    generarListadoLeyes(base),
    generarListadoProyectos(base),
    generarListadoNoticias(base),
    generarListadoLegisladores(base),
  ]);

  // Páginas estáticas (sincrónico, no necesitan API)
  generarSobreNosotros(base);
  generarPrivacidad(base);
  generarContacto(base);
  generarEstadisticas(base);

  console.log("[prerender] ✅ Listo — todas las rutas generadas.");
}

main().catch(e => {
  console.error("[prerender] Error:", e);
  process.exit(0);
});
