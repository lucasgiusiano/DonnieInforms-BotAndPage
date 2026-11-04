"""
research.py — Búsqueda de contexto con browser_search de Groq.

Primera llamada del pipeline de 2 pasos:
  1. research.buscar_contexto()  → browser_search, texto libre (este módulo)
  2. summarizer / noticias      → JSON estructurado, sin tools

Se separa en dos llamadas porque browser_search rompe el modo JSON estricto:
el modelo agrega razonamiento y resultados de búsqueda al output, y el
json.loads() falla. Con la separación, el research devuelve texto libre y
la segunda llamada mantiene el JSON limpio de siempre.

Degradación elegante: si la búsqueda falla (429, timeout, lo que sea),
devuelve None y el pipeline sigue generando el análisis sin contexto extra.
Nunca hace fallar el procesamiento de una ley/noticia.
"""

import os
import logging
import time
from groq import Groq

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "openai/gpt-oss-120b"  # browser_search solo funciona en gpt-oss

MAX_REINTENTOS = 2
BACKOFF_SEGUNDOS = 20


def _construir_prompt_ley(titulo_ley):
    return (
        f'Buscá en internet información sobre esta ley aprobada por el Parlamento '
        f'uruguayo: "{titulo_ley}"\n\n'
        "Primero, intentá confirmar el contenido oficial de esta ley específica en "
        "impo.com.uy.\n\n"
        "Después, evaluá cuáles de los siguientes ejes son realmente relevantes para "
        "esta ley en particular — no todos aplican a todas las leyes, y forzar una "
        "respuesta donde no hay nada real es peor que omitirla. Para los ejes que sí "
        "apliquen, buscá información actual en Uruguay:\n\n"
        "1. Quién gana y quién paga: identificá los sectores o grupos que se benefician "
        "y los que cargan con el costo, el esfuerzo o quedan afuera. Un mismo anuncio "
        "suele tener beneficiarios claros y perjudicados silenciosos — buscá reacciones "
        "de ambos lados, no solo de quien celebra la medida. Por ejemplo: una ley que "
        "baja impuestos a un sector puede significar menor recaudación que se compensa "
        "subiendo otro impuesto o recortando otro gasto.\n\n"
        "2. De dónde sale realmente el recurso: no te quedes con \"el gobierno destinará "
        "fondos\" — buscá el origen concreto (impuestos generales, un fondo específico "
        "ya existente, deuda nueva, recursos redirigidos de otra partida). Un anuncio de "
        "\"más presupuesto\" sin origen claro suele significar que sale de otro lado que "
        "no se menciona.\n\n"
        "3. Contradicciones entre el beneficio declarado y la realidad que lo rodea. "
        "Buscá específicamente:\n"
        "   - Costos o factores que erosionen el beneficio declarado en la práctica. "
        "Por ejemplo: un tratado reduce aranceles de exportación, pero el costo del "
        "combustible o transporte necesario para producir y exportar viene en aumento; "
        "o se anuncia presupuesto para un área, pero hay gastos públicos recientes en "
        "rubros no relacionados que compiten por esos mismos recursos.\n"
        "   - Si es un acuerdo colectivo o regional (Mercosur, bloques, tratados "
        "multilaterales), si existe un mecanismo claro de reparto del beneficio entre "
        "las partes, o si un socio con más capacidad puede terminar capturando la mayor "
        "parte, dejando a Uruguay en posición marginal dentro del propio acuerdo.\n"
        "   - Cualquier otra brecha entre lo que la ley anuncia lograr y las condiciones "
        "reales (estructurales, logísticas, de mercado) que determinan si ese logro se "
        "concreta.\n\n"
        "4. Si esto ya se intentó antes, con otro nombre. Buscá si Uruguay (u otro país "
        "en contexto similar) ya aplicó una medida equivalente en el pasado, y qué "
        "resultado tuvo. Una ley \"nueva\" que repite un mecanismo que ya fracasó antes "
        "es una noticia en sí misma.\n\n"
        "5. Si el anuncio tiene mecanismo o es solo una declaración de intención. Buscá "
        "si existe presupuesto asignado, plazos concretos y responsable de ejecución, o "
        "si la ley fija un objetivo sin ninguno de esos tres elementos.\n\n"
        "6. Cifras que den escala real. Un monto solo no dice nada — buscá con qué "
        "compararlo (presupuesto total del área, gasto de años anteriores, tamaño de la "
        "población afectada) para saber si es una cifra significativa o simbólica.\n\n"
        "Respondé en máximo 2 párrafos cortos, en español, con SOLO hechos y datos "
        "verificables que encontraste en la búsqueda, cubriendo únicamente los ejes que "
        "resultaron relevantes para esta ley. No mencionés ni fuerces los ejes que no "
        "tengan aplicación real al tema. No saques conclusiones ni emitas juicios de "
        "valor — eso se hace en otro paso posterior. Si la conexión entre dos hechos que "
        "encontraste es especulativa o no está confirmada, aclaralo explícitamente en "
        "vez de presentarla como un hecho establecido. Si no encontrás información "
        "adicional relevante más allá del texto de la ley, decilo explícitamente en vez "
        "de inventar o forzar contexto que no existe."
    )


