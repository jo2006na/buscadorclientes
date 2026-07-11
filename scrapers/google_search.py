"""
Scraper de Google Search
Busca sitios web de negocios en Montevideo
y extrae datos de contacto de cada resultado.
Fuentes: Brave API → SerpAPI → DuckDuckGo → Bing
"""

import os
import re
import time
import random
import requests
from bs4 import BeautifulSoup
from utils.logger import setup_logger

logger = setup_logger()

USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:125.0) Gecko/20100101 Firefox/125.0",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/123.0.0.0 Safari/537.36",
    "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36",
]

def _get_headers():
    return {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept-Language": "es-UY,es;q=0.9,en;q=0.8",
        "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
        "Accept-Encoding": "gzip, deflate, br",
        "Connection": "keep-alive",
    }


def scrape_google_search(rubro: str, ciudad: str, max_resultados: int = 30) -> list:
    """Busca en múltiples motores y extrae info de los resultados."""
    leads = []
    queries = [
        f"{rubro} {ciudad} contacto",
        f"{rubro} Montevideo Uruguay teléfono",
        f"empresas {rubro} en Montevideo Uruguay",
    ]

    urls_vistas = set()

    for query in queries:
        if len(leads) >= max_resultados:
            break

        nuevos = _buscar_query(query, urls_vistas)
        leads.extend(nuevos)
        time.sleep(random.uniform(1.5, 3.0))

    return leads[:max_resultados]


def _buscar_query(query: str, urls_vistas: set) -> list:
    """Prueba múltiples fuentes en orden de prioridad."""
    leads = []

    # Opción 1: Brave Search API (gratuita, 2000 requests/mes)
    brave_key = os.getenv("BRAVE_API_KEY", "")
    if brave_key:
        leads = _buscar_brave(query, urls_vistas, brave_key)
        if leads:
            return leads

    # Opción 2: SerpAPI
    serp_key = os.getenv("SERPAPI_KEY", "")
    if serp_key:
        leads = _buscar_serpapi(query, urls_vistas, serp_key)
        if leads:
            return leads

    # Opción 3: DuckDuckGo (sin bloqueo, HTML scraping)
    leads = _buscar_duckduckgo(query, urls_vistas)
    if leads:
        return leads

    # Opción 4: Bing como último fallback
    leads = _buscar_bing(query, urls_vistas)
    return leads


def _buscar_brave(query: str, urls_vistas: set, api_key: str) -> list:
    """Usa Brave Search API."""
    leads = []
    url = "https://api.search.brave.com/res/v1/web/search"
    headers = {**_get_headers(), "Accept": "application/json", "X-Subscription-Token": api_key}
    params = {"q": query, "country": "UY", "search_lang": "es", "count": 10}

    try:
        response = requests.get(url, headers=headers, params=params, timeout=10)
        data = response.json()
        for item in data.get("web", {}).get("results", []):
            url_item = item.get("url", "")
            nombre = item.get("title", "")
            snippet = item.get("description", "")
            if url_item in urls_vistas:
                continue
            urls_vistas.add(url_item)
            leads.append({
                "nombre": _limpiar_titulo(nombre),
                "direccion": "",
                "telefono": _extraer_telefono(snippet),
                "web": url_item,
                "email": _extraer_email(snippet),
                "instagram": "",
                "rating": "",
                "total_reseñas": "",
                "descripcion": snippet[:200],
                "fuente": "Brave Search",
            })
    except Exception as e:
        logger.warning(f"Error en Brave Search: {e}")
    return leads


def _buscar_serpapi(query: str, urls_vistas: set, api_key: str) -> list:
    """Usa SerpAPI para buscar en Google."""
    leads = []
    url = "https://serpapi.com/search"
    params = {"q": query, "gl": "uy", "hl": "es", "api_key": api_key, "num": 10}

    try:
        response = requests.get(url, params=params, timeout=10)
        data = response.json()
        for item in data.get("organic_results", []):
            url_item = item.get("link", "")
            nombre = item.get("title", "")
            snippet = item.get("snippet", "")
            if url_item in urls_vistas:
                continue
            urls_vistas.add(url_item)
            leads.append({
                "nombre": _limpiar_titulo(nombre),
                "direccion": "",
                "telefono": _extraer_telefono(snippet),
                "web": url_item,
                "email": _extraer_email(snippet),
                "instagram": "",
                "rating": "",
                "total_reseñas": "",
                "descripcion": snippet[:200],
                "fuente": "Google Search",
            })
    except Exception as e:
        logger.warning(f"Error en SerpAPI: {e}")
    return leads


