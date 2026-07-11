"""
Deduplicador de leads
Elimina duplicados basándose en nombre, teléfono y web
"""

import re
from utils.logger import setup_logger

logger = setup_logger()


def deduplicate(leads: list) -> list:
    """Elimina duplicados y combina información de la misma empresa."""
    if not leads:
        return []

    # Agrupar por clave única
    grupos = {}

    for lead in leads:
        clave = _generar_clave(lead)
        if clave in grupos:
            # Combinar con el existente
            grupos[clave] = _combinar(grupos[clave], lead)
        else:
            grupos[clave] = lead.copy()

    resultado = list(grupos.values())

    # Ordenar por completitud de datos (más datos primero)
    resultado.sort(key=_puntaje_completitud, reverse=True)

    logger.debug(f"Deduplicación: {len(leads)} → {len(resultado)} leads únicos")
    return resultado


def _generar_clave(lead: dict) -> str:
    """Genera una clave única para identificar duplicados."""
    # Normalizar nombre
    nombre = _normalizar(lead.get("nombre", ""))

    # Normalizar teléfono (solo dígitos)
    telefono = re.sub(r'\D', '', lead.get("telefono", ""))[-8:] if lead.get("telefono") else ""

    # Normalizar web (sin http, www, ni trailing slash)
    web = lead.get("web", "")
    web = re.sub(r'^https?://(www\.)?', '', web).rstrip("/").lower()

    # Usar la combinación más específica disponible
    if telefono:
        return f"tel_{telefono}"
    elif web and len(web) > 5:
        return f"web_{web[:50]}"
    elif nombre:
        return f"nombre_{nombre[:30]}"
    else:
        return f"raw_{str(lead)[:50]}"


def _normalizar(texto: str) -> str:
    """Normaliza texto para comparación."""
    if not texto:
        return ""
    # Minúsculas, sin acentos, sin caracteres especiales
    texto = texto.lower().strip()
    reemplazos = {"á": "a", "é": "e", "í": "i", "ó": "o", "ú": "u", "ñ": "n"}
    for orig, repl in reemplazos.items():
        texto = texto.replace(orig, repl)
    texto = re.sub(r'[^\w\s]', '', texto)
    texto = re.sub(r'\s+', ' ', texto)
    return texto


def _combinar(lead1: dict, lead2: dict) -> dict:
    """Combina dos leads del mismo negocio, priorizando datos no vacíos."""
    combinado = lead1.copy()
    for key, value in lead2.items():
        if value and not combinado.get(key):
            combinado[key] = value
        elif key == "fuente" and value != combinado.get(key):
            # Concatenar fuentes
            fuentes = combinado.get("fuente", "")
            if value not in fuentes:
                combinado["fuente"] = f"{fuentes} + {value}"
    return combinado


def _puntaje_completitud(lead: dict) -> int:
    """Puntaje basado en cuántos campos tiene llenos."""
    campos_importantes = ["nombre", "telefono", "email", "web", "direccion", "instagram", "rating"]
    return sum(1 for campo in campos_importantes if lead.get(campo))
