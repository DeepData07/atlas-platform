import json
import logging
import os
import sqlite3
import time
from collections import Counter
from functools import lru_cache
from http.server import BaseHTTPRequestHandler
from pathlib import Path
from urllib.parse import urlsplit, parse_qs
from atlas.analysis import detect, retrieve

DB = os.getenv("ATLAS_DB", "data/atlas.db")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

def connect():
    Path(DB).parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(DB, timeout=5)
    db.row_factory = sqlite3.Row
    db.execute("CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, service TEXT NOT NULL, summary TEXT NOT NULL, severity TEXT NOT NULL)")
    db.execute("CREATE INDEX IF NOT EXISTS incidents_service ON incidents(service)")
    if not db.execute("SELECT 1 FROM incidents LIMIT 1").fetchone():
        seed = json.loads(Path(__file__).with_name("seed.json").read_text())
        db.executemany("INSERT OR IGNORE INTO incidents VALUES(?,?,?,?)", [(x["id"],x["service"],x["summary"],x["severity"]) for x in seed])
    db.commit()
    return db

def incidents():
    from contextlib import closing
    with closing(connect()) as db:
        return [dict(r) for r in db.execute("SELECT * FROM incidents ORDER BY id")]

@lru_cache(maxsize=128)
def search(query):
    return retrieve(query, incidents())

class Handler(BaseHTTPRequestHandler):
    def send_json(self, status, payload):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        start = time.monotonic()
        u = urlsplit(self.path)
        try:
            if u.path == "/health":
                incidents()
                self.send_json(200, {"status":"ok"})
            elif u.path == "/incidents":
                self.send_json(200, incidents())
            elif u.path == "/search":
                q = parse_qs(u.query).get("q", [""])[0].strip()
                self.send_json(200, search(q))
            elif u.path == "/metrics":
                self.send_json(200, {"incidents":len(incidents()),"cache":search.cache_info()._asdict()})
            elif u.path == "/docs":
                self.send_json(200, {"GET":["/health","/incidents","/search?q=timeout","/metrics"],"POST":["/analyze","/incidents"]})
            else:
                self.send_json(404, {"error":"not found"})
        except sqlite3.Error:
            logging.exception("database failure")
            self.send_json(503, {"error":"storage unavailable"})
        finally:
            logging.info("request path=%s duration_ms=%.2f", u.path, (time.monotonic()-start)*1000)

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length", "0"))
            if not 0 < n <= 65536:
                self.send_json(413, {"error":"invalid body size"})
                return
            data = json.loads(self.rfile.read(n))
            if not isinstance(data, dict):
                raise ValueError("expected object")
            if self.path == "/analyze":
                self.send_json(200, detect(data["values"]))
            elif self.path == "/incidents":
                from contextlib import closing
                fields = [data[k] for k in ("service","summary","severity")]
                if any(not isinstance(v,str) or not v.strip() or len(v)>2000 for v in fields):
                    raise ValueError("invalid fields")
                if fields[2] not in ("low","medium","high","critical"):
                    raise ValueError("invalid severity")
                with closing(connect()) as db:
                    cur = db.execute("INSERT INTO incidents(service,summary,severity) VALUES(?,?,?)", fields)
                    db.commit()
                    self.send_json(201, {"id":cur.lastrowid})
            else:
                self.send_json(404, {"error":"not found"})
        except (ValueError, TypeError, KeyError):
            self.send_json(400, {"error":"invalid input"})
        except sqlite3.Error:
            self.send_json(503, {"error":"storage unavailable"})
