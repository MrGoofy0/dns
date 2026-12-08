from flask import Flask, Response, request
import requests
from waitress import serve
from config import PROXY_HOST, PROXY_PORT
from core import get_domain

app = Flask("custom_dns_http_proxy")
HOP_HEADERS = {"connection", "keep-alive", "proxy-authenticate", "proxy-authorization",
               "te", "trailers", "transfer-encoding", "upgrade", "host", "content-length"}

@app.route("/", defaults={"path": ""}, methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
@app.route("/<path:path>", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS", "HEAD"])
def proxy(path):
    host = (request.host or "").split(":")[0].lower().rstrip(".")
    rule = get_domain(host)
    if not rule:
        return "Unknown local domain. Add this hostname in the Custom DNS dashboard.", 404

    url = f"http://{rule['target_ip']}:{rule['target_port']}/{path}"
    if request.query_string:
        url += "?" + request.query_string.decode("latin-1")

    headers = {k: v for k, v in request.headers.items() if k.lower() not in HOP_HEADERS}
    headers["Host"] = request.host
    headers["X-Forwarded-Host"] = request.host
    headers["X-Forwarded-Proto"] = "http"
    headers["X-Forwarded-For"] = request.remote_addr or ""

    try:
        upstream = requests.request(
            method=request.method, url=url, headers=headers, data=request.get_data(),
            allow_redirects=False, stream=True, timeout=(5, 60)
        )
    except requests.RequestException:
        return "Backend server is unavailable. Check the target IP and port.", 502

    response_headers = [(k, v) for k, v in upstream.headers.items() if k.lower() not in HOP_HEADERS]
    def generate():
        try:
            for chunk in upstream.iter_content(chunk_size=65536):
                if chunk:
                    yield chunk
        finally:
            upstream.close()
    return Response(generate(), status=upstream.status_code, headers=response_headers)

def serve_proxy():
    print(f"HTTP reverse proxy listening on {PROXY_HOST}:{PROXY_PORT}", flush=True)
    serve(app, host=PROXY_HOST, port=PROXY_PORT, threads=16)
