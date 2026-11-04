"""
x_bot.py — Bot de X (Twitter) para DonnieInforms.

Publica en rotación:
  1. Leyes aprobadas (tabla summaries)
  2. Proyectos en trámite con resumen (tabla proyectos)
  3. Noticias del parlamento (tabla noticias)

Límite: 500 posts/mes. Corre diariamente a las 12PM.
"""

import logging
import yaml
import os
import smtplib
from email.mime.text import MIMEText
from time import sleep
from random import uniform
from tweepy import Client, TweepyException
from dotenv import load_dotenv

import sys
PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)

from database.database import (
    get_pending_summaries,
    mark_as_posted,
    init_db,
    init_monthly_stats,
    get_posts_made_this_month,
    increment_posts_made,
    get_connection,
    contar_pendientes,
)

SITE_URL = os.getenv("SITE_URL", "https://donnieinforms.com.uy")
PANEL_URL = os.getenv("PANEL_URL", "https://panel.donnieinforms.com.uy")
MAX_MONTHLY_POSTS = 500

# Si es "false", el bot no intenta publicar vía API — deja todo pendiente
# (posted=FALSE / publicado=FALSE, que ya es el estado por defecto) para
# publicar manualmente desde el panel. Volver a "true" reactiva la API.
X_API_ENABLED = os.getenv("X_API_ENABLED", "true").lower() == "true"


def _cuerpo_pendientes(pendientes):
    return (
        f"Leyes: {pendientes['leyes']}\n"
        f"Proyectos: {pendientes['proyectos']}\n"
        f"Noticias: {pendientes['noticias']}\n\n"
        f"Publicalos desde el panel:\n{PANEL_URL}"
    )


# ─── ALERTA DE EMAIL ──────────────────────────────────────

class SaldoAgotadoError(Exception):
    pass


def enviar_alerta_email(asunto, cuerpo):
    """Manda un email de alerta via Gmail SMTP."""
    gmail_user = os.getenv("GMAIL_USER")
    gmail_password = os.getenv("GMAIL_APP_PASSWORD")

    if not gmail_user or not gmail_password:
        logging.warning("⚠️ GMAIL_USER o GMAIL_APP_PASSWORD no configurados. No se puede enviar alerta.")
        return

    try:
        msg = MIMEText(cuerpo, "plain", "utf-8")
        msg["Subject"] = asunto
        msg["From"] = gmail_user
        msg["To"] = gmail_user

        with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
            server.login(gmail_user, gmail_password)
            server.sendmail(gmail_user, gmail_user, msg.as_string())

        logging.info(f"📧 Alerta enviada a {gmail_user}")
    except Exception as e:
        logging.error(f"❌ Error enviando alerta email: {e}")


# ─── CONFIG ───────────────────────────────────────────────

def load_config():
    env_cfg = {
        "twitter": {
            "api_key":            os.getenv("API_KEY"),
            "api_secret":         os.getenv("API_SECRET"),
            "access_token":       os.getenv("ACCESS_TOKEN"),
            "access_token_secret":os.getenv("ACCESS_TOKEN_SECRET"),
            "bearer_token":       os.getenv("BEARER_TOKEN"),
            "sandbox":            os.getenv("SANDBOX", "false").lower() == "true",
        }
    }
    if all(v for k, v in env_cfg["twitter"].items() if k != "sandbox"):
        logging.info("🌍 Usando credenciales desde variables de entorno.")
        return env_cfg

    paths_to_try = [
        os.path.join(PROJECT_ROOT, "config", "config.yaml"),
        os.path.join(PROJECT_ROOT, "src", "bot", "config.yaml"),
    ]
    for config_path in paths_to_try:
        if os.path.exists(config_path):
            with open(config_path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
    raise FileNotFoundError(f"No se encontró config.yaml en: {paths_to_try}")


def get_twitter_client(cfg):
    return Client(
        bearer_token=cfg["twitter"].get("bearer_token"),
        consumer_key=cfg["twitter"]["api_key"],
        consumer_secret=cfg["twitter"]["api_secret"],
        access_token=cfg["twitter"]["access_token"],
        access_token_secret=cfg["twitter"]["access_token_secret"],
        wait_on_rate_limit=True,
    )


def post_to_x(client, texto, sandbox=False):
    """Publica un tweet. Retorna True si tuvo éxito.
    Lanza SaldoAgotadoError si la cuenta no tiene créditos (402/403 spend cap)."""
    if len(texto) > 280:
        texto = texto[:277] + "..."

    if sandbox:
        logging.info(f"[SANDBOX] Tweet simulado ({len(texto)} chars):\n{texto}")
        return True
    try:
        response = client.create_tweet(text=texto, user_auth=True)
        logging.info(f"✅ Publicado. Tweet ID: {response.data['id']}")
        return True
    except TweepyException as e:
        error_str = str(e)
        logging.error(f"❌ Error al publicar: {e}")

        if "402" in error_str or ("403" in error_str and "spend cap" in error_str):
            raise SaldoAgotadoError(error_str)

        if "429" in error_str:
            logging.warning("⚠️ Rate limit. Esperando 15 minutos...")
            sleep(60 * 15)

        return False


# ─── LEYES ────────────────────────────────────────────────

def publicar_leyes(client, sandbox, posts_made):
    summaries = get_pending_summaries()
    logging.info(f"📋 {len(summaries)} leyes pendientes.")

    for summary_id, text, url in summaries:
        if posts_made >= MAX_MONTHLY_POSTS:
            break
        link = f"{SITE_URL}/ley/{summary_id}"
        tweet = f"{text}\n\n{link}"
        success = post_to_x(client, tweet, sandbox)
        if success:
            mark_as_posted(summary_id)
            increment_posts_made()
            posts_made += 1
            sleep(uniform(3, 7))

    return posts_made


# ─── PROYECTOS ────────────────────────────────────────────

def get_proyectos_pendientes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, titulo, resumen_tweet, url_parlamento
        FROM proyectos
        WHERE publicado = FALSE
          AND resumen_tweet IS NOT NULL
        ORDER BY created_at DESC
        LIMIT 3
        """
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def marcar_proyecto_publicado(proyecto_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE proyectos SET publicado = TRUE WHERE id = %s", (proyecto_id,)
    )
    conn.commit()
    cursor.close()
    conn.close()


def publicar_proyectos(client, sandbox, posts_made):
    proyectos = get_proyectos_pendientes()
    logging.info(f"📋 {len(proyectos)} proyectos pendientes.")

    for proyecto_id, titulo, resumen_tweet, url_parlamento in proyectos:
        if posts_made >= MAX_MONTHLY_POSTS:
            break

        link = f"{SITE_URL}/proyecto/{proyecto_id}"
        tweet = f"📋 PROYECTO EN TRÁMITE\n\n{resumen_tweet}\n\n{link}"

        success = post_to_x(client, tweet, sandbox)
        if success:
            marcar_proyecto_publicado(proyecto_id)
            increment_posts_made()
            posts_made += 1
            sleep(uniform(3, 7))

    return posts_made


# ─── NOTICIAS ─────────────────────────────────────────────

def get_noticias_pendientes():
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, titulo, resumen, url_original
        FROM noticias
        WHERE (publicado = FALSE OR publicado IS NULL)
          AND resumen IS NOT NULL
        ORDER BY created_at DESC
        LIMIT 3
        """
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def marcar_noticia_publicada(noticia_id):
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        "UPDATE noticias SET publicado = TRUE WHERE id = %s", (noticia_id,)
    )
    conn.commit()
    cursor.close()
    conn.close()


