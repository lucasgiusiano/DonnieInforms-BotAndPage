"""
noticias_scraper.py — Scraper + resumidor de noticias del Parlamento.

URL confirmada: https://parlamento.gub.uy/noticiasyeventos/noticias

NOTAS SOBRE EL PARSING:
  - Las clases CSS del HTML son estimadas. El scraper usa múltiples
    estrategias de fallback para encontrar título, link, fecha y contenido.
  - Si ninguna estrategia funciona, se loguea el error y se continúa.
  - La fecha se intenta parsear desde el HTML; si falla, queda como NULL.

Corre diariamente a las 6AM.
"""

import os
import sys
import logging
import requests
import json
import re
from bs4 import BeautifulSoup
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from dotenv import load_dotenv

load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)

from database.database import get_connection, init_db
from nlp.research import buscar_contexto
from groq import Groq

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [NOTICIAS] %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("/app/logs/cron.log"),
        logging.StreamHandler(),
    ],
)

BASE = "https://parlamento.gub.uy"
NEWS_URL = f"{BASE}/noticiasyeventos/noticias"
HEADERS = {"User-Agent": "DonnieInforms/1.0 (donnieinforms.uy)"}

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "openai/gpt-oss-120b"  # llama-3.3-70b-versatile se decomisiona el 16/08/2026
client = Groq(api_key=GROQ_API_KEY)

# Meses en español para parsear fechas del HTML
MESES = {
    "enero": 1,
    "febrero": 2,
    "marzo": 3,
    "abril": 4,
    "mayo": 5,
    "junio": 6,
    "julio": 7,
    "agosto": 8,
    "septiembre": 9,
    "octubre": 10,
    "noviembre": 11,
    "diciembre": 12,
}


def parsear_fecha(texto):
    """
    Intenta parsear una fecha desde texto libre.
    Formatos que intenta: 'DD/MM/YYYY', 'YYYY-MM-DD', 'DD de Mes de YYYY'.
    Retorna un objeto date o None.
    """
    if not texto:
        return None
    texto = texto.strip()

    # DD/MM/YYYY o DD-MM-YYYY
    m = re.search(r"(\d{1,2})[/\-](\d{1,2})[/\-](\d{4})", texto)
    if m:
        try:
            return datetime(int(m.group(3)), int(m.group(2)), int(m.group(1))).date()
        except Exception:
            pass

    # YYYY-MM-DD
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", texto)
    if m:
        try:
            return datetime(int(m.group(1)), int(m.group(2)), int(m.group(3))).date()
        except Exception:
            pass

    # "DD de Mes de YYYY" o "DD Mes YYYY"
    texto_lower = texto.lower()
    for mes_str, mes_num in MESES.items():
        if mes_str in texto_lower:
            nums = re.findall(r"\d+", texto)
            if len(nums) >= 2:
                try:
                    dia = int(nums[0])
                    anio = int(nums[-1])
                    if 1 <= dia <= 31 and 2000 <= anio <= 2099:
                        return datetime(anio, mes_num, dia).date()
                except Exception:
                    pass

    return None


def fetch_noticias_lista():
    """
    Obtiene la lista de noticias del parlamento.
    Usa múltiples estrategias de fallback para el HTML.
    """
    try:
        res = requests.get(NEWS_URL, headers=HEADERS, timeout=30)
        res.raise_for_status()
        soup = BeautifulSoup(res.text, "html.parser")

        noticias = []

        # Estrategia 1: items con clase views-row (Drupal estándar)
        items = soup.find_all("div", class_=lambda c: c and "views-row" in c)

        # Estrategia 2: si no hay views-row, buscar articles
        if not items:
            items = soup.find_all("article")

        # Estrategia 3: buscar cualquier li con links a /noticiasyeventos/
        if not items:
            links_noticias = soup.find_all(
                "a", href=lambda h: h and "/noticiasyeventos/noticias/" in h
            )
            for link in links_noticias:
                href = link.get("href", "")
                url = BASE + href if href.startswith("/") else href
                titulo = link.get_text(strip=True)
                if titulo and url and url != NEWS_URL:
                    noticias.append({"titulo": titulo, "url": url, "fecha": None})
            logging.info(f"Lista (estrategia links): {len(noticias)} noticias")
            return noticias[:20]

        # Procesar items encontrados
        for item in items:
            # Título: buscar h2/h3/h4 o el primer link con texto
            titulo = None
            url = None
            fecha = None

            for tag in ["h2", "h3", "h4", "h5"]:
                h = item.find(tag)
                if h:
                    a = h.find("a")
                    if a:
                        titulo = a.get_text(strip=True)
                        href = a.get("href", "")
                        url = BASE + href if href.startswith("/") else href
                        break
                    elif h.get_text(strip=True):
                        titulo = h.get_text(strip=True)

            # Si no encontró en h*, buscar primer link
            if not url:
                a = item.find(
                    "a", href=lambda h: h and "/noticiasyeventos/" in (h or "")
                )
                if a:
                    if not titulo:
                        titulo = a.get_text(strip=True)
                    href = a.get("href", "")
                    url = BASE + href if href.startswith("/") else href

            if not titulo or not url:
                continue

            # Fecha: buscar en elementos con clases típicas de fecha
            for clase in [
                "date",
                "datetime",
                "field-date",
                "submitted",
                "meta",
                "time",
            ]:
                fecha_tag = item.find(class_=lambda c: c and clase in (c or "").lower())
                if fecha_tag:
                    fecha = parsear_fecha(fecha_tag.get_text(strip=True))
                    if fecha:
                        break

            # Fallback fecha: buscar tag <time>
            if not fecha:
                time_tag = item.find("time")
                if time_tag:
                    fecha = parsear_fecha(
                        time_tag.get("datetime") or time_tag.get_text(strip=True)
                    )

            noticias.append({"titulo": titulo, "url": url, "fecha": fecha})

        logging.info(f"Lista: {len(noticias)} noticias encontradas")
        return noticias[:20]

    except Exception as e:
        logging.error(f"Error obteniendo lista de noticias: {e}")
        return []


