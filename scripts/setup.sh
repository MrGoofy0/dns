#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."
pkg update -y
pkg install -y python nginx openssl openssl-tool
command -v openssl >/dev/null 2>&1 || { echo "ERROR: OpenSSL installation failed."; exit 1; }
python -m pip --version
python -m pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
mkdir -p data logs run certs
python -c "from core import init_db; init_db(); print('Database ready')"
echo 'Setup complete. The dashboard allows private LAN clients by default; review ADMIN_ALLOWED_IPS in .env.'
