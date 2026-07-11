"""
Scraper de MercadoLibre Uruguay
Busca vendedores/tiendas del rubro para obtener leads de negocios.
MercadoLibre UY tiene muchos negocios registrados con datos de contacto públicos.
"""

import re
import time
import random
import requests
from bs4 import BeautifulSoup
from utils.logger import setup_logger

logger = setup_logger()

BASE_URL = "https://listado.mercadolibre.com.uy"

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
]

def _get_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "es-UY,es;q=0.9",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    }


def scrape_mercadolibre(rubro: str, ciudad: str = "Montevideo", max_resultados: int = 50) -> list:
    """
    Busca en MercadoLibre Uruguay y extrae datos de vendedores/tiendas.
    ML tiene muchos negocios registrados con info de contacto.
    """
    leads = []
    vendedores_vistos = set()

    # Construir query para ML
    rubro_fmt = rubro.strip().lower().replace(" ", "-")
    url = f"{BASE_URL}/{rubro_fmt}"

    pagina = 0
    while len(leads) < max_resultados:
        url_pag = f"{url}_Desde_{pagina * 48 + 1}" if pagina > 0 else url

        try:
            logger.debug(f"MercadoLibre: {url_pag}")
            response = requests.get(url_pag, headers=_get_headers(), timeout=15)

            if response.status_code != 200:
                logger.warning(f"MercadoLibre: status {response.status_code}")
                break

            soup = BeautifulSoup(response.text, "html.parser")

            # Buscar artículos de búsqueda
            items = soup.select(".ui-search-result__wrapper, .ui-search-layout__item, [class*='search-result']")

            if not items:
                # Intentar selector alternativo
                items = soup.select("li.ui-search-layout__item")

            if not items:
                logger.warning("MercadoLibre: no se encontraron items")
                break

            for item in items:
                lead = _extraer_vendedor(item, vendedores_vistos)
                if lead:
                    leads.append(lead)
                if len(leads) >= max_resultados:
                    break

            # Verificar si hay más páginas
            siguiente = soup.select_one("a.andes-pagination__link[title='Siguiente página'], li.andes-pagination__button--next a")
            if not siguiente:
                break

            pagina += 1
            time.sleep(random.uniform(1.0, 2.5))

        except requests.exceptions.Timeout:
            logger.warning("MercadoLibre: timeout")
            break
        except Exception as e:
            logger.error(f"MercadoLibre error: {e}")
            break

    logger.debug(f"MercadoLibre: {len(leads)} vendedores encontrados")
    return leads


def _extraer_vendedor(item, vendedores_vistos: set) -> dict:
    """Extrae datos del vendedor de un item de MercadoLibre."""
    try:
        # Nombre de la tienda/vendedor
        tienda_tag = item.select_one(
            ".ui-search-official-store-label, "
            ".ui-search-item__store-name, "
            "[class*='store-name'], "
            "[class*='official-store']"
        )

        # Título del producto (para inferir el negocio)
        titulo_tag = item.select_one(
            ".ui-search-item__title, "
            "h2.ui-search-item__title, "
            "[class*='item__title']"
        )

        # URL del producto/tienda
        link_tag = item.select_one("a.ui-search-link, a[href*='mercadolibre.com.uy']")
        url_item = link_tag["href"] if link_tag else ""

        # Nombre del vendedor
        nombre = ""
        if tienda_tag:
            nombre = tienda_tag.get_text(strip=True)
        elif titulo_tag:
            nombre = titulo_tag.get_text(strip=True)[:60]

        if not nombre:
            return None

        # Evitar duplicados por nombre de tienda
        clave = nombre.lower().strip()
        if clave in vendedores_vistos:
            return None
        vendedores_vistos.add(clave)

        # Solo tiendas oficiales tienen más datos
        es_tienda_oficial = tienda_tag is not None

        return {
            "nombre": nombre,
            "web": url_item[:200] if url_item else "",
            "telefono": "",
            "email": "",
            "direccion": "",
            "instagram": "",
            "rating": "",
            "total_reseñas": "",
            "descripcion": f"Vendedor en MercadoLibre UY {'(Tienda Oficial)' if es_tienda_oficial else ''}",
            "fuente": "MercadoLibre UY",
        }

    except Exception:
        return None
