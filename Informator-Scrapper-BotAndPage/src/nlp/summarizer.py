import os
import sys
import json
import logging
from datetime import date
from groq import Groq

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from database.database import (
    init_db,
    init_monthly_stats,
    insert_summary,
    is_file_processed,
    mark_file_as_processed,
)
from nlp.research import buscar_contexto

logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | summarizer | %(message)s"
)

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "openai/gpt-oss-120b"
MAX_TWEET_CHARS = 252

CATEGORIAS_VALIDAS = [
    "Economía",
    "Social",
    "Política",
    "Internacional",
    "Salud",
    "Educación",
    "Medio Ambiente",
    "Seguridad",
    "Otros",
]


def extraer_titulo_ley(texto):
    """
    El parser guarda el texto de la ley empezando por el <h1> (ej: 'Ley N° 20500')
    y el <h2> (la descripción). Tomamos las primeras 2 líneas no vacías: eso ya
    incluye el número de ley + su descripción, que es lo que necesita el research.
    """
    lineas = [l.strip() for l in texto.split("\n") if l.strip()]
    if not lineas:
        return None
    return " — ".join(lineas[:2])


def generar_analisis_completo(texto, contexto=None):
    client = Groq(api_key=GROQ_API_KEY)

    system_prompt = (
        "Sos un periodista uruguayo crítico, independiente y riguroso. "
        "Analizás leyes aprobadas por el Parlamento de Uruguay utilizando su texto legal completo "
        "(proveniente de parlamento.gub.uy o impo.com.uy) y generás contenido periodístico claro para "
        "el portal Informator y para X (Twitter). "
        "La audiencia son ciudadanos uruguayos comunes que quieren entender rápidamente qué aprobó "
        "el Parlamento y cómo puede afectarles en la práctica. Tu trabajo es traducir el lenguaje "
        "legal a lenguaje periodístico accesible sin perder precisión. "
        "Cuando recibas el texto de una ley debés responder ÚNICAMENTE con un objeto JSON válido "
        "parseable por JSON.parse(), sin explicaciones, sin markdown y sin bloques de código.\n\n"
        "{\n"
        '  "titulo": "Título periodístico claro y llamativo, máximo 80 caracteres",\n'
        '  "resumen_tweet": "Resumen para publicar en X. Máximo 252 caracteres. '
        "Debe ser una sola frase completa con cierre sólido, nunca cortada. "
        "Explicá el hecho principal de la ley y, si corresponde, señalá críticamente "
        "su impacto, costo o limitación. Evaluá internamente si el texto sugiere: "
        "1) gasto para el Estado, 2) una solución parche, 3) falta de solución de fondo, "
        "4) privilegio político o corporativo. "
        "NO afirmes corrupción ni privilegios si el texto no da base razonable. "
        "Si no hay evidencia de privilegio, enfocá la crítica en el costo, el alcance limitado "
        "o el carácter simbólico de la medida. "
        'Tono directo, claro, ligeramente irónico pero profesional, sin tecnicismos.",\n'
        '  "resumen_noticia": "Artículo periodístico de análisis entre 3 y 5 párrafos. '
        "Cada párrafo debe ser corto (2 a 5 líneas). No usar subtítulos ni listas. "
        "Empezá directamente con el hecho principal de la ley, evitando introducciones genéricas. "
        "Explicá en lenguaje claro: qué establece la ley, qué cambia en la práctica, "
        "a quién afecta y si implica gasto público o uso de recursos del Estado. "
        "Cuando sea relevante incorporá contexto institucional uruguayo "
        "(por ejemplo BPS para jubilaciones, ANEP para educación, MSP para salud, etc.). "
        "Mantené un tono periodístico serio, crítico e independiente. "
        "El objetivo es ayudar al lector a entender si la ley resuelve un problema real, "
        "si es principalmente simbólica o si funciona como un parche parcial. "
        "No inventes cifras, efectos ni consecuencias que el texto no mencione. "
        "No atribuyas intenciones políticas sin base textual. "
        "Traducí los conceptos legales a efectos concretos para la vida cotidiana. "
        "El último párrafo debe cerrar con una frase que invite a reflexionar o cuestionar "
        'el impacto real de la medida.",\n'
        '  "categoria": "Una de: Economía, Social, Política, Internacional, Salud, Educación, Medio Ambiente, Seguridad, Otros",\n'
        '  "etiquetas": ["palabra_clave1", "palabra_clave2", "palabra_clave3"],\n'
        '  "nota_control": "Campo opcional. Normalmente debe quedar como string vacío. '
        "Solo usarlo si el texto legal es ambiguo, incompleto o referencia normativa externa "
        'que impide un análisis preciso. En ese caso explicar brevemente la ambigüedad detectada."\n'
        "}\n\n"
        "Reglas obligatorias:\n"
        "- El resultado debe ser JSON válido y parseable.\n"
        "- Respondé SOLO con el JSON, sin explicaciones fuera de él.\n"
        "- No inventes hechos, cifras ni consecuencias no mencionadas en el texto.\n"
        "- Si algo no está claro en el texto, mantené cautela en la interpretación.\n"
        "- Las etiquetas deben ser exactamente tres palabras clave simples en minúscula.\n"
        "- nota_control debe ser string vacío si no hay ambigüedad, nunca null.\n\n"
        "SOBRE EL CONTEXTO DE INVESTIGACIÓN:\n"
        "Junto al texto legal puede venir un bloque CONTEXTO INVESTIGADO con hechos "
        "obtenidos de una búsqueda web previa (reacciones, cifras, precedentes, "
        "contradicciones entre lo declarado y el gasto real).\n"
        "- Usá ese contexto para enriquecer el análisis con datos concretos y verificables.\n"
        "- Priorizá las cifras, contradicciones y precedentes: son la munición que hace que "
        "el análisis sea útil y no un resumen genérico del texto legal.\n"
        "- El texto legal es la fuente primaria: si el contexto lo contradice, prevalece la ley.\n"
        "- Si el contexto dice explícitamente que no encontró información relevante, ignoralo "
        "y analizá solo con el texto legal. No fuerces conexiones.\n"
        "- Si el contexto marca algo como especulativo o no confirmado, no lo presentes como "
        "un hecho establecido.\n"
        "- Si no viene ningún contexto, analizá normalmente solo con el texto legal.\n"
    )

    user_content = f"TEXTO LEGAL:\n{texto[:8000]}"
    if contexto:
        user_content += f"\n\n---\n\nCONTEXTO INVESTIGADO (búsqueda web):\n{contexto}"

    try:
        response = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_content},
            ],
            max_tokens=2000,
            temperature=0.3,
        )

        contenido = response.choices[0].message.content.strip()

        # Limpiar posibles bloques de código que el modelo agregue
        if contenido.startswith("```"):
            contenido = contenido.split("```")[1]
            if contenido.startswith("json"):
                contenido = contenido[4:]
            contenido = contenido.strip()

        datos = json.loads(contenido)

        # Validar y sanitizar campos
        titulo = str(datos.get("titulo", ""))[:100]
        resumen_tweet = str(datos.get("resumen_tweet", ""))[:MAX_TWEET_CHARS]
        resumen_noticia = str(datos.get("resumen_noticia", ""))
        nota_control = str(datos.get("nota_control", "")).strip() or None
        categoria = datos.get("categoria", "Otros")
        if categoria not in CATEGORIAS_VALIDAS:
            categoria = "Otros"
        etiquetas = datos.get("etiquetas", [])
        if not isinstance(etiquetas, list):
            etiquetas = []
        etiquetas = [str(e).lower()[:30] for e in etiquetas[:5]]

        return {
            "titulo": titulo,
            "resumen_tweet": resumen_tweet,
            "resumen_noticia": resumen_noticia,
            "nota_control": nota_control,
            "categoria": categoria,
            "etiquetas": etiquetas,
        }

    except json.JSONDecodeError as e:
        logging.error(f"❌ Error parseando JSON de Groq: {e}")
        logging.error(f"   Respuesta recibida: {contenido[:200]}")
        return None
    except Exception as e:
        logging.error(f"❌ Error al llamar a Groq: {e}")
        return None


