"""EuroRadar: a loopback-only server and CLI using Python's built-in SQLite."""
import argparse
from contextlib import contextmanager
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
from urllib.parse import urlsplit

from eurostat import ARCHIVE_GEOS, ARCHIVE_METRICS, GEOS, fetch_all, reject_lost_periods, utc_now

ROOT = Path(__file__).resolve().parent
WEB = ROOT / "europe"
SCHEMA = """
CREATE TABLE IF NOT EXISTS series(metric TEXT PRIMARY KEY, payload TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS revisions(id INTEGER PRIMARY KEY,
    retrieved TEXT NOT NULL, payload TEXT NOT NULL, changes TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY, value TEXT NOT NULL);
"""
NAMES = {
    "hicp": "Inflacja HICP", "unemployment": "Bezrobocie",
    "PL": "Polska", "EU27_2020": "UE-27",
}
KINDS = {
    "new": "Nowy miesiąc", "backfill": "Uzupełnienie danych",
    "revision": "Korekta wartości", "flag": "Zmiana flagi jakości",
}


def snapshot():
    return json.loads((WEB / "snapshot.json").read_text(encoding="utf-8"))


def dump(value):
    return json.dumps(value, ensure_ascii=False, allow_nan=False, separators=(",", ":"))


@contextmanager
def database(path):
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    try:
        with conn:
            yield conn
    finally:
        conn.close()


def archive_payload(metrics):
    return {k: {g: metrics[k]["values"][g] for g in ARCHIVE_GEOS} for k in ARCHIVE_METRICS}


def archive_changes(old, new):
    changes = []
    for metric in ARCHIVE_METRICS:
        for geo in ARCHIVE_GEOS:
            before, after = old[metric][geo], new[metric][geo]
            reject_lost_periods(before, after)
            start, end = min(before), max(before)
            for period, point in after.items():
                previous = before.get(period)
                if previous is None:
                    if period < start:
                        continue
                    kind = "new" if period > end else "backfill"
                elif previous[0] != point[0]:
                    kind = "revision"
                elif previous[1] != point[1]:
                    kind = "flag"
                else:
                    continue
                changes.append({"kind": kind, "metric": metric, "geo": geo, "period": period,
                                "old": previous, "new": point})
    return sorted(changes, key=lambda x: x["period"], reverse=True)


def initialize(path):
    seed = snapshot()
    path.parent.mkdir(parents=True, exist_ok=True)
    with database(path) as db:
        db.executescript(SCHEMA)
        db.execute("BEGIN IMMEDIATE")
        db.executemany("INSERT OR IGNORE INTO series VALUES(?,?)", [
            (key, dump(dict(value, fallback=True))) for key, value in seed["metrics"].items()
        ])
        db.execute("INSERT INTO revisions(retrieved,payload,changes) SELECT ?,?,? "
                   "WHERE NOT EXISTS(SELECT 1 FROM revisions)",
                   (seed["retrieved"], dump(archive_payload(seed["metrics"])), "[]"))


def read_metrics(db):
    return {r["metric"]: json.loads(r["payload"]) for r in db.execute("SELECT * FROM series")}


def refresh(path, fetch=fetch_all):
    fresh, errors = fetch()
    with database(path) as db:
        db.execute("BEGIN IMMEDIATE")
        previous = read_metrics(db)
        accepted = {}
        for key, entry in fresh.items():
            try:
                if entry["retrieved"] < previous[key]["retrieved"]:
                    raise ValueError("Odczyt jest starszy niż zapis w bazie")
                for geo in GEOS:
                    reject_lost_periods(previous[key]["values"][geo], entry["values"][geo])
                accepted[key] = entry
            except (ValueError, KeyError) as error:
                errors[key] = str(error)
        changes = []
        if all(key in accepted for key in ARCHIVE_METRICS):
            head = db.execute("SELECT payload FROM revisions ORDER BY id DESC LIMIT 1").fetchone()
            payload = archive_payload(accepted)
            changes = archive_changes(json.loads(head["payload"]), payload)
            if changes:
                stamp = max(accepted[k]["retrieved"] for k in ARCHIVE_METRICS)
                db.execute("INSERT INTO revisions(retrieved,payload,changes) VALUES(?,?,?)",
                           (stamp, dump(payload), dump(changes)))
            db.execute("INSERT OR REPLACE INTO meta VALUES('archive_checked',?)", (utc_now(),))
        db.executemany("UPDATE series SET payload=? WHERE metric=?",
                       [(dump(entry), key) for key, entry in accepted.items()])
    return accepted, errors, changes


def read_archive(db):
    row = db.execute("SELECT value FROM meta WHERE key='archive_checked'").fetchone()
    versions = db.execute("SELECT id,retrieved,changes FROM revisions ORDER BY id DESC LIMIT 50")
    return {"checked_at": row["value"] if row else None,
            "versions": [dict(row, changes=json.loads(row["changes"])) for row in versions]}


