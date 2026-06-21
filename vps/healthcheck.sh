#!/usr/bin/env bash
#
# healthcheck.sh — Chequeo de salud READ-ONLY del VPS Aureum
# ---------------------------------------------------------------
# Servidor:  161.35.102.246 (DigitalOcean, Ubuntu)
# Uso:       córrelo DENTRO del VPS por SSH y pega la salida.
#
#   scp vps/healthcheck.sh usuario@161.35.102.246:~/
#   ssh usuario@161.35.102.246 'bash ~/healthcheck.sh'
#
# Este script NO modifica nada. Solo lee estado.
# Las acciones de arreglo están en maintenance.sh (separadas y explícitas).
# ---------------------------------------------------------------
set -uo pipefail

# --- Configuración (ajusta si cambian los nombres de unidad) ---
SERVICES=(caddy mercurio-api mercurio-admin-console postgresql sofia-api radar robinhood aureum)
PORTS=(80 443 3001 3002 5432 8000 8001 8787)
DOMAINS=(casaaureum.aureumops.com mercurio.aureumops.com rotaractleon.aureumops.com)
CERT_WARN_DAYS=15

# --- Colores / helpers ---
if [ -t 1 ]; then G=$'\e[32m'; Y=$'\e[33m'; R=$'\e[31m'; B=$'\e[1m'; X=$'\e[0m'; else G=; Y=; R=; B=; X=; fi
ok()   { echo "  ${G}OK${X}    $*"; }
warn() { echo "  ${Y}WARN${X}  $*"; }
bad()  { echo "  ${R}FAIL${X}  $*"; }
hdr()  { echo; echo "${B}=== $* ===${X}"; }
have() { command -v "$1" >/dev/null 2>&1; }

echo "${B}VPS Aureum — Health check (read-only)${X}"
echo "Host: $(hostname)  |  $(date -u '+%Y-%m-%d %H:%M:%S UTC')"

# --- 1. Sistema: carga, memoria, disco -------------------------
hdr "1. Sistema"
echo "  uptime:$(uptime | sed 's/.*up/ up/')"
if have free; then
  mem=$(free -m | awk '/^Mem:/{printf "%d/%d MB (%.0f%% usado)", $3,$2, $3*100/$2}')
  echo "  memoria: $mem"
  swap=$(free -m | awk '/^Swap:/{print $2}')
  [ "${swap:-0}" -eq 0 ] && warn "sin swap configurado (un build de Next.js puede causar OOM)" || ok "swap: ${swap} MB"
fi
# Disco: avisar si alguna partición supera 85%
df -hP | awk 'NR==1{next} {gsub("%","",$5); if($5+0>=85) print "  '"$R"'FAIL'"$X"'  disco "$6" al "$5"% ("$4" libre)"; else print "  '"$G"'OK'"$X"'    disco "$6" al "$5"% ("$4" libre)"}'

# --- 2. Servicios systemd --------------------------------------
hdr "2. Servicios (systemd)"
for s in "${SERVICES[@]}"; do
  if ! systemctl list-unit-files "${s}.service" >/dev/null 2>&1 || ! systemctl cat "${s}.service" >/dev/null 2>&1; then
    warn "${s}: unidad no encontrada (¿nombre distinto o gestionado por pm2?)"
    continue
  fi
  state=$(systemctl is-active "${s}" 2>/dev/null)
  enabled=$(systemctl is-enabled "${s}" 2>/dev/null)
  case "$state" in
    active) ok "${s}: active (boot=${enabled})";;
    *)      bad "${s}: ${state} (boot=${enabled})";;
  esac
done

# nginx DEBE estar deshabilitado (Caddy es el reverse proxy real)
hdr "2b. nginx (debe estar deshabilitado)"
if systemctl list-unit-files nginx.service >/dev/null 2>&1; then
  nstate=$(systemctl is-active nginx 2>/dev/null)
  if [ "$nstate" = "active" ]; then
    bad "nginx ACTIVO — choca con Caddy en puerto 80. Esperado: deshabilitado."
  else
    ok "nginx ${nstate} (correcto)"
  fi
else
  ok "nginx no instalado"
fi

# --- 3. pm2 (aureum Next.js) -----------------------------------
hdr "3. pm2"
if have pm2; then
  pm2 jlist 2>/dev/null | (have jq && jq -r '.[] | "  \(.name): \(.pm2_env.status) (restarts=\(.pm2_env.restart_time), cpu=\(.monit.cpu)%, mem=\(.monit.memory/1048576|floor)MB)"' || pm2 list)
  # Avisar si algún proceso acumula muchos restarts (señal del problema de Server Actions)
  if have jq; then
    pm2 jlist 2>/dev/null | jq -r '.[] | select(.pm2_env.restart_time>=10) | "  '"$Y"'WARN'"$X"'  \(.name) tiene \(.pm2_env.restart_time) reinicios (clientes con JS cacheado pueden dar Failed to find Server Action)"'
  fi
