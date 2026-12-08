# 🏥 Health Client Finder — Montevideo, Uruguay

Herramienta de línea de comandos en Python para encontrar clientes del **rubro salud** en Montevideo. Combina **6 fuentes** para darte los datos más completos posibles.

---

## 📦 Fuentes de datos

| Fuente | Qué extrae |
|---|---|
| 🗺️ **Google Maps** | Nombre, dirección, teléfono, web, rating, reseñas |
| 🔎 **Google Search** | Sitios web, teléfono, email desde snippets |
| 📒 **Páginas Amarillas UY** | Nombre, teléfono, email, dirección, categoría |
| ⭐ **Yelp** | Nombre, teléfono, rating, dirección |
| 🌐 **Sitios Web** | Email, teléfono, Instagram, Facebook, dirección |
| 📸 **Instagram** | Perfil, seguidores, bio, email, teléfono |

---

## 🚀 Instalación

```bash
# 1. Clonar o descargar el repositorio
cd health-client-finder

# 2. Instalar dependencias
pip install -r requirements.txt

# 3. Configurar variables de entorno (opcional pero recomendado)
cp .env.example .env
# Editar .env y agregar tu GOOGLE_API_KEY
```

---

## ▶️ Uso

### 🖥️ Modo fácil (recomendado): interfaz web

Hacé **doble clic en `INICIAR.bat`** — se abre solo en el navegador (http://localhost:5000).

Desde ahí podés:
1. Escribir el **rubro** y la **ciudad** que quieras
2. Elegir con casillas en **qué plataformas** buscar
3. Elegir con casillas **qué datos capturar** (los que no se encuentren quedan en blanco)
4. Ver el progreso en vivo, la tabla de resultados y **descargar el CSV** con un botón

También podés arrancarlo manualmente con `python app.py`.

### Modo línea de comandos

### Búsqueda básica
```bash
python main.py --rubro "clinica dental"
```

### Con todos los parámetros
```bash
python main.py --rubro "fisioterapia" --ciudad "Montevideo Uruguay" --max-resultados 100
```

### Solo algunas fuentes
```bash
python main.py --rubro "psicologia" --fuentes google instagram web
```

### Guardar con nombre específico
```bash
python main.py --rubro "odontologia" --output results/mis_leads.csv
```

---

## 📋 Rubros disponibles

```
clinica          odontologia      fisioterapia     psicologia
oftalmologia     dermatologia     pediatria        ginecologia
traumatologia    cardiologia      nutricion        laboratorio
farmacia         optica           veterinaria      spa salud
```

---

## 📊 Resultado (CSV)

El archivo CSV generado incluye estas columnas:

| Campo | Descripción |
|---|---|
| `nombre` | Nombre del negocio |
| `telefono` | Número de teléfono |
| `email` | Email de contacto |
| `web` | Sitio web |
| `instagram` | Usuario de Instagram (@usuario) |
| `instagram_url` | URL completa del perfil |
| `seguidores_ig` | Cantidad de seguidores |
| `direccion` | Dirección física |
| `rating` | Puntuación (Google/Yelp) |
| `total_reseñas` | Cantidad de reseñas |
| `facebook` | Página de Facebook |
| `fuente` | De dónde se obtuvo el dato |
| `puntaje` | Puntaje para Tippy, de 0 a 100 (ver abajo) |
| `grado` | A+ (90+), A (75+), B (60+), C (40+), D |
| `sector` | Sector detectado (mutualista, emergencia, clínica, colegio...) |
| `angulo` | Qué ofrecerle a ese sector |
| `mensaje` | Primer mensaje de WhatsApp listo para mandar |

Los resultados salen **ordenados por puntaje**: los mejores prospectos arriba.

### 🎯 Puntaje para Tippy

Adaptado del método de [ai-sales-team-claude](https://github.com/zubair-trabzada/ai-sales-team-claude), en español y para venta B2B de bordado en Uruguay. Usa solo los datos que ya trae la búsqueda, sin consultas extra.

| Categoría | Peso | Qué mide |
|---|---|---|
| Encaje con Tippy | 35% | Si el rubro compra uniformes, bolsos o merch (mutualistas y emergencias arriba) |
| Tamaño / señales | 20% | Reseñas, seguidores, varias sedes, web propia |
| Acceso a contacto | 25% | Celular (WhatsApp), email, teléfono, Instagram, dirección |
| Ganchos para el pitch | 20% | Descripción, bio, web y palabras como "equipo" o "domiciliario" |

Los sectores, palabras clave y mensajes se editan en `utils/scorer.py`.

---

## 🔑 Google API Key (opcional)

Sin API key el script funciona igual usando OpenStreetMap y DuckDuckGo.  
**Con API key de Google obtenés muchos más resultados y más precisos.**

1. Ir a [Google Cloud Console](https://console.cloud.google.com/)
2. Crear un proyecto nuevo
3. Habilitar **Places API**
4. Crear credencial → API Key
5. Pegar en `.env` → `GOOGLE_API_KEY=tu_clave_aqui`

> 💡 Google da **$200 USD de crédito mensual gratis**, suficiente para ~40.000 búsquedas.

---

## 📁 Estructura del proyecto

```
health-client-finder/
├── main.py                    # Punto de entrada CLI
├── requirements.txt
├── .env.example               # Plantilla de configuración
├── scrapers/
│   ├── google_maps.py         # Google Maps / Places API
│   ├── google_search.py       # DuckDuckGo Search
│   ├── yellowpages.py         # Páginas Amarillas Uruguay
│   ├── yelp_scraper.py        # Yelp
│   ├── web_scraper.py         # Sitios web (email, tel, redes)
│   └── instagram.py           # Perfiles Instagram
├── utils/
│   ├── deduplicator.py        # Elimina duplicados
│   ├── exporter.py            # Exporta a CSV
│   ├── scorer.py              # Puntaje de prospectos para Tippy
│   └── logger.py              # Logs
├── results/                   # CSVs generados aquí
└── logs/                      # Logs del scraper
```

---

## ⚠️ Notas importantes

- **Instagram** puede bloquear requests frecuentes. Si falla, esperá unos minutos.
- **Yelp** tiene poca cobertura en Uruguay; puede traer pocos resultados.
- **Páginas Amarillas UY** es la fuente más confiable para Uruguay.
- Respetar los términos de uso de cada sitio. Usar con moderación.

---

## 💡 Tips para conseguir más leads

1. Buscá varios rubros relacionados: `"clinica"`, `"centro medico"`, `"consultorio"`
2. Combiná búsquedas: `"odontologia"` + `"dentista"` + `"ortodoncia"`
3. Usá el CSV en herramientas como **Apollo.io** o **Hunter.io** para enriquecer emails
4. Filtrá por `rating` alto para priorizar negocios activos

---

*Desarrollado para encontrar clientes del rubro salud en Montevideo, Uruguay* 🇺🇾
