# DonnieInforms

**An autonomous pipeline that reads the Uruguayan Parliament, researches every law on the web, and explains it in plain language with a critical eye — published to a web portal, X and a weekly newsletter with no human in the loop.**

[![Live site](https://img.shields.io/badge/live-donnieinforms.com.uy-003366?style=flat-square)](https://donnieinforms.com.uy)
[![X](https://img.shields.io/badge/X-@donnieinforms-000000?style=flat-square&logo=x)](https://x.com/donnieinforms)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?style=flat-square&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=flat-square&logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-61DAFB?style=flat-square&logo=react&logoColor=black)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?style=flat-square&logo=postgresql&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-2496ED?style=flat-square&logo=docker&logoColor=white)

🇪🇸 [Leer en español](README.es.md)

<p align="center">
  <img src="docs/img/home-desktop.png" alt="DonnieInforms home page" width="860">
</p>

<table>
  <tr>
    <td width="68%"><img src="docs/img/stats-desktop.png" alt="Statistics dashboard"></td>
    <td width="32%"><img src="docs/img/home-mobile.png" alt="Mobile layout"></td>
  </tr>
</table>

---

## What it does

Uruguay's Parliament passes dozens of laws a month, written in dense legal language. Most people have no time to follow what is being legislated in their name. DonnieInforms does it for them:

- **Laws, bills and parliamentary news** are detected, downloaded and analysed automatically, every day.
- **Each item gets a short post for X and a 3–5 paragraph analysis** that explains what changes, who pays, and whether the measure solves anything or is just symbolic.
- **Public spending data** (budget, state purchases, suppliers, regional governments) is scraped from open-data portals and shown next to the legislation.
- Everything lands in one PostgreSQL database that feeds the portal, the X bot and the newsletter.

I built and operate it end to end: scrapers, LLM pipeline, API, frontend, CI/CD and the self-hosted infrastructure.

## How it works

```mermaid
flowchart TB
  subgraph SRC["Public sources"]
    P["parlamento.gub.uy<br/>laws · bills · news · legislators"]
    I["impo.com.uy<br/>official law text"]
    O["OPP · ARCE · RUPE<br/>open data"]
  end
  subgraph BOT["Bot container (Python + cron)"]
    S["Scrapers<br/>idempotent upserts"]
    R["research.py<br/>Groq browser_search"]
    A["summarizer.py<br/>GPT-OSS 120B → JSON"]
    X["x_bot.py<br/>publisher"]
    N["newsletter.py"]
  end
  DB[("PostgreSQL 16")]
  subgraph WEB["Web containers"]
    API["FastAPI<br/>REST · sitemap · rate limit"]
    FE["React + Nginx<br/>prerendered HTML"]
  end
  P --> S
  I --> S
  O --> S
  S --> DB
  S --> R --> A --> DB
  DB --> X --> XO["X · @donnieinforms"]
  DB --> N --> MAIL["Weekly email"]
  DB --> API --> FE --> U["Readers + Google"]
```

1. **Collect.** Scrapers pull laws (full text from IMPO), bills (RSS + case file), news, legislators (CSV) and open data. All of them are safe to re-run.
2. **Research.** For each law, a first LLM call uses web search to gather verifiable context: who benefits, where the money comes from, precedents, figures that give scale.
3. **Analyse.** A second LLM call receives the legal text plus that context and returns strict JSON: headline, tweet-length summary, long analysis, category, tags and an editorial note.
4. **Publish.** Content is stored once and distributed to the portal, X and the weekly newsletter.

## Engineering highlights

**LLM pipeline**
- **Two calls instead of one.** Groq's `browser_search` tool breaks strict JSON output (the model mixes reasoning and search results into the response). Research returns free text; a second call with no tools returns clean JSON. See [`research.py`](Informator-Scrapper-BotAndPage/src/nlp/research.py).
- **Degrades gracefully.** If the research call fails or is rate-limited (retry with backoff on 429), the law is still analysed from its own text. The pipeline never blocks on the optional step. Citation markers are stripped before the context reaches the final prompt.
- **Editorial guardrails in the prompt.** The legal text always wins over web context; no invented figures or intentions; speculative findings must be flagged as such; and an optional `nota_control` field lets the model tell the reader when the text is ambiguous. The site renders it as a visible warning.
- **A critical framework, not a generic summary.** The research prompt works through six axes (who gains / who pays, funding source, declared benefit vs. surrounding reality, precedent, mechanism vs. statement of intent, scale of the figures) and only uses the ones that actually apply to each law.

**Data engineering**
- **Idempotent by design.** Eight scrapers, each with a natural key and `ON CONFLICT` upserts (or a tracking table / existence check), so any cron can run twice without duplicating anything. New-URL detection is delegated to Postgres with `= ANY()` instead of loading history into Python.
- **Messy public data, handled.** State purchases (ARCE, OCDS format) come in mixed currencies: they are converted to UYU with the central-bank reference rate and the original currency is kept for audit. Closed years are skipped unless `--force` is passed.
- **Statistics computed in SQL** (`UNNEST`, `DATE_TRUNC`, `GROUP BY`) rather than in Python or the browser.

**Backend and frontend**
- **SEO for a single-page app without SSR.** A prerender script runs when the frontend container starts, queries the API and writes static HTML for every route (laws, bills, legislators, listings). Nginx serves those files and React mounts on top. The backend also generates `sitemap.xml` and `robots.txt` dynamically.
- **Hardened API.** Per-route rate limits (`slowapi`), CORS restricted to the production origin, parameterised queries only.
- **No UI framework.** Hand-written CSS on design tokens, responsive layouts that differ between mobile (bottom tab bar) and desktop (contextual sidebars), light and dark themes.

**Operations**
- **Cost-aware publishing.** X moved to pay-per-use pricing, where a post with a link costs far more than one without. The bot enforces a monthly cap, waits a random 3–7 s between posts, emails an alert when credits run out, and has an `X_API_ENABLED` switch that leaves everything pending so it can be published manually instead.
- **Self-hosted on purpose.** Everything runs in Docker on a home server managed with [Coolify](https://coolify.io), behind Cloudflare with dynamic DNS, with database backups to Backblaze B2. Cron lives inside the bot container (`printenv > /etc/environment` so jobs inherit the environment).
- **CI/CD.** Push to `main` → GitHub Actions → Coolify API, with path filters so only the changed service redeploys and an enforced backend → frontend order. A sanitized copy is in [`docs/deploy-workflow.example.yml`](docs/deploy-workflow.example.yml).
- **Nginx re-resolves Docker DNS** (`resolver 127.0.0.11 valid=10s` plus a variable in `proxy_pass`), so restarting the backend does not leave the proxy pointing at a stale IP.

## Tech stack

| Layer | Technology |
|---|---|
| Bot | Python 3.11, Requests, BeautifulSoup, feedparser, Tweepy, Pillow, cron |
| AI | Groq API — GPT-OSS 120B for laws and news, with web search for research |
| API | FastAPI, Pydantic, slowapi, psycopg2 |
| Frontend | React 18, React Router 6, Vite 5, Recharts, hand-written CSS |
| Database | PostgreSQL 16 (12 tables) |
| Infra | Docker, Nginx, Coolify, Cloudflare, Backblaze B2, GitHub Actions |

## Data sources

| Source | Data | Format |
|---|---|---|
| [parlamento.gub.uy](https://parlamento.gub.uy) | Laws, bills in progress, news, legislators | HTML, RSS, CSV |
| [impo.com.uy](https://www.impo.com.uy) | Official text of each law | HTML |
| OPP — Transparencia Presupuestaria | Budget allocated vs. executed, by ministry | CSV |
| ARCE | State purchases and tenders | OCDS (JSON in ZIP) |
| RUPE | State supplier registry | CSV |
| OPP via [catalogodatos.gub.uy](https://catalogodatos.gub.uy) | Spending of the 19 departmental governments | CSV |

## Scheduled jobs

| Job | Schedule |
|---|---|
| `downloader.py` — new laws from IMPO | every 6 h |
| `proyectos_scraper.py` — bills + summaries | every 6 h |
| `summarizer.py` — research + analysis | daily 04:00 |
| `noticias_scraper.py` — news + summaries | daily 06:00 |
| `x_bot.py` — publish to X | daily 12:00 |
| `newsletter.py` — weekly email | Mondays 09:00 |
| `legisladores_scraper.py` | Sundays 03:00 |
| `rupe_scraper.py`, `compras_scraper.py` | monthly |
| `intendencias_scraper.py` | quarterly |
| `gasto_scraper.py` | January and August |
| `image_selector.py`, `image_generator.py` — 1080×1080 social cards (Pillow) | daily 11:05 / 11:10 |

## Repository layout

```
Informator-Scrapper-BotAndPage/     Python bot (scrapers, NLP, publishers) + Dockerfile with cron
├── src/scraping/                   laws, bills, news, legislators, budget, purchases, suppliers
├── src/nlp/                        research.py (web context) · summarizer.py (analysis)
├── src/bot/                        x_bot.py · newsletter.py · social card generator
└── src/database/database.py        schema (idempotent migrations) + queries
Informator-Scrapper-Page/
├── backend/                        FastAPI: 19 REST endpoints + sitemap + robots
└── frontend/                       React + Vite, prerender script, Nginx
docs/                               screenshots and an example deploy workflow
```

## Run it locally

Requires Python 3.11 or 3.12, Node 20+ and a PostgreSQL 16 database.

```bash
# 1. Bot
cd Informator-Scrapper-BotAndPage
python -m venv venv && source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env                  # fill in DATABASE_URL and GROQ_API_KEY at least
set -a; source .env; set +a           # export the variables to the shell
python -c "from src.database.database import init_db; init_db()"   # create tables
python src/scraping/downloader.py     # fetch new laws
python src/nlp/summarizer.py          # research + analyse them
SANDBOX=true python src/bot/x_bot.py  # logs the tweets instead of publishing

# 2. API
cd ../Informator-Scrapper-Page/backend
pip install -r requirements.txt
cp .env.example .env && set -a; source .env; set +a
uvicorn main:app --reload --port 8000

# 3. Frontend (second terminal)
cd Informator-Scrapper-Page/frontend
npm install
npm run dev                           # http://localhost:5173, /api proxied to :8000
```

`SANDBOX=true` makes the bot log what it would post and never touches the X API. The X credentials are only needed for real publishing.

## Notes

The editorial line is deliberately critical, and the analysis is AI-generated. The prompts are written to keep it grounded in the legal text, but it is a tool for reading the law, not a substitute for it: every law page links to the official text on IMPO.

---

Built by **Lucas Giusiano** — Montevideo, Uruguay · [Portfolio](https://lucasgiusiano.uy) · [GitHub](https://github.com/lucasgiusiano)
