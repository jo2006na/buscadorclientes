#!/usr/bin/env python3
"""
Health Client Finder - Montevideo, Uruguay
Busca clínicas y negocios de salud en múltiples fuentes
"""

import argparse
import os
from dotenv import load_dotenv

# Cargar variables de entorno desde .env antes de importar scrapers
load_dotenv()

from scrapers.google_maps import scrape_google_maps
from scrapers.yellowpages import scrape_yellowpages
from scrapers.yelp_scraper import scrape_yelp
from scrapers.instagram import scrape_instagram
from scrapers.web_scraper import scrape_websites
from scrapers.google_search import scrape_google_search
from scrapers.mercadolibre import scrape_mercadolibre
from utils.deduplicator import deduplicate
from utils.exporter import export_to_csv
from utils.logger import setup_logger

logger = setup_logger()

RUBROS_SALUD = [
    "clinica", "odontologia", "fisioterapia", "psicologia",
    "oftalmologia", "dermatologia", "pediatria", "ginecologia",
    "traumatologia", "cardiologia", "nutricion", "laboratorio",
    "farmacia", "optica", "veterinaria", "spa salud"
]

def main():
    import sys
    # Forzar UTF-8 en la salida de consola para evitar UnicodeEncodeError en Windows
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    if hasattr(sys.stderr, 'reconfigure'):
        sys.stderr.reconfigure(encoding='utf-8')

    # Si se ejecuta sin argumentos adicionales, solicitar datos interactivamente
    if len(sys.argv) == 1:
        print("\n" + "="*60)
        print("🏥  HEALTH CLIENT FINDER (MODO PROGRAMA INTERACTIVO)")
        print("="*60)
        
        # Solicitar Rubro
        default_rubro = "clinica"
        rubro = input(f"📝 Ingrese el rubro/negocio a buscar (ej: clinica, uniformes de colegios) [Por defecto: {default_rubro}]: ").strip()
        if not rubro:
            rubro = default_rubro
            
        # Solicitar Ciudad
        default_ciudad = os.getenv("DEFAULT_CIUDAD", "Montevideo Uruguay")
        ciudad = input(f"📍 Ingrese la ciudad, departamento o país (ej: Maldonado, Uruguay) [Por defecto: {default_ciudad}]: ").strip()
        if not ciudad:
            ciudad = default_ciudad
            
        # Solicitar cantidad máxima
        default_max = int(os.getenv("DEFAULT_MAX_RESULTADOS", "50"))
        max_input = input(f"📊 Cantidad máxima de resultados a buscar [Por defecto: {default_max}]: ").strip()
        try:
            max_resultados = int(max_input) if max_input else default_max
        except ValueError:
            max_resultados = default_max
            
        fuentes = ["google", "yellowpages", "yelp", "instagram", "web", "google_search", "mercadolibre"]
        output = None
    else:
        # Modo línea de comandos original
        parser = argparse.ArgumentParser(
            description="🏥 Health Client Finder - Encuentra clientes de cualquier rubro"
        )
        parser.add_argument(
            "--rubro",
            type=str,
            default="clinica",
            help="Rubro a buscar"
        )
        parser.add_argument(
            "--ciudad",
            type=str,
            default=os.getenv("DEFAULT_CIUDAD", "Montevideo Uruguay"),
            help="Ciudad a buscar"
        )
        parser.add_argument(
            "--fuentes",
            nargs="+",
            default=["google", "yellowpages", "yelp", "instagram", "web", "google_search", "mercadolibre"],
            choices=["google", "yellowpages", "yelp", "instagram", "web", "google_search", "mercadolibre"],
            help="Fuentes a usar"
        )
        parser.add_argument(
            "--max-resultados",
            type=int,
            default=int(os.getenv("DEFAULT_MAX_RESULTADOS", "50")),
            help="Máximo de resultados"
        )
        parser.add_argument(
            "--output",
            type=str,
            default=None,
            help="Nombre del archivo CSV de salida"
        )
        args = parser.parse_args()
        rubro = args.rubro
        ciudad = args.ciudad
        fuentes = args.fuentes
        max_resultados = args.max_resultados
        output = args.output

    print("\n" + "="*60)
    print("🏥  HEALTH CLIENT FINDER - Procesando búsqueda...")
    print("="*60)
    print(f"📌 Rubro:    {rubro}")
    print(f"📍 Ciudad:   {ciudad}")
    print(f"🔍 Fuentes:  {', '.join(fuentes)}")
    print(f"📊 Máx/fuente: {max_resultados}")
    print("="*60 + "\n")

    todos_los_leads = []

    # --- GOOGLE MAPS ---
    if "google" in fuentes:
        print("🗺️  Buscando en Google Maps...")
        leads = scrape_google_maps(rubro, ciudad, max_resultados)
        print(f"   ✅ {len(leads)} resultados encontrados")
        todos_los_leads.extend(leads)

    # --- GOOGLE SEARCH ---
    if "google_search" in fuentes:
        print("🔎 Buscando en Google Search...")
        leads = scrape_google_search(rubro, ciudad, max_resultados)
        print(f"   ✅ {len(leads)} resultados encontrados")
        todos_los_leads.extend(leads)

    # --- YELLOW PAGES ---
    if "yellowpages" in fuentes:
        print("📒 Buscando en Yellow Pages Uruguay (Páginas Amarillas)...")
        leads = scrape_yellowpages(rubro, ciudad, max_resultados)
        print(f"   ✅ {len(leads)} resultados encontrados")
        todos_los_leads.extend(leads)

    # --- YELP ---
    if "yelp" in fuentes:
        print("⭐ Buscando en Yelp...")
        leads = scrape_yelp(rubro, ciudad, max_resultados)
        print(f"   ✅ {len(leads)} resultados encontrados")
        todos_los_leads.extend(leads)

    # --- WEB SCRAPER ---
    if "web" in fuentes:
        print("🌐 Extrayendo datos de contacto de los sitios web encontrados (Emails y Celulares)...")
        # Toma los sitios web encontrados en otras fuentes
        sitios = [l.get("web") for l in todos_los_leads if l.get("web")]
        leads = scrape_websites(sitios)  # Sin límite para extraer de todos los sitios
        print(f"   ✅ Datos enriquecidos de {len(leads)} sitios web")
        # Merge con leads existentes
        web_dict = {l["web"]: l for l in leads if l.get("web")}
        for lead in todos_los_leads:
            if lead.get("web") in web_dict:
                lead.update({k: v for k, v in web_dict[lead["web"]].items() if v and not lead.get(k)})

    # --- INSTAGRAM ---
    if "instagram" in fuentes:
        print("📸 Buscando en Instagram...")
        leads = scrape_instagram(rubro, ciudad, max_resultados)
        print(f"   ✅ {len(leads)} perfiles encontrados")
        todos_los_leads.extend(leads)

    # --- MERCADOLIBRE ---
    if "mercadolibre" in fuentes:
        print("🛍️  Buscando en MercadoLibre Uruguay...")
        leads = scrape_mercadolibre(rubro, ciudad, max_resultados)
        print(f"   ✅ {len(leads)} resultados encontrados")
        todos_los_leads.extend(leads)

    # --- DEDUPLICAR ---
    print(f"\n🔄 Deduplicando {len(todos_los_leads)} resultados...")
    leads_unicos = deduplicate(todos_los_leads)
    print(f"   ✅ {len(leads_unicos)} leads únicos")

    # --- EXPORTAR ---
    output_file = export_to_csv(leads_unicos, rubro, ciudad, output)

    print("\n" + "="*60)
    print(f"🎉 ¡Listo! {len(leads_unicos)} leads exportados a:")
    print(f"   📁 {output_file}")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
