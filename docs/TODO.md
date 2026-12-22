# TODO

## Workflowz review — 2026-11-10

### WFZ-REASON-01 — P2: Validate the Zenodo refresh before replacing publication history

- [ ] Preserve the existing publication history if a requested page is
  unavailable, incomplete, or invalid. Replace the history after all
  requested pages and the rendered result pass validation.

The [refresh recipe](../Makefile) uses one loop for four downloads. A
failed last download stops Make before it reaches the renderer. If an
earlier download fails and the last succeeds, the renderer can still run.
The recipe omits curl's HTTP failure option. The
[renderer](../scripts/zenodo_history.py) processes the page files it finds,
prints zero records for a concept with no downloaded pages, and writes
through a redirection to the tracked history.

**Acceptance evidence.** Use disposable fixtures to check a failed early
download followed by a successful final download, an invalid response
returned with transport success, and a complete set of valid pages. The
failure cases should preserve the previous history byte for byte. The
successful case should include every expected record. Keep the refresh an
explicit network operation and keep the Python tool standard-library-only.

### WFZ-REASON-02 — P2: Account for every intended quotation check

- [ ] Report audit entries whose intended quotations were skipped.
  Provide an actionable diagnostic when the review check's helper
  cannot load.

The [raw-audit checker](../scripts/check_raw_quotes.py) skips entries whose
ID or quote field it cannot parse. Its exit status depends on missing
fragments among the fragments it extracted, so an empty extraction returns
success. The [review checker](../scripts/check_review_quotes.py) loads
`check_audit_quotes.py` before collecting quotations. An import error
already stops that command. The remaining improvement is a clear
dependency diagnostic.

**Acceptance evidence.** Use disposable fixtures to confirm that unchecked
intended quotations and a broken helper both fail the gate with useful
diagnostics. Preserve verbatim matching and the documented Markdown formats.
