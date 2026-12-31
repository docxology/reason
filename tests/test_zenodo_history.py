"""Exercise the real refresh recipe using local files for the HTTP responses."""
import json
import os
import shlex
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


class ZenodoHistoryTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.pages = self.root / "pages"
        self.cache = self.root / "previous downloads"
        self.history = self.root / "notes/zenodo-history.md"
        self.previous = b"Previous publication history\r\n"
        for directory in (self.pages, self.cache, self.history.parent, self.root / "scripts"):
            directory.mkdir()
        self.history.write_bytes(self.previous)
        shutil.copyfile(ROOT / "scripts/zenodo_history.py", self.root / "scripts/zenodo_history.py")
        for concept, total in (("17957561", 26), ("22975036", 3)):
            records = [
                {"id": int(concept) + index + 1, "conceptrecid": concept,
                 "created": "2026-01-01T12:00:00Z",
                 "metadata": {"title": f"Title | {index}", "publication_date": "2026-01-01"}}
                for index in range(total)
            ]
            for page in (1, 2):
                rows = records[(page - 1) * 25:page * 25]
                body = {"hits": {"total": total, "hits": rows}}
                name = f"c{concept}_p{page}.json"
                (self.pages / name).write_text(json.dumps(body), encoding="utf-8")
                shutil.copyfile(self.pages / name, self.cache / name)

        # Only replace transport. The Make recipe, parser and filesystem are real.
        curl = self.root / "curl"
        curl.write_text("""#!/bin/sh
set -eu
test "$1" = --fail
while test "$1" != -o; do shift; done
name=${2##*/}
echo "$name" >> calls
test "$name" != "$FAIL_PAGE" || exit 22
cp "pages/$name" "$2"
""", encoding="utf-8")
        curl.chmod(0o755)

    def refresh(self, fail_page=""):
        env = dict(os.environ, PATH=str(self.root) + os.pathsep + os.environ["PATH"],
                   FAIL_PAGE=fail_page)
        result = subprocess.run(
            ["make", "-f", str(ROOT / "Makefile"), "zenodo", f"ZENODO={self.cache}",
             f"PY={shlex.quote(sys.executable)} -I"],
            cwd=self.root, env=env, text=True, capture_output=True, timeout=20,
        )
        self.assertEqual(list(self.history.parent.iterdir()), [self.history])
        return result

    def test_early_http_failure_cannot_reuse_cached_pages(self):
        result = self.refresh("c17957561_p1.json")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual((self.root / "calls").read_text().splitlines(), ["c17957561_p1.json"])
        self.assertEqual(self.history.read_bytes(), self.previous)

    def test_last_download_failure_cannot_publish_earlier_pages(self):
        first = self.cache / "c17957561_p1.json"
        first.write_bytes(b"old cache")
        result = self.refresh("c22975036_p2.json")
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(len((self.root / "calls").read_text().splitlines()), 4)
        self.assertEqual(first.read_bytes(), b"old cache")
        self.assertEqual(self.history.read_bytes(), self.previous)

    def test_invalid_or_incomplete_response_preserves_previous_history(self):
        page = self.pages / "c17957561_p2.json"
        original = json.loads(page.read_text(encoding="utf-8"))
        row = original["hits"]["hits"][0]
        for body in (
            "<html>unavailable</html>", '{"status": 500}',
            '{"hits": {"total": 0, "hits": []}}',
            '{"hits": {"total": 26, "hits": []}}',
            json.dumps({"hits": {"total": 27, "hits": [row]}}),
            json.dumps({"hits": {"total": 51, "hits": [row]}}),
            json.dumps({"hits": {"total": {"relation": "gte", "value": 26}, "hits": [row]}}),
            json.dumps({"hits": {"total": 26, "hits": [{**row, "conceptrecid": "22975036"}]}}),
            json.dumps({"hits": {"total": 26, "hits": [{**row, "id": 17957562}]}}),
            json.dumps({"hits": {"total": 26, "hits": [{**row, "metadata": {}}]}}),
        ):
            with self.subTest(body=body):
                page.write_text(body, encoding="utf-8")
                result = self.refresh()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(page.name, result.stderr)
                self.assertEqual(self.history.read_bytes(), self.previous)

    def test_missing_or_conflicting_concept_and_shared_ids_are_rejected(self):
        page = self.pages / "c22975036_p1.json"
        response = json.loads(page.read_text(encoding="utf-8"))
        records = response["hits"]["hits"]
        original = records[0]
        for invalid in (
            {k: v for k, v in original.items() if k != "conceptrecid"},
            {**original, "parent": {"id": "17957561"}},
            {**original, "id": "17957562"},  # Already in the other concept.
        ):
            with self.subTest(record=invalid):
                records[0] = invalid
                page.write_text(json.dumps(response), encoding="utf-8")
                result = self.refresh()
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(page.name, result.stderr)
                self.assertEqual(self.history.read_bytes(), self.previous)

    def test_failed_final_cache_move_preserves_previous_history(self):
        destination = self.cache / "c22975036_p2.json"
        destination.unlink()
        destination.mkdir()
        sentinel = destination / "keep"
        sentinel.write_bytes(b"occupied")
        result = self.refresh()
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(destination.name, result.stderr)
        self.assertEqual(sentinel.read_bytes(), b"occupied")
        self.assertEqual(self.history.read_bytes(), self.previous)

    def test_renderer_needs_every_requested_page_before_printing(self):
        missing = self.pages / "c22975036_p2.json"
        missing.unlink()
        result = subprocess.run(
            [sys.executable, "-I", "scripts/zenodo_history.py", str(self.pages)],
            cwd=self.root, text=True, capture_output=True, timeout=10,
        )
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn(missing.name, result.stderr)

    def test_complete_refresh_includes_every_record(self):
        first = self.pages / "c22975036_p1.json"
        response = json.loads(first.read_text(encoding="utf-8"))
        record = response["hits"]["hits"][0]
        record["parent"] = {"id": record.pop("conceptrecid")}
        first.write_text(json.dumps(response), encoding="utf-8")
        page = self.pages / "c22975036_p2.json"
        page.write_text('{"hits": {"total": {"relation": "eq", "value": 3}, "hits": []}}',
                        encoding="utf-8")
        result = self.refresh()
        self.assertEqual(result.returncode, 0, result.stderr)
        history = self.history.read_text(encoding="utf-8")
        self.assertIn("17957561: 26 records", history)
        self.assertIn("22975036: 3 records", history)
        self.assertIn("Title / 0", history)
        for page in self.pages.glob("*.json"):
            for row in json.loads(page.read_text(encoding="utf-8"))["hits"]["hits"]:
                self.assertEqual(history.count(f"/records/{row['id']})"), 1)
