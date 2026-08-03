#!/usr/bin/env bash
# Despliegue del Control Remoto en el VPS: frontend + backend + systemd + serve.
# Uso: bash deploy-vps.sh   (desde la carpeta control-remoto/)
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
cd "$AQUI"

echo "── Control Remoto · despliegue en VPS ──"

command -v python3 >/dev/null || { echo "Falta python3"; exit 1; }
command -v npm >/dev/null || { echo "Falta node/npm (para compilar el frontend)"; exit 1; }

echo "[1/5] Compilando frontend…"
(cd frontend && npm install --no-fund --no-audit && npm run build)

echo "[2/5] Preparando backend (venv + dependencias)…"
cd backend
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

if [[ ! -f .env ]]; then
  cp .env.example .env
  # Secretos generados; el resto de COMPLETAR sigue pendiente de editar.
  sed -i "s|^APP_SECRET=.*|APP_SECRET=$(python3 -c 'import secrets; print(secrets.token_hex(32))')|" .env
  sed -i "s|^AGENT_TOKEN=.*|AGENT_TOKEN=$(python3 -c 'import secrets; print(secrets.token_hex(32))')|" .env
  echo
  echo "*** Se creó backend/.env con APP_SECRET y AGENT_TOKEN ya generados."
  echo "*** EDÍTALO AHORA y completa: APP_PASSWORD, AUREUM_HOST, IGNEO_HOST,"
  echo "*** MERCURIO_BASE_URL y MERCURIO_TOKEN.  (nano $AQUI/backend/.env)"
  echo "*** Copia el AGENT_TOKEN al .env de cada torre."
  echo
  read -rp "Presiona Enter cuando el .env esté completo… "
fi

echo "[3/5] Instalando servicio systemd…"
PUERTO="$(grep -oP '^BACKEND_PORT=\K.*' .env 2>/dev/null || echo 8000)"
sudo tee /etc/systemd/system/control-remoto.service >/dev/null <<UNIT
[Unit]
Description=Control Remoto (API + PWA)
After=network-online.target

[Service]
WorkingDirectory=$AQUI/backend
ExecStart=$AQUI/backend/.venv/bin/uvicorn app.main:app --host 127.0.0.1 --port $PUERTO
Restart=on-failure
User=$USER

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now control-remoto

echo "[4/5] Verificando API…"
sleep 2
curl -fsS "http://127.0.0.1:$PUERTO/api/health" >/dev/null \
  && echo "   API arriba en 127.0.0.1:$PUERTO" \
  || { echo "   La API no responde; revisa: journalctl -u control-remoto -n 50"; exit 1; }

echo "[5/5] Publicando solo dentro del tailnet…"
if command -v tailscale >/dev/null; then
  sudo tailscale serve --bg "$PUERTO"
  echo
  echo "Listo. Abre en el teléfono (con Tailscale activo):"
  tailscale status --json 2>/dev/null | grep -oP '"DNSName":\s*"\K[^"]*' | head -1 \
    | sed 's|^|   https://|; s|\.$||' || true
  echo "   y agrégala a la pantalla de inicio."
else
  echo "   tailscale no está instalado: instálalo y corre: sudo tailscale serve --bg $PUERTO"
fi
