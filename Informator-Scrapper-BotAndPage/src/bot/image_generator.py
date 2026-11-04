"""
image_generator.py — Genera imágenes 1080x1080 para Instagram/Facebook.

Lee registros con plantilla_ig asignada y genera la imagen correspondiente.
Guarda en /tmp/posts/{tipo}_{id}.jpg

Plantillas:
  A — Línea editorial (línea dorada izq + hook + pill categoría)
  B — Dato destacado (número grande centrado)
  C — Franja resumen (pill arriba + título + banda dorada inferior)
"""

import os
import sys
import logging
import urllib.request

from PIL import Image, ImageDraw, ImageFont

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from database.database import get_connection, init_db

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | image_generator | %(message)s",
)

OUTPUT_DIR = "/tmp/posts"

# Colores
BG          = (8,  14, 20)       # #080e14
DARK1       = (10, 21, 32)       # #0a1520
DARK2       = (13, 26, 38)       # #0d1a26
GOLD        = (255, 215, 0)      # #FFD700
WHITE       = (255, 255, 255)
GREY        = (136, 153, 170)    # #8899aa
NAVY        = (0,  51, 102)      # #003366
DARK_NAVY   = (0,  26, 51)       # #001a33

SIZE = 1080


# ─── FUENTES ──────────────────────────────────────────────

FONT_DIR = os.path.join(PROJECT_ROOT, "assets", "fonts")
BEBAS_PATH = os.path.join(FONT_DIR, "BebasNeue-Regular.ttf")
BEBAS_URL = "https://github.com/dharmatype/Bebas-Neue/raw/master/fonts/BebasNeue-Regular.ttf"


def ensure_font():
    """Descarga Bebas Neue si no está presente."""
    os.makedirs(FONT_DIR, exist_ok=True)
    if not os.path.exists(BEBAS_PATH):
        logging.info("⬇️  Descargando Bebas Neue...")
        try:
            urllib.request.urlretrieve(BEBAS_URL, BEBAS_PATH)
            logging.info("✅ Bebas Neue descargada.")
        except Exception as e:
            logging.warning(f"⚠️  No se pudo descargar Bebas Neue: {e}")


def load_font(path, size):
    try:
        return ImageFont.truetype(path, size)
    except Exception:
        return ImageFont.load_default()


# ─── HELPERS ──────────────────────────────────────────────

def wrap_text(text, font, max_width, draw):
    """Parte el texto en líneas que entren en max_width."""
    words = text.split()
    lines = []
    current = ""
    for word in words:
        test = (current + " " + word).strip()
        w = draw.textlength(test, font=font)
        if w <= max_width:
            current = test
        else:
            if current:
                lines.append(current)
            current = word
    if current:
        lines.append(current)
    return lines


def draw_pill(draw, x, y, text, font, bg_color, text_color, border_color=None, padding_x=28, padding_h=18):
    """Dibuja un pill redondeado con texto."""
    tw = draw.textlength(text, font=font)
    w = int(tw + padding_x * 2)
    h = padding_h * 2 + int(font.size)
    r = h // 2
    draw.rounded_rectangle([x, y, x + w, y + h], radius=r, fill=bg_color,
                            outline=border_color, width=2 if border_color else 0)
    draw.text((x + padding_x, y + padding_h), text, font=font, fill=text_color)
    return w, h


def draw_building_silhouette(draw):
    """Silueta simple del Palacio Legislativo."""
    cx = SIZE // 2

    # Cuerpo principal
    draw.rectangle([cx - 300, 820, cx + 300, 1000], fill=DARK2)
    # Alas
    draw.rectangle([cx - 400, 860, cx - 300, 1000], fill=DARK1)
    draw.rectangle([cx + 300, 860, cx + 400, 1000], fill=DARK1)
    # Columnas (líneas verticales)
    for i in range(-4, 5):
        x = cx + i * 60
        draw.rectangle([x - 5, 820, x + 5, 1000], fill=DARK1)
    # Techo central
    draw.rectangle([cx - 120, 760, cx + 120, 820], fill=DARK2)
    # Cúpula
    draw.ellipse([cx - 70, 700, cx + 70, 790], fill=DARK1)
    draw.rectangle([cx - 20, 660, cx + 20, 710], fill=DARK1)
    # Banderita
    draw.rectangle([cx - 4, 630, cx, 665], fill=GOLD)
    draw.polygon([(cx, 633), (cx + 26, 645), (cx, 656)], fill=GOLD)


