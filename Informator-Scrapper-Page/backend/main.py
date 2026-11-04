from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import Response
from slowapi import Limiter, _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from pydantic import BaseModel
from typing import List, Optional
import psycopg2
import psycopg2.extras
import os

app = FastAPI(title="Informator API", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://donnieinforms.com.uy"],
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

limiter = Limiter(key_func=get_remote_address)
app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)

DATABASE_URL = os.getenv("DATABASE_URL")


def get_connection():
    return psycopg2.connect(DATABASE_URL, cursor_factory=psycopg2.extras.RealDictCursor)


# ----------------------------------------
# MODELOS
# ----------------------------------------


class Ley(BaseModel):
    id: int
    titulo: Optional[str]
    resumen_tweet: str
    resumen_noticia: Optional[str]
    nota_control: Optional[str]
    url: Optional[str]
    fecha: Optional[str]
    created_at: Optional[str]
    categoria: Optional[str]
    etiquetas: Optional[List[str]]
    posted: bool


class EstadisticasCategoria(BaseModel):
    categoria: str
    cantidad: int


class EstadisticasMes(BaseModel):
    mes: str
    cantidad: int


class Estadisticas(BaseModel):
    total_leyes: int
    leyes_este_mes: int
    categoria_mas_activa: str
    por_categoria: List[EstadisticasCategoria]
    por_mes: List[EstadisticasMes]
    etiquetas_frecuentes: List[dict]


# ----------------------------------------
# HELPERS
# ----------------------------------------


def row_to_ley(row) -> dict:
    return {
        "id": row["id"],
        "titulo": row["titulo"] or f"Ley #{row['id']}",
        "resumen_tweet": row["resumen_tweet"],
        "resumen_noticia": row["resumen_noticia"],
        "url": row["url"],
        "fecha": str(row["fecha"]) if row["fecha"] else None,
        "categoria": row["categoria"] or "Otros",
        "etiquetas": row["etiquetas"] or [],
        "nota_control": row["nota_control"] or None,
        "posted": row["posted"],
        "created_at": str(row["created_at"]) if row["created_at"] else None,
    }


# ----------------------------------------
# ENDPOINTS — LEYES
# ----------------------------------------


@app.get("/")
def root():
    return {"status": "ok", "service": "Informator API"}


@app.get("/api/leyes", response_model=List[Ley])
@limiter.limit("30/minute")
def get_leyes(
    request: Request, limite: int = 20, offset: int = 0, categoria: Optional[str] = None
):
    conn = get_connection()
    cursor = conn.cursor()
    if categoria:
        cursor.execute(
            "SELECT * FROM summaries WHERE categoria = %s ORDER BY fecha DESC, id DESC LIMIT %s OFFSET %s",
            (categoria, limite, offset),
        )
    else:
        cursor.execute(
            "SELECT * FROM summaries ORDER BY fecha DESC, id DESC LIMIT %s OFFSET %s",
            (limite, offset),
        )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [row_to_ley(r) for r in rows]


@app.get("/api/leyes/recientes", response_model=List[Ley])
@limiter.limit("30/minute")
def get_leyes_recientes(request: Request, limite: int = 5):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM summaries ORDER BY id DESC LIMIT %s", (limite,))
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [row_to_ley(r) for r in rows]


@app.get("/api/leyes/{ley_id}", response_model=Ley)
@limiter.limit("30/minute")
def get_ley(request: Request, ley_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM summaries WHERE id = %s", (ley_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Ley no encontrada")
    return row_to_ley(row)


@app.get("/api/estadisticas", response_model=Estadisticas)
@limiter.limit("10/minute")
def get_estadisticas(request: Request):
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT COUNT(*) as total FROM summaries")
    total = cursor.fetchone()["total"]

    cursor.execute("""
        SELECT COUNT(*) as total FROM summaries
        WHERE EXTRACT(MONTH FROM fecha) = EXTRACT(MONTH FROM NOW())
        AND EXTRACT(YEAR FROM fecha) = EXTRACT(YEAR FROM NOW())
    """)
    este_mes = cursor.fetchone()["total"]

    cursor.execute(
        "SELECT categoria, COUNT(*) as cantidad FROM summaries WHERE categoria IS NOT NULL GROUP BY categoria ORDER BY cantidad DESC"
    )
    por_categoria = [
        {"categoria": r["categoria"], "cantidad": r["cantidad"]}
        for r in cursor.fetchall()
    ]

    categoria_mas_activa = por_categoria[0]["categoria"] if por_categoria else "N/A"

    cursor.execute("""
        SELECT TO_CHAR(fecha, 'Mon YYYY') as mes, COUNT(*) as cantidad
        FROM summaries
        WHERE fecha IS NOT NULL AND fecha >= NOW() - INTERVAL '7 months'
        GROUP BY TO_CHAR(fecha, 'Mon YYYY'), DATE_TRUNC('month', fecha)
        ORDER BY DATE_TRUNC('month', fecha)
    """)
    por_mes = [{"mes": r["mes"], "cantidad": r["cantidad"]} for r in cursor.fetchall()]

    cursor.execute("""
        SELECT etiqueta, COUNT(*) as cantidad
        FROM summaries, UNNEST(etiquetas) as etiqueta
        GROUP BY etiqueta
        ORDER BY cantidad DESC
        LIMIT 10
    """)
    etiquetas = [
        {"etiqueta": r["etiqueta"], "cantidad": r["cantidad"]}
        for r in cursor.fetchall()
    ]

    cursor.close()
    conn.close()

    return {
        "total_leyes": total,
        "leyes_este_mes": este_mes,
        "categoria_mas_activa": categoria_mas_activa,
        "por_categoria": por_categoria,
        "por_mes": por_mes,
        "etiquetas_frecuentes": etiquetas,
    }


