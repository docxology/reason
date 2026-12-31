# TODO

## Workflowz review — 2026-11-10

### WFZ-REASON-01 — P2: Validate the Zenodo refresh before replacing publication history

- [x] Preserve the existing publication history if a requested page is
  unavailable, incomplete, or invalid. Replace the history after all
  requested pages and the rendered result pass validation.

The [refresh recipe](../Makefile) stages four downloads and stops on the
first failed request. The [renderer](../scripts/zenodo_history.py) checks
both concepts before printing. The recipe replaces the note by rename after
a successful, nonempty render.

**Acceptance evidence.** Use disposable fixtures to check a failed early
download followed by a successful final download, an invalid response
returned with transport success, and a complete set of valid pages. The
failure cases should preserve the previous history byte for byte. The
successful case should include every expected record. Keep the refresh an
explicit network operation and keep the Python tool standard-library-only.

### WFZ-REASON-02 — P2: Account for every intended quotation check

- [x] Report audit entries whose intended quotations were skipped.
- [ ] Provide an actionable diagnostic when the review check's helper
  cannot load.

The [raw-audit checker](../scripts/check_raw_quotes.py) reports malformed
entries, including unchecked items beside valid quotations in a single
field, and fails on skipped entries or empty extractions.
The [review checker](../scripts/check_review_quotes.py) loads
`check_audit_quotes.py` before collecting quotations. An import error
already stops that command. The remaining improvement is a clear
dependency diagnostic.

**Acceptance evidence.** Use disposable fixtures to confirm that unchecked
intended quotations and a broken helper both fail the gate with useful
diagnostics. Preserve verbatim matching and the documented Markdown formats.
