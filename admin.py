import csv
import io
import ipaddress
from flask import Flask, request, redirect, url_for, flash, render_template, make_response
from waitress import serve
from config import WEB_HOST, WEB_PORT
from core import init_db, list_domains, save_domain, delete_domain, toggle_domain, recent_queries, dashboard_stats

app = Flask(__name__)
app.secret_key = "change-this-local-dashboard-key"
app.config["MAX_CONTENT_LENGTH"] = 1024 * 1024
init_db()

def lan_client_allowed(address):
    try:
        ip = ipaddress.ip_address(address)
        return ip.is_loopback or ip.is_private
    except ValueError:
        return False

@app.before_request
def restrict_dashboard_to_lan():
    if not lan_client_allowed(request.remote_addr or ""):
        return "Dashboard is available only from localhost or a private LAN address.", 403

@app.get("/")
def home():
    return render_template("index.html", domains=list_domains(), logs=recent_queries(30), stats=dashboard_stats())

@app.post("/domains")
def add_domain():
    try:
        save_domain(request.form.get("domain"), request.form.get("target_ip"),
                    request.form.get("target_port", "8000"))
        flash("Domain rule saved.", "success")
    except Exception as exc:
        flash(str(exc), "error")
    return redirect(url_for("home"))

@app.post("/domains/<int:row_id>/delete")
def remove_domain(row_id):
    delete_domain(row_id)
    flash("Domain rule deleted.", "success")
    return redirect(url_for("home"))

@app.post("/domains/<int:row_id>/toggle")
def change_status(row_id):
    toggle_domain(row_id)
    return redirect(url_for("home"))

@app.get("/domains/template.csv")
def csv_template():
    response = make_response("domain,target_ip,target_port,enabled\nsite.home.arpa,127.0.0.1,8000,true\n")
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = "attachment; filename=custom-dns-template.csv"
    return response

@app.post("/domains/import")
def import_csv():
    upload = request.files.get("file")
    if not upload or not upload.filename:
        flash("Choose a CSV file.", "error")
        return redirect(url_for("home"))
    try:
        content = upload.read()
        if len(content) > 1024 * 1024:
            raise ValueError("CSV file must be 1 MB or smaller.")
        reader = csv.DictReader(io.StringIO(content.decode("utf-8-sig")))
        headers = {h.strip().lower() for h in (reader.fieldnames or []) if h}
        if not {"domain", "target_ip"}.issubset(headers):
            raise ValueError("CSV headers must include domain and target_ip.")
        added = skipped = 0
        for row in reader:
            try:
                save_domain(row.get("domain"), row.get("target_ip"),
                            row.get("target_port") or "8000",
                            (row.get("enabled") or "true").strip().lower() not in ("0", "false", "no", "disabled"))
                added += 1
            except Exception:
                skipped += 1
        flash(f"CSV import complete: {added} added, {skipped} skipped. Duplicate domains are skipped.", "success")
    except (UnicodeDecodeError, csv.Error, ValueError) as exc:
        flash(str(exc), "error")
    return redirect(url_for("home"))

if __name__ == "__main__":
    serve(app, host=WEB_HOST, port=WEB_PORT, threads=8)
