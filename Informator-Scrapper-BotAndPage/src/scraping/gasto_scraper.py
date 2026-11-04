"""
gasto_scraper.py
Descarga los CSVs de crédito presupuestal del Portal de Transparencia Presupuestaria (OPP)
y los inserta/actualiza en la tabla gasto_publico.

URL patrón: https://transparenciapresupuestaria.opp.gub.uy/sites/default/files/datos-abiertos/credito_presupuestal_detalle_{año}.csv

Solo accesible desde IPs uruguayas (el server en casa de Coolify funciona ok).
Se corre 2 veces al año (enero y agosto) para actualizar datos históricos y parciales.
Detecta automáticamente si existe un CSV para el año siguiente (nuevo quinquenio).
"""

import csv
import io
import logging
import sys
import os
from datetime import datetime

import requests

sys.path.insert(0, "/app")
from src.database.database import upsert_gasto_publico, get_anios_gasto_disponibles

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [gasto_scraper] %(levelname)s %(message)s",
    handlers=[logging.StreamHandler()],
)
log = logging.getLogger(__name__)

BASE_URL = "https://transparenciapresupuestaria.opp.gub.uy/sites/default/files/datos-abiertos"
ANIO_INICIO = 2022
TIMEOUT = 60


def parse_monto(valor: str) -> int:
    """Convierte '37997270,00' → 37997270 (entero, sin decimales)."""
    if not valor:
        return 0
    try:
        return int(float(valor.replace(",", ".").strip()))
    except (ValueError, AttributeError):
        return 0


def get_available_years() -> list[int]:
    """
    Detecta qué años tienen CSV disponible haciendo HEAD requests.
    Prueba desde ANIO_INICIO hasta el año actual + 1.
    """
    anios = []
    anio_max = datetime.now().year + 1
    for anio in range(ANIO_INICIO, anio_max + 1):
        url = f"{BASE_URL}/credito_presupuestal_detalle_{anio}.csv"
        try:
            r = requests.head(url, timeout=10)
            if r.status_code == 200:
                anios.append(anio)
                log.info(f"CSV disponible: {anio}")
            else:
                log.debug(f"CSV no disponible: {anio} (HTTP {r.status_code})")
        except Exception as e:
            log.debug(f"Error chequeando {anio}: {e}")
    return anios


def descargar_y_procesar_anio(anio: int) -> int:
    """
    Descarga el CSV de un año, agrupa por organismo+ap+grupo+fuente_financ y hace upsert.
    Devuelve el número de filas procesadas.
    """
    url = f"{BASE_URL}/credito_presupuestal_detalle_{anio}.csv"
    log.info(f"Descargando: {url}")

    try:
        r = requests.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception as e:
        log.error(f"Error descargando CSV {anio}: {e}")
        return 0

    # El CSV puede venir en UTF-8 o Latin-1
    try:
        contenido = r.content.decode("utf-8")
    except UnicodeDecodeError:
        contenido = r.content.decode("latin-1")

    reader = csv.DictReader(io.StringIO(contenido))

    # Agrupa por clave para reducir filas (de ~35k a ~500)
    agregado: dict[tuple, dict] = {}

    for row in reader:
        clave = (
            row.get("organismo_codigo", "").strip(),
            row.get("organismo_nombre", "").strip(),
            row.get("ap_nombre", "").strip(),
            row.get("tipo_gasto_nombre", "").strip(),
            row.get("grupo_nombre", "").strip(),
            row.get("fuente_financ_nombre", "").strip(),
        )
        if clave not in agregado:
            agregado[clave] = {"credito": 0, "ejecutado": 0}
        agregado[clave]["credito"] += parse_monto(row.get("credito", "0"))
        agregado[clave]["ejecutado"] += parse_monto(row.get("ejecutado", "0"))

    filas = []
    for (org_cod, org_nom, ap, tipo_gasto, grupo, fuente), vals in agregado.items():
        filas.append({
            "anio": anio,
            "organismo_codigo": org_cod,
            "organismo_nombre": org_nom,
            "ap_nombre": ap,
            "tipo_gasto_nombre": tipo_gasto,
            "grupo_nombre": grupo,
            "fuente_financ_nombre": fuente,
            "credito": vals["credito"],
            "ejecutado": vals["ejecutado"],
        })

    upsert_gasto_publico(filas)
    log.info(f"Año {anio}: {len(filas)} filas upserted en gasto_publico.")
    return len(filas)


def main():
    log.info("=== gasto_scraper iniciado ===")
    anios = get_available_years()

    if not anios:
        log.warning("No se encontró ningún CSV disponible. ¿El servidor tiene IP uruguaya?")
        return

    log.info(f"Años disponibles: {anios}")
    total = 0
    for anio in anios:
        total += descargar_y_procesar_anio(anio)

    log.info(f"=== gasto_scraper finalizado. Total filas procesadas: {total} ===")


if __name__ == "__main__":
    main()
