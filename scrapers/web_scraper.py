"""
Scraper de sitios web
Dado una lista de URLs, extrae: email, teléfono, dirección, redes sociales
"""

import re
import time
import requests
from bs4 import BeautifulSoup
from utils.logger import setup_logger

logger = setup_logger()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "es,en;q=0.9",
}

# Páginas donde suele haber info de contacto
PAGINAS_CONTACTO = ["contacto", "contact", "sobre-nosotros", "about", "quienes-somos", "inicio"]

PATRON_EMAIL = re.compile(r'[\w\.-]+@[\w\.-]+\.[a-zA-Z]{2,}')
PATRON_TELEFONO_UY = re.compile(r'(\+598[\s\-]?)?(\(0?2\)[\s\-]?)?\d{4}[\s\-]?\d{4}|09\d[\s\-]?\d{3}[\s\-]?\d{3}')
PATRON_INSTAGRAM = re.compile(r'instagram\.com/([a-zA-Z0-9_\.]+)')
PATRON_FACEBOOK = re.compile(r'facebook\.com/([a-zA-Z0-9_\.]+)')


def scrape_websites(urls: list) -> list:
    """Enriquece una lista de URLs extrayendo datos de contacto."""
    resultados = []

    for url in urls:
        if not url or not url.startswith("http"):
            continue

        logger.debug(f"Scraping web: {url}")
        datos = _extraer_contacto_sitio(url)
        if datos:
            resultados.append(datos)
        time.sleep(1)

    return resultados


def _extraer_contacto_sitio(url_base: str) -> dict:
    """Extrae info de contacto de un sitio web."""
    emails = set()
    telefonos = set()
    instagram = ""
    facebook = ""
    direccion = ""
    nombre = ""

    # Páginas a revisar
    urls_a_revisar = [url_base]
    for pagina in PAGINAS_CONTACTO:
        urls_a_revisar.append(f"{url_base.rstrip('/')}/{pagina}")

    for url in urls_a_revisar[:4]:  # Máximo 4 páginas por sitio
        try:
            response = requests.get(url, headers=HEADERS, timeout=8, allow_redirects=True)
            if response.status_code != 200:
                continue

            soup = BeautifulSoup(response.text, "html.parser")

            # Extraer nombre del sitio
            if not nombre:
                title = soup.find("title")
                if title:
                    nombre = title.get_text(strip=True).split("|")[0].split("-")[0].strip()

            texto = soup.get_text(separator=" ")

            # Emails
            for email in PATRON_EMAIL.findall(texto):
                if not any(skip in email for skip in ["example", "domain", "test", "noreply", "info@sentry"]):
                    emails.add(email.lower())

            # Teléfonos
            for tel in PATRON_TELEFONO_UY.findall(texto):
                tel_str = "".join(tel).strip()
                if len(tel_str) >= 7:
                    telefonos.add(tel_str)

            # Instagram
            if not instagram:
                match = PATRON_INSTAGRAM.search(response.text)
                if match:
                    user = match.group(1)
                    if user not in ["sharer", "share", "p", "reel"]:
                        instagram = f"@{user}"

            # Facebook
            if not facebook:
                match = PATRON_FACEBOOK.search(response.text)
                if match:
                    user = match.group(1)
                    if user not in ["sharer", "share", "plugins"]:
                        facebook = f"facebook.com/{user}"

            # Dirección (buscar schema.org o texto con "Montevideo")
            if not direccion:
                dir_tag = soup.select_one("[itemprop='address'], [class*='address'], [class*='direccion']")
                if dir_tag:
                    direccion = dir_tag.get_text(strip=True)
                elif "Montevideo" in texto:
                    # Buscar frase con Montevideo
                    idx = texto.find("Montevideo")
                    direccion = texto[max(0, idx-50):idx+30].strip()

        except Exception as e:
            logger.debug(f"No se pudo acceder a {url}: {e}")
            continue

    if not emails and not telefonos and not instagram:
        return None

    return {
        "nombre": nombre,
        "web": url_base,
        "email": ", ".join(list(emails)[:3]),
        "telefono": ", ".join(list(telefonos)[:2]),
        "instagram": instagram,
        "facebook": facebook,
        "direccion": direccion,
        "fuente": "Sitio Web",
    }