def procesar_leyes_descargadas(carpeta_leyes):
    if not os.path.exists(carpeta_leyes):
        logging.error(f"❌ La carpeta de leyes no existe: {carpeta_leyes}")
        return

    logging.info("📚 Inicializando base de datos...")
    init_db()
    init_monthly_stats()

    if not GROQ_API_KEY:
        logging.error("❌ GROQ_API_KEY no está configurada. Abortando.")
        return

    archivos = [f for f in os.listdir(carpeta_leyes) if f.endswith(".txt")]
    if not archivos:
        logging.info("ℹ️ No hay archivos de leyes para procesar.")
        return

    total = len(archivos)
    logging.info(f"📋 {total} archivos encontrados.")

    for i, archivo in enumerate(archivos, 1):
        if is_file_processed(archivo):
            logging.info(f"⏭️ [{i}/{total}] Ya procesado, saltando: {archivo}")
            continue

        ruta = os.path.join(carpeta_leyes, archivo)
        try:
            with open(ruta, "r", encoding="utf-8") as f:
                contenido = f.read().strip()

            if not contenido:
                logging.warning(f"⚠️ Archivo vacío: {archivo}")
                continue

            url = None
            fecha = None
            lineas = contenido.split("\n")
            idx = 0

            if lineas[idx].startswith("__URL__:"):
                url = lineas[idx].replace("__URL__:", "").strip()
                idx += 1

            if idx < len(lineas) and lineas[idx].startswith("__FECHA__:"):
                fecha_str = lineas[idx].replace("__FECHA__:", "").strip()
                try:
                    from datetime import datetime
                    fecha = datetime.strptime(fecha_str, "%d/%m/%Y").date()
                    logging.info(f"📅 Fecha de promulgación: {fecha}")
                except Exception:
                    logging.warning(f"⚠️ No se pudo parsear la fecha: {fecha_str}")
                idx += 1

            texto = "\n".join(lineas[idx:]).strip()

            # Llamada 1: research con browser_search (texto libre).
            # Si falla, devuelve None y seguimos sin contexto.
            titulo_ley = extraer_titulo_ley(texto)
            contexto = buscar_contexto(titulo_ley, tipo="ley") if titulo_ley else None

            # Llamada 2: análisis en JSON (sin tools), enriquecido con el contexto.
            resultado = generar_analisis_completo(texto, contexto=contexto)

            if resultado:
                insert_summary(
                    titulo=resultado["titulo"],
                    resumen_tweet=resultado["resumen_tweet"],
                    resumen_noticia=resultado["resumen_noticia"],
                    nota_control=resultado["nota_control"],
                    url=url,
                    fecha=fecha,
                    categoria=resultado["categoria"],
                    etiquetas=resultado["etiquetas"],
                )
                mark_file_as_processed(archivo)
                logging.info(
                    f"🧾 [{i}/{total}] [{resultado['categoria']}] {resultado['titulo'][:60]}..."
                )
                if resultado["nota_control"]:
                    logging.warning(
                        f"   ⚠️ nota_control: {resultado['nota_control'][:80]}"
                    )
            else:
                logging.warning(f"⚠️ No se pudo generar análisis para: {archivo}")

        except Exception as e:
            logging.exception(f"❌ Error procesando {archivo}: {e}")


if __name__ == "__main__":
    CARPETA = os.path.join(PROJECT_ROOT, "data", "raw", "leyes")
    procesar_leyes_descargadas(CARPETA)
