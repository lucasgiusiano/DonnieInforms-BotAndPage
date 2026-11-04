# DonnieInforms

**Un pipeline autónomo que lee el Parlamento uruguayo, investiga cada ley en la web y la explica en lenguaje simple y con mirada crítica, y la publica en un portal web, en X y en un newsletter semanal sin intervención humana.**

[![Sitio](https://img.shields.io/badge/live-donnieinforms.com.uy-003366?style=flat-square)](https://donnieinforms.com.uy)
[![X](https://img.shields.io/badge/X-@donnieinforms-000000?style=flat-square&logo=x)](https://x.com/donnieinforms)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

🇬🇧 [Read in English](README.md)

<p align="center">
  <img src="docs/img/home-desktop.png" alt="Home de DonnieInforms" width="860">
</p>

<table>
  <tr>
    <td width="68%"><img src="docs/img/stats-desktop.png" alt="Panel de estadísticas"></td>
    <td width="32%"><img src="docs/img/home-mobile.png" alt="Versión mobile"></td>
  </tr>
</table>

---

## Qué hace

El Parlamento uruguayo aprueba decenas de leyes por mes, redactadas en un lenguaje legal denso. Casi nadie tiene tiempo de seguir qué se legisla en su nombre. DonnieInforms lo hace por ellos:

- **Leyes, proyectos y noticias parlamentarias** se detectan, descargan y analizan automáticamente todos los días.
- **Cada ítem recibe un post corto para X y un análisis de 3 a 5 párrafos** que explica qué cambia, quién paga y si la medida resuelve algo o es solo simbólica.
- **Datos de gasto público** (presupuesto, compras del Estado, proveedores, gobiernos departamentales) se obtienen de portales de datos abiertos y se muestran junto a la legislación.
- Todo termina en una única base PostgreSQL que alimenta el portal, el bot de X y el newsletter.

Lo construí y lo opero de punta a punta: scrapers, pipeline de IA, API, frontend, CI/CD e infraestructura self-hosted.

## Cómo funciona

```mermaid
flowchart TB
  subgraph SRC["Fuentes públicas"]
    P["parlamento.gub.uy<br/>leyes · proyectos · noticias · legisladores"]
    I["impo.com.uy<br/>texto oficial de la ley"]
    O["OPP · ARCE · RUPE<br/>datos abiertos"]
  end
  subgraph BOT["Contenedor bot (Python + cron)"]
    S["Scrapers<br/>upserts idempotentes"]
    R["research.py<br/>Groq browser_search"]
    A["summarizer.py<br/>GPT-OSS 120B → JSON"]
    X["x_bot.py<br/>publicador"]
    N["newsletter.py"]
  end
  DB[("PostgreSQL 16")]
  subgraph WEB["Contenedores web"]
    API["FastAPI<br/>REST · sitemap · rate limit"]
    FE["React + Nginx<br/>HTML prerenderizado"]
  end
  P --> S
  I --> S
  O --> S
  S --> DB
  S --> R --> A --> DB
  DB --> X --> XO["X · @donnieinforms"]
  DB --> N --> MAIL["Email semanal"]
  DB --> API --> FE --> U["Lectores + Google"]
```

1. **Recolectar.** Los scrapers traen leyes (texto completo desde IMPO), proyectos (RSS + ficha), noticias, legisladores (CSV) y datos abiertos. Todos se pueden volver a correr sin riesgo.
2. **Investigar.** Para cada ley, una primera llamada al LLM usa búsqueda web para reunir contexto verificable: quién gana, de dónde sale el dinero, antecedentes y cifras que den escala.
3. **Analizar.** Una segunda llamada recibe el texto legal más ese contexto y devuelve JSON estricto: titular, resumen para X, análisis largo, categoría, etiquetas y nota editorial.
4. **Publicar.** El contenido se guarda una vez y se distribuye al portal, a X y al newsletter semanal.

## Aspectos técnicos destacados

**Pipeline de IA**
- **Dos llamadas en vez de una.** La herramienta `browser_search` de Groq rompe el JSON estricto (el modelo mezcla razonamiento y resultados de búsqueda en la respuesta). La investigación devuelve texto libre y una segunda llamada sin herramientas devuelve JSON limpio. Ver [`research.py`](Informator-Scrapper-BotAndPage/src/nlp/research.py).
- **Degrada con elegancia.** Si la investigación falla o hay rate limit (reintento con backoff ante 429), la ley se analiza igual con su propio texto. El paso opcional nunca bloquea el pipeline. Los marcadores de cita se limpian antes de pasar el contexto al prompt final.
- **Guardarraíles editoriales en el prompt.** El texto legal siempre prevalece sobre el contexto web; no se inventan cifras ni intenciones; lo especulativo se marca como tal; y un campo opcional `nota_control` permite al modelo avisarle al lector que el texto es ambiguo. El sitio lo muestra como advertencia visible.
- **Un marco crítico, no un resumen genérico.** El prompt de investigación recorre seis ejes (quién gana y quién paga, origen del recurso, beneficio declarado vs. realidad, antecedentes, mecanismo vs. declaración de intención, escala de las cifras) y usa solo los que aplican a cada ley.

**Ingeniería de datos**
- **Idempotente por diseño.** Ocho scrapers, cada uno con clave natural y upserts `ON CONFLICT` (o tabla de seguimiento / chequeo de existencia), así que cualquier cron puede correr dos veces sin duplicar nada. La detección de URLs nuevas se delega a Postgres con `= ANY()` en vez de cargar el historial en Python.
- **Datos públicos desprolijos, resueltos.** Las compras del Estado (ARCE, formato OCDS) vienen en monedas mezcladas: se convierten a UYU con la tasa de referencia del BCU y se conserva la moneda original para auditoría. Los años cerrados se saltan salvo que se pase `--force`.
- **Estadísticas calculadas en SQL** (`UNNEST`, `DATE_TRUNC`, `GROUP BY`) y no en Python ni en el navegador.

**Backend y frontend**
- **SEO para una SPA sin SSR.** Un script de prerender corre al arrancar el contenedor del frontend, consulta la API y escribe HTML estático para cada ruta (leyes, proyectos, legisladores, listados). Nginx sirve esos archivos y React se monta encima. El backend además genera `sitemap.xml` y `robots.txt` dinámicamente.
- **API endurecida.** Rate limit por ruta (`slowapi`), CORS restringido al origen de producción y solo consultas parametrizadas.
- **Sin framework de UI.** CSS escrito a mano sobre design tokens, layouts distintos para mobile (barra inferior) y desktop (sidebars contextuales), temas claro y oscuro.

**Operación**
- **Publicación consciente del costo.** X pasó a precios por uso, donde un post con link cuesta mucho más que uno sin link. El bot aplica un tope mensual, espera entre 3 y 7 s al azar entre posts, manda un email cuando se acaban los créditos y tiene un interruptor `X_API_ENABLED` que deja todo pendiente para publicarlo a mano.
- **Self-hosted a propósito.** Todo corre en Docker sobre un servidor propio gestionado con [Coolify](https://coolify.io), detrás de Cloudflare con DNS dinámico y backups de la base en Backblaze B2. El cron vive dentro del contenedor del bot (`printenv > /etc/environment` para que los jobs hereden el entorno).
- **CI/CD.** Push a `main` → GitHub Actions → API de Coolify, con filtros por ruta para redeployar solo el servicio que cambió y orden forzado backend → frontend. Hay una copia sanitizada en [`docs/deploy-workflow.example.yml`](docs/deploy-workflow.example.yml).
- **Nginx re-resuelve el DNS de Docker** (`resolver 127.0.0.11 valid=10s` más una variable en `proxy_pass`), así que reiniciar el backend no deja al proxy apuntando a una IP vieja.

## Stack

| Capa | Tecnología |
|---|---|
| Bot | Python 3.11, Requests, BeautifulSoup, feedparser, Tweepy, Pillow, cron |
| IA | Groq API — GPT-OSS 120B para leyes y noticias, con búsqueda web para la investigación |
| API | FastAPI, Pydantic, slowapi, psycopg2 |
| Frontend | React 18, React Router 6, Vite 5, Recharts, CSS escrito a mano |
| Base de datos | PostgreSQL 16 (12 tablas) |
| Infra | Docker, Nginx, Coolify, Cloudflare, Backblaze B2, GitHub Actions |

## Fuentes de datos

| Fuente | Datos | Formato |
|---|---|---|
| [parlamento.gub.uy](https://parlamento.gub.uy) | Leyes, proyectos en trámite, noticias, legisladores | HTML, RSS, CSV |
| [impo.com.uy](https://www.impo.com.uy) | Texto oficial de cada ley | HTML |
| OPP — Transparencia Presupuestaria | Presupuesto asignado vs. ejecutado, por ministerio | CSV |
| ARCE | Compras y licitaciones del Estado | OCDS (JSON en ZIP) |
| RUPE | Registro de proveedores del Estado | CSV |
| OPP vía [catalogodatos.gub.uy](https://catalogodatos.gub.uy) | Gasto de los 19 gobiernos departamentales | CSV |

## Jobs programados

| Job | Frecuencia |
|---|---|
| `downloader.py` — leyes nuevas desde IMPO | cada 6 h |
| `proyectos_scraper.py` — proyectos + resúmenes | cada 6 h |
| `summarizer.py` — investigación + análisis | diario 04:00 |
| `noticias_scraper.py` — noticias + resúmenes | diario 06:00 |
| `x_bot.py` — publicación en X | diario 12:00 |
| `newsletter.py` — email semanal | lunes 09:00 |
| `legisladores_scraper.py` | domingos 03:00 |
| `rupe_scraper.py`, `compras_scraper.py` | mensual |
| `intendencias_scraper.py` | trimestral |
| `gasto_scraper.py` | enero y agosto |
| `image_selector.py`, `image_generator.py` — tarjetas 1080×1080 (Pillow) | diario 11:05 / 11:10 |

## Estructura del repo

```
Informator-Scrapper-BotAndPage/     Bot en Python (scrapers, NLP, publicadores) + Dockerfile con cron
├── src/scraping/                   leyes, proyectos, noticias, legisladores, presupuesto, compras, proveedores
├── src/nlp/                        research.py (contexto web) · summarizer.py (análisis)
├── src/bot/                        x_bot.py · newsletter.py · generador de tarjetas
└── src/database/database.py        esquema (migraciones idempotentes) + queries
Informator-Scrapper-Page/
├── backend/                        FastAPI: 19 endpoints REST + sitemap + robots
└── frontend/                       React + Vite, script de prerender, Nginx
docs/                               capturas y un workflow de deploy de ejemplo
```

## Correrlo en local

Requiere Python 3.11 o 3.12, Node 20+ y una base PostgreSQL 16.

```bash
# 1. Bot
cd Informator-Scrapper-BotAndPage
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                  # completá al menos DATABASE_URL y GROQ_API_KEY
set -a; source .env; set +a           # exporta las variables a la shell
python -c "from src.database.database import init_db; init_db()"   # crea las tablas
python src/scraping/downloader.py     # descarga leyes nuevas
python src/nlp/summarizer.py          # las investiga y analiza
SANDBOX=true python src/bot/x_bot.py  # muestra los tweets en el log, no publica

# 2. API
cd ../Informator-Scrapper-Page/backend
pip install -r requirements.txt
cp .env.example .env && set -a; source .env; set +a
uvicorn main:app --reload --port 8000

# 3. Frontend (otra terminal)
cd Informator-Scrapper-Page/frontend
npm install
npm run dev                           # http://localhost:5173, /api va al puerto 8000
```

Con `SANDBOX=true` el bot solo registra lo que publicaría y nunca toca la API de X. Las credenciales de X solo hacen falta para publicar de verdad.

## Notas

La línea editorial es deliberadamente crítica y el análisis lo genera una IA. Los prompts están escritos para mantenerlo pegado al texto legal, pero es una herramienta para leer la ley, no un sustituto: cada página de ley enlaza al texto oficial en IMPO.

---

Desarrollado por **Lucas Giusiano** — Montevideo, Uruguay · [Portfolio](https://lucasgiusiano.uy) · [GitHub](https://github.com/lucasgiusiano)
