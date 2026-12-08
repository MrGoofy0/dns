import csv,io,os
from flask import Flask,request,render_template,redirect,url_for,flash,make_response,jsonify
from waitress import serve
from config import WEB_HOST,WEB_PORT,SERVER_IP,DEFAULT_DOMAIN
from core import init_db,allowed_client,domains,save_domain,delete_domain,queries,stats
app=Flask(__name__); app.secret_key=os.getenv('FLASK_SECRET_KEY','local-dev-change-me'); init_db()
@app.before_request
def access():
 if not allowed_client(request.remote_addr or ''): return ('403 Dashboard access denied. Add this client IP to ADMIN_ALLOWED_IPS in .env.',403)
@app.get('/')
def home(): return render_template('index.html',domains=domains(),queries=queries(15),stats=stats(),server_ip=SERVER_IP,default_domain=DEFAULT_DOMAIN)
@app.post('/domains')
def add():
 try: save_domain(request.form['domain'],request.form['redirect_ip'],request.form.get('target_port',8080)); flash('Saved. Reload Nginx to apply routing.','ok')
 except Exception as e: flash(str(e),'err')
 return redirect(url_for('home'))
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
