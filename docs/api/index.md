# API index — reason

The supported interfaces are Make targets and checkout-local Python scripts documented in [README.md](README.md).

| Entry point | Location | Purpose |
| --- | --- | --- |
| Make targets | `Makefile` | `verify`, `listings`, `repro`, `numbers`, `audit`, `quotes`, `sha`, `ledger`, `ledger-check`, `test`, `text`, `zenodo` |
| Verification scripts | `scripts/check_listings.py`, `check_numbers.py`, `audit_index.py`, `triage.py`, `check_claim_ledger.py`, `check_*_quotes.py`, `locate.py` | Evidence and quotation checks |
| Review ledger | `scripts/build_review_ledger.py` → `docs/review_ledger.json` | Deterministic source/finding/quotation/output ledger (`make ledger`, `make ledger-check`) |
| Reproduction scripts | `repro/v0_lower_loop.py`, `diagnostic_cycle.py`, `dup_paragraphs.py` | Local reproducible examples |
| Regression tests | `tests/test_verification_scripts.py` | Standard-library verification-script tests |
