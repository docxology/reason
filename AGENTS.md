# AGENTS.md — reason

Guidance for agents working in this repository.

## What this repository is

A referee-style review of Tkalic's two-volume *Foundations of Reason* and *Engineering of
Reason*. The [referee report](docs/review.md) and the [audit register](docs/audit/README.md)
are the review deliverables. The committed extracts in `text/` support quotation checks.
`repro/` contains restored listings and the local checks behind the review's derived results.

Python 3.11 or newer, standard library only. CI uses Python 3.14.

## Layout

| Path | Role |
|---|---|
| `sources/` | The source volumes the review is written against |
| `text/` | Committed text extractions from the two reviewed source PDFs |
| `repro/` | Restored listings and the duplicate-paragraph check |
| `notes/` | Working notes |
| `scripts/` | Build and release helpers |
| `assets/` | Figures and other binary material |
| `docs/` | Documentation |
| `docs/review.md` | The review itself, and the entry point for a reader |

## Commands

```bash
make verify
```

`verify` runs `listings`, `repro`, `numbers`, `audit`, `quotes`, and `sha`.
Use the [verification guide](docs/verification.md) to keep receipt output
separate and to render the manuscript with its pinned Template revision.
The [interface guide](docs/api/README.md) explains script boundaries and the
separate `text` and `zenodo` targets.

## Working here

- **Never hand-edit a derived artifact.** A quotation, a listing or a number that appears in
  the review is backed by source passages, restored listings, or derived receipts. Change
  the appropriate source and regenerate derived files, then run `make verify`.
- **Quotations must match the source exactly.** Editing one to read better is a correctness bug,
  and it is the failure this repository is built to prevent.
- The review is referee-style: it argues about someone else's work. Keep that register. Do not
  rewrite it as an endorsement or as an attack.
- Standard library only. Adding a dependency to a reproducibility script makes the review
  harder to check, which is the opposite of the point.
- CI runs `make verify`. Report the actual local result, including any target that failed.
