"""Run two fictional support exports against a temporary loopback HTTP server."""
import json
import sqlite3
from contextlib import contextmanager, closing
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import parse_qs, urlsplit
from urllib.request import build_opener, ProxyHandler

SQL = Path(__file__).with_name("reconcile.sql").read_text(encoding="utf-8")


def database():
    db = sqlite3.connect(":memory:", check_same_thread=False)
    db.executescript("""
        CREATE TABLE tickets(ticket INTEGER PRIMARY KEY, open INTEGER DEFAULT 1);
        INSERT INTO tickets(ticket) VALUES (41),(42),(43),(44),(45);
        CREATE TABLE frozen(snapshot INTEGER, ticket INTEGER,
                            PRIMARY KEY(snapshot, ticket));
        INSERT INTO frozen SELECT 1, ticket FROM tickets WHERE open=1;
        CREATE TABLE delivered(ticket INTEGER NOT NULL);
    """)
    return db


def page(db, query):
    params = parse_qs(query, strict_parsing=True, keep_blank_values=True)
    if set(params) - {"limit", "offset", "snapshot"}:
        raise ValueError
    if any(len(v) != 1 or not v[0].isascii() or not v[0].isdecimal()
           for v in params.values()):
        raise ValueError
    limit, offset = int(params["limit"][0]), int(params["offset"][0])
    if not 1 <= limit <= 100 or not 0 <= offset <= 2**63 - 1:
        raise ValueError
    if "snapshot" in params:
        if params["snapshot"] != ["1"]:
            raise ValueError
        source = "SELECT ticket FROM frozen WHERE snapshot=1"
    else:
        source = "SELECT ticket FROM tickets WHERE open=1"
    return [row[0] for row in db.execute(
        source + " ORDER BY ticket LIMIT ? OFFSET ?", (limit, offset))]


class Tickets(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_GET(self):
        url = urlsplit(self.path)
        if url.path != "/tickets":
            return self.send_error(404)
        try:
            body = json.dumps(page(self.server.db, url.query)).encode()
        except (KeyError, ValueError):
            return self.send_error(400)
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)


@contextmanager
def api(db):
    # Each synchronous GET finishes its query before the client changes data.
    with HTTPServer(("127.0.0.1", 0), Tickets) as server:
        server.db = db
        thread = Thread(target=server.serve_forever, args=(0.01,))
        thread.start()
        try:
            yield "http://127.0.0.1:%d" % server.server_port
        finally:
            server.shutdown()
            thread.join()


def replay(frozen, change="close", size=2):
    trace = []
    prefix = "snapshot=1&" if frozen else ""
    opener = build_opener(ProxyHandler({}))
    with closing(database()) as db, api(db) as root:
        offset = 0
        while True:
            path = f"/tickets?{prefix}offset={offset}&limit={size}"
            with opener.open(root + path, timeout=3) as response:
                ids = json.load(response)
                trace.append(dict(path=path, status=response.status, ids=ids))
            db.executemany("INSERT INTO delivered VALUES (?)", [(i,) for i in ids])
            if len(ids) < size:
                break
            if offset == 0:
                if change == "close":
                    db.execute("UPDATE tickets SET open=0 WHERE ticket=41")
                elif change == "insert":
                    db.execute("INSERT INTO tickets(ticket) VALUES (40)")
            offset += size
        findings = db.execute(SQL, {"snapshot": 1}).fetchall()
        return trace, findings


if __name__ == "__main__":
    for frozen in (False, True):
        trace, findings = replay(frozen)
        for request in trace:
            print("GET {path} -> {status} {ids}".format(**request))
        print("SQL findings:", findings)
