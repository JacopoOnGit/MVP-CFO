"""Global configuration for the MVP CFO application."""

import os
from dotenv import load_dotenv

load_dotenv()

# --- Database ---
DATABASE_URL = "sqlite:///mvp_cfo.db"

# --- Default cost assumptions for CNC manufacturing ---
ENERGY_COST_PER_KWH = 0.25  # €/kWh — industrial electricity in Italy

# Overhead allocation coefficient (indirect costs / direct costs)
# Typical range for CNC job shops: 0.15 — 0.35
DEFAULT_OVERHEAD_COEFFICIENT = 0.25

# Default markup on full cost (15–40% typical for contoterzisti CNC)
DEFAULT_MARKUP_PERCENT = 0.25

# Default material waste percentages by type
DEFAULT_WASTE_PERCENT = {
    "acciaio": 5.0,
    "alluminio": 4.0,
    "lega": 6.0,
    "plastica": 3.0,
    "altro": 4.0,
}

# Fixed cost categories (Italian chart of accounts)
CATEGORIE_COSTI_FISSI = [
    "Affitto capannone",
    "Stipendi personale indiretto",
    "Consulenze (commercialista, legale)",
    "Assicurazioni",
    "Utenze (luce, gas, acqua)",
    "Manutenzione ordinaria",
    "Licenze software (CAD/CAM, ERP)",
    "Ammortamenti",
    "Spese amministrative",
    "Spese commerciali / marketing",
    "Altri costi fissi",
]

# CNC machine types
TIPI_MACCHINARI = [
    "Tornio CNC",
    "Fresa CNC",
    "Centro di lavoro",
    "Taglio laser",
    "Piegatrice CNC",
    "Elettroerosione",
    "Rettifica CNC",
    "Altro",
]

# Job statuses
STATI_COMMESSA = [
    "Preventivo",
    "Confermata",
    "In lavorazione",
    "Completata",
    "Fatturata",
    "Annullata",
]

# --- AI Chatbot (DeepSeek) ---
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com/v1")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
