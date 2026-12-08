"""
Exportador de leads a CSV
"""

import os
import csv
from datetime import datetime
from utils.logger import setup_logger

logger = setup_logger()

COLUMNAS = [
    "puntaje",
    "grado",
    "sector",
    "nombre",
    "telefono",
    "email",
    "web",
    "instagram",
    "instagram_url",
    "seguidores_ig",
    "direccion",
    "rating",
    "total_reseñas",
    "facebook",
    "descripcion",
    "bio_ig",
    "fuente",
    "angulo",
    "mensaje",
]


def export_to_csv(leads: list, rubro: str, ciudad: str, output_path: str = None, campos: list = None) -> str:
    """Exporta leads a un archivo CSV. `campos` permite elegir qué columnas incluir."""
    os.makedirs("results", exist_ok=True)

    columnas = [c for c in COLUMNAS if c in campos] if campos else COLUMNAS

    if not output_path:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        rubro_fmt = rubro.replace(" ", "_").lower()
        ciudad_fmt = ciudad.split(",")[0].split(" ")[0].replace(" ", "_").lower() or "busqueda"
        output_path = f"results/{rubro_fmt}_{ciudad_fmt}_{timestamp}.csv"

    with open(output_path, "w", newline="", encoding="utf-8-sig") as f:
        writer = csv.DictWriter(f, fieldnames=columnas, extrasaction="ignore")
        writer.writeheader()

        for lead in leads:
            # Asegurar que todas las columnas existen
            row = {col: lead.get(col, "") for col in columnas}
            writer.writerow(row)

    logger.info(f"✅ Exportado: {output_path} ({len(leads)} leads)")
    return output_path
