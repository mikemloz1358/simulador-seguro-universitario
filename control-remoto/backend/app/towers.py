"""Cliente hacia los agentes de torre (Aureum / Igneo) por Tailscale."""
import httpx

from . import config


def _headers() -> dict:
    return {"X-Agent-Token": config.AGENT_TOKEN}


async def dispatch(torre: str, job_id: str, prompt: str) -> None:
    """Manda el trabajo al agente de la torre. Lanza excepción si falla."""
    url = f"{config.tower_base_url(torre)}/run"
    async with httpx.AsyncClient(timeout=15) as client:
        resp = await client.post(
            url, json={"job_id": job_id, "prompt": prompt}, headers=_headers()
        )
        resp.raise_for_status()


async def fetch_status(torre: str, job_id: str) -> dict | None:
    """Consulta estado + salida de un trabajo en el agente.

    Devuelve el dict del agente, o None si el agente no responde
    (la torre puede estar apagada; el trabajo se queda como está).
    """
    url = f"{config.tower_base_url(torre)}/jobs/{job_id}"
    try:
        async with httpx.AsyncClient(timeout=15) as client:
            resp = await client.get(url, headers=_headers())
    except httpx.HTTPError:
        return None
    if resp.status_code == 404:
        return {"estado": "desconocido"}
    resp.raise_for_status()
    return resp.json()