@app.get("/api/categorias")
@limiter.limit("10/minute")
def get_categorias(request: Request):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT DISTINCT categoria FROM summaries WHERE categoria IS NOT NULL ORDER BY categoria"
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [r["categoria"] for r in rows]


# ----------------------------------------
# NEWSLETTER
# ----------------------------------------


@app.post("/api/newsletter/subscribe")
@limiter.limit("5/minute")
def subscribe(request: Request, email: str):
    import re

    if not re.match(r"[^@]+@[^@]+\.[^@]+", email):
        raise HTTPException(status_code=400, detail="Email inválido")
    conn = get_connection()
    cursor = conn.cursor()
    try:
        cursor.execute(
            """
            INSERT INTO subscribers (email, activo)
            VALUES (%s, TRUE)
            ON CONFLICT (email) DO UPDATE SET activo = TRUE
        """,
            (email.lower().strip(),),
        )
        conn.commit()
    except Exception:
        conn.rollback()
        raise HTTPException(status_code=500, detail="Error al suscribir")
    finally:
        cursor.close()
        conn.close()
    return {"ok": True, "message": "¡Suscripción exitosa!"}


@app.get("/api/newsletter/unsubscribe")
def unsubscribe(email: str):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE subscribers SET activo = FALSE WHERE email = %s",
        (email.lower().strip(),),
    )
    conn.commit()
    cursor.close()
    conn.close()
    return {"ok": True, "message": "Desuscripto correctamente"}


# ----------------------------------------
# LEGISLADORES
# ----------------------------------------


@app.get("/api/legisladores")
@limiter.limit("30/minute")
def get_legisladores(
    request: Request, camara: Optional[str] = None, partido: Optional[str] = None
):
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM legisladores WHERE activo = TRUE"
    params = []
    if camara:
        query += " AND camara = %s"
        params.append(camara)
    if partido:
        query += " AND partido ILIKE %s"
        params.append(f"%{partido}%")
    query += " ORDER BY camara, nombre"
    cursor.execute(query, params)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/legisladores/{legislador_id}")
@limiter.limit("30/minute")
def get_legislador(request: Request, legislador_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "SELECT * FROM legisladores WHERE id = %s OR parlamento_id = %s",
        (legislador_id, legislador_id),
    )
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Legislador no encontrado")
    return dict(row)


# ----------------------------------------
# PROYECTOS
# ----------------------------------------


@app.get("/api/proyectos")
@limiter.limit("30/minute")
def get_proyectos(
    request: Request, estado: Optional[str] = None, limite: int = 50, offset: int = 0
):
    conn = get_connection()
    cursor = conn.cursor()
    query = "SELECT * FROM proyectos"
    params = []
    if estado:
        query += " WHERE estado = %s"
        params.append(estado)
    query += " ORDER BY ultima_actualizacion DESC LIMIT %s OFFSET %s"
    params.extend([limite, offset])
    cursor.execute(query, params)
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/proyectos/{proyecto_id}")
@limiter.limit("30/minute")
def get_proyecto(request: Request, proyecto_id: int):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT * FROM proyectos WHERE id = %s", (proyecto_id,))
    row = cursor.fetchone()
    cursor.close()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="Proyecto no encontrado")
    return dict(row)


# ----------------------------------------
# NOTICIAS
# ----------------------------------------


@app.get("/api/noticias")
@limiter.limit("30/minute")
def get_noticias(
    request: Request, limite: int = 20, offset: int = 0, categoria: Optional[str] = None
):
    conn = get_connection()
    cursor = conn.cursor()
    if categoria:
        cursor.execute(
            "SELECT * FROM noticias WHERE categoria = %s ORDER BY created_at DESC LIMIT %s OFFSET %s",
            (categoria, limite, offset),
        )
    else:
        cursor.execute(
            "SELECT * FROM noticias ORDER BY created_at DESC LIMIT %s OFFSET %s",
            (limite, offset),
        )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [dict(r) for r in rows]


