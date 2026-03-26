"""
newsletter.py — Newsletter semanal de DonnieInforms
Envía cada lunes las leyes de la semana anterior a todos los suscriptores.

Variables de entorno necesarias en el contenedor bot:
  DATABASE_URL       — ya existe
  GMAIL_USER         — tu cuenta Gmail (ej: donnieinforms@gmail.com)
  GMAIL_APP_PASSWORD — contraseña de aplicación de Gmail (no la contraseña normal)
                       Generala en: myaccount.google.com → Seguridad → Contraseñas de aplicación

Cómo generar la contraseña de aplicación:
  1. Activá la verificación en 2 pasos en tu cuenta Google
  2. Entrá a myaccount.google.com → Seguridad → Contraseñas de aplicaciones
  3. Creá una nueva para "Correo" / "Otro (nombre personalizado)" → DonnieInforms
  4. Copiá la contraseña de 16 caracteres y ponela en GMAIL_APP_PASSWORD
"""

import os
import sys
import smtplib
import logging
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from datetime import datetime, timedelta

PROJECT_ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "../../"))
sys.path.insert(0, os.path.join(PROJECT_ROOT, "src"))

from dotenv import load_dotenv
load_dotenv(os.path.join(PROJECT_ROOT, ".env"), override=True)

from database.database import get_connection

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [NEWSLETTER] %(levelname)s — %(message)s",
    handlers=[
        logging.FileHandler("/app/logs/cron.log"),
        logging.StreamHandler(),
    ],
)

SITE_URL    = os.getenv("SITE_URL", "https://donnieinforms.lucasgiusiano.uy")
GMAIL_USER  = os.getenv("GMAIL_USER")
GMAIL_PASS  = os.getenv("GMAIL_APP_PASSWORD")


# ─── DB HELPERS ───────────────────────────────────────────

