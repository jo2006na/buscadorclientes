"""
Scraper de Google Maps para negocios de salud en Montevideo
Usa la API de Google Places (gratuita hasta 200 requests/mes con $200 crédito)
O modo sin API usando requests + parsing
"""

import os
import time
import requests
from utils.logger import setup_logger

logger = setup_logger()

GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")

def scrape_google_maps(rubro: str, ciudad: str, max_resultados: int = 50) -> list:
    """Busca negocios en Google Maps. Usa API si hay key, sino modo scraping."""
    if GOOGLE_API_KEY:
        return _buscar_con_api(rubro, ciudad, max_resultados)
    else:
        logger.warning("⚠️  No se encontró GOOGLE_API_KEY. Usando modo sin API (menos resultados).")
        return _buscar_sin_api(rubro, ciudad, max_resultados)


def _buscar_con_api(rubro: str, ciudad: str, max_resultados: int) -> list:
    """Usa Google Places API (New) para buscar negocios."""
    leads = []
    query = f"{rubro} en {ciudad}"
    url = "https://places.googleapis.com/v1/places:searchText"

    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": GOOGLE_API_KEY,
        "X-Goog-FieldMask": "places.displayName,places.formattedAddress,places.rating,places.userRatingCount,places.nationalPhoneNumber,places.websiteUri,places.id,places.location,nextPageToken"
    }

    body = {
        "textQuery": query,
        "languageCode": "es"
    }

    intentos = 0
    while len(leads) < max_resultados and intentos < 3:
        try:
            response = requests.post(url, headers=headers, json=body, timeout=10)
            if response.status_code != 200:
                logger.error(f"Error Google API: Status {response.status_code} - {response.text}")
                break

            data = response.json()
            places = data.get("places", [])
            if not places:
                break

            for place in places:
                lead = _extraer_datos_place_new(place)
                if lead:
                    leads.append(lead)
                if len(leads) >= max_resultados:
                    break

            next_page_token = data.get("nextPageToken")
            if not next_page_token:
                break

            body["pageToken"] = next_page_token
            time.sleep(1)  # Pequeña espera recomendada

        except Exception as e:
            logger.error(f"Error buscando en Google Maps (New API): {e}")
            break

        intentos += 1

    return leads[:max_resultados]


def _extraer_datos_place_new(place: dict) -> dict:
    """Extrae datos de un resultado de Google Places API (New)."""
    location = place.get("location", {})
    return {
        "nombre": place.get("displayName", {}).get("text", ""),
        "direccion": place.get("formattedAddress", ""),
        "rating": place.get("rating", ""),
        "total_reseñas": place.get("userRatingCount", ""),
        "telefono": place.get("nationalPhoneNumber", ""),
        "web": place.get("websiteUri", ""),
        "email": "",
        "instagram": "",
        "estado": "",
        "fuente": "Google Maps",
        "place_id": place.get("id", ""),
        "lat": location.get("latitude", ""),
        "lng": location.get("longitude", ""),
    }


def _buscar_sin_api(rubro: str, ciudad: str, max_resultados: int) -> list:
    """
    Modo sin API: usa DuckDuckGo Maps embed o scraping de búsqueda.
    Retorna resultados básicos.
    """
    leads = []
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }

    query = f"{rubro} {ciudad}"
    # Usa OpenStreetMap Nominatim como fallback gratuito
    url = "https://nominatim.openstreetmap.org/search"
    params = {
        "q": query,
        "format": "json",
        "limit": min(max_resultados, 50),
        "addressdetails": 1,
        "extratags": 1,
        "countrycodes": "uy",
    }

    try:
        response = requests.get(url, params=params, headers=headers, timeout=10)
        data = response.json()

        for item in data:
            tags = item.get("extratags") or {}
            address = item.get("address") or {}
            lead = {
                "nombre": item.get("display_name", "").split(",")[0],
                "direccion": f"{address.get('road', '')} {address.get('house_number', '')}, {address.get('suburb', '')}, {address.get('city', 'Montevideo')}".strip(", "),
                "telefono": tags.get("phone", ""),
                "web": tags.get("website", ""),
                "email": tags.get("email", ""),
                "instagram": "",
                "rating": "",
                "total_reseñas": "",
                "fuente": "OpenStreetMap",
                "lat": item.get("lat", ""),
                "lng": item.get("lon", ""),
            }
            if lead["nombre"]:
                leads.append(lead)
        time.sleep(1)  # Rate limit de Nominatim

    except Exception as e:
        logger.error(f"Error en búsqueda sin API: {e}")

    return leads
