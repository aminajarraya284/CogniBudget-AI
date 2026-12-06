# Scientific results and report

## Publication status

The local workspace contains audit outputs and scientific validation notes,
The team authorized publication of its report, figures, demo media, and
aggregate findings. Full row-level tables and source datasets remain excluded.
This page is an inventory and release boundary, not a claim that every local
output has been published.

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

## Published report

The report in `docs/SCIENTIFIC_REPORT.md` presents validated aggregate
results, negative findings, methods, and limitations. The core audit has
been reproduced against the unchanged local source file. Profile and ML
results are carried forward from the latest archived validation records;
they were not rerun for this publication task.

Do not add raw records, prompt text, model completions, or full derived
tables without separate source-specific permission.
