#!/usr/bin/env bash
set -euo pipefail
if [[ "$(id -u)" -ne 0 ]]; then echo "Run with: sudo bash scripts/install.sh"; exit 1; fi
ROOT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
if [[ "$ROOT_DIR" != "/opt/custom-dns" ]]; then
  echo "Clone this repository to /opt/custom-dns first."
  echo "Example: sudo git clone https://github.com/MrGoofy0/dns.git /opt/custom-dns"
  exit 1
fi
apt-get update
apt-get install -y python3 python3-venv python3-pip
id customdns >/dev/null 2>&1 || useradd --system --home "$ROOT_DIR" --shell /usr/sbin/nologin customdns
python3 -m venv "$ROOT_DIR/.venv"
"$ROOT_DIR/.venv/bin/pip" install --upgrade pip
"$ROOT_DIR/.venv/bin/pip" install -r "$ROOT_DIR/requirements.txt"
mkdir -p "$ROOT_DIR/data"
chown -R customdns:customdns "$ROOT_DIR"
cat >/etc/systemd/system/custom-dns.service <<EOF
[Unit]
Description=Custom DNS and HTTP Domain Server
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=customdns
Group=customdns
WorkingDirectory=$ROOT_DIR
Environment=PYTHONUNBUFFERED=1
ExecStart=$ROOT_DIR/.venv/bin/python $ROOT_DIR/run.py
Restart=on-failure
RestartSec=3
AmbientCapabilities=CAP_NET_BIND_SERVICE
CapabilityBoundingSet=CAP_NET_BIND_SERVICE
NoNewPrivileges=true
ProtectSystem=full
ProtectHome=true
ReadWritePaths=$ROOT_DIR/data

[Install]
WantedBy=multi-user.target
EOF
systemctl daemon-reload
systemctl enable --now custom-dns
echo "Installed. Dashboard: http://SERVER-LAN-IP:8000"
echo "Allow TCP 80, TCP/UDP 53, and TCP 8000 from your private LAN in the firewall."