def _buscar_duckduckgo(query: str, urls_vistas: set) -> list:
    """Scraping de DuckDuckGo HTML (sin bloqueo agresivo)."""
    leads = []
    url = "https://html.duckduckgo.com/html/"
    params = {"q": query, "kl": "uy-es"}

    try:
        response = requests.get(url, params=params, headers=_get_headers(), timeout=15)
        soup = BeautifulSoup(response.text, "html.parser")

        for resultado in soup.select(".result")[:12]:
            try:
                titulo_tag = resultado.select_one(".result__a")
                snippet_tag = resultado.select_one(".result__snippet")
                url_tag = resultado.select_one(".result__url")

                if not titulo_tag:
                    continue

                nombre = titulo_tag.get_text(strip=True)
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""
                url_texto = url_tag.get_text(strip=True) if url_tag else ""

                # Reconstruir URL completa
                href = titulo_tag.get("href", "")
                if href and "uddg=" in href:
                    from urllib.parse import unquote, parse_qs, urlparse
                    parsed = parse_qs(urlparse(href).query)
                    url_item = unquote(parsed.get("uddg", [""])[0])
                else:
                    url_item = href

                if not url_item or not url_item.startswith("http"):
                    continue
                if url_item in urls_vistas:
                    continue
                if any(skip in url_item for skip in ["duckduckgo.com", "wikipedia.org"]):
                    continue

                urls_vistas.add(url_item)
                leads.append({
                    "nombre": _limpiar_titulo(nombre),
                    "direccion": "",
                    "telefono": _extraer_telefono(snippet),
                    "web": url_item,
                    "email": _extraer_email(snippet),
                    "instagram": "",
                    "rating": "",
                    "total_reseñas": "",
                    "descripcion": snippet[:200],
                    "fuente": "DuckDuckGo",
                })
            except Exception:
                continue

        logger.debug(f"DuckDuckGo: {len(leads)} resultados para '{query}'")

    except Exception as e:
        logger.error(f"Error en DuckDuckGo: {e}")

    return leads


def _buscar_bing(query: str, urls_vistas: set) -> list:
    """Scraping de Bing como último fallback."""
    leads = []
    url = "https://www.bing.com/search"
    params = {"q": query, "cc": "UY", "setlang": "ES", "count": 10, "first": 1}

    try:
        time.sleep(random.uniform(1, 2))
        response = requests.get(url, params=params, headers=_get_headers(), timeout=15)
        soup = BeautifulSoup(response.text, "html.parser")

        for resultado in soup.select(".b_algo")[:10]:
            try:
                titulo_tag = resultado.select_one("h2 a")
                snippet_tag = resultado.select_one(".b_caption p, .b_snippet, .b_algoSlug")

                if not titulo_tag:
                    continue

                nombre = titulo_tag.get_text(strip=True)
                url_item = titulo_tag.get("href", "")
                snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

                if url_item in urls_vistas or not url_item.startswith("http"):
                    continue
                if any(skip in url_item for skip in ["bing.com", "microsoft.com", "wikipedia.org"]):
                    continue

                urls_vistas.add(url_item)
                leads.append({
                    "nombre": _limpiar_titulo(nombre),
                    "direccion": "",
                    "telefono": _extraer_telefono(snippet),
                    "web": url_item,
                    "email": _extraer_email(snippet),
                    "instagram": "",
                    "rating": "",
                    "total_reseñas": "",
                    "descripcion": snippet[:200],
                    "fuente": "Bing Search",
                })
            except Exception:
                continue

    except Exception as e:
        logger.error(f"Error en Bing Search: {e}")

    return leads


def _limpiar_titulo(titulo: str) -> str:
    """Limpia el título de resultado de búsqueda."""
    for sep in ["|", " - ", " – ", " — ", " · "]:
        if sep in titulo:
            titulo = titulo.split(sep)[0]
    return titulo.strip()


def _extraer_telefono(texto: str) -> str:
    """Extrae número de teléfono de un texto (Uruguay)."""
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


def _extraer_email(texto: str) -> str:
    """Extrae email de un texto."""
    match = re.search(r'[\w\.-]+@[\w\.-]+\.\w+', texto)
    return match.group() if match else ""
