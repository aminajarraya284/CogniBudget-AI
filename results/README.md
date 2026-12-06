# Scientific results and report

## Publication status

The local workspace contains audit outputs and scientific validation notes,
but their redistribution rights have not been established. They are
intentionally excluded from this public repository. This page is an inventory
and release gate, not a substitute for the results or a claim that they have
been published.

The local research materials include:

- Exploratory and descriptive analyses of the official catalog.
- Dominance, constant-population sensitivity, and baseline comparisons.
- Hidden-capability regression and selective-evaluation experiments.
- Application profiles and historical/task-level validation.
- Environmental projections, temporal analyses, and negative results.
- Demo validation evidence and scientific report drafts.

These are not all independently re-executed by the public CI. The audit entry
point that can be reproduced locally is
[`experiments/reproduce_audit.py`](../experiments/reproduce_audit.py). It reads
an authorized original CSV and writes outputs outside the tracked source tree.
See [data and provenance](../data/README.md) for the applicable conditions.

## Release checklist

Before any result is added here:

- Re-run its generating script against the unchanged source data.
- Verify values, denominators, units, cohort definitions, and comparison
  baselines.
- Include negative results, uncertainty, limitations, and the reproduction
  command.
- Confirm organizer and third-party rights for derived results and figures.
- Scan the exact release files for secrets and personal/sensitive data.
- Link only files that are present in the repository or publicly accessible
  without authentication.

No scientific result is represented as publicly available until the relevant
files have passed those checks and are verified on GitHub.
