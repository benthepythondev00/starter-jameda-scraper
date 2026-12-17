import csv
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "python"))

import jameda_cli as cli  # noqa: E402

PROXY = {
    "useApifyProxy": True,
    "apifyProxyGroups": ["RESIDENTIAL"],
    "apifyProxyCountry": "DE",
}

RAW_ROWS = [
    {
        "slug": "gerhard-olaf-wendler",
        "url": "https://www.jameda.de/profil/gerhard-olaf-wendler",
        "name": "Gerhard Olaf Wendler",
        "title_prefix": "Dr. med. dent.",
        "specialty": "Zahnarzt",
        "sub_specialties": ["Ästhetische Zahnmedizin", "Kieferorthopädie"],
        "is_sponsored": True,
        "review_count": 6,
        "scraped_at": "2026-12-17T09:39:58.882755+00:00",
        "search_specialty": "zahnarzt",
        "search_city": "berlin",
        "address": "Franz-Jacob-Straße 10, Bezirk Lichtenberg, 10369 Berlin",
        "plz": "10369",
        "city": "Berlin",
        "street": "Franz-Jacob-Straße 10",
        "district": "Bezirk Lichtenberg",
        "practice_name": "MVZ Policum Berlin Fennpfuhl - Zahnmedizin",
        "phones": ["030 86204681171"],
        "primary_phone": "+493086204681171",
        "website": "https://termin.samedi.de/b/policum-berlin-mvz-gmbh-fennpfuhl/1",
        "languages": ["Deutsch", "Russisch", "Englisch"],
        "insurance_types": ["Gesetzliche Krankenkassen", "Private Krankenkassen", "Selbstzahler"],
        "opening_hours_text": "Montag 09:00 - 19:00; Dienstag 08:00 - 15:30",
    },
    {
        "slug": "josef-luszpinski",
        "url": "https://www.jameda.de/profil/josef-luszpinski",
        "name": "Josef Luszpinski",
        "title_prefix": None,
        "specialty": "Zahnarzt",
        "sub_specialties": ["Parodontologie"],
        "is_sponsored": True,
        "review_count": 45,
        "scraped_at": "2026-12-17T09:39:58.883206+00:00",
        "search_specialty": "zahnarzt",
        "search_city": "berlin",
        "address": "Schönwalder Allee 26/48b, 13587 Berlin",
        "plz": "13587",
        "city": "Berlin",
        "street": "Schönwalder Allee 26/48b",
        "practice_name": "Joannesstiftszahnarzt",
        "phones": ["030 33609826"],
        "primary_phone": "+493033609826",
        "website": "http://www.johannesstiftszahnarzt.de",
        "languages": ["Deutsch", "Polnisch"],
        "insurance_types": ["Gesetzliche Krankenkassen", "Private Krankenkassen"],
    },
    {
        "slug": "andreea-krauss",
        "url": "https://www.jameda.de/profil/andreea-krauss",
        "name": "Andreea Krauss",
        "title_prefix": "Doctor-medic stom.",
        "specialty": "Zahnärztin",
        "sub_specialties": [],
        "is_sponsored": True,
        "review_count": 40,
        "scraped_at": "2026-12-17T09:39:58.884154+00:00",
        "search_specialty": "zahnarzt",
        "search_city": "berlin",
        "address": "Köpenicker Str. 80-82, Mitte, 10179 Berlin",
        "plz": "10179",
        "city": "Berlin",
        "street": "Köpenicker Str. 80-82",
        "district": "Mitte",
        "practice_name": "Praxis Andreea Krauss Zahnärztin",
        "phones": ["030 27580767"],
        "primary_phone": "+493027580767",
        "website": "https://zakberlin.de/",
        "languages": ["Deutsch", "Englisch", "Rumänisch"],
        "insurance_types": ["Gesetzliche Krankenkassen", "Private Krankenkassen", "Selbstzahler"],
        "opening_hours_text": "Montag 08:30 - 19:00; Freitag 08:30 - 15:00",
    },
]

