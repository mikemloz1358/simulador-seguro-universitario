"""Auth simple: contraseña única → token de sesión firmado (HMAC).

El token es "exp_epoch.firma_hex". Sin dependencias extra ni estado en BD:
verificable con APP_SECRET y con expiración incluida.
"""
import hashlib
import hmac
import time

from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from . import config

_bearer = HTTPBearer(auto_error=False)


def _firma(payload: str) -> str:
    return hmac.new(config.APP_SECRET.encode(), payload.encode(), hashlib.sha256).hexdigest()


def emitir_token() -> str:
    exp = int(time.time() + config.SESSION_TTL_HORAS * 3600)
    payload = str(exp)
    return f"{payload}.{_firma(payload)}"


def token_valido(token: str) -> bool:
    try:
        payload, firma = token.split(".", 1)
        exp = int(payload)
    except ValueError:
        return False
    if exp < time.time():
        return False
    return hmac.compare_digest(firma, _firma(payload))


def password_correcta(password: str) -> bool:
    return bool(config.APP_PASSWORD) and hmac.compare_digest(password, config.APP_PASSWORD)


def require_auth(cred: HTTPAuthorizationCredentials | None = Depends(_bearer)) -> None:
    if cred is None or not token_valido(cred.credentials):
        raise HTTPException(status_code=401, detail="Sesión inválida o expirada")
