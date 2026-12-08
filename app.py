import csv,io,os
from flask import Flask,request,render_template,redirect,url_for,flash,make_response,jsonify
from waitress import serve
from config import WEB_HOST,WEB_PORT,SERVER_IP,DEFAULT_DOMAIN
from core import init_db,allowed_client,domains,save_domain,delete_domain,queries,stats,import_domains
app=Flask(__name__); app.secret_key=os.getenv('FLASK_SECRET_KEY','local-dev-change-me'); app.config['MAX_CONTENT_LENGTH']=1024*1024; init_db()
@app.before_request
def access():
 if not allowed_client(request.remote_addr or ''): return ('403 Dashboard access denied. Add this client IP to ADMIN_ALLOWED_IPS in .env.',403)
def dashboard(import_results=None):
 return render_template('index.html',domains=domains(),queries=queries(15),stats=stats(),server_ip=SERVER_IP,default_domain=DEFAULT_DOMAIN,import_results=import_results)
@app.get('/')
def home(): return dashboard()
@app.post('/domains')
def add():
 try: save_domain(request.form['domain'],request.form['redirect_ip'],request.form.get('target_port',8080)); flash('Saved. Reload Nginx to apply routing.','ok')
 except Exception as e: flash(str(e),'err')
 return redirect(url_for('home'))
@app.get('/domains/template.csv')
def import_template():
 content='domain,redirect_ip,target_port,enabled\\nexample.home.arpa,192.168.15.62,8080,true\\nshop.home.arpa,192.168.15.62,5000,true\\n'
 r=make_response(content); r.headers['Content-Type']='text/csv; charset=utf-8'; r.headers['Content-Disposition']='attachment; filename=domain-import-template.csv'; return r
@app.post('/domains/import')
def bulk_import():
 upload=request.files.get('file')
 if not upload or not upload.filename:
  flash('Choose a CSV file first.','err'); return redirect(url_for('home'))
 try:
  raw=upload.read()
  if len(raw)>1024*1024: raise ValueError('CSV file exceeds 1 MB limit.')
  text=raw.decode('utf-8-sig')
  reader=csv.DictReader(io.StringIO(text))
  required={'domain','redirect_ip'}
  headers={h.strip().lower() for h in (reader.fieldnames or []) if h}
  if not required.issubset(headers): raise ValueError('CSV headers must include domain and redirect_ip. Download the template for the correct format.')
  normalized=[]
  for line,row in enumerate(reader,start=2):
   normalized.append((line,{(k or '').strip().lower(): (v or '').strip() for k,v in row.items() if k}))
   if len(normalized)>500: raise ValueError('Maximum 500 data rows per import.')
  results=import_domains(normalized)
  imported=sum(x['status']=='Imported' for x in results)
  skipped=len(results)-imported
  flash(f'Import finished: {imported} imported, {skipped} skipped. Validate and reload Nginx to apply changes.','ok' if imported else 'err')
  return dashboard(results)
 except (UnicodeDecodeError,csv.Error,ValueError) as e:
  flash(str(e),'err'); return redirect(url_for('home'))
@app.post('/domains/<int:i>/delete')
def remove(i): delete_domain(i); flash('Deleted. Reload Nginx.','ok'); return redirect(url_for('home'))
@app.post('/domains/<int:i>/toggle')
def toggle(i):
 d=next((x for x in domains() if x['id']==i),None)
 if d: save_domain(d['domain'],d['redirect_ip'],d['target_port'],not d['enabled'],i)
 return redirect(url_for('home'))
@app.get('/api/status')
def status(): return jsonify({'status':'online',**stats(),'server_ip':SERVER_IP})
@app.get('/export.csv')
def export():
 s=io.StringIO(); w=csv.writer(s); w.writerow(['client_ip','domain','qtype','source','response','created_at'])
 for q in queries(10000): w.writerow([q[k] for k in ('client_ip','domain','qtype','source','response','created_at')])
 r=make_response(s.getvalue()); r.headers['Content-Type']='text/csv'; r.headers['Content-Disposition']='attachment; filename=dns-queries.csv'; return r
if __name__=='__main__': serve(app,host=WEB_HOST,port=WEB_PORT,threads=8)