def fetch_contenido_noticia(url):
    """
    Obtiene el contenido de una noticia individual.
    Intenta múltiples selectores CSS.
    """
    try:
        res = requests.get(url, headers=HEADERS, timeout=20)
        if not res.ok:
            return None
        soup = BeautifulSoup(res.text, "html.parser")

        # Intentar múltiples selectores en orden de especificidad
        selectores = [
            ("div", "field-body"),
            ("div", "field--name-body"),
            ("div", "node__content"),
            ("div", "field-items"),
            ("article", None),
            ("div", "content"),
            ("main", None),
        ]

        for tag, clase in selectores:
            if clase:
                el = soup.find(tag, class_=clase)
            else:
                el = soup.find(tag)
            if el:
                texto = el.get_text(" ", strip=True)
                if len(texto) > 100:  # Ignorar contenedores vacíos
                    return texto[:3000]

        return None

    except Exception as e:
        logging.warning(f"Error obteniendo contenido de {url}: {e}")
        return None


def resumir_noticia(titulo, contenido, contexto=None):
    """Resume una noticia con Groq. Segunda llamada del pipeline: JSON, sin tools."""
    bloque_contexto = ""
    if contexto:
        bloque_contexto = (
            f"\nCONTEXTO INVESTIGADO (búsqueda web previa):\n{contexto}\n"
            "\nUsá este contexto para que el resumen aporte un dato concreto "
            "(cifra, reacción, contradicción) en vez de solo repetir el titular. "
            "El contenido de la noticia es la fuente primaria: si el contexto lo "
            "contradice, prevalece la noticia. Si el contexto dice que no encontró "
            "información relevante, ignoralo y no fuerces conexiones.\n"
        )

    prompt = f"""Sos un periodista uruguayo que resume noticias parlamentarias para el ciudadano común.

NOTICIA:
Título: {titulo}
Contenido: {contenido}
{bloque_contexto}
Respondé SOLO con un JSON con este formato exacto:
{{
  "resumen": "Resumen claro en 1-2 oraciones, MÁXIMO 130 caracteres en total. No repitas literalmente el título: aportá información que el título no dice.",
  "categoria": "una de: Política, Economía, Social, Internacional, Salud, Educación, Medio Ambiente, Seguridad, Otros"
}}

No inventes cifras ni consecuencias que no estén en la noticia o en el contexto.
Sin texto adicional, sin markdown, solo el JSON."""

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=300,
            temperature=0.2,
        )
        raw = response.choices[0].message.content.strip()
        raw = raw.replace("```json", "").replace("```", "").strip()
        return json.loads(raw)
    except Exception as e:
        logging.error(f"Error resumiendo noticia: {e}")
        return None


def ya_existe(conn, url):
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM noticias WHERE url_original = %s", (url,))
    result = cursor.fetchone()
    cursor.close()
    return result is not None


def insertar_noticia(conn, noticia):
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO noticias (titulo, resumen, url_original, fecha, categoria)
        VALUES (%s, %s, %s, %s, %s)
        ON CONFLICT (url_original) DO NOTHING
        """,
        (
            noticia["titulo"],
            noticia["resumen"],
            noticia["url"],
            noticia.get("fecha"),
            noticia.get("categoria", "Otros"),
        ),
    )
    cursor.close()


def scrape_noticias():
    init_db()
    logging.info("Iniciando scraping de noticias del Parlamento...")

    lista = fetch_noticias_lista()
    if not lista:
        logging.warning("No se encontraron noticias.")
        return

    conn = get_connection()
    procesadas = 0
    omitidas = 0
    sin_contenido = 0

    for item in lista:
        if ya_existe(conn, item["url"]):
            omitidas += 1
            continue

        contenido = fetch_contenido_noticia(item["url"])
        if not contenido:
            logging.warning(f"Sin contenido: {item['titulo'][:60]}")
            sin_contenido += 1
            continue

        # Llamada 1: research con browser_search. Si falla, sigue sin contexto.
        contexto = buscar_contexto(item["titulo"], tipo="noticia")

        # Llamada 2: resumen en JSON (sin tools), enriquecido con el contexto.
        resultado = resumir_noticia(item["titulo"], contenido, contexto=contexto)
        if not resultado:
            continue

        noticia = {
            "titulo": item["titulo"],
            "resumen": resultado.get("resumen", ""),
            "url": item["url"],
            "fecha": item.get("fecha"),  # puede ser None
            "categoria": resultado.get("categoria", "Otros"),
        }

        try:
            insertar_noticia(conn, noticia)
            procesadas += 1
            logging.info(f"  ✓ {item['titulo'][:60]}")
        except Exception as e:
            logging.warning(f"Error insertando noticia: {e}")
            conn.rollback()

    conn.commit()
    conn.close()
    logging.info(
        f"✅ {procesadas} procesadas | {omitidas} ya existían | {sin_contenido} sin contenido"
    )


if __name__ == "__main__":
    scrape_noticias()
