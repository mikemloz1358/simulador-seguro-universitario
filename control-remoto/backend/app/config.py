"""Configuración central del backend.

Todos los valores vienen de variables de entorno (ver .env.example).
No hay hostnames, puertos ni rutas inventadas en el código: lo que no esté
configurado falla con un mensaje claro en el momento en que se necesita.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent.parent


def requerida(nombre: str) -> str:
    """Devuelve una variable de entorno obligatoria o falla con mensaje claro."""
    valor = os.getenv(nombre, "").strip()
    if not valor:
        raise RuntimeError(
            f"Falta la variable de entorno {nombre} — cópiala de .env.example y complétala."
        )
    return valor


# --- App / auth -------------------------------------------------------------
APP_PASSWORD = os.getenv("APP_PASSWORD", "")
APP_SECRET = os.getenv("APP_SECRET", "")
SESSION_TTL_HORAS = int(os.getenv("SESSION_TTL_HORAS", "720"))  # 30 días

# --- Persistencia -----------------------------------------------------------
DATA_DIR = Path(os.getenv("DATA_DIR", str(BASE_DIR / "data")))
DB_PATH = DATA_DIR / "jobs.db"

# --- Torres (agentes por Tailscale) ----------------------------------------
# Los hosts se completan en .env: nombre MagicDNS o IP 100.x de cada torre.
AGENT_PORT = int(os.getenv("AGENT_PORT", "8787"))
AGENT_TOKEN = os.getenv("AGENT_TOKEN", "")

TOWERS = {
    "aureum": {"nombre": "Torre Aureum", "cli": "Claude Code", "host_env": "AUREUM_HOST"},
    "igneo": {"nombre": "Torre Igneo", "cli": "Codex", "host_env": "IGNEO_HOST"},
}


def tower_base_url(torre: str) -> str:
    host = requerida(TOWERS[torre]["host_env"])
    return f"http://{host}:{AGENT_PORT}"


# --- Mercurio / vault -------------------------------------------------------
# MERCURIO_MODE=http  → habla con la API de Mercurio (default).
# MERCURIO_MODE=fs    → lee el vault directo del filesystem (VAULT_PATH).
MERCURIO_MODE = os.getenv("MERCURIO_MODE", "http").strip().lower()
MERCURIO_BASE_URL = os.getenv("MERCURIO_BASE_URL", "")
MERCURIO_TOKEN = os.getenv("MERCURIO_TOKEN", "")
# Plantillas de endpoint, ajustables sin tocar código si la API real difiere.
MERCURIO_LIST_ENDPOINT = os.getenv("MERCURIO_LIST_ENDPOINT", "/list?path={path}")
MERCURIO_READ_ENDPOINT = os.getenv("MERCURIO_READ_ENDPOINT", "/read?path={path}")
VAULT_PATH = os.getenv("VAULT_PATH", "")
TABLERO_PATH = os.getenv("TABLERO_PATH", "02_Escritorio/Tablero")

# --- Poller de trabajos -----------------------------------------------------
POLL_INTERVAL_SEG = float(os.getenv("POLL_INTERVAL_SEG", "5"))

# --- Frontend build (servido por el backend) --------------------------------
FRONTEND_DIST = Path(os.getenv("FRONTEND_DIST", str(BASE_DIR.parent / "frontend" / "dist")))
