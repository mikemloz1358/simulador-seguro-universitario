#!/usr/bin/env bash
#
# maintenance.sh — Acciones de mantenimiento del VPS Aureum
# ---------------------------------------------------------------
# A DIFERENCIA de healthcheck.sh, este script SÍ modifica estado.
# Cada acción es explícita y se invoca por nombre. Sin argumentos,
# solo muestra el menú y no hace nada.
#
#   ssh usuario@161.35.102.246 'bash ~/maintenance.sh <accion>'
#
# Acciones disponibles:
#   restart-aureum     pm2 restart aureum   (arregla "Failed to find Server Action")
#   reload-caddy       valida y recarga Caddy sin downtime
#   restart-mercurio   reinicia mercurio-api por systemd (con la key real)
#   disable-nginx      deshabilita nginx (Caddy es el reverse proxy)
#   renew-certs        fuerza revisión de certificados de Caddy
# ---------------------------------------------------------------
set -euo pipefail

action="${1:-}"

confirm() {
  read -r -p ">> $1 ¿Continuar? [y/N] " a
  [[ "$a" == "y" || "$a" == "Y" ]] || { echo "Cancelado."; exit 0; }
}

case "$action" in
  restart-aureum)
    confirm "pm2 restart aureum"
    pm2 restart aureum && pm2 save
    ;;
  reload-caddy)
    CADDYFILE=/etc/caddy/Caddyfile
    echo "Validando $CADDYFILE ..."
    caddy validate --config "$CADDYFILE"
    confirm "Caddyfile válido. Recargar Caddy (sin downtime)"
    systemctl reload caddy
    ;;
  restart-mercurio)
    # IMPORTANTE: siempre por systemd para que lea /etc/mercurio-api.env.
    # Si arranca manual usa el placeholder CHANGE_ME y devuelve 401.
    confirm "systemctl restart mercurio-api (usará /etc/mercurio-api.env)"
    systemctl restart mercurio-api
    sleep 2
    systemctl status mercurio-api --no-pager -l | head -n 15
    ;;
  disable-nginx)
    confirm "systemctl disable --now nginx (Caddy ocupa el puerto 80)"
    systemctl disable --now nginx
    ;;
  renew-certs)
    confirm "Recargar Caddy para reintentar emisión de certificados"
    systemctl reload caddy
    echo "Revisa: journalctl -u caddy --since '5 min ago' | grep -i certificate"
    ;;
  *)
    cat <<EOF
maintenance.sh — usa una acción explícita:

  restart-aureum     pm2 restart aureum  (clientes con JS cacheado -> Server Action)
  reload-caddy       valida y recarga Caddy sin downtime
  restart-mercurio   reinicia mercurio-api por systemd (key real, no placeholder)
  disable-nginx      deshabilita nginx
  renew-certs        fuerza revisión de certificados de Caddy

Ejemplo:
  bash ~/maintenance.sh restart-aureum
EOF
    ;;
esac
