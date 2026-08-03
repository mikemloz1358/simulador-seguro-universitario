# Control Remoto — la torre desde el teléfono

App web mobile-first (PWA) que vive en el **VPS** y sirve como control remoto de
las operaciones: desde el teléfono mandas prompts a las torres (Aureum → Claude
Code, Igneo → Codex), ves el Tablero del vault (vía Mercurio) y revisas el
estado y la salida de cada trabajo. El celular nunca habla directo con las
torres: todo pasa por el VPS, dentro del tailnet.

```
   [ Teléfono / navegador ]
            │   HTTPS (Tailscale Serve, solo dentro del tailnet)
            ▼
   ┌─────────────────────────────────────────┐
   │  VPS                                     │
   │   • frontend/  PWA (servida por backend) │
   │   • backend/   API + cola de trabajos    │
   │       ├─ lee Tablero ── Mercurio (vault) │
   │       └─ despacha trabajos a las torres  │
   └───────────────┬──────────────────────────┘
                   │  Tailscale (red privada)
        ┌──────────┴───────────┐
        ▼                      ▼
 [ Torre Aureum ]        [ Torre Igneo ]
  agente-torre/           agente-torre/
  + Claude Code headless  + Codex headless
```

## Estructura

```
control-remoto/
  frontend/        PWA React + Vite + Tailwind (instalable en el teléfono)
  backend/         FastAPI + SQLite + cliente Mercurio (corre en el VPS)
  agente-torre/    daemon que ejecuta el CLI headless (uno por torre)
  README.md
```

Estados de un trabajo: `queued → running → done | error`. El VPS consulta a la
torre cada `POLL_INTERVAL_SEG` (default 5 s) hasta que termina.

---

## 1. Desplegar en el VPS

Requisitos: Python 3.11+, Node 20+ (solo para compilar el frontend), Tailscale.

```bash
cd control-remoto

# Frontend: compilar la PWA (queda en frontend/dist, la sirve el backend)
cd frontend && npm install && npm run build && cd ..

# Backend
cd backend
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
nano .env        # ← completar TODOS los valores COMPLETAR (ver sección 4)

# Probar a mano
.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
```

### Servicio systemd (VPS)

`/etc/systemd/system/control-remoto.service`:

```ini
[Unit]
Description=Control Remoto (API + PWA)
After=network-online.target

[Service]
WorkingDirectory=/RUTA/A/control-remoto/backend
ExecStart=/RUTA/A/control-remoto/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port 8000
Restart=on-failure
User=TU_USUARIO

[Install]
WantedBy=multi-user.target
```

```bash
sudo systemctl daemon-reload && sudo systemctl enable --now control-remoto
```

### Publicar solo dentro del tailnet

```bash
tailscale serve --bg 8000
```

Eso da `https://<vps>.<tailnet>.ts.net` con HTTPS válido, visible **solo** para
dispositivos del tailnet. **No usar `tailscale funnel`** (eso lo abriría a
internet). El backend escucha en 127.0.0.1, así que sin Tailscale Serve no hay
acceso ni siquiera desde la LAN del VPS.

En el teléfono (con la app de Tailscale activa): abrir la URL → menú del
navegador → "Añadir a pantalla de inicio". Queda como app instalada, pantalla
completa. El campo de prompt acepta el dictado nativo del teclado.

---

## 2. Desplegar el agente en cada torre

Copiar la carpeta `agente-torre/` a Aureum y a Igneo (o clonar el repo).

```bash
cd agente-torre
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
cp .env.example .env
nano .env
```

En el `.env` de cada torre:

- `BIND_HOST` → la IP Tailscale de **esa** torre (`tailscale ip -4`). El agente
  escucha solo ahí.
- `AGENT_TOKEN` → el mismo valor que en el `.env` del VPS.
- `CMD_TEMPLATE` → el comando headless de esa torre. `{prompt}` se sustituye
  como argumento completo, **sin shell** (el prompt nunca se interpreta):
  - **Aureum:** `CMD_TEMPLATE=claude -p {prompt}`
  - **Igneo:** `CMD_TEMPLATE=codex exec {prompt}`

**Verificar el CLI antes de arrancar** (los flags cambian entre versiones):

