"""
compras_scraper.py
Descarga el ZIP OCDS de ARCE (compras del Estado) y guarda en compras_estado.

Correcciones aplicadas:
  1. Monedas mixtas: convierte USD → UYU usando tasa de referencia del BCU.
     Guarda la moneda original en columna `moneda` para auditoría.
  2. Solo reprocesa el año actual en crons periódicos. Los años cerrados
     se saltan si ya tienen datos. Usar --force para reprocesar todo.
  4. tipo_contratacion() guarda el valor raw en columna `metodo_raw`.
"""

import io
import json
import logging
import sys
import zipfile
from datetime import datetime

import requests
import psycopg2
import psycopg2.extras
import os

sys.path.insert(0, "/app")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [compras_scraper] %(levelname)s %(message)s",
    handlers=[logging.StreamHandler()],
)
log = logging.getLogger(__name__)

DATABASE_URL = os.getenv("DATABASE_URL")

ARCE_ZIPS = {
    2023: "https://catalogodatos.gub.uy/dataset/5203d170-e9ec-44d3-b09c-c0ef02270cc9/resource/e4de0c01-285a-4ba2-ba9c-bc5411cacd5e/download/ocds-2023.zip",
    2024: "https://catalogodatos.gub.uy/dataset/5203d170-e9ec-44d3-b09c-c0ef02270cc9/resource/12508c0e-6857-406b-8aca-a63e66920e9f/download/ocds-2024.zip",
    2025: "https://catalogodatos.gub.uy/dataset/5203d170-e9ec-44d3-b09c-c0ef02270cc9/resource/cb26fe02-3bc2-4d79-95f3-a9d8d502134a/download/ocds-2025.zip",
}

TIMEOUT = 120
USD_TO_UYU_DEFAULT = 41.5


def get_tasa_usd() -> float:
    """Obtiene la tasa USD/UYU del BCU. Fallback al valor por defecto."""
    try:
        fecha = datetime.now().strftime("%d%m%Y")
        url = f"https://cotizaciones.bcu.gub.uy/wscotizaciones/servlet/awsbtcotiza?Tipo=0&Fecha={fecha}&Fmt=3"
        r = requests.get(url, timeout=8)
        for linea in r.text.splitlines():
            partes = linea.split(";")
            if len(partes) >= 4 and partes[0].strip() == "2225":
                venta = partes[3].strip().replace(",", ".")
                tasa = float(venta)
                log.info(f"Tasa USD/UYU obtenida del BCU: {tasa}")
                return tasa
    except Exception as e:
        log.warning(f"No se pudo obtener tasa BCU: {e}. Usando default {USD_TO_UYU_DEFAULT}")
    return USD_TO_UYU_DEFAULT


def convertir_a_uyu(monto: float, moneda: str, tasa_usd: float) -> int:
    if moneda == "USD":
        return int(monto * tasa_usd)
    return int(monto)


def anio_ya_procesado(anio: int) -> bool:
    """Retorna True si el año ya tiene datos y no es el año actual."""
    if anio >= datetime.now().year:
        return False
    try:
        conn = psycopg2.connect(DATABASE_URL)
        cursor = conn.cursor()
        cursor.execute("SELECT COUNT(*) FROM compras_estado WHERE anio = %s", (anio,))
        count = cursor.fetchone()[0]
        cursor.close()
        conn.close()
        return count > 0
    except Exception:
        return False


def tipo_contratacion(record: dict) -> tuple:
    """Retorna (tipo_normalizado, metodo_raw)."""
    tender = record.get("tender")
    if not tender:
        return "Compra Directa", ""

    metodo_raw = tender.get("procurementMethodDetails", "") or ""
    metodo = metodo_raw.lower().strip()

    if "abreviada" in metodo:
        return "Licitación Abreviada", metodo_raw
    if "pública" in metodo or "publica" in metodo:
        return "Licitación Pública", metodo_raw
    if "directa" in metodo:
        return "Compra Directa", metodo_raw
    if metodo in ("la", "lao"):
        return "Licitación Abreviada", metodo_raw
    if metodo == "lp":
        return "Licitación Pública", metodo_raw
    if metodo == "cd":
        return "Compra Directa", metodo_raw

    return metodo_raw or "Otro", metodo_raw


def parse_fecha(fecha_str):
    if not fecha_str:
        return None
    try:
        return fecha_str[:10]
    except Exception:
        return None


def upsert_compras_batch(filas: list):
    if not filas:
        return
    conn = psycopg2.connect(DATABASE_URL)
    cursor = conn.cursor()
    psycopg2.extras.execute_batch(cursor, """
        INSERT INTO compras_estado
            (ocid, anio, tipo, metodo_raw, organismo, proveedor_rut, proveedor_nombre,
             monto, moneda, descripcion, fecha_adjudicacion)
        VALUES (%(ocid)s, %(anio)s, %(tipo)s, %(metodo_raw)s, %(organismo)s,
                %(proveedor_rut)s, %(proveedor_nombre)s, %(monto)s, %(moneda)s,
                %(descripcion)s, %(fecha_adjudicacion)s)
        ON CONFLICT (ocid) DO UPDATE SET
            monto              = EXCLUDED.monto,
            moneda             = EXCLUDED.moneda,
            metodo_raw         = EXCLUDED.metodo_raw,
            proveedor_nombre   = EXCLUDED.proveedor_nombre,
            fecha_adjudicacion = EXCLUDED.fecha_adjudicacion
    """, filas, page_size=500)
    conn.commit()
    cursor.close()
    conn.close()