def publicar_noticias(client, sandbox, posts_made):
    noticias = get_noticias_pendientes()
    logging.info(f"📋 {len(noticias)} noticias pendientes.")

    for noticia_id, titulo, resumen, url_original in noticias:
        if posts_made >= MAX_MONTHLY_POSTS:
            break

        max_resumen = 280 - len(titulo) - 33
        if max_resumen < 20:
            max_resumen = 20
        resumen_corto = resumen[:max_resumen].rstrip() if len(resumen) > max_resumen else resumen
        tweet = f"📰 {titulo}\n\n{resumen_corto}\n\n{url_original}"
        success = post_to_x(client, tweet, sandbox)
        if success:
            marcar_noticia_publicada(noticia_id)
            increment_posts_made()
            posts_made += 1
            sleep(uniform(3, 7))

    return posts_made


# ─── MAIN ─────────────────────────────────────────────────

def run_bot():
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(levelname)s - %(message)s",
        handlers=[
            logging.FileHandler("/app/logs/cron.log"),
            logging.StreamHandler(),
        ],
    )

    init_db()
    init_monthly_stats()

    if not X_API_ENABLED:
        logging.warning("⚠️ X_API_ENABLED=false — modo manual activo, no se publica vía API.")
        pendientes = contar_pendientes()
        total = sum(pendientes.values())
        enviar_alerta_email(
            asunto=f"📋 DonnieInforms — {total} pendientes de publicar",
            cuerpo=(
                f"Modo manual activo (X_API_ENABLED=false), no se intentó publicar vía API.\n\n"
                f"{_cuerpo_pendientes(pendientes)}"
            ),
        )
        return

    cfg = load_config()
    sandbox = cfg["twitter"].get("sandbox", False)
    client  = get_twitter_client(cfg)

    posts_made = get_posts_made_this_month()
    logging.info(f"📅 Publicaciones este mes: {posts_made}/{MAX_MONTHLY_POSTS}")

    if posts_made >= MAX_MONTHLY_POSTS:
        logging.warning("⚠️ Límite mensual alcanzado. No se publica nada.")
        return

    try:
        posts_made = publicar_leyes(client, sandbox, posts_made)
        posts_made = publicar_proyectos(client, sandbox, posts_made)
        posts_made = publicar_noticias(client, sandbox, posts_made)
    except SaldoAgotadoError as e:
        logging.error("🚨 Saldo de X API agotado. Abortando sesión.")
        pendientes = contar_pendientes()
        enviar_alerta_email(
            asunto="🚨 DonnieInforms — Saldo de X API agotado",
            cuerpo=(
                f"El bot de DonnieInforms no pudo publicar porque la cuenta de X API se quedó sin créditos.\n\n"
                f"Error: {e}\n\n"
                f"{_cuerpo_pendientes(pendientes)}\n\n"
                f"O recargá crédito y reactivá la API poniendo X_API_ENABLED=true:\n"
                f"https://developer.x.com/en/portal/dashboard\n\n"
                f"Posts publicados esta sesión: {posts_made}"
            ),
        )
        return

    logging.info(f"🏁 Sesión completada. Total publicado hoy desde bot: {posts_made} posts este mes.")


if __name__ == "__main__":
    run_bot()