def get_leyes_semana():
    """Devuelve las leyes creadas en los últimos 7 días."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute(
        """
        SELECT id, titulo, resumen_tweet, resumen_noticia, categoria, etiquetas, url, fecha
        FROM summaries
        WHERE created_at >= NOW() - INTERVAL '7 days'
        ORDER BY id DESC
        """,
    )
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return rows


def get_stats_semana():
    """Devuelve estadísticas de la semana."""
    conn = get_connection()
    cursor = conn.cursor()

    cursor.execute(
        "SELECT COUNT(*) FROM summaries WHERE created_at >= NOW() - INTERVAL '7 days'"
    )
    total = cursor.fetchone()[0]

    cursor.execute(
        """
        SELECT categoria, COUNT(*) as n
        FROM summaries
        WHERE created_at >= NOW() - INTERVAL '7 days' AND categoria IS NOT NULL
        GROUP BY categoria ORDER BY n DESC LIMIT 1
        """
    )
    row = cursor.fetchone()
    categoria_top = row[0] if row else "N/A"

    cursor.close()
    conn.close()
    return total, categoria_top


def get_subscribers():
    """Devuelve todos los emails activos."""
    conn = get_connection()
    cursor = conn.cursor()
    cursor.execute("SELECT email FROM subscribers WHERE activo = TRUE")
    rows = cursor.fetchall()
    cursor.close()
    conn.close()
    return [r[0] for r in rows]


# ─── EMAIL HTML ───────────────────────────────────────────

def build_html(leyes, total, categoria_top):
    semana_inicio = (datetime.now() - timedelta(days=7)).strftime("%d/%m/%Y")
    semana_fin    = datetime.now().strftime("%d/%m/%Y")

    leyes_html = ""
    for ley in leyes:
        id_, titulo, resumen_tweet, _, categoria, etiquetas, url, fecha = ley
        titulo     = titulo or f"Ley #{id_}"
        categoria  = categoria or "Otros"
        fecha_str  = str(fecha) if fecha else ""
        ley_url    = f"{SITE_URL}/ley/{id_}"
        etiq_html  = "".join(
            f'<span style="background:#e8f4f8;color:#003366;padding:2px 8px;border-radius:3px;font-size:11px;margin-right:4px;">{e}</span>'
            for e in (etiquetas or [])[:3]
        )

        leyes_html += f"""
        <div style="border:1px solid #e2e8f0;border-left:4px solid #003366;padding:20px;margin-bottom:20px;background:#ffffff;">
          <div style="font-size:11px;font-weight:700;color:#003366;text-transform:uppercase;letter-spacing:1px;margin-bottom:8px;">
            {categoria} · {fecha_str}
          </div>
          <h2 style="font-size:17px;font-weight:800;color:#1a1a1a;margin:0 0 10px;line-height:1.3;">{titulo}</h2>
          <p style="font-size:14px;color:#475569;line-height:1.7;margin:0 0 14px;">{resumen_tweet}</p>
          <div style="margin-bottom:12px;">{etiq_html}</div>
          <a href="{ley_url}" style="display:inline-block;background:#003366;color:#FFD700;padding:8px 18px;font-size:12px;font-weight:700;text-decoration:none;letter-spacing:0.5px;">
            Leer análisis completo →
          </a>
        </div>
        """

    return f"""
    <!DOCTYPE html>
    <html lang="es">
    <head>
      <meta charset="UTF-8"/>
      <meta name="viewport" content="width=device-width,initial-scale=1"/>
      <title>DonnieInforms — Semana {semana_inicio} al {semana_fin}</title>
    </head>
    <body style="margin:0;padding:0;background:#f1f5f9;font-family:'Helvetica Neue',Arial,sans-serif;">

      <!-- Header -->
      <div style="background:#003366;padding:32px 40px;text-align:center;">
        <div style="font-size:28px;font-weight:900;color:#FFD700;letter-spacing:1px;">DONNIE INFORMS</div>
        <div style="font-size:13px;color:rgba(255,255,255,0.7);margin-top:6px;letter-spacing:2px;text-transform:uppercase;">
          Resumen legislativo semanal
        </div>
      </div>

      <!-- Stats bar -->
      <div style="background:#FFD700;padding:16px 40px;display:flex;justify-content:center;gap:48px;text-align:center;">
        <div>
          <div style="font-size:28px;font-weight:900;color:#003366;">{total}</div>
          <div style="font-size:11px;font-weight:700;color:#003366;text-transform:uppercase;letter-spacing:1px;">Leyes esta semana</div>
        </div>
        <div>
          <div style="font-size:28px;font-weight:900;color:#003366;">{categoria_top}</div>
          <div style="font-size:11px;font-weight:700;color:#003366;text-transform:uppercase;letter-spacing:1px;">Categoría más activa</div>
        </div>
        <div>
          <div style="font-size:28px;font-weight:900;color:#003366;">{semana_inicio}</div>
          <div style="font-size:11px;font-weight:700;color:#003366;text-transform:uppercase;letter-spacing:1px;">al {semana_fin}</div>
        </div>
      </div>

      <!-- Body -->
      <div style="max-width:640px;margin:0 auto;padding:32px 24px;">

        <p style="font-size:15px;color:#475569;line-height:1.7;margin-bottom:28px;">
          Estas son las leyes que el Parlamento uruguayo aprobó esta semana,
          resumidas y analizadas en lenguaje claro para que puedas entenderlas y juzgarlas.
        </p>

        {leyes_html if leyes_html else '<p style="color:#94a3b8;text-align:center;padding:40px 0;">No hubo leyes nuevas esta semana.</p>'}

        <!-- CTA -->
        <div style="text-align:center;margin:32px 0;">
          <a href="{SITE_URL}" style="display:inline-block;background:#003366;color:#FFD700;padding:14px 32px;font-weight:700;font-size:14px;text-decoration:none;letter-spacing:1px;">
            Ver todas las leyes →
          </a>
        </div>

      </div>

      <!-- Footer -->
      <div style="background:#1a1a1a;padding:24px 40px;text-align:center;">
        <div style="font-size:12px;color:#64748b;line-height:1.8;">
          Recibís este email porque te suscribiste en <a href="{SITE_URL}" style="color:#94a3b8;">{SITE_URL}</a><br/>
          <a href="{SITE_URL}/api/newsletter/unsubscribe?email={{email}}" style="color:#64748b;">Cancelar suscripción</a>
          &nbsp;·&nbsp;
          <a href="{SITE_URL}" style="color:#64748b;">DonnieInforms</a>
        </div>
      </div>

    </body>
    </html>
    """


# ─── SEND ─────────────────────────────────────────────────

def send_newsletter():
    if not GMAIL_USER or not GMAIL_PASS:
        logging.error("GMAIL_USER o GMAIL_APP_PASSWORD no configurados.")
        return

    leyes              = get_leyes_semana()
    total, cat_top     = get_stats_semana()
    subscribers        = get_subscribers()

    if not subscribers:
        logging.info("No hay suscriptores activos. Abortando.")
        return

    logging.info(f"Enviando newsletter a {len(subscribers)} suscriptores — {len(leyes)} leyes esta semana.")

    html = build_html(leyes, total, cat_top)
    semana = datetime.now().strftime("%d/%m/%Y")
    subject = f"DonnieInforms — Leyes de la semana ({semana})"

    ok = 0
    fail = 0

    with smtplib.SMTP_SSL("smtp.gmail.com", 465) as server:
        server.login(GMAIL_USER, GMAIL_PASS)
        for email in subscribers:
            try:
                msg = MIMEMultipart("alternative")
                msg["Subject"] = subject
                msg["From"]    = f"DonnieInforms <{GMAIL_USER}>"
                msg["To"]      = email
                msg.attach(MIMEText(html.replace("{email}", email), "html"))
                server.sendmail(GMAIL_USER, email, msg.as_string())
                ok += 1
            except Exception as e:
                logging.error(f"Error enviando a {email}: {e}")
                fail += 1

    logging.info(f"Newsletter enviada — OK: {ok} / Fallidos: {fail}")


if __name__ == "__main__":
    send_newsletter()
