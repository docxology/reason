import contextlib
import importlib.util
import io
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_script(name):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / f"{name}.py")
    module = importlib.util.module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


class CheckNumbersTests(unittest.TestCase):
    def test_context_rejects_a_wrong_value(self):
        check_numbers = load_script("check_numbers")
        template = r"about {value} for the frozen control\b"
        self.assertTrue(check_numbers.contains_context(
            "held-out error is about 0.97 for the frozen control.", "0.97", template))
        self.assertFalse(check_numbers.contains_context(
            "held-out error is about 0.50 for the frozen control.", "0.97", template))

    def test_substring_elsewhere_does_not_count(self):
        check_numbers = load_script("check_numbers")
        template = r"interval of {value}\b"
        self.assertFalse(check_numbers.contains_context(
            "a 95% world-bootstrap interval of 0.959–0.972", "0.97", template))


class AuditQuoteTests(unittest.TestCase):
    def test_unknown_finding_id_fails(self):
        module = load_script("check_audit_quotes")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = module.main(["MAJ-99"])
        self.assertNotEqual(status, 0)
        self.assertIn("MAJ-99", out.getvalue())

    def test_known_finding_id_checks_the_file(self):
        module = load_script("check_audit_quotes")
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            status = module.main(["MIN-08"])
        self.assertEqual(status, 0)
        self.assertIn("quotations in docs/audit/", out.getvalue())


class LocateTests(unittest.TestCase):
    def test_invalid_lines_fail_clearly(self):
        locate = load_script("locate")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_text("first line\nsecond line\n", encoding="utf-8")
            for arguments in (["0"], ["-1"], ["99"], [], ["abc"]):
                err = io.StringIO()
                with contextlib.redirect_stderr(err):
                    status = locate.main(["locate.py", str(path), "--line", *arguments])
                self.assertNotEqual(status, 0, arguments)
                self.assertTrue(err.getvalue().strip(), arguments)

    def test_valid_line_reports_page_and_section(self):
        locate = load_script("locate")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_text("first line\nsecond line\n", encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = locate.main(["locate.py", str(path), "--line", "2"])
            self.assertEqual(status, 0)
            self.assertIn(":2 page 1", out.getvalue())

    def test_missing_file_fails_clearly_for_quotes(self):
        locate = load_script("locate")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "does-not-exist.txt"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                status = locate.main(["locate.py", str(path), "quote"])
            self.assertEqual(status, 2)
            self.assertIn("cannot read", err.getvalue())

    def test_missing_file_fails_clearly_for_line(self):
        locate = load_script("locate")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "does-not-exist.txt"
            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                status = locate.main(["locate.py", str(path), "--line", "1"])
            self.assertEqual(status, 2)
            self.assertIn("cannot read", err.getvalue())


class ClaimLedgerTests(unittest.TestCase):
    def test_valid_ledger_passes(self):
        ledger = load_script("check_claim_ledger")
        counts = ledger.actual_counts()
        claims = ledger.load_claims(ledger.LEDGER)
        self.assertEqual(ledger.check(claims, counts), [])

    def test_ledger_drift_is_reported(self):
        ledger = load_script("check_claim_ledger")
        counts = ledger.actual_counts()
        claims = ledger.load_claims(ledger.LEDGER)
        self.assertEqual(ledger.check(claims, counts), [])
        mutated = [dict(claim) for claim in claims]
        for claim in mutated:
            if claim["claim_id"] == "audit-findings":
                claim["value"] = "999"
        errors = ledger.check(mutated, counts)
        self.assertTrue(any("audit-findings" in error and "999" in error for error in errors))

    def test_empty_ledger_fails_with_missing_claims(self):
        ledger = load_script("check_claim_ledger")
        errors = ledger.check([], ledger.actual_counts())
        for claim_id in ledger.EXPECTED_CLAIMS:
            self.assertTrue(
                any(claim_id in error and "missing" in error for error in errors), claim_id)

    def test_missing_claim_fails(self):
        ledger = load_script("check_claim_ledger")
        counts = ledger.actual_counts()
        claims = ledger.load_claims(ledger.LEDGER)
        trimmed = [claim for claim in claims if claim["claim_id"] != "major-findings"]
        errors = ledger.check(trimmed, counts)
        self.assertTrue(any("major-findings" in error and "missing" in error for error in errors))

    def test_duplicate_claim_fails(self):
        ledger = load_script("check_claim_ledger")
        counts = ledger.actual_counts()
        claims = ledger.load_claims(ledger.LEDGER)
        duplicated = claims + [dict(claims[0])]
        errors = ledger.check(duplicated, counts)
        self.assertTrue(any("duplicate" in error and claims[0]["claim_id"] in error
                            for error in errors))

    def test_wrong_artifact_path_fails(self):
        ledger = load_script("check_claim_ledger")
        counts = ledger.actual_counts()
        claims = ledger.load_claims(ledger.LEDGER)
        mutated = [dict(claim) for claim in claims]
        for claim in mutated:
            if claim["claim_id"] == "audit-findings":
                claim["artifact_path"] = "README.md"
        errors = ledger.check(mutated, counts)
        self.assertTrue(any("audit-findings" in error and "artifact_path" in error
                            for error in errors))


class ReviewLedgerTests(unittest.TestCase):
    def test_review_ledger_is_current_and_binds_findings_to_sources(self):
        ledger = load_script("build_review_ledger")
        self.assertEqual(ledger.main(["--check"]), 0)
        import json
        manifest = json.loads((ROOT / "docs" / "review_ledger.json").read_text(encoding="utf-8"))
        self.assertEqual(manifest["schema_version"], 1)
        self.assertEqual(len(manifest["findings"]), 66)
        self.assertTrue(all(source["verified"] for source in manifest["reviewed_sources"]))
        self.assertTrue(all(finding["file"]["sha256"] for finding in manifest["findings"]))
        self.assertTrue(any(finding["checked_quotation_sha256s"] for finding in manifest["findings"]))
        self.assertIn("make ledger-check", manifest["reproduction"]["commands"])
        self.assertEqual(ledger.render_ledger(), (ROOT / "docs" / "review_ledger.json").read_text(encoding="utf-8"))

    def test_ledger_check_detects_drift(self):
        ledger = load_script("build_review_ledger")
        manifest = ledger.build_ledger()
        mutated = dict(manifest)
        mutated["findings"] = []
        ledger_now = ledger.LEDGER_PATH
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            temp_path = Path(tmp) / "review_ledger.json"
            temp_path.write_text(ledger.render_ledger(), encoding="utf-8")
            original = ledger.LEDGER_PATH
            ledger.LEDGER_PATH = temp_path
            try:
                self.assertEqual(ledger.main(["--check"]), 0)
                mutated_path = Path(tmp) / "mutated.json"
                mutated_path.write_text("{}", encoding="utf-8")
                ledger.LEDGER_PATH = mutated_path
                self.assertEqual(ledger.main(["--check"]), 1)
            finally:
                ledger.LEDGER_PATH = original


class SourcesReadmeTests(unittest.TestCase):
    def test_review_link_resolves(self):
        text = (ROOT / "sources" / "README.md").read_text(encoding="utf-8")
        self.assertNotIn("REVIEW.md", text)
        self.assertIn("(../docs/review.md)", text)
        self.assertTrue((ROOT / "docs" / "review.md").exists())


if __name__ == "__main__":
    unittest.main()
