import ipaddress,sqlite3
from datetime import datetime,timezone
from config import DB_PATH,ADMIN_ALLOWED_IPS,NGINX_GENERATED

def dbopen():
 c=sqlite3.connect(DB_PATH,timeout=10); c.row_factory=sqlite3.Row; return c
def now():
 return datetime.now(timezone.utc).isoformat(timespec='seconds')
def init_db():
 with dbopen() as c:
  c.executescript('CREATE TABLE IF NOT EXISTS domains(id INTEGER PRIMARY KEY,domain TEXT UNIQUE COLLATE NOCASE,redirect_ip TEXT,target_port INTEGER DEFAULT 8080,enabled INTEGER DEFAULT 1,created_at TEXT); CREATE TABLE IF NOT EXISTS queries(id INTEGER PRIMARY KEY,client_ip TEXT,domain TEXT,qtype TEXT,source TEXT,response TEXT,created_at TEXT);')
def valid_domain(s):
 s=s.strip().rstrip('.').lower()
 if not s or len(s)>253 or '/' in s or ' ' in s: return False
 return all(1<=len(x)<=63 and x[0]!='-' and x[-1]!='-' and all(ch.isascii() and (ch.isalnum() or ch=='-') for ch in x) for x in s.split('.'))
def allowed_client(ip):
 try:
  a=ipaddress.ip_address(ip); return any(a in ipaddress.ip_network(x,strict=False) for x in ADMIN_ALLOWED_IPS)
 except ValueError: return False
def domains():
 with dbopen() as c: return [dict(x) for x in c.execute('SELECT * FROM domains ORDER BY domain')]
def generate_nginx():
 out=['# Auto-generated; edit domain rules in dashboard.']
 for d in domains():
  if not d['enabled']: continue
  host=d['domain']; port=int(d['target_port'])
  for listen,ssl in [('8081',False),('8443',True)]:
   out += ['server {',f' listen {listen};',f' server_name {host};']
   if ssl: out += [' ssl_certificate certs/server.crt;',' ssl_certificate_key certs/server.key;',' ssl_protocols TLSv1.2 TLSv1.3;']
   out += [' location / {',f'  proxy_pass http://127.0.0.1:{port};','  proxy_set_header Host $host;','  proxy_set_header X-Real-IP $remote_addr;','  proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;','  proxy_set_header X-Forwarded-Proto $scheme;',' }','}']
 NGINX_GENERATED.write_text('\\n'.join(out)+'\\n',encoding='utf-8')
def save_domain(domain,ip,port=8080,enabled=True,row_id=None):
 domain=domain.strip().rstrip('.').lower(); ipaddress.IPv4Address(ip)
 if not valid_domain(domain): raise ValueError('Invalid domain name (ASCII hostname required)')
 port=int(port)
 if not 1<=port<=65535: raise ValueError('Invalid target port')
 with dbopen() as c:
  if row_id: c.execute('UPDATE domains SET domain=?,redirect_ip=?,target_port=?,enabled=? WHERE id=?',(domain,ip,port,int(enabled),row_id))
  else: c.execute('INSERT INTO domains(domain,redirect_ip,target_port,enabled,created_at) VALUES(?,?,?,?,?)',(domain,ip,port,int(enabled),now()))
 generate_nginx()
def import_domains(rows):
 results=[]; seen=set()
 with dbopen() as c:
  for line,row in rows:
   domain=(row.get('domain') or '').strip().rstrip('.').lower()
   ip=(row.get('redirect_ip') or '').strip()
   raw_port=(row.get('target_port') or '8080').strip()
   raw_enabled=(row.get('enabled') or 'true').strip().lower()
   if not valid_domain(domain):
    results.append({'line':line,'domain':domain or '(empty)','status':'Invalid domain'}); continue
   if domain in seen:
    results.append({'line':line,'domain':domain,'status':'Duplicate in CSV'}); continue
   seen.add(domain)
   try: ipaddress.IPv4Address(ip)
   except ValueError:
    results.append({'line':line,'domain':domain,'status':'Invalid IPv4 address'}); continue
   try: port=int(raw_port)
   except ValueError:
    results.append({'line':line,'domain':domain,'status':'Invalid target port'}); continue
   if not 1<=port<=65535:
    results.append({'line':line,'domain':domain,'status':'Invalid target port'}); continue
   if raw_enabled not in ('1','0','true','false','yes','no','enabled','disabled'):
    results.append({'line':line,'domain':domain,'status':'Invalid enabled value'}); continue
   enabled=raw_enabled in ('1','true','yes','enabled')
   exists=c.execute('SELECT 1 FROM domains WHERE domain=?',(domain,)).fetchone()
   if exists:
    results.append({'line':line,'domain':domain,'status':'Already exists'}); continue
   c.execute('INSERT INTO domains(domain,redirect_ip,target_port,enabled,created_at) VALUES(?,?,?,?,?)',(domain,ip,port,int(enabled),now()))
   results.append({'line':line,'domain':domain,'status':'Imported'})
 generate_nginx()
 return results
def delete_domain(i):
 with dbopen() as c: c.execute('DELETE FROM domains WHERE id=?',(i,))
 generate_nginx()
def log_query(ip,domain,qtype,source,response):
 with dbopen() as c: c.execute('INSERT INTO queries(client_ip,domain,qtype,source,response,created_at) VALUES(?,?,?,?,?,?)',(ip,domain,qtype,source,str(response)[:500],now()))
def queries(limit=100):
 with dbopen() as c: return [dict(x) for x in c.execute('SELECT * FROM queries ORDER BY id DESC LIMIT ?',(limit,))]
def stats():
 with dbopen() as c: return {'domains':c.execute('SELECT COUNT(*) FROM domains WHERE enabled=1').fetchone()[0],'queries':c.execute('SELECT COUNT(*) FROM queries').fetchone()[0],'clients':c.execute('SELECT COUNT(DISTINCT client_ip) FROM queries').fetchone()[0]}
