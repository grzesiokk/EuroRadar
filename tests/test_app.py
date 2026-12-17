from copy import deepcopy
from http.client import HTTPConnection
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
import unittest

from app import archive_changes, archive_payload, database, initialize, make_server, read_archive, read_metrics, refresh, snapshot
from eurostat import GEOS, metric_url, parse_cube


class LocalEuroRadar(unittest.TestCase):
    def setUp(self):
        self.temp = TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.path = Path(self.temp.name) / "euroradar.sqlite3"
        self.seed = snapshot()
        initialize(self.path)

    def fresh(self):
        data = deepcopy(self.seed["metrics"])
        for value in data.values():
            value["retrieved"] = "2026-12-18T12:00:00.000Z"
        return data

    def test_seed_offline_and_idempotent(self):
        initialize(self.path)
        self.assertTrue(self.path.is_file())
        with database(self.path) as db:
            data = read_metrics(db)
            self.assertEqual(len(data), 4)
            self.assertTrue(all(v["fallback"] for v in data.values()))
            self.assertTrue(all(set(v["values"]) == set(GEOS) for v in data.values()))
            self.assertEqual(len(read_archive(db)["versions"]), 1)

    def test_revisions_persist_without_duplicates(self):
        data = self.fresh()
        rows = data["hicp"]["values"]["PL"]
        latest, second = sorted(rows)[-2:]
        rows[latest][0] += 0.1
        rows[second][1] = "p" if rows[second][1] != "p" else None
        rows["2026-12"] = [3.2, "p"]
        _, errors, changes = refresh(self.path, lambda: (data, {}))
        self.assertEqual(errors, {})
        self.assertEqual({r["kind"] for r in changes}, {"new", "revision", "flag"})
        _, _, same = refresh(self.path, lambda: (data, {}))
        self.assertEqual(same, [])
        initialize(self.path)
        with database(self.path) as db:
            self.assertEqual(len(read_archive(db)["versions"]), 2)
            self.assertIsNotNone(read_archive(db)["checked_at"])
            self.assertEqual(read_metrics(db)["hicp"]["values"]["PL"]["2026-12"], [3.2, "p"])

    def test_backfill_and_older_history_distinguished(self):
        data = deepcopy(archive_payload(self.seed["metrics"]))
        rows = data["hicp"]["PL"]
        missing = sorted(rows)[5]
        del rows[missing]
        new = deepcopy(data)
        new["hicp"]["PL"]["1900-01"] = [10, None]
        new["hicp"]["PL"][missing] = [1, None]
        diffs = archive_changes(data, new)
        self.assertEqual([(x["period"], x["kind"]) for x in diffs], [(missing, "backfill")])

    def test_partial_refresh_does_not_update_archive(self):
        data = self.fresh()
        del data["unemployment"]
        accepted, errors, changes = refresh(self.path, lambda: (data, {"unemployment": "timeout"}))
        self.assertEqual(len(accepted), 3)
        self.assertIn("unemployment", errors)
        self.assertFalse(changes)
        with database(self.path) as db:
            self.assertIsNone(read_archive(db)["checked_at"])
            self.assertTrue(read_metrics(db)["unemployment"]["fallback"])
            self.assertFalse(read_metrics(db)["gdp"].get("fallback"))

    def test_regression_keeps_previous_series(self):
        data = self.fresh()
        rows = data["hicp"]["values"]["PL"]
        del rows[max(rows)]
        _, errors, _ = refresh(self.path, lambda: (data, {}))
        self.assertIn("hicp", errors)
        with database(self.path) as db:
            self.assertTrue(read_metrics(db)["hicp"]["fallback"])

    def test_real_http_routes(self):
        server = make_server(self.path, port=0)
        self.addCleanup(server.server_close)
        thread = Thread(target=server.serve_forever, daemon=True)
        thread.start()
        self.addCleanup(thread.join)
        self.addCleanup(server.shutdown)

        def get(route, method="GET", headers=None):
            conn = HTTPConnection("127.0.0.1", server.server_port, timeout=2)
            try:
                conn.request(method, route, headers=headers or {})
                response = conn.getresponse()
                return response.status, response.read().decode("utf-8"), response.getheader("Location")
            finally:
                conn.close()

        status, page, _ = get("/?a=PL&b=CZ&k=gdp")
        self.assertEqual(status, 200)
        self.assertIn('id="trend"', page)
        self.assertNotIn("/* EUROPE_UI */", page)
        self.assertIn("Migawka początkowa", get("/archiwum")[1])
        self.assertIn('"metrics"', get("/api/europe")[1])
        self.assertIn('"versions"', get("/api/archive")[1])
        self.assertEqual(get("/europa?a=PL"), (308, "", "/?a=PL"))
        self.assertEqual(get("/", "HEAD"), (200, "", None))
        self.assertEqual(get("/.git/config")[0], 404)
        self.assertEqual(get("/api/archive", "POST")[0], 501)
        self.assertEqual(get("/", headers={"Host": "example.org"})[0], 400)


class EurostatSource(unittest.TestCase):
    def test_public_filters(self):
        self.assertIn("s_adj=SCA", metric_url("gdp"))
        self.assertIn("lcstruct=D11", metric_url("wages"))
        self.assertEqual(metric_url("hicp").count("geo="), 28)

    def test_jsonstat_monthly_and_quarterly(self):
        for frequency, periods in [
            ("M", [f"{2024 + i//12}-{i%12+1:02d}" for i in range(24)]),
            ("Q", [f"{2020 + i//4}-Q{i%4+1}" for i in range(24)]),
        ]:
            with self.subTest(frequency=frequency):
                doc = {"id": ["time", "geo"], "size": [24, 28],
                       "dimension": {"time": {"category": {"index": periods}},
                                     "geo": {"category": {"index": dict(zip(GEOS, range(28)))}}},
                       "value": {str(i): i % 28 for i in range(672)}, "status": {"20": "p"}}
                data = parse_cube(doc, frequency)
                self.assertEqual(data["PL"][periods[0]], [20, "p"])
                self.assertEqual(data["CZ"][periods[-1]], [5, None])
                doc["size"][1] = 27
                with self.assertRaises(ValueError):
                    parse_cube(doc, frequency)
