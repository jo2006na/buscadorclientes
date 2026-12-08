"""
Puntaje de prospectos para Tippy Bordados.

Adaptado del método de puntaje de ai-sales-team-claude
(github.com/zubair-trabzada/ai-sales-team-claude), pero en español y
pensado para la venta B2B de bordado, uniformes y marroquinería en Uruguay.

Usa solo los datos que ya traen los scrapers (nombre, descripción, bio,
reseñas, seguidores, contacto). No hace pedidos extra a internet.

Puntaje 0-100 = promedio ponderado de 4 categorías:
    Encaje con Tippy      35%  ¿El rubro compra uniformes, bolsos o merch?
    Tamaño / señales      20%  Reseñas, seguidores, varias sedes
    Acceso a contacto     25%  Celular (WhatsApp), email, teléfono, Instagram
    Ganchos para el pitch 20%  Datos para personalizar el primer mensaje
"""

import re
import unicodedata

PESOS = {"encaje": 0.35, "tamano": 0.20, "contacto": 0.25, "ganchos": 0.20}

# Sectores, de mejor a peor encaje con Tippy. Cada uno trae palabras clave,
# puntaje de encaje (0-100) y el ángulo de venta sugerido.
SECTORES = [
    {
        "id": "salud_grande",
        "publico": "mutualistas y hospitales",
        "nombre": "Salud (mutualista / hospital)",
        "claves": ["mutualista", "hospital", "sanatorio", "casmu", "asociacion espanola",
                   "medica uruguaya", "britanico", "smi", "cosem", "circulo catolico",
                   "evangelico", "iamc", "seguro integral", "asistencial"],
        "encaje": 100,
        "angulo": "bordado de nombre y servicio en ambos y uniformes por sector, y bolsos para equipos domiciliarios",
    },
    {
        "id": "emergencia",
        "publico": "emergencias móviles",
        "nombre": "Emergencia móvil",
        "claves": ["emergencia", "ucm", "semm", "emergencia movil", "ambulancia", "1727", "sum"],
        "encaje": 95,
        "angulo": "mochilas y bolsos técnicos a medida con logo, y bordado de identificación en uniformes",
    },
    {
        "id": "salud",
        "publico": "clínicas y laboratorios",
        "nombre": "Salud (clínica / laboratorio)",
        "claves": ["clinica", "laboratorio", "policlinica", "centro medico", "odontolog",
                   "fisioterap", "kinesiolog", "diagnostico", "imagenolog", "residencial",
                   "enfermeria", "veterinari", "optica", "farmacia"],
        "encaje": 85,
        "angulo": "ambos bordados con logo y nombre para todo el equipo, con reposición rápida",
    },
    {
        "id": "educacion",
        "publico": "colegios e institutos",
        "nombre": "Educación",
        "claves": ["colegio", "escuela", "liceo", "instituto", "jardin", "universidad",
                   "facultad", "kinder"],
        "encaje": 80,
        "angulo": "escudos bordados, uniformes y mochilas con logo para alumnos y personal",
    },
    {
        "id": "servicios_tecnicos",
        "publico": "empresas de servicios técnicos",
        "nombre": "Servicios técnicos / industria",
        "claves": ["seguridad", "vigilancia", "limpieza", "mantenimiento", "electric",
                   "sanitari", "logistica", "transporte", "constructora", "industria",
                   "taller", "fabrica", "frigorifico"],
        "encaje": 75,
        "angulo": "uniformes de trabajo bordados y bolsos de herramientas de cuero o lona con logo",
    },
    {
        "id": "gastronomia_hoteleria",
        "publico": "restaurantes y hoteles",
        "nombre": "Gastronomía / hotelería",
        "claves": ["restaurant", "hotel", "parrilla", "cafe", "bar", "catering", "panaderia",
                   "confiteria", "hostel"],
        "encaje": 65,
        "angulo": "delantales, chaquetas y gorros bordados con la marca",
    },
    {
        "id": "corporativo",
        "publico": "empresas",
        "nombre": "Empresa / corporativo",
        "claves": ["s.a.", "srl", "estudio", "consultora", "banco", "cooperativa",
                   "inmobiliaria", "agencia", "empresa", "corporativo"],
        "encaje": 60,
        "angulo": "merchandising bordado y kits de bienvenida para el equipo o clientes",
    },
    {
        "id": "marca_moda",
        "publico": "marcas de ropa",
        "nombre": "Marca de ropa / streetwear",
        "claves": ["streetwear", "indumentaria", "ropa", "moda", "clothing", "brand", "tienda"],
        "encaje": 70,
        "angulo": "producción de bordado para sus colecciones, con muestras rápidas y buenos tiempos",
    },
]

SECTOR_OTRO = {
    "id": "otro",
        "publico": "empresas de distintos rubros",
    "nombre": "Otro",
    "claves": [],
    "encaje": 35,
    "angulo": "bordado de uniformes o merchandising con su logo",
}

# Palabras que muestran tamaño o varias sedes
CLAVES_TAMANO = ["sedes", "sucursales", "filiales", "todo el pais", "interior", "socios",
                 "afiliados", "funcionarios", "equipo de", "mas de"]

# Palabras que dan un gancho concreto para el primer mensaje
CLAVES_GANCHO = ["uniforme", "equipo", "domicili", "personal", "staff", "aniversario",
                 "evento", "congreso", "jornada", "nuevo", "inaugura", "apertura", "plan"]

