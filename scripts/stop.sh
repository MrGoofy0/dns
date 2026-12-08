#!/data/data/com.termux/files/usr/bin/bash
cd "$(dirname "$0")/.."
for item in dashboard dns; do f="run/$item.pid"; if [ -f "$f" ]; then kill "$(cat "$f")" 2>/dev/null || true; rm -f "$f"; fi; done
nginx -p "$PWD/" -c proxy/nginx.conf -s quit 2>/dev/null || true
echo 'Stopped.'
