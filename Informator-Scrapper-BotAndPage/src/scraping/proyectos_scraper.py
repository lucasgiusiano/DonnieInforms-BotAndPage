"""
proyectos_scraper.py — Scraper de proyectos de ley en trámite.

Fuentes:
  - RSS: https://parlamento.gub.uy/rss/proyectos_entrados/rss.xml
  - Ficha individual: /documentosyleyes/ficha-asunto/{ID}/tramite

Para cada proyecto nuevo:
  1. Scrapeá el contenido completo de la ficha
  2. Extrae iniciantes (legisladores que lo presentaron)
  3. Genera resumen_tweet y resumen_largo con Groq
  4. Guarda en DB con publicado=FALSE

Corre cada 6 horas.
"""

import os
import sys
import re
import csv
import json
import logging
import requests
import feedparser
from bs4 import BeautifulSoup
from urllib.parse import unquote

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from dotenv import load_dotenv
load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)

from database.database import get_connection, init_db
from groq import Groq

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [PROYECTOS] %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("/app/logs/cron.log"),
        logging.StreamHandler(),
    ],
)

BASE     = "https://parlamento.gub.uy"
RSS_URL  = "https://parlamento.gub.uy/rss/proyectos_entrados/rss.xml"
HEADERS  = {"User-Agent": "DonnieInforms/1.0 (donnieinforms.lucasgiusiano.uy)"}
SITE_URL = os.getenv("SITE_URL", "https://donnieinforms.lucasgiusiano.uy")

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
client = Groq(api_key=GROQ_API_KEY)


# ─── URL HELPERS ──────────────────────────────────────────

def limpiar_url(url_raw):
    """El RSS a veces devuelve la URL como HTML codificado con tag <a>."""
    if not url_raw:
        return None
    decoded = unquote(url_raw)
    if "<a " in decoded:
        soup = BeautifulSoup(decoded, "html.parser")
        a = soup.find("a")
        if a and a.get("href"):
            decoded = a["href"]
    return decoded.replace("http://parlamento", "https://parlamento").strip()


def extraer_asunto_id(url):
    """Extrae el ID numérico del asunto desde la URL."""
    if not url:
        return None
    m = re.search(r"/ficha-asunto/(\d+)", url)
    if m:
        return m.group(1)
    nums = re.findall(r"/(\d{4,})", url)
    return nums[-1] if nums else None


# ─── ESTADO DEL TRÁMITE ───────────────────────────────────

def parse_estado(texto):
    t = texto.lower()
    if "promulg" in t:
        return "Promulgado"
    if "archiv" in t:
        return "Archivado"
    if "sanciona" in t or "aprueba" in t or "aprobado" in t:
        if "senado" in t or "c.ss" in t:
            return "Aprobado en Senado"
        if "representantes" in t or "c.rr" in t or "diputados" in t:
            return "Aprobado en Diputados"
        return "Aprobado"
    if "comisión" in t or "comision" in t:
        return "En comisión"
    return "Ingresado"


