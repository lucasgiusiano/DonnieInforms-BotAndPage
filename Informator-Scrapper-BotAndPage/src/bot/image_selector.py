"""
image_selector.py — Decide qué plantilla usar para cada publicación visual.

Para cada registro sin plantilla_ig asignada (leyes, proyectos, noticias),
llama a Groq y guarda en DB:
  - plantilla_ig: 'A', 'B' o 'C'
  - titulo_social: hook corto (≤60 chars)

Plantillas:
  A — Línea editorial: default, leyes/proyectos con contexto, hook con pregunta
  B — Dato destacado: cuando hay número impactante (%, monto, cantidad)
  C — Franja resumen: noticias, o cuando el resumen es suficientemente claro
"""

import os
import sys
import json
import logging

from groq import Groq

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from database.database import get_connection, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | image_selector | %(message)s",
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "llama-3.3-70b-versatile"

SYSTEM_PROMPT = """Sos el editor visual de DonnieInforms, un portal uruguayo de legislación independiente.
Tu tarea es decidir el formato de imagen para Instagram/Facebook y generar un título social impactante.

Tenés tres plantillas disponibles:
- A (Línea editorial): para leyes y proyectos. Usa un hook en forma de pregunta o afirmación provocadora. Ej: "¿Sabías que esta ley te afecta directamente?"
- B (Dato destacado): cuando hay un número impactante (porcentaje, monto en pesos/dólares, cantidad de personas). El titulo_social ES el dato. Ej: "$800M", "+40%", "300.000 afectados"
- C (Franja resumen): para noticias, o cuando el contenido es informativo y directo sin dato numérico destacable.

Respondé ÚNICAMENTE con JSON válido, sin markdown ni explicaciones:
{
  "plantilla": "A" | "B" | "C",
  "titulo_social": "texto de máximo 60 caracteres",
  "categoria_display": "nombre de categoría en mayúsculas, máximo 2 palabras"
}

Reglas:
- titulo_social para A: hook corto, puede ser pregunta, tono crítico/directo
- titulo_social para B: SOLO el dato numérico con unidad. Ej: "$800M", "+40%"
- titulo_social para C: título informativo claro, sin pregunta
- categoria_display: ej "SALUD PÚBLICA", "ECONOMÍA", "SEGURIDAD", "EDUCACIÓN"
- JSON válido y parseable, sin texto fuera del JSON"""


def llamar_groq(tipo, titulo, resumen):
    """Llama a Groq para decidir plantilla y titulo_social."""
    client = Groq(api_key=GROQ_API_KEY)

    user_content = f"Tipo: {tipo}\nTítulo: {titulo}\nResumen: {resumen[:300]}"

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_content},
            ],
            max_tokens=150,
            temperature=0.3,
        )
        contenido = response.choices[0].message.content.strip()
        if contenido.startswith("```"):
            contenido = contenido.split("```")[1]
            if contenido.startswith("json"):
                contenido = contenido[4:]
            contenido = contenido.strip()

        datos = json.loads(contenido)
        plantilla = datos.get("plantilla", "A")
        if plantilla not in ("A", "B", "C"):
            plantilla = "A"
        titulo_social = str(datos.get("titulo_social", titulo[:60]))[:60]
        categoria_display = str(datos.get("categoria_display", "URUGUAY"))[:30].upper()

        return plantilla, titulo_social, categoria_display

    except Exception as e:
        logging.error(f"❌ Error Groq: {e}")
        return "A", titulo[:60], "URUGUAY"


def guardar_seleccion(tabla, registro_id, plantilla, titulo_social, categoria_display):
    conn = get_connection()
    cursor = conn.cursor()
    # categoria_display se guarda en el campo categoria existente solo si está vacío
    cursor.execute(
        f"""
        UPDATE {tabla}
        SET plantilla_ig = %s,
            titulo_social = %s,
            categoria = COALESCE(NULLIF(categoria, ''), %s)
        WHERE id = %s
        """,
        (plantilla, titulo_social, categoria_display, registro_id),
    )
    conn.commit()
    cursor.close()
    conn.close()


def procesar_tabla(tipo_label, tabla, col_titulo, col_resumen, condicion_extra=""):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        f"""
        SELECT id, {col_titulo}, {col_resumen}
        FROM {tabla}
        WHERE plantilla_ig IS NULL
          AND {col_resumen} IS NOT NULL
          {condicion_extra}
        ORDER BY created_at DESC
        LIMIT 20
        """
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()

    logging.info(f"📋 {len(rows)} registros sin plantilla en {tabla}")

    for registro_id, titulo, resumen in rows:
        plantilla, titulo_social, categoria_display = llamar_groq(
            tipo_label, titulo or "", resumen or ""
        )
        guardar_seleccion(tabla, registro_id, plantilla, titulo_social, categoria_display)
        logging.info(
            f"  ✅ [{tabla}] id={registro_id} → plantilla={plantilla} | {titulo_social}"
        )


def run():
    init_db()

    if not GROQ_API_KEY:
        logging.error("❌ GROQ_API_KEY no configurada.")
        return

    # Leyes
    procesar_tabla("ley", "summaries", "titulo", "resumen_tweet")

    # Proyectos (solo los que tienen resumen generado)
    procesar_tabla(
        "proyecto", "proyectos", "titulo", "resumen_tweet",
        "AND resumen_tweet IS NOT NULL"
    )

    # Noticias
    procesar_tabla("noticia", "noticias", "titulo", "resumen")

    logging.info("🏁 image_selector finalizado.")


if __name__ == "__main__":
    run()
