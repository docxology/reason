---
id: MIN-10
title: No statement of the tools used for drafting, translation and typesetting
severity: minor
area: provenance
volumes: I, II
sections: Vol I A.2, title page; Vol II title page; PDF metadata of both volumes
review: Appendix B
status: open
github_issue: 56
---

# MIN-10 · No statement of the tools used for drafting, translation and typesetting

## Claims under review

- **Vol I A.2, p. 94:** "The project archive preserves repeated studies using Elicit: [...]
  and memory of errors. These are materials of scientific search and AI-assisted analysis that
  can be checked against the cited sources; their status belongs to the author's research
  process and is separate from journal decisions."
- **Vol I A.2, p. 93:** "Comparisons with scientific literature were carried out after the
  author's propositions had been formed."
- **Vol I title page, p. 8:** "Author: Mihail Tkalic"; **Vol II title page, p. 9:** "Author:
  Mihail Tkalic".

## Finding

The deposits for [Volume I 8.0](https://doi.org/10.5281/zenodo.23271702) and
[Volume II 3.5](https://doi.org/10.5281/zenodo.23271781) identify English and Russian
editions. The earlier [Volume I 7.5 deposit](https://doi.org/10.5281/zenodo.23107559)
also identifies a Chinese edition. This finding concerns the two English PDFs under
review. Volume I reports that the author formulated the propositions before comparing
them with the scientific literature. It also names Elicit in its account of the literature
search and assessment of novelty and priority. Each title page names the author.
Both PDFs list `OpenAI / PyMuPDF` in the Producer field. That field identifies PDF
production metadata. The tool use involved in drafting and translation remains undisclosed
in the reviewed editions.

## Evidence

- **PDF metadata** (`pdfinfo`): `Producer: OpenAI / PyMuPDF` for both
  `Foundations_of_Reason_8.0_EN.pdf` and `Engineering_of_Reason_3.5_EN.pdf`.
- **Vol I A.2, p. 94:** three Elicit reports are listed among the "Historical materials".
- Both cover images were inspected, and the full layout and raw text extracts of the
  223 PDF pages were searched for disclosures about drafting, translation, and typesetting.
  The search found the Elicit research disclosure but no statement of those production
  steps. The source PDFs and digests are listed in the [archive](../../sources/README.md).

## Why it matters

A disclosure costs one paragraph and pre-empts speculation. It also helps readers interpret
editorial artefacts such as merged duplicate paragraphs (MIN-01) and untranslated
identifiers (MIN-05).

## Ideas & possible recommendations

- **A short tool-use statement in each volume.** It could describe the tools used for
  drafting, translation, literature search and typesetting, and what was checked by hand.
- **One statement in the shared guide.** Both volumes open with the same short guide, so a
  single statement there would reach both.
- **Say how the PDFs were produced.** The statement could also explain why the PDF metadata
  names `OpenAI / PyMuPDF` as the producer.

## Resolved when

- [ ] Each volume carries a tool-use statement.

[GitHub issue #56](https://github.com/docxology/reason/issues/56) was closed as
not planned in the November 2026 backlog cleanup. This record preserves the
review's finding and resolution criterion.

## Related

- Review: [Appendix B](../review.md#appendix-b-what-i-verified-and-how)
- Issues: MED-23, MIN-01
