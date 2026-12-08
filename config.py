import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "custom_dns.sqlite3"

WEB_HOST = os.getenv("WEB_HOST", "0.0.0.0")
WEB_PORT = int(os.getenv("WEB_PORT", "8000"))
DNS_HOST = os.getenv("DNS_HOST", "0.0.0.0")
DNS_PORT = int(os.getenv("DNS_PORT", "53"))
PROXY_HOST = os.getenv("PROXY_HOST", "0.0.0.0")
PROXY_PORT = int(os.getenv("PROXY_PORT", "80"))
SERVER_IP = os.getenv("SERVER_IP", "")
DNS_UPSTREAMS = [x.strip() for x in os.getenv("DNS_UPSTREAMS", "1.1.1.1,1.0.0.1").split(",") if x.strip()]
