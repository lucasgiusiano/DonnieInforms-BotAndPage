import os
import psycopg2
import psycopg2.extras
from datetime import datetime

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    if not DATABASE_URL:
        raise EnvironmentError("DATABASE_URL no está configurada.")
    return psycopg2.connect(DATABASE_URL)


def init_db():
    """Inicializa todas las tablas de la base de datos."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("""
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
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS processed_files (
            filename     TEXT PRIMARY KEY,
            processed_at TIMESTAMP NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS monthly_stats (
            year       INTEGER,
            month      INTEGER,
            posts_made INTEGER DEFAULT 0,
            PRIMARY KEY (year, month)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS downloaded_urls (
            url           TEXT PRIMARY KEY,
            downloaded_at TIMESTAMP NOT NULL
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS subscribers (
            email      TEXT PRIMARY KEY,
            activo     BOOLEAN DEFAULT TRUE,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS legisladores (
            id            SERIAL PRIMARY KEY,
            parlamento_id INTEGER UNIQUE,
            nombre        TEXT NOT NULL UNIQUE,
            partido       TEXT,
            camara        TEXT,
            departamento  TEXT,
            foto_url      TEXT,
            perfil_url    TEXT,
            activo        BOOLEAN DEFAULT TRUE,
            created_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at    TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proyectos (
            id                   SERIAL PRIMARY KEY,
            asunto_id            TEXT,
            titulo               TEXT NOT NULL,
            estado               TEXT DEFAULT 'Ingresado',
            camara_origen        TEXT,
            fecha_ingreso        DATE,
            url_parlamento       TEXT UNIQUE NOT NULL,
            resumen_tweet        TEXT,
            resumen_largo        TEXT,
            iniciantes           TEXT,
            publicado            BOOLEAN DEFAULT FALSE,
            ultima_actualizacion TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_at           TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    for col, definition in [
        ("resumen_tweet", "TEXT"),
        ("resumen_largo",  "TEXT"),
        ("iniciantes",     "TEXT"),
        ("publicado",      "BOOLEAN DEFAULT FALSE"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE proyectos ADD COLUMN IF NOT EXISTS {col} {definition}")
        except Exception:
            pass

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS noticias (
            id           SERIAL PRIMARY KEY,
            titulo       TEXT NOT NULL,
            resumen      TEXT,
            url_original TEXT UNIQUE NOT NULL,
            fecha        DATE,
            categoria    TEXT DEFAULT 'Otros',
            relevancia   TEXT DEFAULT 'media',
            publicado    BOOLEAN DEFAULT FALSE,
            created_at   TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    try:
        cursor.execute("ALTER TABLE noticias ADD COLUMN IF NOT EXISTS publicado BOOLEAN DEFAULT FALSE")
    except Exception:
        pass

    for tabla in ["summaries", "proyectos", "noticias"]:
        for col, definition in [
            ("titulo_social", "TEXT"),
            ("plantilla_ig",  "CHAR(1)"),
            ("posted_ig",     "BOOLEAN DEFAULT FALSE"),
            ("posted_fb",     "BOOLEAN DEFAULT FALSE"),
        ]:
            try:
                cursor.execute(f"ALTER TABLE {tabla} ADD COLUMN IF NOT EXISTS {col} {definition}")
            except Exception:
                pass

    # ── NUEVAS TABLAS: Estadísticas de gasto público ──────────────

    # Presupuesto nacional (OPP) — crédito y ejecución por organismo/área
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS gasto_publico (
            id                  SERIAL PRIMARY KEY,
            anio                INTEGER NOT NULL,
            organismo_codigo    TEXT,
            organismo_nombre    TEXT NOT NULL,
            ap_nombre           TEXT,
            tipo_gasto_nombre   TEXT,
            grupo_nombre        TEXT,
            fuente_financ_nombre TEXT,
            credito             BIGINT DEFAULT 0,
            ejecutado           BIGINT DEFAULT 0,
            updated_at          TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            UNIQUE (anio, organismo_codigo, ap_nombre, grupo_nombre, fuente_financ_nombre)
        )
    """)

    # Compras del Estado (ARCE OCDS) — adjudicaciones
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS compras_estado (
            id              SERIAL PRIMARY KEY,
            ocid            TEXT UNIQUE NOT NULL,
            anio            INTEGER NOT NULL,
            tipo            TEXT NOT NULL,
            metodo_raw      TEXT DEFAULT '',
            organismo       TEXT,
            proveedor_rut   TEXT,
            proveedor_nombre TEXT,
            monto           BIGINT DEFAULT 0,
            moneda          TEXT DEFAULT 'UYU',
            descripcion     TEXT,
            fecha_adjudicacion DATE,
            created_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Migración: columnas nuevas si la tabla ya existía sin ellas
    for col, definition in [
        ("moneda",     "TEXT DEFAULT 'UYU'"),
        ("metodo_raw", "TEXT DEFAULT ''"),
    ]:
        try:
            cursor.execute(f"ALTER TABLE compras_estado ADD COLUMN IF NOT EXISTS {col} {definition}")
        except Exception:
            pass

    # Proveedores del Estado (ARCE RUPE)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS proveedores_estado (
            rut             TEXT PRIMARY KEY,
            nombre          TEXT NOT NULL,
            domicilio       TEXT,
            localidad       TEXT,
            departamento    TEXT,
            estado          TEXT,
            pais            TEXT DEFAULT 'URUGUAY',
            updated_at      TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Egresos de gobiernos departamentales (OPP)
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS egresos_departamentos (
            id                  SERIAL PRIMARY KEY,
            anio                INTEGER NOT NULL,
            cod_departamento    INTEGER,
            departamento        TEXT NOT NULL,
            programa            TEXT,
            grupo               TEXT,
            gasto_ejecutado     BIGINT DEFAULT 0,
            gasto_pagado        BIGINT DEFAULT 0,
            credito_anual       BIGINT DEFAULT 0,
            UNIQUE (anio, cod_departamento, programa, grupo)
        )
    """)

    conn.commit()
    cursor.close()
    conn.close()
    print("[database] init_db() completado.")


# ── SUMMARIES ─────────────────────────────────────────────────────


def insert_summary(titulo, resumen_tweet, resumen_noticia=None, nota_control=None,
                   url=None, fecha=None, categoria=None, etiquetas=None):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO summaries (titulo, resumen_tweet, resumen_noticia, nota_control, url, fecha, categoria, etiquetas, posted)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, FALSE)
    """, (titulo, resumen_tweet, resumen_noticia, nota_control or None,
          url, fecha, categoria, etiquetas or []))
    conn.commit()
    cursor.close()
    conn.close()


def get_pending_summaries():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT id, resumen_tweet, url FROM summaries WHERE posted = FALSE")
    results = cursor.fetchall()
    cursor.close()
    conn.close()
    return results


def mark_as_posted(summary_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("UPDATE summaries SET posted = TRUE WHERE id = %s", (summary_id,))
    conn.commit()
    cursor.close()
    conn.close()


# ── PENDIENTES (para digest de mail / panel manual) ───────────────


def contar_pendientes():
    """Cuenta cuántos ítems quedaron sin publicar en las tres tablas de contenido."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) FROM summaries WHERE posted = FALSE")
    leyes = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM proyectos WHERE publicado = FALSE AND resumen_tweet IS NOT NULL"
    )
    proyectos = cursor.fetchone()[0]

    cursor.execute(
        "SELECT COUNT(*) FROM noticias WHERE (publicado = FALSE OR publicado IS NULL) AND resumen IS NOT NULL"
    )
    noticias = cursor.fetchone()[0]

    cursor.close()
    conn.close()
    return {"leyes": leyes, "proyectos": proyectos, "noticias": noticias}


# ── PROCESSED FILES ───────────────────────────────────────────────


def is_file_processed(filename):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT 1 FROM processed_files WHERE filename = %s", (filename,))
    result = cursor.fetchone()
    cursor.close()
    conn.close()
    return result is not None


def mark_file_as_processed(filename):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO processed_files (filename, processed_at) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (filename, datetime.now()),
    )
    conn.commit()
    cursor.close()
    conn.close()


# ── MONTHLY STATS ─────────────────────────────────────────────────


def init_monthly_stats():
    init_db()


def get_posts_made_this_month():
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
    now = datetime.now()
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO monthly_stats (year, month, posts_made)
        VALUES (%s, %s, %s)
        ON CONFLICT (year, month)
        DO UPDATE SET posts_made = monthly_stats.posts_made + %s
    """, (now.year, now.month, count, count))
    conn.commit()
    cursor.close()
    conn.close()


# ── DOWNLOADED URLS ───────────────────────────────────────────────


def get_new_urls(urls):
    if not urls:
        return []
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT url FROM downloaded_urls WHERE url = ANY(%s)", (urls,))
    ya_descargadas = {row[0] for row in cursor.fetchall()}
    cursor.close()
    conn.close()
    return [u for u in urls if u not in ya_descargadas]


def save_downloaded_url(url):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "INSERT INTO downloaded_urls (url, downloaded_at) VALUES (%s, %s) ON CONFLICT DO NOTHING",
        (url, datetime.now()),
    )
    conn.commit()
    cursor.close()
    conn.close()


# ── GASTO PÚBLICO ─────────────────────────────────────────────────


def upsert_gasto_publico(filas):
    """
    Recibe lista de dicts con keys:
    anio, organismo_codigo, organismo_nombre, ap_nombre,
    tipo_gasto_nombre, grupo_nombre, fuente_financ_nombre, credito, ejecutado
    """
    if not filas:
        return
    conn = get_connection()
    cursor = conn.cursor()
    for f in filas:
        cursor.execute("""
            INSERT INTO gasto_publico
                (anio, organismo_codigo, organismo_nombre, ap_nombre,
                 tipo_gasto_nombre, grupo_nombre, fuente_financ_nombre, credito, ejecutado, updated_at)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, NOW())
            ON CONFLICT (anio, organismo_codigo, ap_nombre, grupo_nombre, fuente_financ_nombre)
            DO UPDATE SET
                credito   = EXCLUDED.credito,
                ejecutado = EXCLUDED.ejecutado,
                updated_at = NOW()
        """, (
            f["anio"], f["organismo_codigo"], f["organismo_nombre"],
            f["ap_nombre"], f["tipo_gasto_nombre"], f["grupo_nombre"],
            f["fuente_financ_nombre"], f["credito"], f["ejecutado"],
        ))
    conn.commit()
    cursor.close()
    conn.close()


def get_anios_gasto_disponibles():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT anio FROM gasto_publico ORDER BY anio DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [r[0] for r in rows]


# ── COMPRAS ESTADO ────────────────────────────────────────────────


def upsert_compra(ocid, anio, tipo, organismo, proveedor_rut, proveedor_nombre,
                  monto, descripcion, fecha_adjudicacion):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO compras_estado
            (ocid, anio, tipo, organismo, proveedor_rut, proveedor_nombre,
             monto, descripcion, fecha_adjudicacion)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (ocid) DO UPDATE SET
            monto             = EXCLUDED.monto,
            proveedor_nombre  = EXCLUDED.proveedor_nombre,
            fecha_adjudicacion = EXCLUDED.fecha_adjudicacion
    """, (ocid, anio, tipo, organismo, proveedor_rut, proveedor_nombre,
          monto, descripcion, fecha_adjudicacion))
    conn.commit()
    cursor.close()
    conn.close()


# ── PROVEEDORES (RUPE) ────────────────────────────────────────────


def upsert_proveedor(rut, nombre, domicilio, localidad, departamento, estado, pais="URUGUAY"):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO proveedores_estado (rut, nombre, domicilio, localidad, departamento, estado, pais, updated_at)
        VALUES (%s, %s, %s, %s, %s, %s, %s, NOW())
        ON CONFLICT (rut) DO UPDATE SET
            nombre       = EXCLUDED.nombre,
            domicilio    = EXCLUDED.domicilio,
            localidad    = EXCLUDED.localidad,
            departamento = EXCLUDED.departamento,
            estado       = EXCLUDED.estado,
            updated_at   = NOW()
    """, (rut, nombre, domicilio, localidad, departamento, estado, pais))
    conn.commit()
    cursor.close()
    conn.close()


def upsert_proveedores_bulk(proveedores):
    """Upsert masivo de lista de dicts con keys: rut, nombre, domicilio, localidad, departamento, estado, pais"""
    if not proveedores:
        return
    conn = get_connection()
    cursor = conn.cursor()
    psycopg2.extras.execute_batch(cursor, """
        INSERT INTO proveedores_estado (rut, nombre, domicilio, localidad, departamento, estado, pais, updated_at)
        VALUES (%(rut)s, %(nombre)s, %(domicilio)s, %(localidad)s, %(departamento)s, %(estado)s, %(pais)s, NOW())
        ON CONFLICT (rut) DO UPDATE SET
            nombre       = EXCLUDED.nombre,
            domicilio    = EXCLUDED.domicilio,
            localidad    = EXCLUDED.localidad,
            departamento = EXCLUDED.departamento,
            estado       = EXCLUDED.estado,
            updated_at   = NOW()
    """, proveedores, page_size=500)
    conn.commit()
    cursor.close()
    conn.close()


# ── EGRESOS DEPARTAMENTOS ─────────────────────────────────────────


def upsert_egreso_departamento(anio, cod_departamento, departamento, programa, grupo,
                                gasto_ejecutado, gasto_pagado, credito_anual):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO egresos_departamentos
            (anio, cod_departamento, departamento, programa, grupo,
             gasto_ejecutado, gasto_pagado, credito_anual)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (anio, cod_departamento, programa, grupo)
        DO UPDATE SET
            gasto_ejecutado = EXCLUDED.gasto_ejecutado,
            gasto_pagado    = EXCLUDED.gasto_pagado,
            credito_anual   = EXCLUDED.credito_anual
    """, (anio, cod_departamento, departamento, programa, grupo,
          gasto_ejecutado, gasto_pagado, credito_anual))
    conn.commit()
    cursor.close()
    conn.close()


def upsert_egresos_bulk(egresos):
    """Upsert masivo de lista de dicts."""
    if not egresos:
        return
    conn = get_connection()
    cursor = conn.cursor()
    psycopg2.extras.execute_batch(cursor, """
        INSERT INTO egresos_departamentos
            (anio, cod_departamento, departamento, programa, grupo,
             gasto_ejecutado, gasto_pagado, credito_anual)
        VALUES (%(anio)s, %(cod_departamento)s, %(departamento)s, %(programa)s, %(grupo)s,
                %(gasto_ejecutado)s, %(gasto_pagado)s, %(credito_anual)s)
        ON CONFLICT (anio, cod_departamento, programa, grupo)
        DO UPDATE SET
            gasto_ejecutado = EXCLUDED.gasto_ejecutado,
            gasto_pagado    = EXCLUDED.gasto_pagado,
            credito_anual   = EXCLUDED.credito_anual
    """, egresos, page_size=500)
    conn.commit()
    cursor.close()
    conn.close()
