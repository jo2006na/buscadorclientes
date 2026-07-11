"""
Scraper de Instagram para perfiles de negocios
Genera hashtags dinámicamente según el rubro buscado
"""

import re
import time
import random
import requests
from utils.logger import setup_logger

logger = setup_logger()

HEADERS = {
    "User-Agent": "Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
    "Accept": "*/*",
    "Accept-Language": "es-UY,es;q=0.9",
    "x-ig-app-id": "936619743392459",
}


def _generar_hashtags(rubro: str) -> list:
    """
    Genera hashtags dinámicamente para cualquier rubro.
    Combina variaciones del rubro con ubicación Uruguay/Montevideo.
    """
    # Limpiar rubro: minúsculas, sin espacios ni caracteres especiales
    rubro_clean = rubro.lower().strip()
    rubro_nospace = re.sub(r'\s+', '', rubro_clean)
    rubro_nospace = re.sub(r'[áàä]', 'a', rubro_nospace)
    rubro_nospace = re.sub(r'[éèë]', 'e', rubro_nospace)
    rubro_nospace = re.sub(r'[íìï]', 'i', rubro_nospace)
    rubro_nospace = re.sub(r'[óòö]', 'o', rubro_nospace)
    rubro_nospace = re.sub(r'[úùü]', 'u', rubro_nospace)
    rubro_nospace = re.sub(r'[^a-z0-9]', '', rubro_nospace)

    # Primera palabra del rubro (para hashtags más cortos)
    primera_palabra = rubro_nospace.split()[0] if ' ' in rubro_nospace else rubro_nospace[:12]

    hashtags = [
        f"{rubro_nospace}uruguay",
        f"{rubro_nospace}montevideo",
        f"{rubro_nospace}uy",
        f"{primera_palabra}uruguay",
        f"{primera_palabra}montevideo",
        f"empresas{primera_palabra}",
        f"{rubro_nospace}",
        f"negociosuruguay",
        f"empresasuruguay",
        f"pymeuruguay",
        f"emprenduruguay",
        f"hechoemuruguay",
    ]

    # Eliminar duplicados manteniendo orden
    vistos = set()
    resultado = []
    for h in hashtags:
        if h not in vistos and len(h) >= 3:
            vistos.add(h)
            resultado.append(h)

    return resultado


def scrape_instagram(rubro: str, ciudad: str = "Montevideo", max_resultados: int = 30) -> list:
    """
    Busca perfiles de Instagram relacionados con el rubro.
    Genera hashtags dinámicamente para cualquier tipo de negocio.
    """
    leads = []

    hashtags = _generar_hashtags(rubro)
    logger.debug(f"Instagram: usando hashtags dinámicos {hashtags[:5]}...")

    for hashtag in hashtags:
        if len(leads) >= max_resultados:
            break

        nuevos = _buscar_por_hashtag(hashtag)
        leads.extend(nuevos)
        time.sleep(random.uniform(1.5, 3.0))

    # Búsqueda directa por username basada en el rubro
    nuevos = _buscar_por_username(rubro)
    leads.extend(nuevos)

    # Deduplicar por username
    vistos = set()
    unicos = []
    for lead in leads:
        ig = lead.get("instagram", "")
        if ig and ig not in vistos:
            vistos.add(ig)
            unicos.append(lead)

    return unicos[:max_resultados]


def _buscar_por_hashtag(hashtag: str) -> list:
    """Busca posts recientes de un hashtag y extrae perfiles."""
    leads = []
    url = f"https://www.instagram.com/explore/tags/{hashtag}/?__a=1&__d=dis"

    try:
        response = requests.get(url, headers=HEADERS, timeout=10)

        if response.status_code == 200:
            try:
                data = response.json()
                edges = (
                    data.get("graphql", {})
                        .get("hashtag", {})
                        .get("edge_hashtag_to_media", {})
                        .get("edges", [])
                )

                for edge in edges[:10]:
                    node = edge.get("node", {})
                    owner = node.get("owner", {})
                    username = owner.get("username", "")

                    if username:
                        lead = _obtener_perfil(username)
                        if lead:
                            leads.append(lead)
                        time.sleep(0.5)

            except Exception:
                logger.debug(f"Instagram: respuesta no JSON para #{hashtag} (normal si hay bloqueo)")

        elif response.status_code == 429:
            logger.warning("Instagram: rate limit, esperando 30s...")
            time.sleep(30)
        elif response.status_code in [401, 403]:
            logger.debug(f"Instagram: bloqueado para #{hashtag} (status {response.status_code})")

    except Exception as e:
        logger.warning(f"Error buscando hashtag #{hashtag}: {e}")

    return leads


def _buscar_por_username(rubro: str) -> list:
    """Intenta buscar perfiles por variaciones del nombre del rubro."""
    leads = []

    rubro_clean = re.sub(r'\s+', '', rubro.lower())
    rubro_clean = re.sub(r'[áàä]', 'a', rubro_clean)
    rubro_clean = re.sub(r'[éèë]', 'e', rubro_clean)
    rubro_clean = re.sub(r'[íìï]', 'i', rubro_clean)
    rubro_clean = re.sub(r'[óòö]', 'o', rubro_clean)
    rubro_clean = re.sub(r'[úùü]', 'u', rubro_clean)
    rubro_clean = re.sub(r'[^a-z0-9]', '', rubro_clean)

    candidatos = [
        f"{rubro_clean}montevideo",
        f"{rubro_clean}uruguay",
        f"{rubro_clean}uy",
        f"tienda{rubro_clean}",
    ]

    for termino in candidatos[:3]:
        perfil = _obtener_perfil(termino)
        if perfil:
            leads.append(perfil)
        time.sleep(random.uniform(0.8, 1.5))

    return leads


def _obtener_perfil(username: str) -> dict:
    """Obtiene info pública de un perfil de Instagram."""
    url = f"https://www.instagram.com/{username}/?__a=1&__d=dis"

    try:
        response = requests.get(url, headers=HEADERS, timeout=10)
        if response.status_code == 200:
            try:
                data = response.json()
                user = data.get("graphql", {}).get("user", {})

                if not user:
                    return None

                bio = user.get("biography", "")
                nombre = user.get("full_name", username)
                seguidores = user.get("edge_followed_by", {}).get("count", 0)
                web = user.get("external_url", "")

                # Solo incluir si parece un negocio real
                if seguidores < 50 or not bio:
                    return None

                from scrapers.google_search import _extraer_telefono, _extraer_email
                telefono = user.get("business_phone_number", "") or _extraer_telefono(bio)
                email = user.get("business_email", "") or _extraer_email(bio)

                return {
                    "nombre": nombre,
                    "instagram": f"@{username}",
                    "instagram_url": f"https://www.instagram.com/{username}/",
                    "seguidores_ig": seguidores,
                    "bio_ig": bio[:150],
                    "web": web,
                    "email": email,
                    "telefono": telefono,
                    "direccion": "",
                    "rating": "",
                    "total_reseñas": "",
                    "fuente": "Instagram",
                }

            except Exception:
                pass

    except Exception as e:
        logger.debug(f"Error obteniendo perfil @{username}: {e}")

    return None
