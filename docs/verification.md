# Verification — reason

Run from a clean checkout:

```bash
make test      # stdlib regression tests for verification scripts (tests/)
make verify    # listings, repro, numbers, audit, quotes, sha checks
make audit     # audit index/triage/claim ledger checks only
```

The Makefile targets are defined in `Makefile`; `make verify` runs the restored listings check, local reproducible examples, numeric and quotation checks, audit register checks, and PDF SHA-256 verification. `docs/api/README.md` documents each script and Make target. Manuscript sources live under `docs/manuscript/` with ordered files in `config.yaml` and bibliography `references.bib`. The docxology standard checker verifies docs/manuscript/API/versioning/CI metadata.
