from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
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
    allow_origins=["https://donnieinforms.lucasgiusiano.uy"],
    allow_methods=["GET"],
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
# ENDPOINTS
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
            "SELECT * FROM summaries WHERE categoria = %s ORDER BY id DESC LIMIT %s OFFSET %s",
            (categoria, limite, offset),
        )
    else:
        cursor.execute(
            "SELECT * FROM summaries ORDER BY id DESC LIMIT %s OFFSET %s",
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

    # Total
    cursor.execute("SELECT COUNT(*) as total FROM summaries")
    total = cursor.fetchone()["total"]

    # Este mes
    cursor.execute(
        """
        SELECT COUNT(*) as total FROM summaries
        WHERE EXTRACT(MONTH FROM created_at) = EXTRACT(MONTH FROM NOW())
        AND EXTRACT(YEAR FROM created_at) = EXTRACT(YEAR FROM NOW())
        """
    )
    este_mes = cursor.fetchone()["total"]

    # Por categoría
    cursor.execute(
        "SELECT categoria, COUNT(*) as cantidad FROM summaries WHERE categoria IS NOT NULL GROUP BY categoria ORDER BY cantidad DESC"
    )
    por_categoria = [
        {"categoria": r["categoria"], "cantidad": r["cantidad"]}
        for r in cursor.fetchall()
    ]

    # Categoría más activa
    categoria_mas_activa = por_categoria[0]["categoria"] if por_categoria else "N/A"

    # Por mes (últimos 7 meses)
    cursor.execute(
        """
        SELECT TO_CHAR(created_at, 'Mon YYYY') as mes, COUNT(*) as cantidad
        FROM summaries
        WHERE created_at IS NOT NULL AND created_at >= NOW() - INTERVAL '7 months'
        GROUP BY TO_CHAR(created_at, 'Mon YYYY'), DATE_TRUNC('month', created_at)
        ORDER BY DATE_TRUNC('month', created_at)
        """
    )
    por_mes = [{"mes": r["mes"], "cantidad": r["cantidad"]} for r in cursor.fetchall()]

    # Etiquetas frecuentes
    cursor.execute(
        """
        SELECT etiqueta, COUNT(*) as cantidad
        FROM summaries, UNNEST(etiquetas) as etiqueta
        GROUP BY etiqueta
        ORDER BY cantidad DESC
        LIMIT 10
        """
    )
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
