#!/usr/bin/env bash
# Despliegue del agente en una torre (Aureum o Igneo).
# Uso: bash deploy-torre.sh   (desde la carpeta control-remoto/)
set -euo pipefail

AQUI="$(cd "$(dirname "$0")" && pwd)"
cd "$AQUI/agente-torre"

echo "── Control Remoto · agente de torre ──"

command -v python3 >/dev/null || { echo "Falta python3"; exit 1; }

echo "[1/4] Preparando venv + dependencias…"
python3 -m venv .venv
.venv/bin/pip install -q -r requirements.txt

if [[ ! -f .env ]]; then
  cp .env.example .env
  if command -v tailscale >/dev/null; then
    IP="$(tailscale ip -4 2>/dev/null | head -1 || true)"
    [[ -n "$IP" ]] && sed -i "s|^BIND_HOST=.*|BIND_HOST=$IP|" .env \
      && echo "   BIND_HOST=$IP (IP Tailscale detectada)"
  fi
  echo
  echo "*** Se creó agente-torre/.env. EDÍTALO AHORA:"
  echo "***  - AGENT_TOKEN: el mismo que generó el VPS (backend/.env)"
  echo "***  - CMD_TEMPLATE: claude -p {prompt}  (Aureum)  |  codex exec {prompt}  (Igneo)"
  echo
  read -rp "Presiona Enter cuando el .env esté completo… "
fi

echo "[2/4] Verificando el CLI headless…"
CLI="$(grep -oP '^CMD_TEMPLATE=\K\S+' .env)"
command -v "$CLI" >/dev/null \
  && echo "   $CLI encontrado: $($CLI --version 2>/dev/null | head -1 || true)" \
  || echo "   AVISO: '$CLI' no está en el PATH de este usuario; el agente fallará al ejecutar."

echo "[3/4] Instalando servicio systemd…"
sudo tee /etc/systemd/system/agente-torre.service >/dev/null <<UNIT
[Unit]
Description=Agente de torre (Control Remoto)
After=network-online.target tailscaled.service

[Service]
WorkingDirectory=$AQUI/agente-torre
ExecStart=$AQUI/agente-torre/.venv/bin/python agent.py
Restart=on-failure
User=$USER

[Install]
WantedBy=multi-user.target
UNIT
sudo systemctl daemon-reload
sudo systemctl enable --now agente-torre

echo "[4/4] Estado:"
sleep 2
systemctl --no-pager -l status agente-torre | head -5
echo
echo "Prueba desde el VPS (sustituye IP y token):"
echo '  curl -H "X-Agent-Token: TU_TOKEN" http://IP-DE-ESTA-TORRE:8787/health'
