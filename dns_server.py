import socket
import threading
from dnslib import A, QTYPE, RR, DNSRecord
from dnslib.server import BaseResolver, DNSServer
from config import DNS_HOST, DNS_PORT, DNS_UPSTREAMS, SERVER_IP
from core import get_domain, log_query

def detect_server_ip():
    if SERVER_IP:
        return SERVER_IP
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        sock.connect(("1.1.1.1", 53))
        return sock.getsockname()[0]
    finally:
        sock.close()

class CustomResolver(BaseResolver):
    def __init__(self):
        self.server_ip = detect_server_ip()

    def resolve(self, request, handler):
        q = request.q
        domain = str(q.qname).rstrip(".").lower()
        qtype = QTYPE.get(q.qtype, str(q.qtype))
        record = get_domain(domain)
        if record and qtype == "A":
            reply = request.reply()
            reply.add_answer(RR(qname=q.qname, rtype=QTYPE.A, rdata=A(self.server_ip), ttl=60))
            log_query(handler.client_address[0], domain, qtype, self.server_ip)
            return reply

        last_error = None
        for upstream in DNS_UPSTREAMS:
            try:
                response = request.send(upstream, 53, timeout=3)
                parsed = DNSRecord.parse(response)
                log_query(handler.client_address[0], domain, qtype, "forwarded:" + upstream)
                return parsed
            except Exception as exc:
                last_error = exc
        log_query(handler.client_address[0], domain, qtype, "upstream-error")
        return request.reply(ra=1, rcode=2)

def serve_dns():
    resolver = CustomResolver()
    udp = DNSServer(resolver, port=DNS_PORT, address=DNS_HOST, tcp=False)
    tcp = DNSServer(resolver, port=DNS_PORT, address=DNS_HOST, tcp=True)
    udp.start_thread()
    tcp.start_thread()
    print(f"DNS listening on {DNS_HOST}:{DNS_PORT} (UDP/TCP)", flush=True)
    try:
        while udp.isAlive() and tcp.isAlive():
            threading.Event().wait(1)
    finally:
        udp.stop()
        tcp.stop()
