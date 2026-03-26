import requests
from bs4 import BeautifulSoup
import os
import sys
import logging
from pathlib import Path

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from scraping.parser import extraer_texto_ley
from database.database import init_db, get_new_urls, save_downloaded_url

LOGS_DIR = os.path.join(PROJECT_ROOT, "logs")
Path(LOGS_DIR).mkdir(parents=True, exist_ok=True)
LOG_FILE = os.path.join(LOGS_DIR, "scheduler.log")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | downloader | %(message)s",
    handlers=[logging.FileHandler(LOG_FILE, encoding="utf-8"), logging.StreamHandler()],
)

CARPETA = os.path.join(PROJECT_ROOT, "data", "raw", "leyes")
os.makedirs(CARPETA, exist_ok=True)


def parser():
    """Obtiene todas las URLs de leyes desde el Parlamento."""
    base = "https://parlamento.gub.uy"
    url = f"{base}/documentosyleyes/leyes"
    logging.info(f"🌐 Solicitando lista de leyes desde {url}")
    try:
        response = requests.get(url, timeout=30)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        tds = soup.find_all("td", class_="views-field-Ly-file-1")
        urls = []
        for td in tds:
            a = td.find("a")
            if not a or not a.get("href"):
                continue
            href = a["href"]
            if href.startswith("//"):
                href = "https:" + href
            elif href.startswith("/"):
                href = base + href
            elif not href.startswith("http"):
                href = base + "/" + href.lstrip("/")
            urls.append(href)
        logging.info(f"✅ {len(urls)} URLs encontradas.")
        return urls
    except requests.Timeout:
        logging.error("⏱️ Timeout al obtener lista de leyes.")
        return []
    except requests.RequestException as e:
        logging.error(f"❌ Error HTTP: {e}")
        return []
    except Exception as e:
        logging.exception(f"💥 Error inesperado: {e}")
        return []


def run_downloader():
    logging.info("🚀 Iniciando descarga de nuevas leyes...")

    # Inicializar DB
    init_db()

    urls = parser()
    if not urls:
        logging.warning("⚠️ No se encontraron URLs. Abortando.")
        return

    # La comparación la hace PostgreSQL, no Python
    nuevas_urls = get_new_urls(urls)
    logging.info(f"🔎 {len(urls)} leyes detectadas, {len(nuevas_urls)} nuevas.")

    if not nuevas_urls:
        logging.info("ℹ️ No hay leyes nuevas para descargar.")
        return

    for i, url in enumerate(nuevas_urls, start=1):
        logging.info(f"[{i}/{len(nuevas_urls)}] 📥 Descargando: {url}")
        texto_ley = extraer_texto_ley(url)

        if not texto_ley:
            logging.warning(f"⚠️ Sin texto para: {url}")
            continue

        nombre_archivo = url.split("/")[-1].replace("-", "_") + ".txt"
        ruta_archivo = os.path.join(CARPETA, nombre_archivo)

        try:
            with open(ruta_archivo, "w", encoding="utf-8") as f:
                # URL en primera línea para que el summarizer la lea
                f.write(f"__URL__:{url}\n")
                f.write(texto_ley)
            # Registrar en DB en lugar del CSV
            save_downloaded_url(url)
            logging.info(f"✅ Guardado: {ruta_archivo}")
        except Exception as e:
            logging.exception(f"💥 Error guardando {url}: {e}")

    logging.info(f"🏁 Descarga completa. {len(nuevas_urls)} leyes procesadas.")


if __name__ == "__main__":
    run_downloader()
