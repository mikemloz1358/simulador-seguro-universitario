# VPS Aureum — Setup & Mantenimiento

Servidor: **`161.35.102.246`** (DigitalOcean, Ubuntu). Reverse proxy: **Caddy** (nginx
está deshabilitado a propósito).

> Estos scripts existen porque el entorno remoto de Claude Code **no puede alcanzar el
> VPS** (sin SSH, y los dominios están fuera del allowlist de egress). El flujo es:
> tú los corres por SSH desde tu equipo y me pegas la salida; yo interpreto.

## Cómo usar

```bash
# 1. Copiar los scripts al VPS
scp vps/healthcheck.sh vps/maintenance.sh usuario@161.35.102.246:~/

# 2. Chequeo de salud (READ-ONLY, no toca nada)
ssh usuario@161.35.102.246 'bash ~/healthcheck.sh'

# 3. Acción de mantenimiento concreta (cuando algo falle)
ssh usuario@161.35.102.246 'bash ~/maintenance.sh restart-aureum'
```

`healthcheck.sh` no modifica nada. `maintenance.sh` sí, y cada acción pide confirmación.

## Servicios y puertos (estado esperado)

| Servicio | Puerto | Gestión |
|---|---|---|
| Caddy (reverse proxy) | 80 / 443 | systemd |
| Mercurio API | 8787 | **systemd** (ver trampa abajo) |
| mercurio-admin-console | 3001 | systemd |
| aureum (Next.js) | 3002 | **pm2** |
| Sofia API | 8001 | systemd |
| Robinhood / Radar | 8000 | systemd |
| PostgreSQL 16 | 5432 | systemd |
| nginx | — | **deshabilitado** (correcto) |

Dominios: `casaaureum.aureumops.com`, `mercurio.aureumops.com`, `rotaractleon.aureumops.com`.

## Trampas conocidas (de diagnósticos previos)

- **Mercurio API debe arrancar SIEMPRE por systemd** (`systemctl start mercurio-api`).
  Su `config.json` tiene `api_key: "CHANGE_ME_SERVER_BEFORE_PUBLIC"`; la key real
  viene de `/etc/mercurio-api.env`. Si arranca manual, no autentica (401).
- **nginx debe seguir deshabilitado.** Si arranca en boot choca con Caddy en el puerto 80.
- **aureum (Next.js):** muchos reinicios acumulados + JS cacheado en clientes producen
  `Failed to find Server Action`. Solución: `pm2 restart aureum`.
- **`*.igneolab.com.mx`:** sin registros DNS. En el pasado causaron un loop de TLS en
  Caddy (4 días, certs cada 6h fallando). No reactivar bloques en el Caddyfile sin DNS.
- **Build de Next.js en el VPS consume RAM** — en servidores pequeños puede causar OOM.
  Alternativa futura: build local + `rsync` de `.next/`.

## Ajustes

Si los nombres de unidad systemd de Sofia/Radar/Robinhood son distintos a los del
script, edita el array `SERVICES` al inicio de `healthcheck.sh`.