# ----------------------------------------
# ESTADÍSTICAS DE GASTO PÚBLICO
# ----------------------------------------


@app.get("/api/gasto/anios")
@limiter.limit("10/minute")
def get_anios_gasto(request: Request):
    """Devuelve los años disponibles en la tabla gasto_publico."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT DISTINCT anio FROM gasto_publico ORDER BY anio DESC")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [r["anio"] for r in rows]


@app.get("/api/gasto/presupuesto")
@limiter.limit("20/minute")
def get_presupuesto_por_organismo(request: Request, anio: int = 2025):
    """
    Devuelve crédito y ejecutado agrupado por organismo para el año dado.
    Ordenado de mayor a menor por crédito.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            organismo_nombre,
            SUM(credito)   AS credito,
            SUM(ejecutado) AS ejecutado
        FROM gasto_publico
        WHERE anio = %s
        GROUP BY organismo_nombre
        ORDER BY credito DESC
        LIMIT 30
    """,
        (anio,),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [
        {
            "organismo": r["organismo_nombre"],
            "credito": r["credito"],
            "ejecutado": r["ejecutado"],
            "pct_ejecucion": (
                round(r["ejecutado"] / r["credito"] * 100, 1) if r["credito"] else 0
            ),
        }
        for r in rows
    ]


@app.get("/api/gasto/areas")
@limiter.limit("20/minute")
def get_gasto_por_area(request: Request, anio: int = 2025):
    """
    Devuelve crédito y ejecutado agrupado por área programática.
    Útil para el gráfico de distribución (donut/torta).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            ap_nombre,
            SUM(credito)   AS credito,
            SUM(ejecutado) AS ejecutado
        FROM gasto_publico
        WHERE anio = %s AND ap_nombre IS NOT NULL AND ap_nombre != ''
        GROUP BY ap_nombre
        ORDER BY credito DESC
        LIMIT 20
    """,
        (anio,),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    total_credito = sum(r["credito"] for r in rows) or 1
    return [
        {
            "area": r["ap_nombre"],
            "credito": r["credito"],
            "ejecutado": r["ejecutado"],
            "pct_del_total": round(r["credito"] / total_credito * 100, 1),
        }
        for r in rows
    ]


@app.get("/api/gasto/compras/directas")
@limiter.limit("20/minute")
def get_compras_directas(request: Request, anio: int = 2025, limite: int = 15):
    """
    Ranking de organismos por monto total de compras directas (sin licitación).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            organismo,
            COUNT(*)        AS cantidad,
            SUM(monto)      AS monto_total
        FROM compras_estado
        WHERE anio = %s AND tipo = 'Compra Directa'
        GROUP BY organismo
        ORDER BY monto_total DESC
        LIMIT %s
    """,
        (anio, limite),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [
        {
            "organismo": r["organismo"],
            "cantidad": r["cantidad"],
            "monto_total": r["monto_total"],
        }
        for r in rows
    ]


@app.get("/api/gasto/compras/proveedores")
@limiter.limit("20/minute")
def get_top_proveedores(request: Request, anio: int = 2025, limite: int = 15):
    """
    Ranking de empresas que más facturaron al Estado en el año dado.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            c.proveedor_nombre,
            c.proveedor_rut,
            COUNT(*)        AS contratos,
            SUM(c.monto)    AS monto_total,
            p.departamento  AS departamento_proveedor
        FROM compras_estado c
        LEFT JOIN proveedores_estado p ON c.proveedor_rut = p.rut
        WHERE c.anio = %s AND c.proveedor_nombre IS NOT NULL AND c.proveedor_nombre != ''
        GROUP BY c.proveedor_nombre, c.proveedor_rut, p.departamento
        ORDER BY monto_total DESC
        LIMIT %s
    """,
        (anio, limite),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [
        {
            "proveedor": r["proveedor_nombre"],
            "rut": r["proveedor_rut"],
            "contratos": r["contratos"],
            "monto_total": r["monto_total"],
            "departamento": r["departamento_proveedor"],
        }
        for r in rows
    ]


@app.get("/api/gasto/compras/tipo")
@limiter.limit("20/minute")
def get_compras_por_tipo(request: Request, anio: int = 2025):
    """
    Monto total por tipo de contratación (Compra Directa, Licitación Abreviada, Licitación Pública).
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            tipo,
            COUNT(*)    AS cantidad,
            SUM(monto)  AS monto_total
        FROM compras_estado
        WHERE anio = %s
        GROUP BY tipo
        ORDER BY monto_total DESC
    """,
        (anio,),
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [dict(r) for r in rows]


@app.get("/api/gasto/intendencias")
@limiter.limit("20/minute")
def get_egresos_intendencias(request: Request, anio: int = 2022):
    """
    Gasto ejecutado total por departamento para el año dado.
    """
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT
            departamento,
            SUM(gasto_ejecutado) AS gasto_ejecutado,
            SUM(gasto_pagado)    AS gasto_pagado,
            SUM(credito_anual)   AS credito_anual
        FROM egresos_departamentos
        WHERE anio = %s
        GROUP BY departamento
        ORDER BY gasto_ejecutado DESC
    """,
        (anio,),
    )
    rows = cursor.fetchall()

    # Años disponibles
    cursor.execute("SELECT DISTINCT anio FROM egresos_departamentos ORDER BY anio DESC")
    anios = [r["anio"] for r in cursor.fetchall()]

    cursor.close()
    conn.close()
    return {
        "anio": anio,
        "anios_disponibles": anios,
        "departamentos": [
            {
                "departamento": r["departamento"],
                "gasto_ejecutado": r["gasto_ejecutado"],
                "gasto_pagado": r["gasto_pagado"],
                "credito_anual": r["credito_anual"],
            }
            for r in rows
        ],
    }


