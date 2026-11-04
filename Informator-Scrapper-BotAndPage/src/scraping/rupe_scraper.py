"""
rupe_scraper.py
Descarga el CSV mensual del Registro Único de Proveedores del Estado (RUPE)
y hace upsert en la tabla proveedores_estado.

URL patrón: catalogodatos.gub.uy — el scraper detecta el CSV más reciente disponible.
Corre el 1ro de cada mes.
"""

import csv
import io
import logging
import sys
from datetime import datetime

import requests

sys.path.insert(0, "/app")
from src.database.database import upsert_proveedores_bulk

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [rupe_scraper] %(levelname)s %(message)s",
    handlers=[logging.StreamHandler()],
)
log = logging.getLogger(__name__)

# URL del dataset RUPE en el catálogo CKAN
CKAN_API = "https://catalogodatos.gub.uy/api/3/action/package_show"
TIMEOUT = 60


def get_rupe_url() -> str | None:
    """
    Obtiene la URL del CSV más reciente de RUPE via API CKAN.
    El dataset está separado por año: arce-registro-unico-de-proveedores-del-estado-rupe-{año}
    Prueba el año actual y el anterior como fallback.
    """
    anio_actual = datetime.now().year
    for anio in [anio_actual, anio_actual - 1]:
        dataset_id = f"arce-registro-unico-de-proveedores-del-estado-rupe-{anio}"
        try:
            r = requests.get(CKAN_API, params={"id": dataset_id}, timeout=15)
            if r.status_code != 200:
                continue
            data = r.json()
            if not data.get("success"):
                continue
            resources = data["result"].get("resources", [])
            # Filtrar CSVs de datos (excluir diccionario)
            csvs = [
                res
                for res in resources
                if res.get("format", "").upper() == "CSV"
                and "diccionario" not in res.get("url", "").lower()
            ]
            if not csvs:
                continue
            # Tomar el último (más reciente del año)
            url = csvs[-1]["url"]
            log.info(f"RUPE dataset encontrado: {dataset_id} → {url}")
            return url
        except Exception as e:
            log.debug(f"Error buscando RUPE {anio}: {e}")
            continue
    log.error("No se encontró dataset RUPE para el año actual ni el anterior.")
    return None


def main():
    log.info("=== rupe_scraper iniciado ===")

    url = get_rupe_url()
    if not url:
        log.error("No se pudo obtener la URL del CSV de RUPE.")
        return

    log.info(f"Descargando RUPE desde: {url}")
    try:
        r = requests.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception as e:
        log.error(f"Error descargando RUPE: {e}")
        return

    try:
        contenido = r.content.decode("utf-8")
    except UnicodeDecodeError:
        contenido = r.content.decode("latin-1")

    # El CSV usa ; como separador
    # Columnas: pais_prov;identificacion_prov;denominacion_social_prov;domicilio_fiscal;localidad_prov;departamento_prov;estado_prov
    reader = csv.DictReader(io.StringIO(contenido), delimiter=";")

    proveedores = []
    errores = 0

    for row in reader:
        rut = row.get("identificacion_prov", "").strip()
        if not rut:
            continue
        # Normalizar RUT: quitar puntos y guiones
        rut = rut.replace(".", "").replace("-", "")
        nombre = row.get("denominacion_social_prov", "").strip()
        if not nombre:
            continue

        proveedores.append(
            {
                "rut": rut,
                "nombre": nombre[:255],
                "domicilio": (row.get("domicilio_fiscal") or "").strip()[:255],
                "localidad": (row.get("localidad_prov") or "").strip()[:100],
                "departamento": (row.get("departamento_prov") or "").strip()[:100],
                "estado": (row.get("estado_prov") or "").strip()[:50],
                "pais": (row.get("pais_prov") or "URUGUAY").strip()[:50],
            }
        )

        # Flush cada 2000 para no acumular demasiado en memoria
        if len(proveedores) >= 2000:
            upsert_proveedores_bulk(proveedores)
            log.info(f"Batch de {len(proveedores)} proveedores procesado...")
            proveedores = []

    # Flush final
    if proveedores:
        upsert_proveedores_bulk(proveedores)

    log.info(f"=== rupe_scraper finalizado. Errores: {errores} ===")


if __name__ == "__main__":
    main()
