# Reason review interfaces

The supported entry points are Make targets and checkout-local Python
scripts. The repository publishes a review and its evidence. The scripts
reproduce and check that evidence. Use the [verification guide](../verification.md)
for prerequisites and the documented Template renderer.

## Local verification and artifact generation

| [Make target](../../Makefile) | Contract |
| --- | --- |
| `verify` | Runs `listings`, `repro`, `numbers`, `audit`, `quotes`, `sha` and `ledger-check`. Set `OUT` to a fresh absolute scratch path to keep receipts separate. |
| `listings` | [`check_listings.py`](../../scripts/check_listings.py) compares the restored examples against selected ranges of the Volume II layout extraction, ignoring whitespace differences and skipped page furniture. |
| `repro` | Executes the three [local examples](#reproduction-scripts). The lower-loop example runs with `OUT` as its working directory. |
| `numbers` | Runs `repro`, then [`check_numbers.py OUT`](../../scripts/check_numbers.py) reads the lower-loop report, diagnostic output, duplicate report, and committed text. It checks the named review values and example assertions. |
| `audit` | Runs [`audit_index.py --check`](../../scripts/audit_index.py) for register structure, links and generated text, [`triage.py --check`](../../scripts/triage.py) for complete and current raw-finding mappings, and [`check_claim_ledger.py`](../../scripts/check_claim_ledger.py) for the counts in [`data/claim_ledger.yaml`](../../data/claim_ledger.yaml). These check invocations do not write their targets. |
| `quotes` | Runs the three [quotation checks](#quotation-and-locator-scripts). |
| `sha` | Checks the committed PDFs against [`sources/SHA256SUMS`](../../sources/SHA256SUMS). |
| `ledger` | Rebuilds [the review ledger](../review_ledger.json) from the current evidence and Makefile with [the ledger generator](../../scripts/build_review_ledger.py). |
| `ledger-check` | Compares the committed ledger to a fresh build without writing it. |
| `test` | Runs the standard-library regression tests in [`tests/`](../../tests/). |
| `text` | Replaces the four committed text extracts using Poppler's `pdftotext`, with layout and default extraction modes. |
| `zenodo` | Fetches publication history and replaces its working receipt. See [external boundaries](#external-boundaries). |

Running `audit_index.py` without `--check` regenerates the audit index and
the register appendix in the full report, and adds links for recognized bare
finding IDs in the report body. Running `triage.py` without `--check`
regenerates [`notes/audit-raw/TRIAGE.md`](../../notes/audit-raw/TRIAGE.md).

## Quotation and locator scripts

| Script | Input and result |
| --- | --- |
| [`check_audit_quotes.py [ID ...]`](../../scripts/check_audit_quotes.py) | Checks recognized passages in the full register or selected finding IDs. It checks text against the volumes and cited page labels where the parser can locate the matching text by page. For specified IDs it also reports structural problems. |
| [`check_review_quotes.py`](../../scripts/check_review_quotes.py) | Checks quotes in the defined body slice of the referee report. Longer excerpts require a page citation and pass through the audit quotation checker. |
| [`check_raw_quotes.py PATH ...`](../../scripts/check_raw_quotes.py) | Checks archived audit quotations against the committed layout extracts. Each list entry needs `**id**:`, `**quote**:` and `**problem**:` in that order. The checker parses each nested bullet and each passage in an inline list, including comparisons with locators. A malformed item reports its file, line and entry ID. The command counts each incomplete entry once and fails on skips, unmatched text or any input with no checked fragments. |
| [`locate.py FILE QUOTE [QUOTE ...]` or `FILE --line N`](../../scripts/locate.py) | Uses the supplied layout extraction, printing line, PDF page, and inferred section. Quote mode exits 1 if any query is absent and tries case-insensitive matching if an exact normalized query has no hits. Line and page numbers refer to the original extraction even when lowercasing expands a character. Pages are counted from form feeds. A query that normalizes to an empty string counts as absent. |

The quote checks recognize specific Markdown forms and use normalized
text matches. For a passage whose form, volume, or printed page label is in
doubt, inspect the cited PDF and the [extract conventions](../../text/README.md).

The [review](../review.md) records the original check of 817 fragments.
The current parser also checks nine passages before prose connectors or
ellipses in V1B and a quoted Markdown rule in V2B. It checks the passage containing
the nested word “self” in full. The archived findings are unchanged.

## Reproduction scripts

| Script | Output |
| --- | --- |
| [`v0_lower_loop.py`](../../repro/v0_lower_loop.py) | Prints the example summary as JSON and writes `v0_results/report.json` and `v0_results/trace.jsonl` under the current directory. The local `run(output_dir="v0_results")` helper exposes the output directory. |
| [`diagnostic_cycle.py`](../../repro/diagnostic_cycle.py) | Prints the restored control-episode checks as JSON. The local `plan(...)`, `run_episode(...)`, and `verify()` functions are part of the reproduced listing. |
| [`dup_paragraphs.py TEXT ...`](../../repro/dup_paragraphs.py) | Prints near-duplicate paragraph summaries for the input files. |

See the [reproduction notes](../../repro/README.md) for what the
experiments establish. The examples provide evidence about their fixtures
and assumptions. The [full review](../review.md) discusses the central
comparative claim separately.

## Internal helpers

[`auditlib.py`](../../scripts/auditlib.py) defines the local finding record
`AuditFile`, its front matter and section checks, link checks, issue labels,
and Markdown link rewriting used by the register scripts. The quote checkers
reuse locator normalization and extracted-text matching. These helper
interfaces support the checked-in commands.

## External boundaries

- [`file_issues.py`](../../scripts/file_issues.py) uses authenticated `gh`
  against the configured GitHub repository. It reads existing labels and
  issues, matches issues by the bracketed finding ID in their title, and can
  create labels or issues. `--sync` also changes issue titles, bodies, and
  managed labels. `--dry-run` skips remote writes, but can still read GitHub
  and write existing issue numbers into local finding front matter. Leave it
  outside the ordinary local gate.
- `make zenodo` is an explicit network refresh. It stages two pages of 25
  records per concept and stops on download or HTTP errors. The offline
  [`zenodo_history.py DIR`](../../scripts/zenodo_history.py) requires both
  pages for each concept, even when the final page is empty. It checks
  exact positive totals, page sizes, explicit concept identity (`conceptrecid`
  or `parent.id`), record IDs unique across both volumes and required metadata
  before printing Markdown. A total above 50 requires extending the page
  range in the recipe and renderer first. After successful validation the recipe
  saves the pages in `ZENODO` and atomically replaces the
  [publication-history note](../../notes/zenodo-history.md). The cache files
  move individually. A failed move can leave mixed cache pages, so the next
  refresh downloads all four again. Keep the dated receipt in place during
  ordinary verification.
