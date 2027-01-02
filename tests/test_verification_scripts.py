import contextlib
import hashlib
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


class RawQuoteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checker = load_script("check_raw_quotes")

    def check_paths(self, paths):
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = self.checker.main(paths)
        return status, output.getvalue()

    def test_archived_entries_and_preambles(self):
        folder = ROOT / "notes/audit-raw"
        paths = [folder / f"{name}.md" for name in ("V1A", "V1B", "V2A", "V2B", "V2C")]
        status, output = self.check_paths(paths)
        self.assertEqual(status, 0, output)
        # Includes both sides of prose comparisons in V1B, the quoted
        # Markdown rule in V2B, and four nested curly quotations.
        self.assertIn("827/827 quoted fragments", output)
        self.assertIn("Skipped entries: 0", output)

    def test_unmatched_text_before_a_valid_prose_comparison_is_checked(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reader.md"
            path.write_text('- **id**: X\n- **quote**:\n'
                            '  - §12.8: "Missing-quotation-XYZ-813" through "Foundations of Reason"\n'
                            '- **problem**: details\n', encoding="utf-8")
            status, output = self.check_paths([path])
            self.assertNotEqual(status, 0)
            self.assertIn("NOT FOUND X: Missing-quotation-XYZ-813", output)
            self.assertIn("1/2 quoted fragments", output)
            self.assertIn("Skipped entries: 0", output)

    def test_malformed_item_inside_a_valid_record_reports_the_item_line(self):
        start = ('# Reader pass\n\n- **id**: OK\n  - **quote**:\n'
                 '    - Vol I §12.6: "Foundations of Reason" | “Foundations of Reason”\n'
                 '    - [V1 p.1 l.1] `Foundations of Reason`\n')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reader.md"
            for item in (
                '"Missing-quotation-XYZ-813',
                'Vol II: “Missing-quotation-XYZ-813"',
                'plain text',
                '',
                '""',
                '"......"',
                '"Foundations of Reason" | "Missing-quotation-XYZ-813',
                '"Foundations of Reason" (p. 1, l. 1); Vol I: unquoted',
                '“Foundations of Reason” | ',
                '"Foundations of Reason" | `unclosed quotation',
            ):
                with self.subTest(item=item):
                    bullet = f"    - {item}".rstrip()
                    path.write_text(start + bullet + "\n  - **problem**: details\n", encoding="utf-8")
                    status, output = self.check_paths([path])
                    self.assertNotEqual(status, 0, output)
                    self.assertIn(f"SKIPPED {path}:7 OK", output)
                    self.assertIn("Skipped entries: 1", output)
                    self.assertNotIn("NO QUOTATIONS", output)

    def test_mixed_inline_pair_and_multiple_bad_bullets_count_one_entry(self):
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reader.md"
            path.write_text('- **id**: X\n- **quote**: "Foundations of Reason" | “unfinished\n'
                            '  - Vol II: no delimiters\n  - "Foundations of Reason"\n'
                            '- **problem**: details\n', encoding="utf-8")
            status, output = self.check_paths([path])
            self.assertNotEqual(status, 0, output)
            self.assertIn(f"SKIPPED {path}:2 X", output)
            self.assertIn(f"SKIPPED {path}:3 X", output)
            self.assertIn("Skipped entries: 1", output)
            self.assertIn("2/2 quoted fragments", output)

    def test_one_valid_entry_does_not_hide_an_unchecked_entry(self):
        valid = ('# Reader pass\n\n- **id**: OK\n  - **quote**:\n'
                 '    - "Foundations of Reason" | “Foundations of Reason”\n'
                 '    - `Foundations of Reason`\n  - **problem**: details\n')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reader.md"
            path.write_text(valid, encoding="utf-8")
            status, output = self.check_paths([path])
            self.assertEqual(status, 0, output)
            self.assertIn("3/3 quoted fragments", output)
            for entry in (
                '- **quote**: "Foundations of Reason"\n- **problem**: details',
                '- **id**:\n- **quote**: "Foundations of Reason"\n- **problem**: details',
                '- **id**: ???\n- **quote**: "Foundations of Reason"\n- **problem**: details',
                '- **id**: broken\n- **problem**: details',
                '- **id**: broken\n- **quote**: plain text\n- **problem**: details',
                '- **id** broken\n- **quote** "Foundations of Reason"\n- **problem** details',
                '- **id**: broken\n- **quote**: "......"\n- **problem**: details',
                '- **id**: broken\n- **quote**: "Foundations of Reason"',
            ):
                with self.subTest(entry=entry):
                    path.write_text(valid + entry, encoding="utf-8")
                    status, output = self.check_paths([path])
                    self.assertNotEqual(status, 0)
                    self.assertIn("reader.md:", output)
                    self.assertIn("Skipped entries: 1", output)

    def test_wholly_malformed_entries_are_counted_next_to_valid_entries(self):
        valid = ('- **id**: V2C-01\n- **quote**: "Foundations of Reason"\n'
                 '- **problem**: details\n')
        unstyled = ('- id: V2C-02\n- quote: "Missing-quotation-XYZ-813"\n'
                    '- problem: details\n')
        misspelled = ('- **ident**: V2C-03\n- **qu0te**: "Foundations of Reason"\n'
                      '- **issue**: details\n')
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "reader.md"
            for text, lines in (
                (valid + unstyled, [4]),
                (valid + '\n### V2C-02\n- broken entry\n- unmarked excerpt\n', [6]),
                (unstyled + "\n" + valid, [1]),
                (misspelled + "\n" + valid + "\n" + unstyled, [1, 9]),
            ):
                with self.subTest(lines=lines):
                    path.write_text(text, encoding="utf-8")
                    status, output = self.check_paths([path])
                    self.assertNotEqual(status, 0)
                    self.assertIn("1/1 quoted fragments", output)
                    self.assertIn(f"Skipped entries: {len(lines)}", output)
                    for number in lines:
                        self.assertIn(f"SKIPPED {path}:{number} ", output)

    def test_empty_input_and_missing_text_fail(self):
        self.assertNotEqual(self.check_paths([])[0], 0)
        with tempfile.TemporaryDirectory() as temp:
            path = Path(temp) / "empty.md"
            path.write_text("# Preamble only\n", encoding="utf-8")
            other = Path(temp) / "reader.md"
            other.write_text('- **id**: OK\n- **quote**: "Foundations of Reason"\n- **problem**: OK',
                             encoding="utf-8")
            status, output = self.check_paths([other, path])
            self.assertNotEqual(status, 0)
            self.assertIn("empty.md", output)
            path.write_text('- **id**: X\n- **quote**: "Missing-quotation-XYZ-813"\n- **problem**: x',
                            encoding="utf-8")
            status, output = self.check_paths([path])
            self.assertNotEqual(status, 0)
            self.assertIn("NOT FOUND X", output)


class LocateTests(unittest.TestCase):
    def lookup(self, text, *queries):
        locate = load_script("locate")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.txt"
            path.write_text(text, encoding="utf-8")
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                status = locate.main(["locate.py", str(path), *queries])
            return status, out.getvalue().replace(str(path), "FILE").splitlines()

    def test_fallback_after_expansion_at_end_of_file(self):
        self.assertEqual(self.lookup("İ\nZ", "z"), (
            0, ["FILE:2 page 1 front matter (case-insensitive): z"]))

    def test_fallback_tracks_lines_pages_and_ligatures(self):
        self.assertEqual(self.lookup("İİ\nZ\nnext\fﬂZend", "z"), (
            0, ["FILE:2 page 1 front matter (case-insensitive): z",
                "FILE:3 page 2 front matter (case-insensitive): z"]))

    def test_fallback_inside_expansion_and_contextual_sigma(self):
        self.assertEqual(self.lookup("İ\fΟΣ", "\u0307", "ος"), (
            0, ["FILE:1 page 1 front matter (case-insensitive): \u0307",
                "FILE:1 page 2 front matter (case-insensitive): ος"]))

    def test_exact_match_still_wins_after_fallback(self):
        self.assertEqual(self.lookup("İ\nZ\nz", "i", "z"), (
            0, ["FILE:1 page 1 front matter (case-insensitive): i",
                "FILE:3 page 1 front matter: z"]))

    def test_empty_normalized_query_has_no_source_position(self):
        self.assertEqual(self.lookup("X", " \u00ad "), (1, ["NOT FOUND: "]))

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
        self.assertEqual(manifest["reproduction"]["makefile"], {
            "path": "Makefile",
            "sha256": hashlib.sha256((ROOT / "Makefile").read_bytes()).hexdigest(),
        })
        self.assertEqual(ledger.render_ledger(), (ROOT / "docs" / "review_ledger.json").read_text(encoding="utf-8"))

    def test_ledger_check_detects_drift(self):
        ledger = load_script("build_review_ledger")
        import json
        mutated = ledger.build_ledger()
        mutated["reproduction"]["makefile"]["sha256"] = "stale"
        with tempfile.TemporaryDirectory() as tmp:
            temp_path = Path(tmp) / "review_ledger.json"
            temp_path.write_text(ledger.render_ledger(), encoding="utf-8")
            original = ledger.LEDGER_PATH
            ledger.LEDGER_PATH = temp_path
            try:
                self.assertEqual(ledger.main(["--check"]), 0)
                mutated_path = Path(tmp) / "mutated.json"
                mutated_path.write_text(json.dumps(mutated, indent=2) + "\n", encoding="utf-8")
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
