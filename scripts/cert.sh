#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."
mkdir -p certs
DOMAIN="${1:-test.home.arpa}"
openssl req -x509 -nodes -days 825 -newkey rsa:2048 -keyout certs/server.key -out certs/server.crt -subj "/CN=$DOMAIN" -addext "subjectAltName=DNS:$DOMAIN"
chmod 600 certs/server.key
echo "Created self-signed certificate for $DOMAIN; clients must trust it manually."