def archive_html(data):
    def safe(x):
        return escape(str(x))

    def point(v):
        return "—" if v is None else safe(f"{v[0]:g}%") + (f" [{safe(v[1])}]" if v[1] else "")

    stamp = data["checked_at"] or "jeszcze nie wykonano"
    html = [f"<p>Ostatni pełny odczyt archiwum (UTC): {safe(stamp)}.</p>",
            "<p>Odśwież dane poleceniem <code>uv run app.py refresh</code>. "
            "Historia obejmuje tylko zmiany zauważone od pierwszej migawki.</p>"]
    for row in data["versions"]:
        diffs = row["changes"]
        label = f"{len(diffs)} zmian" if diffs else "Migawka początkowa"
        html.append(f"<details><summary>{label} · {safe(row['retrieved'])}</summary>")
        if diffs:
            html.append("<div class='scroll'><table><thead><tr><th>Typ i okres</th><th>Wskaźnik</th>"
                        "<th>Przed</th><th>Po</th></tr></thead><tbody>")
            for change in diffs:
                kind, period = KINDS[change["kind"]], change["period"]
                metric, geo = NAMES[change["metric"]], NAMES[change["geo"]]
                html.append(f"<tr><th>{kind}<br>{safe(period)}</th><td>{metric}<br>{geo}</td>"
                            f"<td>{point(change['old'])}</td><td>{point(change['new'])}</td></tr>")
            html.append("</tbody></table></div>")
        else:
            html.append("<p>Publiczna migawka dostarczona z aplikacją. Brak wcześniejszego zapisu do porównania.</p>")
        html.append("</details>")
    return "".join(html)


def pages():
    index = (WEB / "index.html").read_text(encoding="utf-8")
    style = index.split("<style>", 1)[1].split("</style>", 1)[0]
    for marker, filename in [
        ("EUROPE_SNAPSHOT", "snapshot.json"), ("EUROPE_MAP", "map.json"), ("EUROPE_UI", "ui.js")
    ]:
        content = (WEB / filename).read_text(encoding="utf-8")
        if filename.endswith(".json"):
            content = content.replace("<", "\\u003c")
        index = index.replace(f"/* {marker} */", content)
    archive = (WEB / "archive.html").read_text(encoding="utf-8")
    return index, archive.replace("/* EUROPE_STYLE */", style)


def make_server(path, port=8000):
    index, archive = pages()

    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.serve()

        def do_HEAD(self):
            self.serve(body=False)

        def reply(self, body, content_type="text/html; charset=utf-8", code=200, *, send_body=True, location=None):
            encoded = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(encoded)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.send_header("Referrer-Policy", "no-referrer")
            if location:
                self.send_header("Location", location)
            self.end_headers()
            if send_body:
                self.wfile.write(encoded)

        def serve(self, body=True):
            hosts = {"localhost", "127.0.0.1"}
            allowed = hosts | {f"{host}:{self.server.server_port}" for host in hosts}
            if self.headers.get("Host", "").lower() not in allowed:
                self.reply("Niedozwolony host", "text/plain", 400, send_body=body)
                return
            url = urlsplit(self.path)
            if url.path == "/":
                self.reply(index, send_body=body)
            elif url.path in ("/europa", "/europa/"):
                self.reply("", code=308, send_body=body, location="/" + ("?" + url.query if url.query else ""))
            elif url.path in ("/archiwum", "/archiwum/", "/api/archive", "/api/europe"):
                with database(path) as db:
                    if url.path == "/api/europe":
                        metrics = read_metrics(db)
                        data = {"metrics": metrics, "retrieved": max(v["retrieved"] for v in metrics.values()),
                                "fallback": all(v.get("fallback") for v in metrics.values())}
                    else:
                        data = read_archive(db)
                if url.path.startswith("/api/"):
                    self.reply(dump(data), "application/json; charset=utf-8", send_body=body)
                else:
                    self.reply(archive.replace("<!-- ARCHIVE_CONTENT -->", archive_html(data)), send_body=body)
            else:
                self.reply("Nie znaleziono", "text/plain", 404, send_body=body)

    return ThreadingHTTPServer(("127.0.0.1", port), Handler)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--db", type=Path, default=ROOT / "euroradar.sqlite3", help="Plik bazy danych")
    parser.add_argument("command", nargs="?", choices=("serve", "refresh"), default="serve")
    parser.add_argument("--port", type=int, default=8000)
    args = parser.parse_args()
    initialize(args.db)
    if args.command == "refresh":
        accepted, errors, changes = refresh(args.db)
        print(f"Odświeżono {len(accepted)}/4 wskaźników. Zmiany w archiwum: {len(changes)}.")
        for metric, message in errors.items():
            print(f"{NAMES.get(metric, metric)}: {message}. Poprzednie dane zachowano.")
        return int(bool(errors))
    with make_server(args.db, args.port) as server:
        print(f"EuroRadar: http://127.0.0.1:{server.server_port} · SQLite: {args.db}", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            return 0


if __name__ == "__main__":
    raise SystemExit(main())