def get_ficha_data(asunto_id):
    """
    Scrapeá la ficha completa del proyecto:
    - Estado del trámite
    - Texto completo del proyecto
    - Iniciantes (legisladores que lo presentaron)
    Retorna dict con keys: estado, contenido, iniciantes
    """
    url = f"{BASE}/documentosyleyes/ficha-asunto/{asunto_id}/tramite"
    result = {"estado": "Ingresado", "contenido": None, "iniciantes": None}

    try:
        res = requests.get(url, headers=HEADERS, timeout=20)
        if not res.ok:
            return result
        soup = BeautifulSoup(res.text, "html.parser")

        # Estado — múltiples estrategias
        for clase in ["view-tramite-parlamentario", "tramite-parlamentario", "view-content"]:
            contenedor = soup.find("div", class_=clase)
            if contenedor:
                filas = contenedor.find_all("tr")
                if filas:
                    texto = filas[-1].get_text(" ", strip=True)
                    estado = parse_estado(texto)
                    if estado != "Ingresado":
                        result["estado"] = estado
                        break

        if result["estado"] == "Ingresado":
            tablas = soup.find_all("table")
            for tabla in tablas:
                filas = tabla.find_all("tr")
                if len(filas) > 1:
                    texto = filas[-1].get_text(" ", strip=True)
                    estado = parse_estado(texto)
                    if estado != "Ingresado":
                        result["estado"] = estado
                        break

        # Iniciantes — buscar en la ficha completa
        url_completa = f"{BASE}/documentosyleyes/ficha-asunto/{asunto_id}"
        res2 = requests.get(url_completa, headers=HEADERS, timeout=20)
        if res2.ok:
            soup2 = BeautifulSoup(res2.text, "html.parser")

            # Buscar sección de iniciantes
            for label in ["Iniciante", "Iniciantes", "Autor", "Autores", "Presentado por"]:
                tag = soup2.find(string=re.compile(label, re.IGNORECASE))
                if tag:
                    parent = tag.parent
                    if parent:
                        next_el = parent.find_next_sibling()
                        if next_el:
                            result["iniciantes"] = next_el.get_text(", ", strip=True)[:300]
                            break

            # Contenido del proyecto para resumir
            for selector in ["div.field-body", "div.field--name-body", "div.node__content", "article"]:
                el = soup2.select_one(selector)
                if el:
                    texto = el.get_text(" ", strip=True)
                    if len(texto) > 100:
                        result["contenido"] = texto[:4000]
                        break

            # Si no hay contenido en body, usar texto completo de la ficha
            if not result["contenido"]:
                result["contenido"] = soup2.get_text(" ", strip=True)[:4000]

    except Exception as e:
        logging.warning(f"Error scrapeando ficha {asunto_id}: {e}")

    return result


# ─── IA ───────────────────────────────────────────────────

def resumir_proyecto(titulo, contenido, estado, iniciantes):
    """Genera resumen_tweet y resumen_largo con Groq."""
    iniciantes_str = f"\nPresentado por: {iniciantes}" if iniciantes else ""

    prompt = f"""Sos un analista político uruguayo crítico e independiente. Analizás proyectos de ley para el ciudadano común.

PROYECTO DE LEY:
Título: {titulo}
Estado: {estado}{iniciantes_str}
Contenido: {contenido}

Respondé SOLO con un JSON con este formato exacto:
{{
  "resumen_tweet": "Resumen crítico de máximo 220 caracteres. Directo, sin eufemismos. Puede incluir una pregunta retórica o señalar quién se beneficia.",
  "resumen_largo": "Explicación clara de 3-5 párrafos. Qué propone, quién lo presentó, qué impacto tiene en la gente común, posibles beneficiados y perjudicados. Lenguaje simple pero sin bajar la guardia crítica.",
  "categoria": "una de: Política, Economía, Social, Internacional, Salud, Educación, Medio Ambiente, Seguridad, Otros"
}}

Sin texto adicional, sin markdown, solo el JSON."""

    try:
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1000,
            temperature=0.3,
        )
        raw = response.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(raw)
    except Exception as e:
        logging.error(f"Error resumiendo proyecto: {e}")
        return None


# ─── RSS ──────────────────────────────────────────────────

def fetch_from_rss():
    try:
        feed = feedparser.parse(RSS_URL)
        if not feed.entries:
            logging.warning("RSS vacío o inaccesible")
            return []

        proyectos = []
        for entry in feed.entries:
            titulo   = (entry.get("title") or "").strip()
            url_raw  = (entry.get("link") or "").strip()
            url      = limpiar_url(url_raw)
            fecha_str = entry.get("published") or entry.get("updated") or ""

            asunto_id = extraer_asunto_id(url)

            fecha = None
            if fecha_str:
                try:
                    from email.utils import parsedate_to_datetime
                    fecha = parsedate_to_datetime(fecha_str).date()
                except Exception:
                    try:
                        from datetime import datetime
                        fecha = datetime.strptime(fecha_str[:10], "%Y-%m-%d").date()
                    except Exception:
                        pass

            if titulo and url:
                proyectos.append({
                    "asunto_id":      asunto_id,
                    "titulo":         titulo,
                    "url_parlamento": url,
                    "fecha_ingreso":  fecha,
                })

        logging.info(f"RSS: {len(proyectos)} proyectos encontrados")
        return proyectos

    except Exception as e:
        logging.error(f"Error leyendo RSS: {e}")
        return []


