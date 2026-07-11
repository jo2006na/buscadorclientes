"""
Scraper de Yelp para negocios de salud en Montevideo
"""

import time
import requests
from bs4 import BeautifulSoup
from utils.logger import setup_logger

logger = setup_logger()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Accept-Language": "es,en;q=0.9",
}


def scrape_yelp(rubro: str, ciudad: str = "Montevideo, Uruguay", max_resultados: int = 30) -> list:
    """Scrape Yelp para el rubro dado en Montevideo."""
    leads = []
    offset = 0

    # Nota: Yelp tiene poca cobertura en Uruguay, pero vale intentarlo
    ciudad_fmt = "Montevideo, Uruguay"

    while len(leads) < max_resultados:
        url = "https://www.yelp.com/search"
        params = {
            "find_desc": rubro,
            "find_loc": ciudad_fmt,
            "start": offset,
        }

        try:
            response = requests.get(url, params=params, headers=HEADERS, timeout=15)

            if response.status_code == 200:
                soup = BeautifulSoup(response.text, "html.parser")
                resultados = soup.select('[class*="businessName"], h3 a[href*="/biz/"]')

                if not resultados:
                    logger.info("Yelp: No hay más resultados o poca cobertura en Uruguay")
                    break

                for tag in resultados:
                    nombre = tag.get_text(strip=True)
                    href = tag.get("href", "")
                    if nombre and "/biz/" in href:
                        lead = _extraer_detalle_yelp(nombre, f"https://www.yelp.com{href}")
                        if lead:
                            leads.append(lead)
                        if len(leads) >= max_resultados:
                            break
                        time.sleep(0.5)

                offset += 10
                time.sleep(2)

            else:
                logger.warning(f"Yelp respondió con status {response.status_code}")
                break

        except Exception as e:
            logger.error(f"Error scraping Yelp: {e}")
            break

    return leads


def _extraer_detalle_yelp(nombre: str, url: str) -> dict:
    """Extrae detalles de una página de negocio en Yelp."""
    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        soup = BeautifulSoup(response.text, "html.parser")

        # Teléfono
        telefono = ""
        tel_tag = soup.select_one("p[class*='phone'], [class*='phone'] p, a[href^='tel:']")
        if tel_tag:
            telefono = tel_tag.get_text(strip=True).replace("tel:", "")

        # Dirección
        direccion = ""
        dir_tag = soup.select_one("address, [class*='address']")
        if dir_tag:
            direccion = dir_tag.get_text(strip=True, separator=" ")

        # Rating
        rating = ""
        rating_tag = soup.select_one("[class*='rating'] span, [aria-label*='star']")
        if rating_tag:
            rating = rating_tag.get("aria-label", "").replace(" star rating", "")

        # Web
        web = ""
        web_tag = soup.select_one("a[href*='biz_redir']")
        if web_tag:
            web = web_tag.get("href", "")

        return {
            "nombre": nombre,
            "direccion": direccion,
            "telefono": telefono,
            "web": web,
            "email": "",
            "instagram": "",
            "rating": rating,
            "total_reseñas": "",
            "fuente": "Yelp",
        }

    except Exception as e:
        logger.warning(f"Error extrayendo detalle Yelp de {nombre}: {e}")
        return {
            "nombre": nombre,
            "direccion": "",
            "telefono": "",
            "web": url,
            "email": "",
            "instagram": "",
            "rating": "",
            "total_reseñas": "",
            "fuente": "Yelp",
        }
