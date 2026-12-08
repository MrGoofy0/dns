#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."
[ -f .env ] || { echo 'Run scripts/setup.sh first'; exit 1; }
set -a; . ./.env; set +a
mkdir -p logs run data certs
if [ ! -f certs/server.crt ] || [ ! -f certs/server.key ]; then bash scripts/cert.sh "${DEFAULT_DOMAIN:-test.home.arpa}"; fi
for item in dashboard dns; do
 file="run/$item.pid"
 if [ -f "$file" ] && kill -0 "$(cat "$file")" 2>/dev/null; then echo "$item already running"; continue; fi
 if [ "$item" = dashboard ]; then nohup python app.py >>logs/dashboard.log 2>&1 & else nohup python dns_server.py >>logs/dns-process.log 2>&1 & fi
 echo $! > "$file"
done
nginx -p "$PWD/" -c proxy/nginx.conf -t
nginx -p "$PWD/" -c proxy/nginx.conf
echo "Dashboard: http://127.0.0.1:$WEB_PORT"
echo 'DNS test: UDP port 5353; Nginx HTTP 8081; HTTPS 8443'
