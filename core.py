import ipaddress
import sqlite3
from datetime import datetime, timezone
from config import DB_PATH

def connect():
    db = sqlite3.connect(DB_PATH, timeout=15)
    db.row_factory = sqlite3.Row
    return db

def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")

def init_db():
    with connect() as db:
        db.executescript("""
        CREATE TABLE IF NOT EXISTS domains (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            domain TEXT NOT NULL UNIQUE COLLATE NOCASE,
            target_ip TEXT NOT NULL,
            target_port INTEGER NOT NULL DEFAULT 8000,
            enabled INTEGER NOT NULL DEFAULT 1,
            created_at TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS query_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            client_ip TEXT NOT NULL,
            domain TEXT NOT NULL,
            qtype TEXT NOT NULL,
            result TEXT NOT NULL,
            created_at TEXT NOT NULL
        );
        """)
        db.commit()

def valid_domain(value):
    value = (value or "").strip().rstrip(".").lower()
    if not value or len(value) > 253 or "/" in value or " " in value:
        return False
    labels = value.split(".")
    return all(
        1 <= len(label) <= 63
        and label[0] != "-"
        and label[-1] != "-"
        and all(ch.isascii() and (ch.isalnum() or ch == "-") for ch in label)
        for label in labels
    )

def valid_target_ip(value):
    try:
        ip = ipaddress.ip_address((value or "").strip())
        return isinstance(ip, ipaddress.IPv4Address) and (ip.is_private or ip.is_loopback)
    except ValueError:
        return False

def validate_rule(domain, target_ip, target_port):
    domain = (domain or "").strip().rstrip(".").lower()
    target_ip = (target_ip or "").strip()
    if not valid_domain(domain):
        raise ValueError("সঠিক Domain লিখুন (যেমন test.home.arpa)।")
    if not valid_target_ip(target_ip):
        raise ValueError("Backend IP অবশ্যই Private IPv4 বা 127.0.0.1 হতে হবে।")
    try:
        port = int(target_port)
    except (TypeError, ValueError):
        raise ValueError("Port অবশ্যই 1 থেকে 65535-এর মধ্যে হতে হবে।")
    if not 1 <= port <= 65535:
        raise ValueError("Port অবশ্যই 1 থেকে 65535-এর মধ্যে হতে হবে।")
    return domain, target_ip, port

def list_domains():
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM domains ORDER BY domain")]

def get_domain(domain):
    with connect() as db:
        row = db.execute("SELECT * FROM domains WHERE domain=? COLLATE NOCASE AND enabled=1", (domain.rstrip(".").lower(),)).fetchone()
        return dict(row) if row else None

def save_domain(domain, target_ip, target_port, enabled=True, row_id=None):
    domain, target_ip, port = validate_rule(domain, target_ip, target_port)
    with connect() as db:
        if row_id:
            db.execute(
                "UPDATE domains SET domain=?, target_ip=?, target_port=?, enabled=? WHERE id=?",
                (domain, target_ip, port, int(bool(enabled)), int(row_id))
            )
        else:
            db.execute(
                "INSERT INTO domains(domain,target_ip,target_port,enabled,created_at) VALUES(?,?,?,?,?)",
                (domain, target_ip, port, int(bool(enabled)), now())
            )
        db.commit()

def delete_domain(row_id):
    with connect() as db:
        db.execute("DELETE FROM domains WHERE id=?", (int(row_id),))
        db.commit()

def toggle_domain(row_id):
    with connect() as db:
        db.execute("UPDATE domains SET enabled=CASE enabled WHEN 1 THEN 0 ELSE 1 END WHERE id=?", (int(row_id),))
        db.commit()

def log_query(client_ip, domain, qtype, result):
    with connect() as db:
        db.execute(
            "INSERT INTO query_logs(client_ip,domain,qtype,result,created_at) VALUES(?,?,?,?,?)",
            (client_ip[:64], domain[:253], qtype[:16], result[:100], now())
        )
        db.commit()

def recent_queries(limit=100):
    with connect() as db:
        return [dict(row) for row in db.execute("SELECT * FROM query_logs ORDER BY id DESC LIMIT ?", (int(limit),))]

def dashboard_stats():
    with connect() as db:
        return {
            "domains": db.execute("SELECT COUNT(*) FROM domains WHERE enabled=1").fetchone()[0],
            "queries": db.execute("SELECT COUNT(*) FROM query_logs").fetchone()[0],
            "clients": db.execute("SELECT COUNT(DISTINCT client_ip) FROM query_logs").fetchone()[0],
        }
