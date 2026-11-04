"""
intendencias_scraper.py
Descarga el CSV de egresos de los 19 gobiernos departamentales desde catalogodatos.gub.uy
y hace upsert en la tabla egresos_departamentos.

Fuente: OPP — dataset "Ingresos y Egresos de los Gobiernos Departamentales"
Cobertura: todos los departamentos, 1989–2022 (se actualiza cuando OPP publica nuevo año).
Corre el 1ro de cada mes (los datos cambian rara vez, el upsert es idempotente).
"""

import csv
import io
import logging
import sys

import requests

sys.path.insert(0, "/app")
from src.database.database import upsert_egresos_bulk

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [intendencias_scraper] %(levelname)s %(message)s",
    handlers=[logging.StreamHandler()],
)
log = logging.getLogger(__name__)

# URL directa del CSV (confirmado accesible sin restricción de IP)
EGRESOS_URL = (
    "https://catalogodatos.gub.uy/dataset/cb7214da-0262-471f-9b73-f8177599d30d"
    "/resource/95b07955-d1ef-413d-8ce5-9a27eae418e3"
    "/download/egresos-de-los-gobiernos-departamentales.csv"
)
TIMEOUT = 60


def parse_monto(valor: str) -> int:
    """Convierte '2701669,2' → 2701669 (entero)."""
    if not valor or valor.strip() in ("No Aplica", "", "N/A"):
        return 0
    try:
        # El CSV usa coma como decimal
        limpio = valor.strip().replace(".", "").replace(",", ".")
        return int(float(limpio))
    except (ValueError, AttributeError):
        return 0


def main():
    log.info("=== intendencias_scraper iniciado ===")
    log.info(f"Descargando desde: {EGRESOS_URL}")

    try:
        r = requests.get(EGRESOS_URL, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception as e:
        log.error(f"Error descargando CSV de egresos departamentales: {e}")
        return

    try:
        contenido = r.content.decode("utf-8")
    except UnicodeDecodeError:
        contenido = r.content.decode("latin-1")

    # Columnas: AÑO,COD DEPARTAMENTO,DEPARTAMENTO,CODPROG,NOMPROG,GRUPO,GASTO PAGADO,GASTO EJECUTADO,CREDITO ANUAL AJUSTADO
    reader = csv.DictReader(io.StringIO(contenido))

    egresos = []
    errores = 0

    for row in reader:
        try:
            anio = int(row.get("AÑO", 0))
            if anio < 2000:  # Ignorar datos muy antiguos (desde 1989)
                continue
            cod_depto = int(row.get("COD DEPARTAMENTO", 0) or 0)
            departamento = (row.get("DEPARTAMENTO") or "").strip()
            programa = (row.get("NOMPROG") or row.get("CODPROG") or "Sin programa").strip()
            grupo = str(row.get("GRUPO", "0")).strip()

            if not departamento:
                continue

            egresos.append({
                "anio": anio,
                "cod_departamento": cod_depto,
                "departamento": departamento[:100],
                "programa": programa[:200],
                "grupo": grupo[:50],
                "gasto_ejecutado": parse_monto(row.get("GASTO EJECUTADO", "0")),
                "gasto_pagado": parse_monto(row.get("GASTO PAGADO", "0")),
                "credito_anual": parse_monto(row.get("CREDITO ANUAL AJUSTADO", "0")),
            })
        except Exception as e:
            errores += 1
            log.debug(f"Fila ignorada: {e}")
            continue

        if len(egresos) >= 2000:
            upsert_egresos_bulk(egresos)
            log.info(f"Batch de {len(egresos)} egresos departamentales procesado...")
            egresos = []

    if egresos:
        upsert_egresos_bulk(egresos)

    log.info(f"=== intendencias_scraper finalizado. Errores: {errores} ===")


if __name__ == "__main__":
    main()
