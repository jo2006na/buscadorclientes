"""
Scraper de Páginas Amarillas Uruguay (paginasamarillas.com.uy)
Extrae: nombre, dirección, teléfono, web, email, categoría
Con reintentos y timeout mejorado
"""

import re
import time
import random
import requests
from bs4 import BeautifulSoup
from utils.logger import setup_logger

logger = setup_logger()

BASE_URL = "https://www.paginasamarillas.com.uy"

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
        "Referer": "https://www.paginasamarillas.com.uy/",
        "Connection": "keep-alive",
    }


def _get_con_reintentos(url: str, intentos: int = 3, timeout: int = 20) -> requests.Response | None:
    """Hace GET con reintentos y backoff exponencial."""
    for intento in range(1, intentos + 1):
        try:
            response = requests.get(url, headers=_get_headers(), timeout=timeout)
            if response.status_code == 200:
                return response
            elif response.status_code == 404:
                return None
            else:
                logger.warning(f"Páginas Amarillas: status {response.status_code} en intento {intento}")
        except requests.exceptions.Timeout:
            logger.warning(f"Timeout en intento {intento}/{intentos} para {url}")
        except requests.exceptions.ConnectionError as e:
            logger.warning(f"Error de conexión en intento {intento}/{intentos}: {e}")
        except Exception as e:
            logger.error(f"Error inesperado en intento {intento}/{intentos}: {e}")

        if intento < intentos:
            espera = 2 ** intento + random.uniform(0, 1)
            logger.info(f"Reintentando en {espera:.1f}s...")
            time.sleep(espera)

    return None


def scrape_yellowpages(rubro: str, ciudad: str = "Montevideo", max_resultados: int = 50) -> list:
    """Scrape Páginas Amarillas Uruguay con reintentos y URL mejorada."""
    leads = []
    pagina = 1

    # Formatear búsqueda: guiones en lugar de espacios (formato de la URL del sitio)
    rubro_fmt = rubro.strip().lower().replace(" ", "-")

    while len(leads) < max_resultados:
        # Probar dos formatos de URL posibles
        urls_a_probar = [
            f"{BASE_URL}/busqueda/{rubro_fmt}/Montevideo/{pagina}",
            f"{BASE_URL}/buscar/{rubro_fmt}/Montevideo/{pagina}",
            f"{BASE_URL}/{rubro_fmt}/Montevideo/{pagina}",
        ]

        response = None
        for url in urls_a_probar:
            logger.debug(f"Probando: {url}")
            response = _get_con_reintentos(url, intentos=2, timeout=20)
            if response:
                break

        if not response:
            logger.warning(f"No se pudo conectar a Páginas Amarillas después de reintentos")
            break

        soup = BeautifulSoup(response.text, "html.parser")

        # Múltiples selectores para encontrar listados
        selectores = [
            ".listing-item",
            ".result-item",
            "article.business-card",
            ".empresa-item",
            "[class*='listing']",
            "[class*='result']",
            "li[class*='empresa']",
            "div[class*='empresa']",
            ".company-card",
            ".business-listing",
            "article",
        ]

        listados = []
        for selector in selectores:
            listados = soup.select(selector)
            if listados:
                logger.debug(f"Páginas Amarillas: encontró {len(listados)} items con selector '{selector}'")
                break

        if not listados:
            logger.warning(f"No se encontraron listados en página {pagina}. Guardando debug...")
            try:
                with open(f"logs/yellowpages_debug_p{pagina}.html", "w", encoding="utf-8") as f:
                    f.write(response.text[:8000])
            except Exception:
                pass
            break

        for item in listados:
            lead = _extraer_empresa(item)
            if lead and lead.get("nombre"):
                leads.append(lead)
            if len(leads) >= max_resultados:
                break

        # Verificar si hay siguiente página
        siguiente = soup.select_one("a[rel='next'], .pagination .next, a.next-page, [aria-label='Siguiente']")
        if not siguiente:
            break

        pagina += 1
        time.sleep(random.uniform(1.5, 2.5))

    return leads


def _extraer_empresa(item) -> dict:
    """Extrae datos de un listado de empresa."""
    try:
        nombre = (
            _texto(item, "h2") or
            _texto(item, "h3") or
            _texto(item, "h4") or
            _texto(item, ".nombre, .name, .company-name, [class*='nombre'], [class*='name']")
        )

        if not nombre:
            return {}

        direccion = _texto(item, ".direccion, .address, [class*='direccion'], [class*='address'], [itemprop='address']")
        telefono = _texto(item, ".telefono, .phone, [class*='telefono'], [class*='phone'], [itemprop='telephone']")

        # Extraer teléfono de texto si no está en selector
        if not telefono:
            texto_completo = item.get_text()
            telefono = _extraer_telefono_texto(texto_completo)

        web_tag = item.select_one("a[href*='http']:not([href*='paginasamarillas'])")
        web = web_tag["href"] if web_tag else ""

        email_tag = item.select_one("a[href^='mailto:']")
        email = email_tag["href"].replace("mailto:", "") if email_tag else ""

        # Extraer email del texto si no está en enlace
        if not email:
            texto_completo = item.get_text()
            match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', texto_completo)
            email = match.group() if match else ""

        return {
            "nombre": nombre,
            "direccion": direccion,
            "telefono": telefono,
            "web": web,
            "email": email,
            "instagram": "",
            "rating": "",
            "total_reseñas": "",
            "fuente": "Páginas Amarillas UY",
        }
    except Exception:
        return {}


def _texto(item, selector: str) -> str:
    """Extrae texto de un selector CSS."""
    tag = item.select_one(selector)
    return tag.get_text(strip=True) if tag else ""


def _extraer_telefono_texto(texto: str) -> str:
    """Extrae teléfono de texto libre (formato Uruguay)."""
    patrones = [
        r'\+598\s?\d{2}\s?\d{3}\s?\d{3}',
        r'09\d\s?\d{3}\s?\d{3}',
        r'2\d{3}[-\s]?\d{4}',
        r'\(\d{2}\)\s?\d{4}[-\s]?\d{4}',
    ]
    for patron in patrones:
        match = re.search(patron, texto)
        if match:
            return match.group().strip()
    return ""