PATRON_CELULAR_UY = re.compile(r"(?:\+?598[\s\-]?)?0?9\d[\s\-]?\d{3}[\s\-]?\d{3}")


def _norm(texto) -> str:
    texto = str(texto or "").lower()
    texto = unicodedata.normalize("NFKD", texto)
    return "".join(c for c in texto if not unicodedata.combining(c))


def _num(valor) -> float:
    """Convierte '1.234', '2,5k', '' a número."""
    s = _norm(valor).replace(" ", "")
    if not s:
        return 0.0
    mult = 1
    if s.endswith("k"):
        mult, s = 1000, s[:-1]
    elif s.endswith("m"):
        mult, s = 1_000_000, s[:-1]
    s = s.replace(".", "").replace(",", ".") if mult == 1 else s.replace(",", ".")
    try:
        return float(re.sub(r"[^\d.]", "", s) or 0) * mult
    except ValueError:
        return 0.0


def _contiene(texto: str, claves) -> bool:
    """True si alguna clave aparece al inicio de una palabra (evita 'sum' en 'consumo')."""
    return any(re.search(r"(?<![a-z0-9])" + re.escape(c), texto) for c in claves)


def detectar_sector(lead: dict, rubro: str = "") -> dict:
    """Elige el sector según nombre, descripción y bio; si no, según el rubro buscado."""
    texto = _norm(" ".join([lead.get("nombre", ""), lead.get("descripcion", ""),
                            lead.get("bio_ig", ""), lead.get("web", "")]))
    for sector in SECTORES:
        if _contiene(texto, sector["claves"]):
            return sector
    rubro_n = _norm(rubro)
    for sector in SECTORES:
        if _contiene(rubro_n, sector["claves"]):
            return sector
    return SECTOR_OTRO


def _puntaje_tamano(lead: dict) -> int:
    puntos = 0
    reseñas = _num(lead.get("total_reseñas"))
    if reseñas >= 500:
        puntos += 45
    elif reseñas >= 100:
        puntos += 35
    elif reseñas >= 30:
        puntos += 20
    elif reseñas > 0:
        puntos += 10

    seguidores = _num(lead.get("seguidores_ig"))
    if seguidores >= 20000:
        puntos += 35
    elif seguidores >= 5000:
        puntos += 25
    elif seguidores >= 1000:
        puntos += 15
    elif seguidores > 0:
        puntos += 5

    texto = _norm(" ".join([lead.get("descripcion", ""), lead.get("bio_ig", "")]))
    if _contiene(texto, CLAVES_TAMANO):
        puntos += 20
    if lead.get("web"):
        puntos += 10  # tener web propia suele indicar empresa establecida
    return min(100, puntos)


def _puntaje_contacto(lead: dict) -> int:
    puntos = 0
    telefono = str(lead.get("telefono", ""))
    if PATRON_CELULAR_UY.search(telefono):
        puntos += 40  # celular = WhatsApp directo
    elif telefono.strip():
        puntos += 25
    if str(lead.get("email", "")).strip():
        puntos += 35
    if str(lead.get("instagram", "")).strip():
        puntos += 15
    if str(lead.get("direccion", "")).strip():
        puntos += 10  # se puede ir en persona con muestras
    return min(100, puntos)


def _puntaje_ganchos(lead: dict) -> int:
    puntos = 0
    if str(lead.get("descripcion", "")).strip():
        puntos += 30
    if str(lead.get("bio_ig", "")).strip():
        puntos += 25
    if str(lead.get("web", "")).strip():
        puntos += 20
    texto = _norm(" ".join([lead.get("descripcion", ""), lead.get("bio_ig", ""),
                            lead.get("nombre", "")]))
    if _contiene(texto, CLAVES_GANCHO):
        puntos += 25
    return min(100, puntos)


def grado(puntaje: int) -> str:
    if puntaje >= 90:
        return "A+"
    if puntaje >= 75:
        return "A"
    if puntaje >= 60:
        return "B"
    if puntaje >= 40:
        return "C"
    return "D"


def _mensaje(lead: dict, sector: dict) -> str:
    nombre = (lead.get("nombre") or "").strip() or "su empresa"
    return (
        f"Hola, ¿qué tal? Soy Jose, de Tippy Bordados, taller de bordado y marroquinería "
        f"en Montevideo. Trabajamos con {sector['publico']} "
        f"y creo que podemos ayudar a {nombre} con {sector['angulo']}. "
        f"¿Con quién puedo hablar para acercarles muestras? Gracias."
    )


def puntuar(lead: dict, rubro: str = "") -> dict:
    """Agrega al lead: puntaje, grado, sector, angulo y mensaje sugerido."""
    sector = detectar_sector(lead, rubro)
    partes = {
        "encaje": sector["encaje"],
        "tamano": _puntaje_tamano(lead),
        "contacto": _puntaje_contacto(lead),
        "ganchos": _puntaje_ganchos(lead),
    }
    total = round(sum(partes[k] * PESOS[k] for k in PESOS))
    lead["puntaje"] = total
    lead["grado"] = grado(total)
    lead["sector"] = sector["nombre"]
    lead["angulo"] = sector["angulo"]
    lead["mensaje"] = _mensaje(lead, sector)
    return lead


def puntuar_todos(leads: list, rubro: str = "") -> list:
    """Puntúa todos los leads y los ordena de mayor a menor puntaje."""
    for lead in leads:
        puntuar(lead, rubro)
    return sorted(leads, key=lambda l: l.get("puntaje", 0), reverse=True)
