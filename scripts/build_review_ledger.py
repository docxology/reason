#!/usr/bin/env python3
"""Build or check the deterministic review-evidence ledger.

Usage:
    python3 -I scripts/build_review_ledger.py
    python3 -I scripts/build_review_ledger.py --check
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import sys
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

from auditlib import load_all  # noqa: E402
import check_audit_quotes  # noqa: E402

LEDGER_PATH = ROOT / "docs" / "review_ledger.json"
SCHEMA_VERSION = 1
EDITION_META = {
    "sources/foundations-8.0/Foundations_of_Reason_8.0_EN.pdf": {
        "volume": "I",
        "edition": "Foundations of Reason 8.0",
        "doi": "10.5281/zenodo.23271702",
        "title": "Superintelligence Technology (ASI): Foundations of Reason 8.0",
    },
    "sources/engineering-3.5/Engineering_of_Reason_3.5_EN.pdf": {
        "volume": "II",
        "edition": "Engineering of Reason 3.5",
        "doi": "10.5281/zenodo.23271781",
        "title": "Engineering of Reason 3.5: ASI Technology",
    },
}


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1 << 20), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _file_binding(rel: str) -> dict[str, str]:
    path = ROOT / rel
    return {"path": rel, "sha256": sha256(path)}


def _reviewed_sources() -> list[dict[str, object]]:
    listed = {}
    for line in (ROOT / "sources" / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        if not line.strip():
            continue
        expected, _, rel = line.partition("  ")
        listed[rel.strip()] = expected.strip()
    rows = []
    for rel, meta in EDITION_META.items():
        actual = sha256(ROOT / rel)
        declared = listed.get(rel)
        rows.append(
            {
                **meta,
                "path": rel,
                "declared_sha256": declared,
                "actual_sha256": actual,
                "verified": declared == actual,
            }
        )
    return rows


def _quote_bindings(audits) -> dict[str, list[str]]:
    bindings: dict[str, list[str]] = {}
    for audit in audits:
        hashes = []
        for _section, _label, text, minimum in check_audit_quotes.units(audit):
            for fragment, _inline in check_audit_quotes.fragments(
                text, minimum, backticks=_section in ("Claims under review", "Passages under review")
            ):
                normalized = " ".join(fragment.split())
                hashes.append(hashlib.sha256(normalized.encode("utf-8")).hexdigest())
        bindings[audit.id] = sorted(set(hashes))
    return bindings


def build_ledger() -> dict[str, object]:
    audits = load_all()
    quotes = _quote_bindings(audits)
    findings = []
    for audit in audits:
        rel = str(audit.path.relative_to(ROOT))
        findings.append(
            {
                "id": audit.id,
                "title": audit.meta.get("title", ""),
                "severity": audit.meta.get("severity", ""),
                "area": audit.meta.get("area", ""),
                "status": audit.meta.get("status", ""),
                "volumes": audit.meta.get("volumes", ""),
                "review": audit.meta.get("review", ""),
                "github_issue": audit.meta.get("github_issue", ""),
                "file": _file_binding(rel),
                "checked_quotation_sha256s": quotes.get(audit.id, []),
            }
        )
    outputs = [
        _file_binding("docs/review.md"),
        _file_binding("docs/audit/README.md"),
        _file_binding("notes/audit-raw/TRIAGE.md"),
        _file_binding("data/claim_ledger.yaml"),
        _file_binding("docs/manuscript/config.yaml"),
        _file_binding("sources/SHA256SUMS"),
    ]
    return {
        "schema_version": SCHEMA_VERSION,
        "generator": "scripts/build_review_ledger.py",
        "review_title": "Artificial Reason as a Research Programme: An Evidence-Based Referee Review",
        "review_version": tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))["project"]["version"],
        "reviewed_sources": _reviewed_sources(),
        "reproduction": {
            "makefile": _file_binding("Makefile"),
            "commands": [
                "make test",
                "make verify",
                "make audit",
                "make quotes",
                "make sha",
                "make ledger-check",
            ],
        },
        "outputs": outputs,
        "findings": findings,
        "claim_ledger": _file_binding("data/claim_ledger.yaml"),
    }


def render_ledger() -> str:
    return json.dumps(build_ledger(), indent=2) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="fail if docs/review_ledger.json is stale")
    args = parser.parse_args(argv)
    rendered = render_ledger()
    if args.check:
        current = LEDGER_PATH.read_text(encoding="utf-8") if LEDGER_PATH.is_file() else ""
        if current != rendered:
            print(f"review ledger is stale: regenerate {LEDGER_PATH}")
            return 1
        print(f"review ledger current: {LEDGER_PATH}")
        return 0
    LEDGER_PATH.parent.mkdir(parents=True, exist_ok=True)
    LEDGER_PATH.write_text(rendered, encoding="utf-8")
    print(f"wrote {LEDGER_PATH}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
