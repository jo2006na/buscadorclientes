#!/usr/bin/env python3
"""
Buscador de Clientes - Interfaz Web
Aplicación fácil de usar para buscar clientes de cualquier rubro
en múltiples plataformas. Ejecutar y abrir http://localhost:5000
"""

import os
import sys
import threading
import traceback
import webbrowser

# Cuando corre empaquetado como .exe (PyInstaller), los datos van junto al
# ejecutable y las plantillas quedan dentro del paquete temporal.
if getattr(sys, "frozen", False):
    BASE_DIR = os.path.dirname(sys.executable)
    TEMPLATE_DIR = os.path.join(sys._MEIPASS, "templates")
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))
    TEMPLATE_DIR = os.path.join(BASE_DIR, "templates")

# Trabajar siempre desde la carpeta del programa (results/, logs/, .env)
os.chdir(BASE_DIR)

from dotenv import load_dotenv

load_dotenv()

from flask import Flask, render_template, request, jsonify, send_file

from scrapers.google_maps import scrape_google_maps
from scrapers.yellowpages import scrape_yellowpages
from scrapers.yelp_scraper import scrape_yelp
from scrapers.instagram import scrape_instagram
from scrapers.web_scraper import scrape_websites
from scrapers.google_search import scrape_google_search
from utils.deduplicator import deduplicate
from utils.exporter import export_to_csv, COLUMNAS
from utils.scorer import puntuar_todos
from utils.logger import setup_logger

logger = setup_logger()

app = Flask(__name__, template_folder=TEMPLATE_DIR)

# --- Catálogo de fuentes y campos disponibles ---

FUENTES = [
    {"id": "google",        "nombre": "Google Maps",        "desc": "Nombre, dirección, teléfono, web, puntuación"},
    {"id": "google_search", "nombre": "Google Search",      "desc": "Sitios web, teléfonos y emails desde resultados de búsqueda"},
    {"id": "yellowpages",   "nombre": "Páginas Amarillas",  "desc": "Directorio de empresas (la más confiable en Uruguay)"},
    {"id": "yelp",          "nombre": "Yelp",               "desc": "Negocios con reseñas (poca cobertura en Uruguay)"},
    {"id": "instagram",     "nombre": "Instagram",          "desc": "Perfiles de negocios, seguidores, bio y contacto"},
    {"id": "web",           "nombre": "Sitios web",         "desc": "Extrae emails y teléfonos de las webs encontradas"},
]

CAMPOS = [
    {"id": "puntaje",       "nombre": "Puntaje para Tippy (0-100)"},
    {"id": "grado",         "nombre": "Grado (A+ a D)"},
    {"id": "sector",        "nombre": "Sector detectado"},
    {"id": "nombre",        "nombre": "Nombre del negocio"},
    {"id": "telefono",      "nombre": "Teléfono"},
    {"id": "email",         "nombre": "Email"},
    {"id": "web",           "nombre": "Sitio web"},
    {"id": "direccion",     "nombre": "Dirección"},
    {"id": "instagram",     "nombre": "Instagram (@usuario)"},
    {"id": "instagram_url", "nombre": "Link de Instagram"},
    {"id": "seguidores_ig", "nombre": "Seguidores de Instagram"},
    {"id": "facebook",      "nombre": "Facebook"},
    {"id": "rating",        "nombre": "Puntuación (estrellas)"},
    {"id": "total_reseñas", "nombre": "Cantidad de reseñas"},
    {"id": "descripcion",   "nombre": "Descripción"},
    {"id": "bio_ig",        "nombre": "Bio de Instagram"},
    {"id": "fuente",        "nombre": "Fuente del dato"},
    {"id": "angulo",        "nombre": "Ángulo de venta sugerido"},
    {"id": "mensaje",       "nombre": "Mensaje de WhatsApp sugerido"},
]

CAMPOS_DEFAULT = ["puntaje", "grado", "sector", "nombre", "telefono", "email", "web", "direccion", "instagram", "fuente", "mensaje"]

# Fuentes que arrancan destildadas por defecto (ej. sitios caídos o muy lentos)
FUENTES_DESACTIVADAS_DEFAULT = ["yellowpages"]

# --- Estado de la búsqueda en curso ---

estado = {
    "activo": False,
    "terminado": False,
    "error": None,
    "mensaje": "",
    "paso": 0,
    "total_pasos": 0,
    "leads_encontrados": 0,
    "resultados": [],
    "campos": [],
    "csv": None,
}
lock = threading.Lock()


def _actualizar(**kwargs):
    with lock:
        estado.update(kwargs)


