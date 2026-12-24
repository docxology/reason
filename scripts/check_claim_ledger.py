#!/usr/bin/env python3
"""Check data/claim_ledger.yaml against the counts its artifacts report.

Usage: python3 -I scripts/check_claim_ledger.py

Each claim names a count and the generated artifact it describes. The audit counts are
recomputed from the audit files in docs/audit/ and the mapped raw findings are counted in
notes/audit-raw/TRIAGE.md. Any difference fails with the claim ID and the two counts.
"""
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
from auditlib import load_all  # noqa: E402

LEDGER = ROOT / "data" / "claim_ledger.yaml"
TRIAGE = ROOT / "notes" / "audit-raw" / "TRIAGE.md"


def load_claims(path):
    claims = []
    current = None
    for raw in Path(path).read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if line.startswith("- claim_id:"):
            current = {"claim_id": line.split(":", 1)[1].strip()}
            claims.append(current)
        elif current is not None and line:
            key, sep, value = line.partition(":")
            if sep and key in ("value", "source", "artifact_path"):
                current[key] = value.strip()
    return claims


def actual_counts():
    audits = load_all()
    counts = {
        "audit-findings": len(audits),
        "major-findings": sum(a.meta["severity"] == "major" for a in audits),
        "medium-findings": sum(a.meta["severity"] == "medium" for a in audits),
        "minor-findings": sum(a.meta["severity"] == "minor" for a in audits),
        "mapped-raw-findings": sum(
            1 for line in TRIAGE.read_text(encoding="utf-8").splitlines()
            if re.match(r"\|\s*V[A-Z0-9]+-\d+\s*\|", line)),
    }
    return counts


def check(claims, counts):
    errors = []
    for claim in claims:
        claim_id = claim.get("claim_id")
        if claim_id not in counts:
            errors.append(f"{claim_id or '<missing id>'}: unknown claim ID")
            continue
        artifact = claim.get("artifact_path")
        if not artifact or not (ROOT / artifact).exists():
            errors.append(f"{claim_id}: missing artifact {artifact!r}")
        try:
            declared = int(claim.get("value", ""))
        except ValueError:
            errors.append(f"{claim_id}: value {claim.get('value')!r} is not an integer")
            continue
        if declared != counts[claim_id]:
            errors.append(f"{claim_id}: ledger shows {declared}, counted {counts[claim_id]}")
    return errors


def main(argv):
    claims = load_claims(LEDGER)
    errors = check(claims, actual_counts())
    if errors:
        print("\n".join(errors))
        return 1
    print(f"claim ledger OK: {len(claims)} claims match their artifacts")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