```bash
claude --version && claude -p "di hola"      # en Aureum
codex --version && codex exec "di hola"      # en Igneo
```

Si tu versión soporta otra forma (p. ej. `claude -p --output-format json`),
ajusta `CMD_TEMPLATE`; no hay que tocar código.

Arrancar: `.venv/bin/python agent.py` — o como servicio:

`/etc/systemd/system/agente-torre.service`:

```ini
[Unit]
Description=Agente de torre (Control Remoto)
After=network-online.target tailscaled.service

[Service]
WorkingDirectory=/RUTA/A/agente-torre
ExecStart=/RUTA/A/agente-torre/.venv/bin/python agent.py
Restart=on-failure
User=TU_USUARIO

[Install]
WantedBy=multi-user.target
```

Nota: el CLI corre con el usuario del servicio; ese usuario debe tener la
sesión de Claude Code / Codex ya autenticada (`WORK_DIR` controla desde qué
carpeta se ejecuta, default `$HOME`).

---

## 3. Mercurio (Tablero)

El backend lee `02_Escritorio/Tablero/` con el acceso
`mercurio-claude-readonly`. Todo el contacto con Mercurio está aislado en
`backend/app/mercurio.py` — es el único archivo a adaptar si la API real
difiere. Dos modos (`MERCURIO_MODE` en el `.env` del VPS):

- **`http`** (default): asume `GET {base}/list?path=…` (listar) y
  `GET {base}/read?path=…` (leer), con `Authorization: Bearer $MERCURIO_TOKEN`.
  Si Mercurio usa otras rutas, ajusta `MERCURIO_LIST_ENDPOINT` /
  `MERCURIO_READ_ENDPOINT` en el `.env` (sin tocar código). El parser tolera
  varias formas de respuesta (lista de strings, `{files: […]}`,
  `{content: …}`, texto plano).
- **`fs`**: lee el vault directo del filesystem del VPS (`VAULT_PATH`), útil si
  Mercurio expone el vault como carpeta montada.

---

## 4. Valores COMPLETAR (pendientes de la sesión)

Quedaron como variables de entorno, sin nada inventado en el código:

| Valor | Dónde va |
|---|---|
| Hostname/IP Tailscale de Aureum e Igneo | `backend/.env` → `AUREUM_HOST`, `IGNEO_HOST` |
| IP Tailscale de cada torre | `agente-torre/.env` → `BIND_HOST` |
| URL y token de Mercurio | `backend/.env` → `MERCURIO_BASE_URL`, `MERCURIO_TOKEN` |
| Comando headless exacto por torre | `agente-torre/.env` → `CMD_TEMPLATE` |
| Contraseña de la app y secretos | `backend/.env` → `APP_PASSWORD`, `APP_SECRET`, `AGENT_TOKEN` |

Puertos elegidos: **8000** backend+PWA (VPS), **8787** agente (torres);
ambos ajustables por env var.

## 5. Seguridad (defensa en capas)

1. Nada expuesto a internet: HTTPS solo dentro del tailnet (Tailscale Serve,
   sin Funnel); backend en 127.0.0.1; agentes solo en su IP de Tailscale.
2. Contraseña de la app → token de sesión firmado (HMAC, expira a los 30 días).
3. Token compartido VPS↔torres en cada llamada (`X-Agent-Token`, comparación
   en tiempo constante).
4. El prompt se pasa al CLI como argumento, sin shell: no hay inyección de
   comandos.
5. Esto **ejecuta código en las torres**: la contraseña y los tokens deben ser
   fuertes (`python3 -c "import secrets; print(secrets.token_hex(32))"`).

## 6. Desarrollo local

```bash
# Terminal 1 — backend (con .env de prueba)
cd backend && .venv/bin/uvicorn app.main:app --port 8000

# Terminal 2 — frontend con recarga (proxy /api → 8000)
cd frontend && npm run dev
```

## Fases

- **Fase 1 (esto):** mandar prompt a una torre, ver estado/salida, auth básica,
  Tailscale Serve. ✔
- **Fase 2 (esto):** pantalla de Tablero vía Mercurio. ✔
- **Fase 3 (pendiente):** streaming de salida en vivo, historial ampliado,
  continuar sesiones de Claude Code/Codex.
