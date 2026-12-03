import os
from dotenv import load_dotenv

load_dotenv()

GEMINI_API_KEY = os.getenv("GEMINI_API_KEY", "")
MODELO = os.getenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
TAMANO_LOTE = 10
MAX_REINTENTOS = 3

SECRETARIA_DEFAULT = "Atención al ciudadano / Otros"
SECRETARIAS = {
"Obras Públicas e Infraestructura": "Huecos, vías, andenes, puentes, alumbrado público, parques.",
    "Ambiente y Servicios Públicos": "Basuras, quemas, contaminación, aguas negras, acueducto, poda de árboles.",
    "Salud": "Hospital, EPS, medicamentos, vacunación, brotes, comida en mal estado.",
    "Seguridad y Convivencia": "Atracos, amenazas, violencia, drogas, ruido, policía.",
    "Movilidad": "Tránsito, semáforos, señalización, comparendos, parqueo indebido.",
    "Educación": "Colegios públicos, docentes, cupos, transporte escolar.",
    "Desarrollo Social": "Adulto mayor, subsidios, ayudas a familias vulnerables.",
    "Hacienda": "Impuestos, paz y salvos, cobros indebidos.",
    "Planeación": "Licencias, construcciones ilegales, estratificación, uso del suelo.",
    SECRETARIA_DEFAULT: "Consultas generales o mensajes que no encajan en otra secretaría.",
}

URGENCIAS = ["Crítica", "Alta", "Media", "Baja"]

DIAS_LEGALES = 15

DIAS_META = {"Crítica": 1, "Alta": 3, "Media": 8, "Baja": 12}
PESO_URGENCIA = {"Crítica": 100, "Alta": 70, "Media": 40, "Baja": 10}
UMBRAL_CONFIANZA = 0.6


