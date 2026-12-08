#!/data/data/com.termux/files/usr/bin/bash
set -e
cd "$(dirname "$0")/.."
pkg update -y
pkg install -y python nginx openssl
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
[ -f .env ] || cp .env.example .env
mkdir -p data logs run certs
python -c "from core import init_db; init_db(); print('Database ready')"
echo 'Setup complete. Edit .env and set ADMIN_ALLOWED_IPS to your admin client IP.'
