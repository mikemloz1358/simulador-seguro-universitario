"""Persistencia de trabajos en SQLite (sin servidor de BD aparte)."""
import sqlite3
import time
import uuid

from . import config

_SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id         TEXT PRIMARY KEY,
    torre      TEXT NOT NULL,
    prompt     TEXT NOT NULL,
    estado     TEXT NOT NULL,          -- queued | running | done | error
    salida     TEXT,
    error      TEXT,
    creado     REAL NOT NULL,
    actualizado REAL NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_jobs_estado ON jobs (estado);
CREATE INDEX IF NOT EXISTS idx_jobs_creado ON jobs (creado DESC);
"""


def _conn() -> sqlite3.Connection:
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    return con


def init_db() -> None:
    config.DATA_DIR.mkdir(parents=True, exist_ok=True)
    with _conn() as con:
        con.executescript(_SCHEMA)


def create_job(torre: str, prompt: str) -> dict:
    ahora = time.time()
    job = {
        "id": uuid.uuid4().hex[:12],
        "torre": torre,
        "prompt": prompt,
        "estado": "queued",
        "salida": None,
        "error": None,
        "creado": ahora,
        "actualizado": ahora,
    }
    with _conn() as con:
        con.execute(
            "INSERT INTO jobs (id, torre, prompt, estado, salida, error, creado, actualizado)"
            " VALUES (:id, :torre, :prompt, :estado, :salida, :error, :creado, :actualizado)",
            job,
        )
    return job


def update_job(job_id: str, **campos) -> None:
    campos["actualizado"] = time.time()
    sets = ", ".join(f"{k} = :{k}" for k in campos)
    campos["id"] = job_id
    with _conn() as con:
        con.execute(f"UPDATE jobs SET {sets} WHERE id = :id", campos)


def get_job(job_id: str) -> dict | None:
    with _conn() as con:
        fila = con.execute("SELECT * FROM jobs WHERE id = ?", (job_id,)).fetchone()
    return dict(fila) if fila else None


def list_jobs(limit: int = 50) -> list[dict]:
    with _conn() as con:
        filas = con.execute(
            "SELECT id, torre, prompt, estado, error, creado, actualizado"
            " FROM jobs ORDER BY creado DESC LIMIT ?",
            (limit,),
        ).fetchall()
    return [dict(f) for f in filas]


def jobs_activos() -> list[dict]:
    with _conn() as con:
        filas = con.execute(
            "SELECT id, torre, creado FROM jobs WHERE estado IN ('queued', 'running')"
        ).fetchall()
    return [dict(f) for f in filas]