def detectar_camara(titulo):
    t = titulo.lower()
    if "senado" in t or "c.ss" in t:
        return "Senado"
    if "representantes" in t or "c.rr" in t or "diputados" in t:
        return "Diputados"
    return None


# ─── DB ───────────────────────────────────────────────────

def upsert_proyecto(conn, proyecto):
    cursor = conn.cursor()
    cursor.execute(
        "SELECT id, estado FROM proyectos WHERE url_parlamento = %s",
        (proyecto["url_parlamento"],),
    )
    existing = cursor.fetchone()

    if existing:
        if existing[1] != proyecto["estado"]:
            cursor.execute(
                "UPDATE proyectos SET estado = %s, ultima_actualizacion = NOW() WHERE id = %s",
                (proyecto["estado"], existing[0]),
            )
            logging.info(f"  ↑ Estado: {proyecto['titulo'][:50]} → {proyecto['estado']}")
        cursor.close()
        return False  # Ya existía, no es nuevo
    else:
        cursor.execute(
            """
            INSERT INTO proyectos
                (asunto_id, titulo, estado, camara_origen, fecha_ingreso,
                 url_parlamento, resumen_tweet, resumen_largo, iniciantes, publicado)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, FALSE)
            """,
            (
                proyecto.get("asunto_id"),
                proyecto["titulo"],
                proyecto["estado"],
                proyecto.get("camara_origen"),
                proyecto.get("fecha_ingreso"),
                proyecto["url_parlamento"],
                proyecto.get("resumen_tweet"),
                proyecto.get("resumen_largo"),
                proyecto.get("iniciantes"),
            ),
        )
        logging.info(f"  + Nuevo: {proyecto['titulo'][:50]}")
        cursor.close()
        return True  # Es nuevo


# ─── MAIN ─────────────────────────────────────────────────

def scrape_proyectos():
    init_db()
    logging.info("Iniciando scraping de proyectos en trámite...")

    proyectos = fetch_from_rss()
    if not proyectos:
        logging.warning("No se obtuvieron proyectos del RSS.")
        return

    conn = get_connection()
    nuevos = 0

    for p in proyectos:
        p["camara_origen"] = detectar_camara(p["titulo"])

        # Obtener datos de la ficha si tenemos ID
        if p.get("asunto_id"):
            ficha = get_ficha_data(p["asunto_id"])
            p["estado"]     = ficha["estado"]
            p["iniciantes"] = ficha["iniciantes"]
            contenido       = ficha["contenido"]
        else:
            p["estado"]     = "Ingresado"
            p["iniciantes"] = None
            contenido       = None

        # Generar resúmenes con IA solo para proyectos nuevos
        # (verificamos si ya existe antes de llamar a Groq)
        cursor = conn.cursor()
        cursor.execute(
            "SELECT id FROM proyectos WHERE url_parlamento = %s",
            (p["url_parlamento"],),
        )
        ya_existe = cursor.fetchone()
        cursor.close()

        if not ya_existe and contenido:
            resultado = resumir_proyecto(
                p["titulo"], contenido, p["estado"], p.get("iniciantes")
            )
            if resultado:
                p["resumen_tweet"] = resultado.get("resumen_tweet")
                p["resumen_largo"] = resultado.get("resumen_largo")
            else:
                p["resumen_tweet"] = None
                p["resumen_largo"] = None
        else:
            p["resumen_tweet"] = None
            p["resumen_largo"] = None

        try:
            es_nuevo = upsert_proyecto(conn, p)
            if es_nuevo:
                nuevos += 1
        except Exception as e:
            logging.warning(f"Error insertando proyecto: {e}")
            conn.rollback()

    conn.commit()
    conn.close()
    logging.info(f"✅ {len(proyectos)} proyectos procesados, {nuevos} nuevos con resumen.")


if __name__ == "__main__":
    scrape_proyectos()
