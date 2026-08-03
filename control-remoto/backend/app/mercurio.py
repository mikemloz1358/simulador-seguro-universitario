"""Cliente de Mercurio: el único punto de contacto con el vault.

Este módulo es EL lugar a adaptar si la API real de Mercurio difiere de lo
asumido aquí. Dos modos (MERCURIO_MODE):

  http (default) — habla con la API de Mercurio usando el acceso
      mercurio-claude-readonly. Se asumen dos endpoints, ajustables por
      variables de entorno sin tocar código:
        listar: GET {MERCURIO_BASE_URL}{MERCURIO_LIST_ENDPOINT}   p.ej. /list?path=02_Escritorio/Tablero
        leer:   GET {MERCURIO_BASE_URL}{MERCURIO_READ_ENDPOINT}   p.ej. /read?path=.../archivo.md
      Auth: header "Authorization: Bearer {MERCURIO_TOKEN}".
      La respuesta de listar se tolera en varias formas: lista de strings,
      lista de objetos con name/path/file, u objeto {"files": [...]}.
      La de leer: texto plano, u objeto {"content"|"contenido"|"text": ...}.

  fs — lee el vault directo del filesystem del VPS ($VAULT_PATH), útil como
      respaldo o si Mercurio expone el vault como carpeta montada.
"""
from pathlib import Path
from urllib.parse import quote

import httpx

from . import config


class MercurioError(RuntimeError):
    pass


# --- Modo fs ----------------------------------------------------------------

def _fs_tablero() -> list[dict]:
    raiz = Path(config.requerida("VAULT_PATH")) / config.TABLERO_PATH
    if not raiz.is_dir():
        raise MercurioError(f"No existe la carpeta del Tablero: {raiz}")
    items = []
    for archivo in sorted(raiz.glob("*.md")):
        items.append({
            "nombre": archivo.stem,
            "ruta": f"{config.TABLERO_PATH}/{archivo.name}",
            "contenido": archivo.read_text(encoding="utf-8", errors="replace"),
        })
    return items


# --- Modo http --------------------------------------------------------------

def _http_headers() -> dict:
    headers = {}
    if config.MERCURIO_TOKEN:
        headers["Authorization"] = f"Bearer {config.MERCURIO_TOKEN}"
    return headers


def _url(plantilla: str, path: str) -> str:
    base = config.requerida("MERCURIO_BASE_URL").rstrip("/")
    return base + plantilla.format(path=quote(path, safe="/"))


def _parse_listado(data) -> list[str]:
    """Tolera las formas más comunes de un listado de archivos."""
    if isinstance(data, dict):
        for clave in ("files", "archivos", "items", "entries"):
            if clave in data:
                data = data[clave]
                break
        else:
            raise MercurioError(f"Listado de Mercurio con forma inesperada: {list(data)[:5]}")
    if not isinstance(data, list):
        raise MercurioError("Listado de Mercurio no es una lista")
    nombres = []
    for item in data:
        if isinstance(item, str):
            nombres.append(item)
        elif isinstance(item, dict):
            for clave in ("path", "name", "nombre", "file"):
                if clave in item:
                    nombres.append(str(item[clave]))
                    break
    return nombres


def _parse_contenido(resp: httpx.Response) -> str:
    if "application/json" in resp.headers.get("content-type", ""):
        data = resp.json()
        if isinstance(data, dict):
            for clave in ("content", "contenido", "text", "data"):
                if clave in data:
                    return str(data[clave])
        return str(data)
    return resp.text


async def _http_tablero() -> list[dict]:
    async with httpx.AsyncClient(timeout=20, headers=_http_headers()) as client:
        resp = await client.get(_url(config.MERCURIO_LIST_ENDPOINT, config.TABLERO_PATH))
        resp.raise_for_status()
        nombres = [n for n in _parse_listado(resp.json()) if n.endswith(".md")]
        items = []
        for nombre in sorted(nombres):
            # El listado puede traer rutas completas o solo nombres de archivo.
            ruta = nombre if "/" in nombre else f"{config.TABLERO_PATH}/{nombre}"
            r = await client.get(_url(config.MERCURIO_READ_ENDPOINT, ruta))
            r.raise_for_status()
            items.append({
                "nombre": Path(ruta).stem,
                "ruta": ruta,
                "contenido": _parse_contenido(r),
            })
        return items


# --- API pública ------------------------------------------------------------

async def get_tablero() -> list[dict]:
    try:
        if config.MERCURIO_MODE == "fs":
            return _fs_tablero()
        return await _http_tablero()
    except (httpx.HTTPError, OSError) as exc:
        raise MercurioError(f"No se pudo leer el Tablero vía Mercurio: {exc}") from exc
