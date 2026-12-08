#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."

# OpenSSL is required to generate the local HTTPS certificate.
if ! command -v openssl >/dev/null 2>&1; then
  echo "OpenSSL not found. Installing it with Termux pkg..."
  if command -v pkg >/dev/null 2>&1; then
    pkg update -y
    pkg install -y openssl openssl-tool
  else
    echo "ERROR: OpenSSL is missing and Termux pkg is unavailable. Install OpenSSL, then run this script again." >&2
    exit 1
  fi
fi

mkdir -p certs
DOMAIN="${1:-test.home.arpa}"
openssl req -x509 -nodes -days 825 -newkey rsa:2048 -keyout certs/server.key -out certs/server.crt -subj "/CN=$DOMAIN" -addext "subjectAltName=DNS:$DOMAIN"
chmod 600 certs/server.key
echo "Created self-signed certificate for $DOMAIN; clients must trust it manually."