def _construir_prompt_noticia(titulo_noticia):
    return (
        f'Buscá en internet información sobre esta noticia del Parlamento uruguayo: '
        f'"{titulo_noticia}"\n\n'
        "Evaluá cuáles de estos ejes son relevantes para esta noticia en particular "
        "— no fuerces todos si no aplican:\n\n"
        "1. Quién gana y quién paga con esto.\n"
        "2. Contradicciones entre el beneficio o prioridad declarada y hechos "
        "recientes que la erosionen (costos que compiten con el beneficio, gastos "
        "públicos en otro rubro, o un socio/actor con más capacidad quedándose con "
        "la mayor parte si es un acuerdo colectivo).\n"
        "3. Si ya se intentó algo equivalente antes y qué resultado tuvo.\n"
        "4. Cifras concretas que den escala real (comparadas con presupuesto o "
        "períodos anteriores).\n\n"
        "Respondé en UN SOLO PÁRRAFO de máximo 120 palabras, en español, con SOLO "
        "hechos verificables, cubriendo únicamente los ejes relevantes. No saques "
        "conclusiones ni emitas juicios de valor. Si una conexión entre hechos es "
        "especulativa, aclaralo. Si no encontrás información adicional relevante, "
        "decilo explícitamente en vez de inventar contexto."
    )


import re


def _limpiar_contexto(texto):
    """
    browser_search agrega marcadores de cita tipo 【1†L17-L32】 y a veces
    negrita markdown al contenido. Los sacamos para que no se filtren tal
    cual al resumen final que lee la gente.
    """
    texto = re.sub(r"【[^】]*】", "", texto)
    texto = re.sub(r"\*\*(.+?)\*\*", r"\1", texto)
    texto = re.sub(r" +([.,;:])", r"\1", texto)  # espacio antes de puntuación
    texto = re.sub(r" {2,}", " ", texto)  # espacios dobles
    return texto.strip()


def _llamar_con_reintentos(client, prompt, max_tokens):
    """Llama a Groq con browser_search. Reintenta ante 429 (rate limit)."""
    for intento in range(1, MAX_REINTENTOS + 1):
        try:
            response = client.chat.completions.create(
                model=GROQ_MODEL,
                messages=[{"role": "user", "content": prompt}],
                tools=[{"type": "browser_search"}],
                max_tokens=max_tokens,
                temperature=0.3,
                reasoning_effort="low",  # recomendado por Groq para browser_search
            )
            return _limpiar_contexto(response.choices[0].message.content.strip())

        except Exception as e:
            error_str = str(e)
            es_rate_limit = "429" in error_str or "rate limit" in error_str.lower()

            if es_rate_limit and intento < MAX_REINTENTOS:
                espera = BACKOFF_SEGUNDOS * intento
                logging.warning(
                    f"⏳ Rate limit en research (intento {intento}/{MAX_REINTENTOS}). "
                    f"Esperando {espera}s..."
                )
                time.sleep(espera)
                continue

            logging.warning(f"⚠️ Research falló: {e}")
            return None

    return None


def buscar_contexto(titulo, tipo="ley"):
    """
    Busca contexto en internet sobre una ley o noticia usando browser_search.

    Args:
        titulo: título de la ley (ya incluye "Ley N° XXXXX") o de la noticia.
        tipo: "ley" o "noticia" — cambia el prompt y el largo esperado.

    Returns:
        str con el contexto encontrado, o None si falló / no hay API key.
        None NO es un error fatal: el pipeline sigue sin contexto.
    """
    if not GROQ_API_KEY:
        logging.warning("⚠️ GROQ_API_KEY no configurada. Se omite el research.")
        return None

    if not titulo or not titulo.strip():
        logging.warning("⚠️ Título vacío. Se omite el research.")
        return None

    client = Groq(api_key=GROQ_API_KEY)

    if tipo == "noticia":
        prompt = _construir_prompt_noticia(titulo)
        max_tokens = 400
    else:
        prompt = _construir_prompt_ley(titulo)
        max_tokens = 600

    logging.info(f"🔍 Buscando contexto para: {titulo[:70]}...")

    contexto = _llamar_con_reintentos(client, prompt, max_tokens)

    if contexto:
        logging.info(f"✅ Contexto obtenido ({len(contexto)} chars).")
    else:
        logging.info("ℹ️ Sin contexto. Se genera el análisis solo con el texto fuente.")

    return contexto
