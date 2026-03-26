import os
import sys
import logging
import requests
from bs4 import BeautifulSoup
from datetime import datetime

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

import psycopg2

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | fix_fechas | %(message)s"
)

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    return psycopg2.connect(DATABASE_URL)


def extraer_fecha_promulgacion(url):
    try:
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        soup = BeautifulSoup(response.text, "html.parser")
        div_container = soup.find("div", id="divContainer")
        if not div_container:
            return None
        for h5 in div_container.find_all("h5"):
            texto = h5.get_text(strip=True)
            if "Promulgación:" in texto:
                fecha_str = texto.replace("Promulgación:", "").strip()
                return datetime.strptime(fecha_str, "%d/%m/%Y").date()
    except Exception as e:
        logging.warning(f"⚠️ Error extrayendo fecha de {url}: {e}")
    return None


def run():
    conn = get_connection()
    cursor = conn.cursor()

    # Traer leyes con fecha incorrecta (1 de enero de cualquier año) y que tienen URL
    cursor.execute("""
        SELECT id, url, fecha FROM summaries
        WHERE url IS NOT NULL
        AND EXTRACT(MONTH FROM fecha) = 1
        AND EXTRACT(DAY FROM fecha) = 1
        ORDER BY id
    """)
    leyes = cursor.fetchall()
    logging.info(f"📋 {len(leyes)} leyes con fecha incorrecta encontradas.")

    actualizadas = 0
    fallidas = 0

    for ley_id, url, fecha_actual in leyes:
        logging.info(f"🔍 [{ley_id}] Procesando: {url}")
        fecha_real = extraer_fecha_promulgacion(url)

        if fecha_real:
            cursor.execute(
                "UPDATE summaries SET fecha = %s WHERE id = %s",
                (fecha_real, ley_id)
            )
            conn.commit()
            logging.info(f"✅ [{ley_id}] Fecha actualizada: {fecha_actual} → {fecha_real}")
            actualizadas += 1
        else:
            logging.warning(f"❌ [{ley_id}] No se pudo obtener fecha.")
            fallidas += 1

    cursor.close()
    conn.close()
    logging.info(f"🏁 Fin. Actualizadas: {actualizadas}, Fallidas: {fallidas}")


if __name__ == "__main__":
    run()
