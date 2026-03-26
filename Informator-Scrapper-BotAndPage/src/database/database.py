import os
import psycopg2
import psycopg2.extras
from datetime import datetime

# La URL de conexión viene de variable de entorno en producción
# Formato: postgresql://usuario:password@host:5432/informator_db
DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    """Devuelve una conexión a PostgreSQL."""
    if not DATABASE_URL:
        raise EnvironmentError("DATABASE_URL no está configurada.")
    return psycopg2.connect(DATABASE_URL)


def init_db():
    """Inicializa todas las tablas de la base de datos."""
    conn = get_connection()
    cursor = conn.cursor()

    # Tabla principal con todos los campos para la web
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS summaries (
            id              SERIAL PRIMARY KEY,
            titulo          TEXT,
            resumen_tweet   TEXT NOT NULL,
            resumen_noticia TEXT,
            nota_control    TEXT,
            url             TEXT,
            fecha           DATE,
            categoria       TEXT,
            etiquetas       TEXT[],
            posted          BOOLEAN DEFAULT FALSE,
            created_at  TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """
    )

    # Tabla para evitar reprocesar archivos ya resumidos
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS processed_files (
            filename     TEXT PRIMARY KEY,
            processed_at TIMESTAMP NOT NULL
        )
    """
    )

    # Tabla de control mensual de publicaciones
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS monthly_stats (
            year       INTEGER,
            month      INTEGER,
            posts_made INTEGER DEFAULT 0,
            PRIMARY KEY (year, month)
        )
    """
    )

    # Tabla para registrar URLs ya descargadas (reemplaza el CSV)
    cursor.execute(
        """
        CREATE TABLE IF NOT EXISTS downloaded_urls (
            url           TEXT PRIMARY KEY,
            downloaded_at TIMESTAMP NOT NULL
        )
    """
    )

    conn.commit()
    cursor.close()
    conn.close()


# -----------------------------
# SUMMARIES
# -----------------------------


def insert_summary(
    titulo,
    resumen_tweet,
    resumen_noticia=None,
    nota_control=None,
    url=None,
    fecha=None,
    categoria=None,
    etiquetas=None,
):
    """Inserta un resumen completo con todos los campos."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO summaries (titulo, resumen_tweet, resumen_noticia, nota_control, url, fecha, categoria, etiquetas, posted)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, FALSE)
        """,
        (
            titulo,
            resumen_tweet,
            resumen_noticia,
            nota_control or None,
            url,
            fecha,
            categoria,
            etiquetas or [],
        ),
    )
    conn.commit()
    cursor.close()
    conn.close()


def get_pending_summaries():
    """Devuelve los resúmenes pendientes de publicar."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, resumen_tweet, url FROM summaries WHERE posted = FALSE")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def mark_as_posted(summary_id):
    """Marca un resumen como publicado."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE summaries SET posted = TRUE WHERE id = %s", (summary_id,))
    conn.commit()
    cursor.close()
    conn.close()


# -----------------------------
# PROCESSED FILES
# -----------------------------


def is_file_processed(filename):
    """Devuelve True si el archivo ya fue resumido."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM processed_files WHERE filename = %s", (filename,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None


def mark_file_as_processed(filename):
    """Registra el archivo para no volver a procesarlo."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO processed_files (filename, processed_at) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (filename, datetime.now()),
    )
    conn.commit()
    cursor.close()
    conn.close()


# -----------------------------
# MONTHLY STATS
# -----------------------------


def init_monthly_stats():
    init_db()


def get_posts_made_this_month():
    """Devuelve cuántos posts se hicieron este mes."""
    now = datetime.now()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT posts_made FROM monthly_stats WHERE year = %s AND month = %s",
        (now.year, now.month),
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    return row[0] if row else 0


def increment_posts_made(count=1):
    """Incrementa el contador de publicaciones de este mes."""
    now = datetime.now()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        INSERT INTO monthly_stats (year, month, posts_made)
        VALUES (%s, %s, %s)
        ON CONFLICT (year, month)
        DO UPDATE SET posts_made = monthly_stats.posts_made + %s
        """,
        (now.year, now.month, count, count),
    )
    conn.commit()
    cursor.close()
    conn.close()


# -----------------------------
# DOWNLOADED URLS
# -----------------------------


def get_new_urls(urls):
    """
    Recibe la lista de URLs del Parlamento (~50) y devuelve
    solo las que NO están en la DB. La comparación la hace
    PostgreSQL, no Python, así escala sin importar el tamaño
    de la tabla downloaded_urls.
    """
    if not urls:
        return []
    conn = get_connection()
    cursor = conn.cursor()
    # ANY(%s) le pasa el array a PG y filtra en el servidor
    cursor.execute("SELECT url FROM downloaded_urls WHERE url = ANY(%s)", (urls,))
    ya_descargadas = {row[0] for row in cursor.fetchall()}
    cursor.close()
    conn.close()
    return [u for u in urls if u not in ya_descargadas]


def save_downloaded_url(url):
    """Registra una URL como descargada."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO downloaded_urls (url, downloaded_at) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (url, datetime.now()),
    )
    conn.commit()
    cursor.close()
    conn.close()
