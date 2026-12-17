# Interface documentation guidance

Follow the [repository rules](../../AGENTS.md) and the
[documentation guidance](../AGENTS.md). Verify Make targets against the
[Makefile](../../Makefile), command arguments against their Python sources,
and file effects against the code that writes them. Keep read-only checks,
receipt generation, and hosted issue operations explicit.

Use the [local evidence gate](../verification.md#local-evidence-gate) for a
fresh verification run. Leave the publication-history record and GitHub
issues outside that run. Preserve the review's stated evidence limits.
