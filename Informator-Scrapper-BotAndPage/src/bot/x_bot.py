import logging
import yaml
import os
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
)


def load_config():
    env_cfg = {
        "twitter": {
            "api_key": os.getenv("API_KEY"),
            "api_secret": os.getenv("API_SECRET"),
            "access_token": os.getenv("ACCESS_TOKEN"),
            "access_token_secret": os.getenv("ACCESS_TOKEN_SECRET"),
            "bearer_token": os.getenv("BEARER_TOKEN"),
            "sandbox": os.getenv("SANDBOX", "false").lower() == "true",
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


def formatear_tweet(text, url, summary_id=None):
    """
    Formatea el tweet final con el resumen y el link.
    Si hay summary_id, usa el link de la página propia.
    Si no, usa la URL de IMPO como fallback.
    """
    SITE_URL = os.getenv("SITE_URL", "https://donnieinforms.lucasgiusiano.uy")
    
    if summary_id:
        link = f"{SITE_URL}/ley/{summary_id}"
    elif url:
        link = url
    else:
        return text
    
    return f"{text}\n\n🔗 {link}"


def post_to_x(client, text, url, summary_id=None, sandbox=False):
    tweet = formatear_tweet(text, url, summary_id=summary_id)

    if sandbox:
        logging.info(f"[SANDBOX] Tweet simulado ({len(tweet)} chars):\n{tweet}")
        return True
    try:
        response = client.create_tweet(text=tweet, user_auth=True)
        logging.info(f"✅ Publicado en X. Tweet ID: {response.data['id']}")
        return True
    except TweepyException as e:
        logging.error(f"❌ Error al publicar: {e}")

        if hasattr(e, "response") and e.response is not None:
            logging.error(f"Status code: {e.response.status_code}")
            logging.error(f"Response text: {e.response.text}")

        if "429" in str(e):
            logging.warning("⚠️ Rate limit. Esperando 15 minutos...")
            sleep(60 * 15)

        return False


def run_bot():
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s"
    )

    cfg = load_config()
    logging.info(f"API_KEY cargada: {bool(cfg['twitter'].get('api_key'))}")
    logging.info(f"API_SECRET cargada: {bool(cfg['twitter'].get('api_secret'))}")
    logging.info(f"ACCESS_TOKEN cargado: {bool(cfg['twitter'].get('access_token'))}")
    logging.info(f"ACCESS_TOKEN_SECRET cargado: {bool(cfg['twitter'].get('access_token_secret'))}")
    logging.info(f"BEARER_TOKEN cargado: {bool(cfg['twitter'].get('bearer_token'))}")
    sandbox = cfg["twitter"].get("sandbox", False)
    client = get_twitter_client(cfg)

    init_db()
    init_monthly_stats()

    posts_made = get_posts_made_this_month()
    MAX_MONTHLY_POSTS = 500
    logging.info(f"📅 Publicaciones este mes: {posts_made}/{MAX_MONTHLY_POSTS}")

    # get_pending_summaries ahora devuelve (id, text, url)
    summaries = get_pending_summaries()
    logging.info(f"📋 {len(summaries)} resúmenes pendientes.")

    for summary_id, text, url in summaries:
        if posts_made >= MAX_MONTHLY_POSTS:
            logging.warning("⚠️ Límite mensual alcanzado. Deteniendo bot.")
            break

        success = post_to_x(client, text, url, summary_id=summary_id, sandbox=sandbox)
        if success:
            mark_as_posted(summary_id)
            increment_posts_made()
            posts_made += 1
            sleep(uniform(3, 7))

    logging.info("🏁 Publicación completada.")


if __name__ == "__main__":
    run_bot()