else
  warn "pm2 no está en PATH para este usuario (prueba con el usuario que corre aureum)"
fi

# --- 4. Caddy: validez de config -------------------------------
hdr "4. Caddy"
if have caddy; then
  CADDYFILE=""
  for f in /etc/caddy/Caddyfile /etc/Caddyfile; do [ -f "$f" ] && CADDYFILE="$f" && break; done
  if [ -n "$CADDYFILE" ]; then
    if caddy validate --config "$CADDYFILE" >/dev/null 2>&1; then
      ok "Caddyfile válido ($CADDYFILE)"
    else
      bad "Caddyfile NO valida ($CADDYFILE) — revisa: caddy validate --config $CADDYFILE"
    fi
    if grep -qi 'igneolab.com.mx' "$CADDYFILE" 2>/dev/null; then
      warn "Caddyfile aún menciona igneolab.com.mx (causó loop de TLS en el pasado; requiere DNS antes de reactivar)"
    fi
  else
    warn "no encontré el Caddyfile en rutas habituales"
  fi
else
  warn "binario caddy no encontrado en PATH"
fi

# --- 5. Puertos en escucha -------------------------------------
hdr "5. Puertos en escucha"
if have ss; then
  listen=$(ss -ltnH 2>/dev/null | awk '{print $4}' | sed 's/.*://')
elif have netstat; then
  listen=$(netstat -ltn 2>/dev/null | awk 'NR>2{print $4}' | sed 's/.*://')
else
  listen=""
fi
for p in "${PORTS[@]}"; do
  if echo "$listen" | grep -qx "$p"; then ok "puerto $p escuchando"; else bad "puerto $p NO está escuchando"; fi
done

# --- 6. Certificados TLS (caducidad) ---------------------------
hdr "6. Certificados TLS"
if have openssl; then
  now=$(date +%s)
  for d in "${DOMAINS[@]}"; do
    enddate=$(echo | timeout 10 openssl s_client -servername "$d" -connect "$d:443" 2>/dev/null | openssl x509 -noout -enddate 2>/dev/null | cut -d= -f2)
    if [ -z "$enddate" ]; then bad "$d: no se pudo leer el certificado"; continue; fi
    exp=$(date -d "$enddate" +%s 2>/dev/null)
    days=$(( (exp - now) / 86400 ))
    if   [ "$days" -lt 0 ];                then bad  "$d: CADUCADO ($enddate)"
    elif [ "$days" -lt "$CERT_WARN_DAYS" ]; then warn "$d: caduca en $days días ($enddate)"
    else ok "$d: $days días restantes"; fi
  done
else
  warn "openssl no disponible"
fi

# --- 7. Mercurio API: ¿arrancó por systemd con la key real? ----
hdr "7. Mercurio API (key correcta)"
# Si corre fuera de systemd usa el placeholder CHANGE_ME y no autentica.
if have systemctl && systemctl is-active mercurio-api >/dev/null 2>&1; then
  mpid=$(systemctl show -p MainPID --value mercurio-api 2>/dev/null)
  ok "mercurio-api gestionado por systemd (MainPID=$mpid) — usa /etc/mercurio-api.env"
else
  warn "mercurio-api no figura como activo en systemd; si corre manual usa el placeholder CHANGE_ME y dará 401"
fi
if have curl; then
  lc=$(curl -s -o /dev/null -w '%{http_code}' --max-time 8 http://127.0.0.1:8787/ 2>/dev/null)
  [ -n "$lc" ] && echo "  local :8787 responde HTTP $lc"
fi

# --- 8. PostgreSQL ---------------------------------------------
hdr "8. PostgreSQL"
if have pg_isready; then
  if pg_isready -q 2>/dev/null; then ok "PostgreSQL acepta conexiones"; else bad "PostgreSQL NO acepta conexiones"; fi
else
  warn "pg_isready no disponible (revisa el servicio postgresql arriba)"
fi

# --- 9. Errores recientes en logs ------------------------------
hdr "9. Errores recientes (journalctl, últimas 2h)"
if have journalctl; then
  for s in caddy mercurio-api mercurio-admin-console; do
    n=$(journalctl -u "$s" --since '2 hours ago' -p err --no-pager 2>/dev/null | grep -c . || true)
    if [ "${n:-0}" -gt 0 ]; then warn "$s: $n líneas de error en 2h (revisa: journalctl -u $s -p err --since '2 hours ago')"; else ok "$s: sin errores en 2h"; fi
  done
else
  warn "journalctl no disponible"
fi

hdr "Fin"
echo "Resumen: revisa cualquier línea ${R}FAIL${X} o ${Y}WARN${X} de arriba."
echo "Para acciones de arreglo seguras, mira maintenance.sh"