def procesar_zip(anio: int, url: str, tasa_usd: float) -> int:
    log.info(f"Descargando ZIP {anio}: {url}")
    try:
        r = requests.get(url, timeout=TIMEOUT)
        r.raise_for_status()
    except Exception as e:
        log.error(f"Error descargando ZIP {anio}: {e}")
        return 0

    total = 0
    errores = 0

    with zipfile.ZipFile(io.BytesIO(r.content)) as zf:
        archivos = [n for n in zf.namelist() if (n.startswith("a-") or "/a-" in n) and n.endswith(".json")]
        log.info(f"Año {anio}: {len(archivos)} archivos de adjudicaciones encontrados.")

        for i, nombre_archivo in enumerate(archivos, 1):
            log.info(f"  [{i}/{len(archivos)}] Procesando {nombre_archivo}...")
            try:
                with zf.open(nombre_archivo) as f:
                    contenido = json.load(f)
            except Exception as e:
                log.warning(f"  Error leyendo {nombre_archivo}: {e}")
                errores += 1
                continue

            if isinstance(contenido, list):
                records = contenido
            elif isinstance(contenido, dict):
                records = contenido.get("records", contenido.get("releases", [contenido]))
            else:
                continue

            filas_archivo = []

            for record in records:
                try:
                    if "releases" in record:
                        releases = record["releases"]
                        if releases:
                            record = releases[0]

                    ocid = record.get("ocid") or record.get("id")
                    if not ocid:
                        continue

                    tipo, metodo_raw = tipo_contratacion(record)
                    organismo = (
                        (record.get("buyer") or {}).get("name") or
                        (record.get("buyer") or {}).get("id") or
                        "Desconocido"
                    )

                    awards = record.get("awards", [])
                    if not awards:
                        continue

                    for award in awards:
                        if award.get("status") not in ("active", "unsuccessful", None):
                            continue

                        valor = award.get("value") or {}
                        monto_raw = valor.get("amount", 0) or 0
                        moneda = valor.get("currency", "UYU") or "UYU"

                        try:
                            monto_original = float(monto_raw)
                        except (TypeError, ValueError):
                            monto_original = 0.0

                        if not monto_original:
                            for item in award.get("items", []):
                                unit_val = (item.get("unit") or {}).get("value") or {}
                                item_amount = unit_val.get("amount", 0) or 0
                                item_moneda = unit_val.get("currency", "UYU") or "UYU"
                                qty = item.get("quantity", 1) or 1
                                try:
                                    monto_original += float(item_amount) * float(qty)
                                    if item_moneda and item_moneda != "UYU":
                                        moneda = item_moneda
                                except (TypeError, ValueError):
                                    pass

                        monto = convertir_a_uyu(monto_original, moneda, tasa_usd)

                        suppliers = award.get("suppliers", [])
                        proveedor_nombre = suppliers[0].get("name", "") if suppliers else ""
                        proveedor_rut = suppliers[0].get("id", "") if suppliers else ""
                        if proveedor_rut:
                            proveedor_rut = str(proveedor_rut).replace(".", "").replace("-", "")[:20]

                        descripcion = (award.get("description") or
                                       (record.get("tender") or {}).get("title") or "")[:300]

                        fecha = parse_fecha(
                            award.get("date") or
                            (record.get("tender") or {}).get("awardPeriod", {}).get("startDate")
                        )

                        award_id = award.get("id", "0")
                        ocid_award = f"{ocid}-{award_id}"

                        filas_archivo.append({
                            "ocid": ocid_award,
                            "anio": anio,
                            "tipo": tipo[:100],
                            "metodo_raw": (metodo_raw or "")[:100],
                            "organismo": organismo[:200],
                            "proveedor_rut": proveedor_rut,
                            "proveedor_nombre": proveedor_nombre[:200],
                            "monto": monto,
                            "moneda": moneda[:10],
                            "descripcion": descripcion,
                            "fecha_adjudicacion": fecha,
                        })

                except Exception as e:
                    errores += 1
                    log.debug(f"Error procesando record: {e}")
                    continue

            upsert_compras_batch(filas_archivo)
            total += len(filas_archivo)
            log.info(f"  → {len(filas_archivo)} adjudicaciones guardadas (total acumulado: {total})")

    log.info(f"Año {anio}: {total} adjudicaciones guardadas, {errores} errores.")
    return total


def main():
    log.info("=== compras_scraper iniciado ===")

    force = "--force" in sys.argv
    if force:
        log.info("Modo --force: se reprocesarán todos los años.")

    tasa_usd = get_tasa_usd()
    log.info(f"Tasa USD/UYU en uso: {tasa_usd}")

    anios_a_procesar = sorted(ARCE_ZIPS.keys())
    total_global = 0

    for anio in anios_a_procesar:
        if not force and anio_ya_procesado(anio):
            log.info(f"Año {anio}: ya procesado y cerrado — saltando. (Usar --force para reprocesar)")
            continue
        total_global += procesar_zip(anio, ARCE_ZIPS[anio], tasa_usd)

    log.info(f"=== compras_scraper finalizado. Total adjudicaciones: {total_global} ===")


if __name__ == "__main__":
    main()
