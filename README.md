# DonnieInforms — Plataforma de Legislación Uruguaya con IA

> Portal independiente que scrapeá, resume y publica automáticamente las leyes aprobadas por el Parlamento uruguayo usando inteligencia artificial. Construido y operado en producción desde 2025.

🌐 **[donnieinforms.lucasgiusiano.uy](https://donnieinforms.lucasgiusiano.uy)** · 🐦 **[@donnieinforms](https://x.com/donnieinforms)**

---

## ¿Qué es DonnieInforms?

Cada vez que el Parlamento uruguayo aprueba una ley, DonnieInforms la detecta automáticamente, la analiza con un modelo de lenguaje de gran escala (LLaMA 3.3 70B) y publica un resumen en lenguaje claro tanto en el portal web como en X (Twitter) — sin intervención humana.

El objetivo es democratizar el acceso a la información legislativa: que cualquier ciudadano pueda entender qué leyes lo gobiernan, sin necesidad de ser abogado.

---

## Arquitectura del sistema

```
┌─────────────────────────────────────────────────────────────┐
│                     PIPELINE AUTOMATIZADO                    │
│                                                              │
│  parlamento.gub.uy                                          │
│       │                                                      │
│       ▼                                                      │
│  downloader.py ──► PostgreSQL (downloaded_urls)              │
│  [cada 6h]                                                   │
│       │                                                      │
│       ▼                                                      │
│  summarizer.py ──► Groq API (LLaMA 3.3 70B)                 │
│  [4AM diario]         │                                      │
│                       ▼                                      │
│               PostgreSQL (summaries)                         │
│                       │                                      │
│              ┌────────┴────────┐                             │
│              ▼                 ▼                             │
│          x_bot.py          FastAPI                           │
│       [12PM diario]     (REST API)                           │
│              │                 │                             │
│              ▼                 ▼                             │
│          X / Twitter      React + Nginx                      │
│                          (Portal web)                        │
└─────────────────────────────────────────────────────────────┘
```

---

## Stack tecnológico

### Bot & Automatización (`Informator-Scrapper-BotAndPage/`)
| Tecnología | Uso |
|---|---|
| **Python 3.11** | Lenguaje principal del pipeline |
| **BeautifulSoup4 + requests** | Web scraping del Parlamento |
| **Groq API (LLaMA 3.3 70B)** | Generación de resúmenes y análisis |
| **Tweepy** | Publicación automática en X/Twitter |
| **psycopg2** | Conexión a PostgreSQL |
| **Docker + cron** | Orquestación y ejecución programada |

### Backend (`Informator-Scrapper-Page/backend/`)
| Tecnología | Uso |
|---|---|
| **FastAPI** | API REST asíncrona |
| **PostgreSQL 16** | Base de datos principal |
| **slowapi** | Rate limiting por IP |
| **psycopg2** | ORM liviano |
| **Docker** | Containerización |

### Frontend (`Informator-Scrapper-Page/frontend/`)
| Tecnología | Uso |
|---|---|
| **React 18 + Vite** | SPA con build optimizado |
| **React Router v6** | Navegación cliente |
| **CSS Variables** | Sistema de diseño (dark/light mode) |
| **Nginx** | Servidor de archivos estáticos |

### Infraestructura
| Tecnología | Uso |
|---|---|
| **Coolify v4** | Self-hosted PaaS (orquestación de contenedores) |
| **Cloudflare** | DNS, CDN y DDNS dinámico |
| **Backblaze B2** | Backups automáticos de la DB |
| **Linux (servidor propio)** | Hosting self-hosted |
| **GitHub Actions** | CI/CD |

---

## Base de datos

```sql
-- Tabla principal
summaries (
  id              SERIAL PRIMARY KEY,
  titulo          TEXT,
  resumen_tweet   TEXT,          -- ≤252 chars para X
  resumen_noticia TEXT,          -- análisis periodístico
  nota_control    TEXT,          -- advertencias editoriales
  url             TEXT,          -- link al texto oficial en IMPO
  fecha           DATE,
  categoria       TEXT,          -- Economía, Social, Política...
  etiquetas       TEXT[],
  posted          BOOLEAN,
  created_at      TIMESTAMP
)

-- Control de URLs ya procesadas
downloaded_urls (url, downloaded_at)

-- Control de publicaciones mensuales (límite X API)
monthly_stats (year, month, posts_made)

-- Suscriptores a la newsletter
subscribers (email, activo, created_at)
```

---

## Endpoints de la API

```
GET  /api/leyes              → Lista de leyes (paginada, filtrable por categoría)
GET  /api/leyes/recientes    → Últimas N leyes
GET  /api/leyes/{id}         → Detalle de una ley
GET  /api/estadisticas       → Stats generales (total, por categoría, por mes, etiquetas)
GET  /api/categorias         → Lista de categorías activas
POST /api/newsletter/subscribe    → Suscribirse a la newsletter
GET  /api/newsletter/unsubscribe  → Desuscribirse (desde link del email)
```

---

## Estructura del repositorio

```
DonnieInforms-BotAndPage/
│
├── Informator-Scrapper-BotAndPage/     # Pipeline automatizado
│   ├── src/
│   │   ├── scraping/
│   │   │   └── downloader.py           # Scraper del Parlamento
│   │   ├── nlp/
│   │   │   └── summarizer.py           # Resúmenes con LLaMA 3.3 70B
│   │   ├── bot/
│   │   │   ├── x_bot.py                # Publicación en X
│   │   │   └── newsletter.py           # Newsletter semanal
│   │   └── database/
│   │       └── database.py             # Capa de acceso a datos
│   ├── Dockerfile
│   └── requirements.txt
│
└── Informator-Scrapper-Page/           # Portal web
    ├── backend/
    │   ├── main.py                     # FastAPI REST API
    │   └── Dockerfile
    └── frontend/
        ├── src/
        │   ├── pages/                  # Home, Laws, LeyDetail, Watch, About...
        │   ├── components/             # LeyCard, Header, Footer, AdBanner...
        │   └── api.js                  # Cliente HTTP
        ├── Dockerfile
        └── vite.config.js
```

---

## Cómo correr localmente

### Requisitos
- Docker y Docker Compose
- Python 3.11+
- Node.js 20+
- PostgreSQL 16

### Variables de entorno necesarias

**Bot** (`.env` en `Informator-Scrapper-BotAndPage/`):
```env
DATABASE_URL=postgresql://user:password@host:5432/db
GROQ_API_KEY=...
X_API_KEY=...
X_API_SECRET=...
X_ACCESS_TOKEN=...
X_ACCESS_TOKEN_SECRET=...
X_BEARER_TOKEN=...
SITE_URL=https://donnieinforms.lucasgiusiano.uy
GMAIL_USER=...
GMAIL_APP_PASSWORD=...
```

**Frontend** (`.env.local` en `Informator-Scrapper-Page/frontend/`):
```env
VITE_ADSENSE_PUB_ID=ca-pub-...
VITE_ADSENSE_SLOT_SIDEBAR=...
VITE_ADSENSE_SLOT_INLINE=...
VITE_KOFI_USER=donnieinforms
```

### Ejecución manual del pipeline

```bash
# Descargar nuevas leyes
python3 src/scraping/downloader.py

# Generar resúmenes con IA
python3 src/nlp/summarizer.py

# Publicar en X
python3 src/bot/x_bot.py

# Enviar newsletter (se ejecuta automáticamente los lunes a las 9AM)
python3 src/bot/newsletter.py
```

### Frontend

```bash
cd Informator-Scrapper-Page/frontend
npm install
npm run dev    # http://localhost:5173
```

---

## Decisiones de diseño destacadas

**Self-hosting sobre cloud managed** — El sistema corre en un servidor Linux propio con Coolify, lo que elimina costos recurrentes de AWS/GCP y da control total sobre el stack. DDNS via Cloudflare resuelve la IP dinámica del servidor doméstico.

**LLaMA 3.3 70B via Groq** — Se eligió Groq por su latencia extremadamente baja (~1-2s por resumen completo) vs. otras alternativas. El modelo genera título, resumen para tweet (≤252 chars), análisis periodístico, categoría y etiquetas en una sola llamada.

**Rate limiting en el bot de X** — La API gratuita de X permite 500 posts/mes. El bot gestiona un contador mensual en PostgreSQL y aborta si se acerca al límite, evitando suspensiones de cuenta.

**PostgreSQL array para etiquetas** — Las etiquetas se almacenan como `TEXT[]` nativo de PostgreSQL, lo que permite queries eficientes con `UNNEST()` para el ranking de temas frecuentes sin una tabla intermedia.

---

## Sobre el proyecto

DonnieInforms fue creado en Uruguay en 2025 por **Lucas Giusiano** como un experimento de periodismo automatizado al servicio de la ciudadanía.

> *"Whenever the people are well informed, they can be trusted with their own government."*
> — Thomas Jefferson

---

**Links:** [Portal](https://donnieinforms.lucasgiusiano.uy) · [X @donnieinforms](https://x.com/donnieinforms) · [Portfolio del autor](https://lucasgiusiano.uy)