# ----------------------------------------
# SITEMAP + ROBOTS
# ----------------------------------------

SITE_URL = os.getenv("SITE_URL", "https://donnieinforms.com.uy")

STATIC_ROUTES = [
    {"loc": "/", "priority": "1.0", "changefreq": "daily"},
    {"loc": "/leyes", "priority": "0.9", "changefreq": "daily"},
    {"loc": "/legisladores", "priority": "0.7", "changefreq": "weekly"},
    {"loc": "/proyectos", "priority": "0.8", "changefreq": "daily"},
    {"loc": "/noticias", "priority": "0.8", "changefreq": "daily"},
    {"loc": "/estadisticas", "priority": "0.7", "changefreq": "weekly"},
    {"loc": "/watch", "priority": "0.5", "changefreq": "weekly"},
    {"loc": "/sobre-nosotros", "priority": "0.4", "changefreq": "monthly"},
    {"loc": "/contacto", "priority": "0.4", "changefreq": "monthly"},
    {"loc": "/privacidad", "priority": "0.3", "changefreq": "monthly"},
]


@app.get("/sitemap.xml", include_in_schema=False)
def sitemap():
    conn = get_connection()
    cursor = conn.cursor()

    urls = []

    for route in STATIC_ROUTES:
        urls.append(f"""  <url>
    <loc>{SITE_URL}{route['loc']}</loc>
    <changefreq>{route['changefreq']}</changefreq>
    <priority>{route['priority']}</priority>
  </url>""")

    cursor.execute("SELECT id, created_at FROM summaries ORDER BY id DESC")
    for row in cursor.fetchall():
        lastmod = str(row["created_at"])[:10] if row["created_at"] else ""
        lastmod_tag = f"\n    <lastmod>{lastmod}</lastmod>" if lastmod else ""
        urls.append(f"""  <url>
    <loc>{SITE_URL}/ley/{row['id']}</loc>{lastmod_tag}
    <changefreq>monthly</changefreq>
    <priority>0.8</priority>
  </url>""")

    cursor.execute("SELECT id, ultima_actualizacion FROM proyectos ORDER BY id DESC")
    for row in cursor.fetchall():
        lastmod = (
            str(row["ultima_actualizacion"])[:10] if row["ultima_actualizacion"] else ""
        )
        lastmod_tag = f"\n    <lastmod>{lastmod}</lastmod>" if lastmod else ""
        urls.append(f"""  <url>
    <loc>{SITE_URL}/proyecto/{row['id']}</loc>{lastmod_tag}
    <changefreq>weekly</changefreq>
    <priority>0.7</priority>
  </url>""")

    cursor.execute("SELECT id FROM legisladores WHERE activo = TRUE ORDER BY id")
    for row in cursor.fetchall():
        urls.append(f"""  <url>
    <loc>{SITE_URL}/legislador/{row['id']}</loc>
    <changefreq>monthly</changefreq>
    <priority>0.6</priority>
  </url>""")

    cursor.close()
    conn.close()

    xml = '<?xml version="1.0" encoding="UTF-8"?>\n'
    xml += '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
    xml += "\n".join(urls)
    xml += "\n</urlset>"

    return Response(content=xml, media_type="application/xml")


@app.get("/robots.txt", include_in_schema=False)
def robots():
    content = f"""User-agent: *
Allow: /

Sitemap: {SITE_URL}/sitemap.xml
"""
    return Response(content=content, media_type="text/plain")