def draw_di_icon(draw, cx, cy, r, bebas_font):
    """Dibuja el ícono circular DI."""
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=NAVY)
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], outline=GOLD, width=max(3, r // 10))
    font_size = int(r * 1.1)
    try:
        icon_font = ImageFont.truetype(BEBAS_PATH, font_size)
    except Exception:
        icon_font = bebas_font
    # Centrar "DI"
    bbox = draw.textbbox((0, 0), "DI", font=icon_font)
    tw = bbox[2] - bbox[0]
    th = bbox[3] - bbox[1]
    draw.text((cx - tw // 2, cy - th // 2 - bbox[1]), "DI", font=icon_font, fill=GOLD)


# ─── PLANTILLAS ───────────────────────────────────────────

def render_plantilla_a(titulo_social, resumen, categoria):
    """A — Línea editorial con hook y línea dorada izquierda."""
    img = Image.new("RGB", (SIZE, SIZE), BG)
    draw = ImageDraw.Draw(img)
    draw_building_silhouette(draw)

    bebas = load_font(BEBAS_PATH, 90)
    sans_bold = load_font(BEBAS_PATH, 42)
    sans = load_font(BEBAS_PATH, 36)
    body = load_font(BEBAS_PATH, 32)
    pill_font = load_font(BEBAS_PATH, 30)

    # Línea dorada izquierda
    draw.rectangle([60, 80, 74, 750], fill=GOLD)

    # Hook principal (titulo_social)
    margin_left = 100
    max_w = SIZE - margin_left - 80
    lines = wrap_text(titulo_social, bebas, max_w, draw)
    y = 100
    for line in lines[:4]:
        color = GOLD if y == 100 else WHITE
        draw.text((margin_left, y), line, font=bebas, fill=color)
        y += 95

    # Resumen corto
    y += 20
    resumen_corto = resumen[:180] if resumen else ""
    body_lines = wrap_text(resumen_corto, body, max_w, draw)
    for line in body_lines[:3]:
        draw.text((margin_left, y), line, font=body, fill=GREY)
        y += 40

    # Pill categoría
    y += 30
    draw_pill(draw, margin_left, y, categoria.upper(), pill_font,
              NAVY, GOLD, GOLD, padding_x=24, padding_h=14)

    # Ícono DI (esquina inferior derecha)
    draw_di_icon(draw, SIZE - 100, SIZE - 100, 60, bebas)

    return img


def render_plantilla_b(titulo_social, resumen, categoria):
    """B — Dato destacado con número grande centrado."""
    img = Image.new("RGB", (SIZE, SIZE), BG)
    draw = ImageDraw.Draw(img)
    draw_building_silhouette(draw)

    bebas = load_font(BEBAS_PATH, 90)
    body = load_font(BEBAS_PATH, 36)
    pill_font = load_font(BEBAS_PATH, 30)

    # Barra dorada superior
    draw.rectangle([0, 0, SIZE, 12], fill=GOLD)

    # Número grande (titulo_social ES el dato)
    dato_font = load_font(BEBAS_PATH, 220)
    bbox = draw.textbbox((0, 0), titulo_social, font=dato_font)
    tw = bbox[2] - bbox[0]
    draw.text(((SIZE - tw) // 2, 80), titulo_social, font=dato_font, fill=GOLD)

    # Línea divisoria
    draw.rectangle([120, 360, SIZE - 120, 366], fill=DARK1)

    # Contexto del resumen
    resumen_corto = resumen[:200] if resumen else ""
    lines = wrap_text(resumen_corto, body, SIZE - 160, draw)
    y = 390
    for i, line in enumerate(lines[:4]):
        draw.text((SIZE // 2 - draw.textlength(line, font=body) // 2, y),
                  line, font=body, fill=WHITE if i == 0 else GREY)
        y += 50

    # Pill categoría centrado
    y += 20
    pill_w, pill_h = draw_pill(draw, 0, 0, categoria.upper(), pill_font,
                               NAVY, GOLD, GOLD, padding_x=24, padding_h=14)
    draw_pill(draw, (SIZE - pill_w) // 2, y, categoria.upper(), pill_font,
              NAVY, GOLD, GOLD, padding_x=24, padding_h=14)

    # Ícono DI
    draw_di_icon(draw, SIZE - 100, SIZE - 100, 60, bebas)

    return img


def render_plantilla_c(titulo_social, resumen, categoria):
    """C — Franja resumen: pill arriba + título + banda dorada inferior."""
    img = Image.new("RGB", (SIZE, SIZE), BG)
    draw = ImageDraw.Draw(img)
    draw_building_silhouette(draw)

    bebas = load_font(BEBAS_PATH, 90)
    titulo_font = load_font(BEBAS_PATH, 100)
    body = load_font(BEBAS_PATH, 36)
    pill_font = load_font(BEBAS_PATH, 30)

    # Pill categoría arriba izquierda
    draw_pill(draw, 60, 60, categoria.upper(), pill_font,
              GOLD, DARK_NAVY, None, padding_x=28, padding_h=16)

    # Título principal
    lines = wrap_text(titulo_social, titulo_font, SIZE - 120, draw)
    y = 180
    for i, line in enumerate(lines[:3]):
        color = WHITE if i == 0 else GOLD
        draw.text((60, y), line, font=titulo_font, fill=color)
        y += 110

    # Banda dorada inferior
    band_y = SIZE - 240
    draw.rectangle([0, band_y, SIZE, SIZE], fill=(*GOLD, 235))

    # Texto en la banda
    resumen_corto = resumen[:220] if resumen else ""
    band_lines = wrap_text(resumen_corto, body, SIZE - 280, draw)
    ty = band_y + 30
    for line in band_lines[:4]:
        draw.text((60, ty), line, font=body, fill=DARK_NAVY)
        ty += 48

    # Ícono DI en la banda (dark sobre dorado)
    draw_di_icon(draw, SIZE - 100, band_y + 120, 60, bebas)

    return img


# ─── MAIN ─────────────────────────────────────────────────

def get_pendientes():
    """Devuelve todos los registros con plantilla asignada pero sin imagen generada."""
    conn = get_connection()
    cursor = conn.cursor()

    resultados = []

    # Leyes
    cursor.execute("""
        SELECT 'summaries', id, titulo_social, resumen_tweet, COALESCE(categoria,'Otros')
        FROM summaries
        WHERE plantilla_ig IS NOT NULL AND titulo_social IS NOT NULL
        ORDER BY created_at DESC LIMIT 50
    """)
    resultados.extend(cursor.fetchall())

    # Proyectos
    cursor.execute("""
        SELECT 'proyectos', id, titulo_social, resumen_tweet, COALESCE(categoria,'Otros')
        FROM proyectos
        WHERE plantilla_ig IS NOT NULL AND titulo_social IS NOT NULL
        ORDER BY created_at DESC LIMIT 50
    """)
    resultados.extend(cursor.fetchall())

    # Noticias
    cursor.execute("""
        SELECT 'noticias', id, titulo_social, resumen, COALESCE(categoria,'Otros')
        FROM noticias
        WHERE plantilla_ig IS NOT NULL AND titulo_social IS NOT NULL
        ORDER BY created_at DESC LIMIT 50
    """)
    resultados.extend(cursor.fetchall())

    cursor.close()
    conn.close()
    return resultados


def get_plantilla(tabla, registro_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(f"SELECT plantilla_ig FROM {tabla} WHERE id = %s", (registro_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row[0] if row else "A"


def run():
    init_db()
    ensure_font()
    os.makedirs(OUTPUT_DIR, exist_ok=True)

    pendientes = get_pendientes()
    logging.info(f"🖼️  {len(pendientes)} imágenes a generar.")

    for tabla, registro_id, titulo_social, resumen, categoria in pendientes:
        output_path = os.path.join(OUTPUT_DIR, f"{tabla}_{registro_id}.jpg")

        # Si ya existe, saltar
        if os.path.exists(output_path):
            continue

        plantilla = get_plantilla(tabla, registro_id)
        titulo_social = titulo_social or ""
        resumen = resumen or ""
        categoria = (categoria or "Uruguay").upper()

        try:
            if plantilla == "B":
                img = render_plantilla_b(titulo_social, resumen, categoria)
            elif plantilla == "C":
                img = render_plantilla_c(titulo_social, resumen, categoria)
            else:
                img = render_plantilla_a(titulo_social, resumen, categoria)

            img.save(output_path, "JPEG", quality=92)
            logging.info(f"  ✅ {output_path}")

        except Exception as e:
            logging.error(f"  ❌ [{tabla}] id={registro_id}: {e}")

    logging.info("🏁 image_generator finalizado.")


if __name__ == "__main__":
    run()
