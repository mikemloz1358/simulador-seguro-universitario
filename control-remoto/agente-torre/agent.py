"""Agente de torre: daemon que ejecuta el CLI headless (Claude Code o Codex).

Se despliega igual en Torre Aureum y Torre Igneo; lo que cambia es el .env
(CMD_TEMPLATE con el comando de cada CLI). Escucha SOLO en la IP de Tailscale
de la torre (BIND_HOST) y exige el token compartido del VPS en cada llamada.

Endpoints:
  POST /run        {job_id, prompt} → arranca el CLI en background
  GET  /jobs/{id}  → estado + salida capturada
  GET  /health     → ping (también requiere token)

El comando se define en CMD_TEMPLATE como plantilla shell-like donde el
token {prompt} (como argumento completo) se sustituye por el prompt. Se
ejecuta SIN shell (lista de argumentos), así el prompt nunca se interpreta.
Ejemplos:
  Aureum:  CMD_TEMPLATE=claude -p {prompt}
  Igneo:   CMD_TEMPLATE=codex exec {prompt}
"""
import asyncio
import hmac
import json
import os
import shlex
import time
from pathlib import Path

import uvicorn
from dotenv import load_dotenv
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel, Field

load_dotenv()

BASE_DIR = Path(__file__).resolve().parent


def requerida(nombre: str) -> str:
    valor = os.getenv(nombre, "").strip()
    if not valor:
        raise RuntimeError(f"Falta la variable de entorno {nombre} — ver .env.example")
    return valor


AGENT_TOKEN = requerida("AGENT_TOKEN")
CMD_TEMPLATE = requerida("CMD_TEMPLATE")
BIND_HOST = requerida("BIND_HOST")  # IP Tailscale de la torre: tailscale ip -4
AGENT_PORT = int(os.getenv("AGENT_PORT", "8787"))
JOB_TIMEOUT_SEG = int(os.getenv("JOB_TIMEOUT_SEG", "3600"))
MAX_SALIDA_CHARS = int(os.getenv("MAX_SALIDA_CHARS", "200000"))
WORK_DIR = os.getenv("WORK_DIR", str(Path.home()))
JOBS_DIR = Path(os.getenv("JOBS_DIR", str(BASE_DIR / "jobs")))

if "{prompt}" not in shlex.split(CMD_TEMPLATE):
    raise RuntimeError("CMD_TEMPLATE debe incluir {prompt} como argumento propio")

app = FastAPI(title="Agente de Torre")
_jobs: dict[str, dict] = {}  # estado en memoria; lo terminado se persiste en JOBS_DIR


def _job_path(job_id: str) -> Path:
    # El job_id viene del VPS (uuid hex); se valida para no salirse de JOBS_DIR.
    if not job_id.isalnum() or len(job_id) > 64:
        raise HTTPException(status_code=422, detail="job_id inválido")
    return JOBS_DIR / f"{job_id}.json"


def _persistir(job: dict) -> None:
    JOBS_DIR.mkdir(parents=True, exist_ok=True)
    _job_path(job["job_id"]).write_text(json.dumps(job, ensure_ascii=False), encoding="utf-8")


def _auth(token: str | None) -> None:
    if not token or not hmac.compare_digest(token, AGENT_TOKEN):
        raise HTTPException(status_code=401, detail="Token inválido")


def _armar_comando(prompt: str) -> list[str]:
    return [prompt if parte == "{prompt}" else parte for parte in shlex.split(CMD_TEMPLATE)]


async def _ejecutar(job_id: str, prompt: str) -> None:
    job = _jobs[job_id]
    try:
        proceso = await asyncio.create_subprocess_exec(
            *_armar_comando(prompt),
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.STDOUT,
            cwd=WORK_DIR,
        )
        try:
            salida_bytes, _ = await asyncio.wait_for(
                proceso.communicate(), timeout=JOB_TIMEOUT_SEG
            )
        except asyncio.TimeoutError:
            proceso.kill()
            await proceso.wait()
            job.update(estado="error", error=f"Timeout tras {JOB_TIMEOUT_SEG}s")
            return
        salida = salida_bytes.decode("utf-8", errors="replace")
        if len(salida) > MAX_SALIDA_CHARS:
            salida = "…(salida recortada)…\n" + salida[-MAX_SALIDA_CHARS:]
        job["salida"] = salida
        if proceso.returncode == 0:
            job.update(estado="done", error=None)
        else:
            job.update(estado="error", error=f"El CLI terminó con código {proceso.returncode}")
    except FileNotFoundError:
        job.update(estado="error", error=f"Comando no encontrado: {_armar_comando('')[0]}")
    except Exception as exc:  # cualquier fallo queda registrado en el trabajo
        job.update(estado="error", error=str(exc))
    finally:
        job["terminado"] = time.time()
        _persistir(job)


class RunBody(BaseModel):
    job_id: str = Field(min_length=1, max_length=64)
    prompt: str = Field(min_length=1, max_length=100_000)


@app.post("/run", status_code=202)
async def run(body: RunBody, x_agent_token: str | None = Header(default=None)):
    _auth(x_agent_token)
    _job_path(body.job_id)  # valida el formato del id
    if body.job_id in _jobs or _job_path(body.job_id).exists():
        raise HTTPException(status_code=409, detail="Ese job_id ya existe")
    _jobs[body.job_id] = {
        "job_id": body.job_id,
        "estado": "running",
        "salida": None,
        "error": None,
        "iniciado": time.time(),
        "terminado": None,
    }
    asyncio.create_task(_ejecutar(body.job_id, body.prompt))
    return {"ok": True, "estado": "running"}


@app.get("/jobs/{job_id}")
def ver_job(job_id: str, x_agent_token: str | None = Header(default=None)):
    _auth(x_agent_token)
    job = _jobs.get(job_id)
    if job is None:
        ruta = _job_path(job_id)
        if ruta.exists():
            job = json.loads(ruta.read_text(encoding="utf-8"))
        else:
            raise HTTPException(status_code=404, detail="Trabajo desconocido en esta torre")
    return job


@app.get("/health")
def health(x_agent_token: str | None = Header(default=None)):
    _auth(x_agent_token)
    return {"ok": True, "comando": shlex.split(CMD_TEMPLATE)[0]}


if __name__ == "__main__":
    uvicorn.run(app, host=BIND_HOST, port=AGENT_PORT)