CARD_ONLY_ROW = {
    "slug": "max-mustermann",
    "url": "https://www.jameda.de/profil/max-mustermann",
    "name": "Max Mustermann",
    "title_prefix": "Dr.",
    "specialty": "Zahnarzt",
    "sub_specialties": [],
    "is_sponsored": False,
    "review_count": None,
    "scraped_at": "2026-12-17T09:40:00+00:00",
    "search_specialty": "zahnarzt",
    "search_city": "berlin",
}

DUPLICATE_ROW = {
    **CARD_ONLY_ROW,
    "url": "https://www.jameda.de/profil/max-mustermann/",
    "review_count": 0,
}

INCOMPLETE_ROW = {
    "slug": None,
    "url": "not-a-url",
    "name": None,
    "review_count": "bad",
    "is_sponsored": "yes",
}


class JamedaStarterTests(unittest.TestCase):
    def test_build_input_defaults_and_validation(self) -> None:
        self.assertEqual(
            cli.build_input(),
            {
                "specialty": "zahnarzt",
                "city": "berlin",
                "fetchDetails": True,
                "maxResults": 3,
                "delaySeconds": 2.0,
                "proxyConfiguration": PROXY,
            },
        )
        self.assertEqual(cli.build_input(max_results=5000)["maxResults"], 5000)
        self.assertEqual(cli.build_input(max_results=99999)["maxResults"], 5000)
        self.assertEqual(cli.build_input(max_results=0)["maxResults"], 1)
        self.assertEqual(cli.build_input(max_results=-5)["maxResults"], 1)
        self.assertEqual(cli.build_input(max_results="20")["maxResults"], 20)
        self.assertEqual(cli.build_input(max_results="bad")["maxResults"], 3)
        self.assertEqual(cli.build_input(max_results=True)["maxResults"], 3)
        self.assertEqual(cli.build_input(delay_seconds=0.1)["delaySeconds"], 1.0)
        self.assertEqual(cli.build_input(delay_seconds=99)["delaySeconds"], 10.0)
        self.assertEqual(cli.build_input(delay_seconds="bad")["delaySeconds"], 2.0)
        self.assertEqual(cli.build_input(fetch_details=False)["fetchDetails"], False)
        payload = cli.build_input(specialty="Hautarzt", city="Hamburg", district="Eimsbuettel")
        self.assertEqual(payload["specialty"], "hautarzt")
        self.assertEqual(payload["city"], "hamburg")
        self.assertEqual(payload["district"], "eimsbuettel")
        for bad in (
            {"specialty": "zahn arzt"},
            {"specialty": "zahnarzt.de"},
            {"specialty": "/zahnarzt/berlin"},
            {"city": "berlin!"},
            {"district": "mitte/1"},
        ):
            with self.assertRaises(ValueError):
                cli.build_input(**bad)

    def test_start_urls_override_and_dedupe(self) -> None:
        payload = cli.build_input(
            specialty="hautarzt",
            city="hamburg",
            start_urls=[
                "https://www.jameda.de/zahnarzt/berlin",
                " https://www.jameda.de/zahnarzt/berlin ",
                "http://jameda.de/hautarzt/hamburg",
                "https://m.jameda.de/zahnarzt/berlin?page=2",
            ],
        )
        self.assertEqual(
            payload["startUrls"],
            [
                "https://www.jameda.de/zahnarzt/berlin",
                "http://jameda.de/hautarzt/hamburg",
                "https://m.jameda.de/zahnarzt/berlin?page=2",
            ],
        )
        for key in ("specialty", "city", "district"):
            self.assertNotIn(key, payload)
        self.assertEqual(cli.build_input(start_urls="https://www.jameda.de/zahnarzt/berlin")["startUrls"], [
            "https://www.jameda.de/zahnarzt/berlin"
        ])
        for bad in (
            "not-a-url",
            "ftp://www.jameda.de/zahnarzt/berlin",
            "https://example.com/zahnarzt/berlin",
            "https://jameda.de.evil.example/zahnarzt/berlin",
            "",
        ):
            with self.assertRaises(ValueError):
                cli.build_input(start_urls=[bad])

    def test_estimate_cap_and_run_url(self) -> None:
        default = cli.build_input()
        self.assertEqual(cli.max_rows(default), 3)
        self.assertAlmostEqual(cli.estimate_cap(default), 0.09005, places=6)
        self.assertAlmostEqual(cli.estimate_cap(cli.build_input(max_results=20)), 0.60005, places=6)
        self.assertAlmostEqual(cli.estimate_cap(cli.build_input(max_results=50)), 1.50005, places=6)
        self.assertAlmostEqual(cli.estimate_cap(cli.build_input(max_results=5000)), 150.00005, places=6)
        two_urls = cli.build_input(
            start_urls=["https://www.jameda.de/zahnarzt/berlin", "https://www.jameda.de/hautarzt/hamburg"],
            max_results=3,
        )
        self.assertEqual(cli.max_rows(two_urls), 6)
        self.assertAlmostEqual(cli.estimate_cap(two_urls), 0.18005, places=6)
        self.assertAlmostEqual(cli.estimate_cap(default, memory_mb=512), 0.09005, places=6)
        self.assertAlmostEqual(cli.estimate_cap(default, memory_mb=2048), 0.09010, places=6)
        url = cli.build_run_url(max_charge_usd=0.09005, memory_mb=1024, timeout_secs=900)
        self.assertIn(
            "/acts/benthepythondev~jameda-scraper/run-sync-get-dataset-items?",
            url,
        )
        self.assertIn("maxTotalChargeUsd=0.09005", url)
        self.assertIn("memory=1024", url)
        self.assertIn("timeout=900", url)

    def test_doctor_key_and_row_flags(self) -> None:
        self.assertEqual(cli.doctor_key(RAW_ROWS[0]), "slug:gerhard-olaf-wendler")
        self.assertEqual(cli.doctor_key({"slug": "  Max-Mustermann "}), "slug:max-mustermann")
        self.assertEqual(
            cli.doctor_key({"url": "HTTPS://WWW.Jameda.de/profil/Foo/?x=1#top"}),
            "url:https://www.jameda.de/profil/foo",
        )
        self.assertIsNone(cli.doctor_key({"url": "not-a-url"}))
        self.assertIsNone(cli.doctor_key({}))
        flags = cli.row_flags(RAW_ROWS[0])
        self.assertEqual(
            flags,
            {"has_details": True, "has_phone": True, "has_address": True, "has_reviews": True},
        )
        card_flags = cli.row_flags(CARD_ONLY_ROW)
        self.assertEqual(
            card_flags,
            {"has_details": False, "has_phone": False, "has_address": False, "has_reviews": False},
        )
        self.assertFalse(cli.row_flags({"review_count": 0})["has_reviews"])
        self.assertTrue(cli.row_flags({"phones": ["030 123"]})["has_phone"])
        self.assertFalse(cli.row_flags({"phones": []})["has_phone"])

    def test_normalize_rows_adds_derived_fields_and_run_stats(self) -> None:
        rows = cli.normalize_rows(RAW_ROWS)
        self.assertEqual(len(rows), 3)
        first = rows[0]
        self.assertEqual(first["slug"], "gerhard-olaf-wendler")
        self.assertTrue(first["has_details"])
        self.assertTrue(first["has_phone"])
        self.assertTrue(first["has_address"])
        self.assertTrue(first["has_reviews"])
        self.assertFalse(first["duplicate_doctor"])
        for row in rows:
            self.assertEqual(row["records_returned"], 3)
            self.assertEqual(row["unique_doctors"], 3)
            self.assertEqual(row["with_details"], 3)
            self.assertEqual(row["with_phone"], 3)
            self.assertEqual(row["with_address"], 3)
            self.assertEqual(row["sponsored_rows"], 3)
            self.assertEqual(row["duplicate_rows"], 0)
        second = rows[1]
        self.assertNotIn("opening_hours_text", second)
        self.assertNotIn("district", second)
        self.assertEqual(second["primary_phone"], "+493033609826")

    def test_normalize_rows_flags_duplicates_and_missing_values(self) -> None:
        rows = cli.normalize_rows([CARD_ONLY_ROW, DUPLICATE_ROW])
        self.assertFalse(rows[0]["duplicate_doctor"])
        self.assertTrue(rows[1]["duplicate_doctor"])
        self.assertEqual(rows[0]["records_returned"], 2)
        self.assertEqual(rows[0]["unique_doctors"], 1)
        self.assertEqual(rows[0]["duplicate_rows"], 1)
        self.assertEqual(rows[0]["sponsored_rows"], 0)
        self.assertEqual(rows[0]["with_details"], 0)
        missing = cli.normalize_row(INCOMPLETE_ROW)
        self.assertIsNone(cli.doctor_key(INCOMPLETE_ROW))
        self.assertFalse(missing["has_reviews"])
        self.assertEqual(missing["records_returned"], 1)
        self.assertEqual(missing["unique_doctors"], 0)
        self.assertEqual(cli.normalize_rows(["not-a-row", None]), [])
        by_url = cli.normalize_rows(
            [
                {"url": "https://www.jameda.de/profil/a", "name": "A"},
                {"url": "https://www.jameda.de/profil/a/", "name": "A again"},
            ]
        )
        self.assertEqual(by_url[0]["unique_doctors"], 1)
        self.assertTrue(by_url[1]["duplicate_doctor"])

    def test_summarize(self) -> None:
        self.assertEqual(cli.summarize(cli.normalize_rows(RAW_ROWS)), "3 Jameda doctor row(s) returned")
        duplicated = cli.normalize_rows([CARD_ONLY_ROW, DUPLICATE_ROW])
        self.assertEqual(
            cli.summarize(duplicated),
            "2 Jameda doctor row(s) returned, 1 duplicate doctor row(s)",
        )
        self.assertEqual(cli.summarize([]), "0 Jameda doctor rows returned")

    def test_csv_output_keeps_all_columns(self) -> None:
        rows = cli.normalize_rows([RAW_ROWS[0], INCOMPLETE_ROW])
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "doctors.csv"
            cli.write_csv(rows, str(path))
            with path.open(encoding="utf-8") as handle:
                out = list(csv.DictReader(handle))
        self.assertEqual(len(out), 2)
        self.assertEqual(list(out[0].keys()), cli.CSV_COLUMNS)
        self.assertEqual(len(cli.CSV_COLUMNS), 35)
        self.assertEqual(out[0]["slug"], "gerhard-olaf-wendler")
        self.assertEqual(out[0]["sub_specialties"], "Ästhetische Zahnmedizin; Kieferorthopädie")
        self.assertEqual(out[0]["phones"], "030 86204681171")
        self.assertEqual(out[0]["is_sponsored"], "true")
        self.assertEqual(out[0]["has_phone"], "true")
        self.assertEqual(out[0]["records_returned"], "2")
        self.assertEqual(out[1]["slug"], "")
        self.assertEqual(out[1]["name"], "")
        self.assertEqual(out[1]["phone"] if "phone" in out[1] else out[1]["primary_phone"], "")

    def test_python_and_node_dry_run_agree(self) -> None:
        args = [
            "--specialty",
            "hautarzt",
            "--city",
            "hamburg",
            "--district",
            "eimsbuettel",
            "--max-results",
            "20",
            "--delay-seconds",
            "3.5",
            "--no-fetch-details",
            "--max-charge",
            "0.50",
            "--timeout",
            "900",
            "--dry-run",
        ]
        py = subprocess.run(
            [sys.executable, "python/jameda_cli.py", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        node = subprocess.run(
            ["node", "node/jameda_cli.mjs", *args],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        py_payload = json.loads(py.stdout)
        node_payload = json.loads(node.stdout)
        self.assertEqual(py_payload, node_payload)
        self.assertEqual(
            py_payload["input"],
            {
                "specialty": "hautarzt",
                "city": "hamburg",
                "district": "eimsbuettel",
                "fetchDetails": False,
                "maxResults": 20,
                "delaySeconds": 3.5,
                "proxyConfiguration": PROXY,
            },
        )
        self.assertAlmostEqual(py_payload["max_total_charge_usd"], 0.50, places=6)
        self.assertAlmostEqual(py_payload["estimated_max_charge_usd"], 0.60005, places=6)
        self.assertIn("maxTotalChargeUsd=0.50000", py_payload["url"])
        self.assertIn("memory=1024", py_payload["url"])
        self.assertIn("timeout=900", py_payload["url"])

    def test_cli_default_dry_run_and_invalid_input(self) -> None:
        for cmd in (
            [sys.executable, "python/jameda_cli.py", "--dry-run"],
            ["node", "node/jameda_cli.mjs", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True, check=True)
            payload = json.loads(result.stdout)
            self.assertEqual(
                payload["input"],
                {
                    "specialty": "zahnarzt",
                    "city": "berlin",
                    "fetchDetails": True,
                    "maxResults": 3,
                    "delaySeconds": 2,
                    "proxyConfiguration": PROXY,
                },
            )
            self.assertAlmostEqual(payload["max_total_charge_usd"], 0.09005, places=6)
            self.assertIn("memory=1024", payload["url"])
        for cmd in (
            [sys.executable, "python/jameda_cli.py", "--memory", "128", "--dry-run"],
            ["node", "node/jameda_cli.mjs", "--memory", "128", "--dry-run"],
            [sys.executable, "python/jameda_cli.py", "--max-charge", "0", "--dry-run"],
            ["node", "node/jameda_cli.mjs", "--max-charge", "0", "--dry-run"],
            [sys.executable, "python/jameda_cli.py", "--specialty", "bad slug", "--dry-run"],
            ["node", "node/jameda_cli.mjs", "--specialty", "bad slug", "--dry-run"],
            [sys.executable, "python/jameda_cli.py", "--start-url", "https://example.com/x", "--dry-run"],
            ["node", "node/jameda_cli.mjs", "--start-url", "https://example.com/x", "--dry-run"],
            ["node", "node/jameda_cli.mjs", "--unknown", "--dry-run"],
        ):
            result = subprocess.run(cmd, cwd=ROOT, text=True, capture_output=True)
            self.assertEqual(result.returncode, 2, cmd)
            self.assertIn("Input error", result.stderr)

    def test_node_normalization_matches_python(self) -> None:
        script = (
            "import { normalizeRows } from './node/jameda_cli.mjs';"
            "const rows = JSON.parse(process.argv[1]);"
            "console.log(JSON.stringify(normalizeRows(rows)));"
        )
        result = subprocess.run(
            ["node", "--input-type=module", "-e", script, json.dumps([RAW_ROWS[0], DUPLICATE_ROW, INCOMPLETE_ROW])],
            cwd=ROOT,
            text=True,
            capture_output=True,
            check=True,
        )
        self.assertEqual(
            json.loads(result.stdout),
            cli.normalize_rows([RAW_ROWS[0], DUPLICATE_ROW, INCOMPLETE_ROW]),
        )

    def test_sample_output_and_snapshot_contract(self) -> None:
        sample = json.loads((ROOT / "examples/sample-output.json").read_text(encoding="utf-8"))
        self.assertEqual(len(sample), 3)
        self.assertEqual(sample, cli.normalize_rows(sample))
        self.assertEqual([row["slug"] for row in sample], [
            "gerhard-olaf-wendler",
            "josef-luszpinski",
            "andreea-krauss",
        ])
        self.assertTrue(all(row["has_details"] for row in sample))
        self.assertTrue(all(row["unique_doctors"] == 3 for row in sample))
        sample_input = json.loads((ROOT / "examples/sample-input.json").read_text(encoding="utf-8"))
        self.assertEqual(
            sample_input,
            {
                "specialty": "zahnarzt",
                "city": "berlin",
                "fetchDetails": True,
                "maxResults": 3,
                "delaySeconds": 2.0,
                "proxyConfiguration": PROXY,
            },
        )
        snapshot = json.loads((ROOT / "schema/actor-snapshot.json").read_text(encoding="utf-8"))
        self.assertEqual(snapshot["actor"]["id"], "eRXV88PrE1Vq87RT2")
        self.assertEqual(snapshot["actor"]["fullName"], "benthepythondev/jameda-scraper")
        self.assertEqual(snapshot["actor"]["title"], "🩺 Jameda Scraper - German Doctor Leads & Contacts")
        self.assertAlmostEqual(snapshot["pricing"]["apify-actor-start"]["FREE"], 0.00005, places=7)
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["FREE"], 0.03, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["BRONZE"], 0.027, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["SILVER"], 0.0255, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["GOLD"], 0.024, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["PLATINUM"], 0.0225, places=7
        )
        self.assertAlmostEqual(
            snapshot["pricing"]["apify-default-dataset-item"]["DIAMOND"], 0.021, places=7
        )
        self.assertEqual(snapshot["storeOffer"], "from $24.00 / 1,000 doctors")
        self.assertEqual(snapshot["defaultRunOptions"]["memoryMbytes"], 4096)
        self.assertEqual(snapshot["defaultRunOptions"]["timeoutSecs"], 3600)
        self.assertEqual(snapshot["sampleRun"]["runId"], "y3k2QqKv1U0Wjk1cV")
        self.assertEqual(snapshot["sampleRun"]["datasetId"], "SCiW30jTx8FhxuR8J")
        self.assertEqual(snapshot["sampleRun"]["rows"], 3)
        self.assertEqual(snapshot["sampleRun"]["status"], "SUCCEEDED")
        self.assertEqual(snapshot["sampleRun"]["buildNumber"], "1.0.8")
        self.assertEqual(snapshot["sampleRun"]["buildId"], "Mv0bJMmgI9Qmo39XA")
        self.assertEqual(snapshot["verifiedAt"], "2026-12-17")

    def test_schema_copies_are_valid(self) -> None:
        input_schema = json.loads((ROOT / "schema/input-schema.json").read_text(encoding="utf-8"))
        props = input_schema["properties"]
        self.assertEqual(props["specialty"]["prefill"], "zahnarzt")
        self.assertEqual(props["city"]["prefill"], "berlin")
        self.assertEqual(props["fetchDetails"]["default"], True)
        self.assertEqual(props["maxResults"]["default"], 50)
        self.assertEqual(props["maxResults"]["maximum"], 5000)
        self.assertEqual(props["delaySeconds"]["default"], 2.0)
        self.assertEqual(props["proxyConfiguration"]["default"], PROXY)
        self.assertEqual(input_schema["required"], [])
        dataset_schema = json.loads(
            (ROOT / "schema/dataset-schema.json").read_text(encoding="utf-8")
        )
        fields = dataset_schema["views"]["overview"]["transformation"]["fields"]
        self.assertEqual(
            fields,
            [
                "name",
                "url",
                "slug",
                "specialty",
                "is_sponsored",
                "review_count",
                "search_specialty",
                "search_city",
            ],
        )
        output_schema = json.loads(
            (ROOT / "schema/output-schema.json").read_text(encoding="utf-8")
        )
        self.assertIn("results", output_schema["properties"])

    def test_readme_skill_and_llms_contract(self) -> None:
        readme = (ROOT / "README.md").read_text(encoding="utf-8")
        for needle in (
            "https://apify.com/benthepythondev/jameda-scraper",
            "python/jameda_cli.py",
            "node/jameda_cli.mjs",
            "maxTotalChargeUsd",
            "maxResults",
            "fetchDetails",
            "delaySeconds",
            "zahnarzt",
            "berlin",
            "gerhard-olaf-wendler",
            "Dr. med. dent.",
            "+493086204681171",
            "has_phone",
            "duplicate_doctor",
            "0.09005",
            "0.03",
            "30.00",
            "y3k2QqKv1U0Wjk1cV",
            "1.0.8",
        ):
            self.assertIn(needle, readme)
        for text in (readme, (ROOT / "llms.txt").read_text(encoding="utf-8")):
            self.assertNotIn("\u2014", text)
            self.assertNotIn("\u2013", text)
        skill = (
            ROOT / "skills/jameda-scraper-starter/SKILL.md"
        ).read_text(encoding="utf-8")
        self.assertTrue(skill.startswith("---\nname: jameda-scraper-starter\n"))
        self.assertIn("fetchDetails", skill)
        self.assertIn("duplicate_doctor", skill)
        llms = (ROOT / "llms.txt").read_text(encoding="utf-8")
        self.assertIn("Jameda Scraper", llms)
        self.assertIn("maxResults", llms)
        self.assertIn("zahnarzt", llms)
        self.assertIn("has_details", llms)
        self.assertIn("0.09005", llms)


if __name__ == "__main__":
    unittest.main()