def _ejecutar_busqueda(rubro, ciudad, max_resultados, fuentes, campos):
    """Corre la búsqueda en un hilo aparte, actualizando el estado."""
    try:
        todos = []
        pasos = [f for f in fuentes]
        total = len(pasos) + 2  # + deduplicar/puntuar + exportar
        _actualizar(total_pasos=total)

        buscadores = {
            "google":        ("Buscando en Google Maps...",        lambda: scrape_google_maps(rubro, ciudad, max_resultados)),
            "google_search": ("Buscando en Google Search...",      lambda: scrape_google_search(rubro, ciudad, max_resultados)),
            "yellowpages":   ("Buscando en Páginas Amarillas...",  lambda: scrape_yellowpages(rubro, ciudad, max_resultados)),
            "yelp":          ("Buscando en Yelp...",               lambda: scrape_yelp(rubro, ciudad, max_resultados)),
            "instagram":     ("Buscando en Instagram...",          lambda: scrape_instagram(rubro, ciudad, max_resultados)),
        }

        paso_actual = 0
        for fuente_id in fuentes:
            if fuente_id == "web":
                continue  # se procesa al final (enriquece con lo ya encontrado)
            mensaje, funcion = buscadores[fuente_id]
            paso_actual += 1
            _actualizar(paso=paso_actual, mensaje=mensaje)
            try:
                leads = funcion()
                todos.extend(leads)
            except Exception as e:
                logger.error(f"Error en fuente {fuente_id}: {e}")
            _actualizar(leads_encontrados=len(todos))

        if "web" in fuentes:
            paso_actual += 1
            _actualizar(paso=paso_actual, mensaje="Extrayendo emails y teléfonos de los sitios web encontrados...")
            try:
                sitios = [l.get("web") for l in todos if l.get("web")]
                enriquecidos = scrape_websites(sitios)
                web_dict = {l["web"]: l for l in enriquecidos if l.get("web")}
                for lead in todos:
                    if lead.get("web") in web_dict:
                        lead.update({k: v for k, v in web_dict[lead["web"]].items() if v and not lead.get(k)})
            except Exception as e:
                logger.error(f"Error enriqueciendo webs: {e}")

        paso_actual += 1
        _actualizar(paso=paso_actual, mensaje="Eliminando duplicados y puntuando prospectos...")
        unicos = deduplicate(todos)
        unicos = puntuar_todos(unicos, rubro)  # ordena: mejores prospectos primero

        paso_actual += 1
        _actualizar(paso=paso_actual, mensaje="Guardando archivo...")
        csv_path = export_to_csv(unicos, rubro, ciudad, campos=campos)

        # Filtrar resultados a los campos elegidos para mostrar en pantalla
        resultados = [{c: (lead.get(c, "") or "") for c in campos} for lead in unicos]

        _actualizar(
            activo=False,
            terminado=True,
            mensaje=f"¡Listo! Se encontraron {len(unicos)} clientes potenciales.",
            leads_encontrados=len(unicos),
            resultados=resultados,
            campos=campos,
            csv=os.path.abspath(csv_path),
        )
    except Exception as e:
        logger.error(traceback.format_exc())
        _actualizar(activo=False, terminado=True, error=str(e), mensaje=f"Ocurrió un error: {e}")


# --- Rutas ---

@app.route("/")
def index():
    return render_template(
        "index.html",
        fuentes=FUENTES,
        campos=CAMPOS,
        campos_default=CAMPOS_DEFAULT,
        fuentes_desactivadas=FUENTES_DESACTIVADAS_DEFAULT,
        ciudad_default=os.getenv("DEFAULT_CIUDAD", "Montevideo, Uruguay"),
        max_default=int(os.getenv("DEFAULT_MAX_RESULTADOS", "50")),
    )


@app.route("/api/buscar", methods=["POST"])
def api_buscar():
    with lock:
        if estado["activo"]:
            return jsonify({"ok": False, "error": "Ya hay una búsqueda en curso. Esperá a que termine."}), 409

    datos = request.get_json(force=True)
    rubro = (datos.get("rubro") or "").strip()
    ciudad = (datos.get("ciudad") or "").strip() or os.getenv("DEFAULT_CIUDAD", "Montevideo, Uruguay")
    fuentes = datos.get("fuentes") or []
    campos = datos.get("campos") or []
    try:
        max_resultados = max(1, min(500, int(datos.get("max_resultados") or 50)))
    except (TypeError, ValueError):
        max_resultados = 50

    if not rubro:
        return jsonify({"ok": False, "error": "Ingresá el rubro que querés buscar."}), 400
    fuentes = [f for f in fuentes if f in {x["id"] for x in FUENTES}]
    if not fuentes:
        return jsonify({"ok": False, "error": "Elegí al menos una plataforma donde buscar."}), 400
    campos = [c for c in [x["id"] for x in CAMPOS] if c in campos]  # respeta el orden de CAMPOS
    if not campos:
        return jsonify({"ok": False, "error": "Elegí al menos un dato a capturar."}), 400

    _actualizar(
        activo=True, terminado=False, error=None, mensaje="Iniciando búsqueda...",
        paso=0, total_pasos=1, leads_encontrados=0, resultados=[], campos=campos, csv=None,
    )
    hilo = threading.Thread(
        target=_ejecutar_busqueda,
        args=(rubro, ciudad, max_resultados, fuentes, campos),
        daemon=True,
    )
    hilo.start()
    return jsonify({"ok": True})


@app.route("/api/estado")
def api_estado():
    with lock:
        return jsonify(estado)


@app.route("/descargar")
def descargar():
    with lock:
        csv_path = estado.get("csv")
    if not csv_path or not os.path.exists(csv_path):
        return "Todavía no hay un archivo para descargar.", 404
    return send_file(csv_path, as_attachment=True, download_name=os.path.basename(csv_path))


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    puerto = int(os.getenv("PUERTO", "5000"))
    print("\n" + "=" * 60)
    print("  BUSCADOR DE CLIENTES - Interfaz Web")
    print(f"  Abriendo el navegador en:  http://localhost:{puerto}")
    print("  Para cerrar el programa: cerrá esta ventana")
    print("=" * 60 + "\n")
    threading.Timer(1.2, lambda: webbrowser.open(f"http://localhost:{puerto}")).start()
    app.run(host="127.0.0.1", port=puerto, debug=False)
