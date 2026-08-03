"""API del control remoto (vive en el VPS).

Endpoints:
  POST /api/auth/login   {password} → {token}
  POST /api/jobs         {torre, prompt} → trabajo creado y despachado
  GET  /api/jobs         → lista de trabajos
  GET  /api/jobs/{id}    → estado + salida
  GET  /api/tablero      → proyectos/etapas del vault vía Mercurio
  GET  /api/health       → ping sin auth

Además sirve el build del frontend (PWA) en /, así Tailscale Serve solo
publica un puerto.
"""
import asyncio
import contextlib
import logging
import time

from fastapi import Depends, FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import auth, config, db, mercurio, towers

log = logging.getLogger("control-remoto")


# --- Poller: sincroniza trabajos activos con los agentes ---------------------

async def _sincronizar_activos() -> None:
    for job in db.jobs_activos():
        estado = await towers.fetch_status(job["torre"], job["id"])
        if estado is None:
            continue  # torre inalcanzable; se reintenta en el siguiente ciclo
        if estado.get("estado") == "desconocido":
            # Margen para el despacho en curso: un trabajo recién creado puede
            # no estar registrado aún en el agente.
            if time.time() - job["creado"] < 30:
                continue
            db.update_job(
                job["id"], estado="error",
                error="El agente no conoce este trabajo (¿se reinició la torre?)",
            )
        elif estado.get("estado") in ("done", "error"):
            db.update_job(
                job["id"], estado=estado["estado"],
                salida=estado.get("salida"), error=estado.get("error"),
            )
        elif estado.get("estado") == "running":
            db.update_job(job["id"], estado="running")


async def _poller() -> None:
    while True:
        try:
            await _sincronizar_activos()
        except Exception:
            log.exception("Error en el poller de trabajos")
        await asyncio.sleep(config.POLL_INTERVAL_SEG)


@contextlib.asynccontextmanager
async def _lifespan(app: FastAPI):
    for var in ("APP_PASSWORD", "APP_SECRET", "AGENT_TOKEN"):
        config.requerida(var)
    db.init_db()
    tarea = asyncio.create_task(_poller())
    yield
    tarea.cancel()


app = FastAPI(title="Control Remoto", lifespan=_lifespan)


# --- Auth -------------------------------------------------------------------

class LoginBody(BaseModel):
    password: str


@app.post("/api/auth/login")
def login(body: LoginBody):
    if not auth.password_correcta(body.password):
        raise HTTPException(status_code=401, detail="Contraseña incorrecta")
    return {"token": auth.emitir_token()}


@app.get("/api/health")
def health():
    return {"ok": True}


# --- Trabajos ---------------------------------------------------------------

class JobBody(BaseModel):
    torre: str
    prompt: str = Field(min_length=1, max_length=100_000)


@app.post("/api/jobs", dependencies=[Depends(auth.require_auth)])
async def crear_job(body: JobBody):
    torre = body.torre.strip().lower()
    if torre not in config.TOWERS:
        raise HTTPException(status_code=422, detail=f"Torre desconocida: {torre}")
    prompt = body.prompt.strip()
    if not prompt:
        raise HTTPException(status_code=422, detail="El prompt está vacío")

    job = db.create_job(torre, prompt)
    try:
        await towers.dispatch(torre, job["id"], prompt)
        db.update_job(job["id"], estado="running")
    except Exception as exc:
        db.update_job(job["id"], estado="error", error=f"No se pudo despachar a la torre: {exc}")
    return db.get_job(job["id"])


@app.get("/api/jobs", dependencies=[Depends(auth.require_auth)])
def listar_jobs():
    return db.list_jobs()


@app.get("/api/jobs/{job_id}", dependencies=[Depends(auth.require_auth)])
def ver_job(job_id: str):
    job = db.get_job(job_id)
    if job is None:
        raise HTTPException(status_code=404, detail="Trabajo no encontrado")
    return job


# --- Tablero ----------------------------------------------------------------

@app.get("/api/tablero", dependencies=[Depends(auth.require_auth)])
async def tablero():
    try:
        return await mercurio.get_tablero()
    except mercurio.MercurioError as exc:
        raise HTTPException(status_code=502, detail=str(exc))


# --- Frontend (PWA) ---------------------------------------------------------

if config.FRONTEND_DIST.is_dir():
    app.mount("/", StaticFiles(directory=config.FRONTEND_DIST, html=True), name="frontend")
else:  # en desarrollo el frontend corre con `npm run dev` y proxy a /api
    log.warning("No existe %s; solo se sirve la API", config.FRONTEND_DIST)
