"""
legisladores_scraper.py — Scraper de legisladores del Parlamento uruguayo.

Usa los endpoints CSV nativos (confirmados):
  - Senadores: /camarasycomisiones/senadores/plenario/integracion/csv?page=&_format=csv
  - Diputados:  /camarasycomisiones/representantes/plenario/integracion/titulares/csv?page=&_format=csv

Formato CSV confirmado:
  Cuerpo, Cargo, "Apellido, Nombre", Lema, Sustituciones

También scrapeá la página HTML para obtener IDs de perfil y fotos.
Corre domingos a las 3AM.
"""

import os
import sys
import csv
import logging
import requests
import io
from bs4 import BeautifulSoup

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from dotenv import load_dotenv
load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)

from database.database import get_connection, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [LEGISLADORES] %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("/app/logs/cron.log"),
        logging.StreamHandler(),
    ],
)

BASE    = "https://parlamento.gub.uy"
HEADERS = {"User-Agent": "DonnieInforms/1.0 (donnieinforms.com.uy)"}

CSV_URLS = {
    "senador": f"{BASE}/camarasycomisiones/senadores/plenario/integracion/csv?page=&_format=csv",
    "representante": f"{BASE}/camarasycomisiones/representantes/plenario/integracion/titulares/csv?page=&_format=csv",
}

HTML_URLS = {
    "senador": f"{BASE}/camarasycomisiones/senadores/plenario/integracion",
    "representante": f"{BASE}/camarasycomisiones/representantes/plenario/integracion/titulares",
}


def fetch_csv(url, camara):
    """Descarga y parsea el CSV de legisladores."""
    try:
        res = requests.get(url, headers=HEADERS, timeout=30)
        res.raise_for_status()
        content = res.content.decode("utf-8", errors="replace")
        reader = csv.DictReader(io.StringIO(content))
        legisladores = []
        for row in reader:
            # Senadores usan "Apellido, Nombre", diputados usan "Nombre"
            nombre = (
                row.get("Apellido, Nombre") or
                row.get('"Apellido, Nombre"') or
                row.get("Nombre") or
                ""
            ).strip().strip('"')

            partido     = (row.get("Lema") or "").strip().strip('"').title()
            sustituc    = (row.get("Sustituciones") or "").strip()
            departamento = (row.get("Depto") or row.get("Departamento") or "").strip().strip('"').title() or None

            if not nombre:
                continue

            # Saltar suplentes temporales (solo senadores tienen esta columna)
            if sustituc and "sustituye" in sustituc.lower():
                continue

            legisladores.append({
                "nombre":      nombre,
                "partido":     partido or None,
                "camara":      camara,
                "departamento": departamento,
            })

        logging.info(f"  {camara}: {len(legisladores)} encontrados en CSV")
        return legisladores

    except Exception as e:
        logging.error(f"Error descargando CSV de {camara}: {e}")
        return []


def fetch_perfiles_html(url, camara):
    """
    Scrapeá la página HTML para obtener IDs de perfil individuales y fotos.
    Retorna dict: {nombre_normalizado: {parlamento_id, foto_url, perfil_url}}
    """
    perfiles = {}
    try:
        res = requests.get(url, headers=HEADERS, timeout=30)
        if not res.ok:
            return perfiles
        soup = BeautifulSoup(res.text, "html.parser")

        # Buscar links a perfiles individuales (/camarasycomisiones/legisladores/ID)
        for a in soup.find_all("a", href=True):
            href = a["href"]
            if "/camarasycomisiones/legisladores/" in href:
                parts = href.strip("/").split("/")
                if parts and parts[-1].isdigit():
                    parlamento_id = int(parts[-1])
                    nombre_tag = a.get_text(strip=True)

                    # Buscar foto cercana al link
                    foto_url = None
                    parent = a.parent
                    if parent:
                        img = parent.find("img")
                        if not img:
                            # Buscar en el contenedor superior
                            grandparent = parent.parent
                            if grandparent:
                                img = grandparent.find("img")
                        if img and img.get("src"):
                            src = img["src"]
                            foto_url = BASE + src if src.startswith("/") else src

                    clave = normalizar_nombre(nombre_tag)
                    perfiles[clave] = {
                        "parlamento_id": parlamento_id,
                        "foto_url":      foto_url,
                        "perfil_url":    BASE + href if href.startswith("/") else href,
                    }

        logging.info(f"  {camara}: {len(perfiles)} perfiles en HTML")
    except Exception as e:
        logging.warning(f"Error scrapeando HTML de {camara}: {e}")

    return perfiles


def normalizar_nombre(nombre):
    """Normaliza un nombre para usarlo como clave de búsqueda."""
    return " ".join(nombre.lower().split())


def upsert_legislador(conn, leg):
    """Inserta o actualiza un legislador usando el nombre como clave única."""
    cursor = conn.cursor()

    if leg.get("parlamento_id"):
        # Si tenemos el ID del parlamento, usarlo como clave
        cursor.execute(
            """
            INSERT INTO legisladores
                (parlamento_id, nombre, partido, camara, foto_url, perfil_url, activo)
            VALUES (%s, %s, %s, %s, %s, %s, TRUE)
            ON CONFLICT (parlamento_id)
            DO UPDATE SET
                nombre     = EXCLUDED.nombre,
                partido    = EXCLUDED.partido,
                camara     = EXCLUDED.camara,
                foto_url   = EXCLUDED.foto_url,
                perfil_url = EXCLUDED.perfil_url,
                activo     = TRUE,
                updated_at = NOW()
            """,
            (
                leg["parlamento_id"],
                leg["nombre"],
                leg["partido"],
                leg["camara"],
                leg.get("foto_url"),
                leg.get("perfil_url"),
            ),
        )
    else:
        # Sin ID, usar nombre como clave
        cursor.execute(
            """
            INSERT INTO legisladores
                (nombre, partido, camara, activo)
            VALUES (%s, %s, %s, TRUE)
            ON CONFLICT (nombre)
            DO UPDATE SET
                partido    = EXCLUDED.partido,
                camara     = EXCLUDED.camara,
                activo     = TRUE,
                updated_at = NOW()
            """,
            (leg["nombre"], leg["partido"], leg["camara"]),
        )

    cursor.close()


def scrape_legisladores():
    init_db()
    logging.info("Iniciando scraping de legisladores...")

    todos = []

    for camara, csv_url in CSV_URLS.items():
        # 1. Datos base desde CSV (nombre, partido)
        legisladores_csv = fetch_csv(csv_url, camara)

        # 2. IDs y fotos desde HTML
        perfiles_html = fetch_perfiles_html(HTML_URLS[camara], camara)

        # 3. Combinar
        for leg in legisladores_csv:
            clave = normalizar_nombre(leg["nombre"])
            perfil = perfiles_html.get(clave, {})
            leg.update({
                "parlamento_id": perfil.get("parlamento_id"),
                "foto_url":      perfil.get("foto_url"),
                "perfil_url":    perfil.get("perfil_url"),
            })
            todos.append(leg)

    if not todos:
        logging.error("No se obtuvieron legisladores. Abortando.")
        return

    conn = get_connection()
    for leg in todos:
        try:
            upsert_legislador(conn, leg)
        except Exception as e:
            logging.warning(f"Error insertando {leg['nombre']}: {e}")
            conn.rollback()

    conn.commit()
    conn.close()
    logging.info(f"✅ {len(todos)} legisladores procesados.")


if __name__ == "__main__":
    scrape_legisladores()
