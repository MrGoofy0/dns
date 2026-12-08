import multiprocessing
from admin import app as admin_app
from config import WEB_HOST, WEB_PORT
from waitress import serve
from dns_server import serve_dns
from proxy_server import serve_proxy
from core import init_db

def serve_admin():
    print(f"Admin dashboard listening on {WEB_HOST}:{WEB_PORT}", flush=True)
    serve(admin_app, host=WEB_HOST, port=WEB_PORT, threads=8)

if __name__ == "__main__":
    multiprocessing.freeze_support()
    init_db()
    jobs = [
        multiprocessing.Process(target=serve_dns, name="dns-server"),
        multiprocessing.Process(target=serve_proxy, name="http-proxy"),
        multiprocessing.Process(target=serve_admin, name="admin-dashboard"),
    ]
    for job in jobs:
        job.start()
    try:
        for job in jobs:
            job.join()
    except KeyboardInterrupt:
        for job in jobs:
            job.terminate()
        for job in jobs:
            job.join()
