import requests
from bs4 import BeautifulSoup
import logging

# Configuración de logging (usa el mismo formato que el scheduler)
logging.basicConfig(
    level=logging.INFO, format="%(asctime)s | %(levelname)s | parser | %(message)s"
)


def extraer_texto_ley(url):
    """
    Recibe la URL de una ley en IMPO y devuelve todo el texto plano de la ley.
    Devuelve None si hay algún problema.
    """
    logging.info(f"🧾 Iniciando extracción de texto desde: {url}")

    try:
        # Obtener HTML
        logging.info("🌐 Solicitando contenido HTML...")
        response = requests.get(url, timeout=20)
        response.raise_for_status()
        html = response.text
        logging.info(f"✅ HTML recibido correctamente ({len(html)} caracteres).")

        # Parsear con BeautifulSoup
        soup = BeautifulSoup(html, "html.parser")
        logging.info("🧩 Analizando estructura HTML...")

        # Buscar el contenedor principal
        div_container = soup.find("div", id="divContainer")
        if not div_container:
            logging.warning(f"⚠️ No se encontró 'divContainer' en la página: {url}")
            return None

        # Título y subtítulo
        titulo_ley = (
            div_container.find("h1").get_text(strip=True)
            if div_container.find("h1")
            else ""
        )
        subtitulo_ley = (
            div_container.find("h2").get_text(strip=True)
            if div_container.find("h2")
            else ""
        )

        logging.info(f"📘 Título: {titulo_ley if titulo_ley else 'No encontrado'}")
        logging.info(
            f"📙 Subtítulo: {subtitulo_ley if subtitulo_ley else 'No encontrado'}"
        )
        
        texto_completo = f"{titulo_ley}\n{subtitulo_ley}\n\n"
        
        # Extraer fecha de promulgación
        fecha_promulgacion = None
        for h5 in div_container.find_all("h5"):
            texto_h5 = h5.get_text(strip=True)
            if "Promulgación:" in texto_h5:
                fecha_str = texto_h5.replace("Promulgación:", "").strip()
                fecha_promulgacion = fecha_str
                break

        if fecha_promulgacion:
            texto_completo = f"__FECHA__:{fecha_promulgacion}\n" + texto_completo


        # Extraer artículos
        articulos = div_container.find_all("h4")
        logging.info(f"📄 Se encontraron {len(articulos)} artículos en la ley.")

        for idx, h4 in enumerate(articulos, start=1):
            articulo_titulo = h4.get_text(strip=True)
            pre = h4.find_next_sibling("pre")
            contenido = pre.get_text(strip=True) if pre else ""

            if not contenido:
                logging.debug(
                    f"⚠️ El artículo {idx} ('{articulo_titulo}') no tiene contenido asociado."
                )

            texto_completo += f"{articulo_titulo}\n{contenido}\n\n"

        logging.info(
            f"✅ Extracción completada para {url} (tamaño final: {len(texto_completo)} caracteres)."
        )
        return texto_completo

    except requests.Timeout:
        logging.error(f"⏱️ Timeout al intentar acceder a: {url}")
        return None

    except requests.RequestException as e:
        logging.error(f"❌ Error de conexión o HTTP en {url}: {e}")
        return None

    except Exception as e:
        logging.exception(f"💥 Error inesperado procesando {url}: {e}")
        return None
