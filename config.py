import os
from pathlib import Path
BASE_DIR=Path(__file__).resolve().parent
DATA_DIR=BASE_DIR/'data'; LOG_DIR=BASE_DIR/'logs'; RUN_DIR=BASE_DIR/'run'; CERT_DIR=BASE_DIR/'certs'
for p in (DATA_DIR,LOG_DIR,RUN_DIR,CERT_DIR): p.mkdir(exist_ok=True)
def integer(k,d):
 try: return int(os.getenv(k,d))
 except (TypeError,ValueError): return d
WEB_HOST=os.getenv('WEB_HOST','0.0.0.0'); WEB_PORT=integer('WEB_PORT',8080)
DNS_HOST=os.getenv('DNS_HOST','0.0.0.0'); DNS_PORT=integer('DNS_PORT',5353)
DNS_UPSTREAMS=[x.strip() for x in os.getenv('DNS_UPSTREAMS','1.1.1.1,1.0.0.1').split(',') if x.strip()]
SERVER_IP=os.getenv('SERVER_IP','192.168.15.62'); DEFAULT_DOMAIN=os.getenv('DEFAULT_DOMAIN','test.home.arpa')
# Allow localhost and private IPv4 networks by default so devices on the same LAN can open the dashboard.
# Override ADMIN_ALLOWED_IPS in .env to narrow access if needed.
ADMIN_ALLOWED_IPS=[x.strip() for x in os.getenv('ADMIN_ALLOWED_IPS','127.0.0.1,10.0.0.0/8,172.16.0.0/12,192.168.0.0/16').split(',') if x.strip()]
DB_PATH=DATA_DIR/'custom_dns.sqlite3'; NGINX_GENERATED=BASE_DIR/'proxy'/'generated.conf'
