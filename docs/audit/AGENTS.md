# Maintaining the audit findings

Start from the [audit register](README.md) and follow its finding ID to the
authored issue file. Preserve the source edition, volume, section, and page
locators when correcting quotations or evidence. Keep the finding and its
resolution criteria grounded in the cited passages.

The [index generator](../../scripts/audit_index.py) builds the register index
and the appendix in the [full referee report](../review.md) from the finding
files. After a correction, run `python3 scripts/audit_index.py` from the
repository root to regenerate both, then use the
[local evidence gate](../verification.md#local-evidence-gate) to check the
resulting record. The [interface guide](../api/README.md#external-boundaries)
explains the separate GitHub issue helper and its local metadata effects.
