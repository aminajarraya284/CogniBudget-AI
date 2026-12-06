# CogniBudget AI

## Jury Deliverables

| Deliverable | Direct link |
|---|---|
| Full demo (3 min 45) | [Watch / download MP4](https://raw.githubusercontent.com/aminajarraya284/CogniBudget-AI/main/demo/CogniBudget_AI_Full_Demo.mp4) |
| Short demo (1 min 18) | [Watch / download MP4](https://raw.githubusercontent.com/aminajarraya284/CogniBudget-AI/main/demo/CogniBudget_AI_Short_Demo.mp4) |
| Scientific report (PDF) | [Download PDF](https://raw.githubusercontent.com/aminajarraya284/CogniBudget-AI/main/docs/SCIENTIFIC_REPORT.pdf) |
| Scientific report (Markdown) | [Read Markdown](https://raw.githubusercontent.com/aminajarraya284/CogniBudget-AI/main/docs/SCIENTIFIC_REPORT.md) |
| Interactive presentation (HTML) | [Open live presentation](https://aminajarraya284.github.io/CogniBudget-AI/presentation/) · [Download HTML](https://raw.githubusercontent.com/aminajarraya284/CogniBudget-AI/main/presentation/index.html) |
| Live Streamlit prototype | [Open app](https://cognibudget-ai.streamlit.app/) |

**Preserve what matters. Reduce what costs.**

CogniBudget AI is an application-aware migration advisor for teams operating
large language model (LLM) applications. It helps an AI Engineer or LLMOps
Engineer compare candidate model configurations against a workload's required
capabilities before considering a migration.

> **Submission status:** the application, reproduction instructions,
> team-authorized aggregate scientific results, report, and final demo videos
> are public. The official dataset, row-level derivatives, and third-party task
> records remain excluded. See [data and publication status](data/README.md).

## The problem

The lowest-energy configuration is not necessarily suitable for a workload.
A model or hosting change can reduce estimated energy while weakening a
capability the application depends on. Conversely, an incomplete benchmark
record does not prove that a candidate is safe.

CogniBudget treats migration as a constrained, evidence-based decision. It is
a local advisor, not a production router or a guarantee of application quality.

## Who it is for

- AI and LLMOps engineers maintaining LLM-backed applications.
- Teams evaluating model, API, hosting, or inference-mode changes.
- Technical reviewers who need to inspect capability trade-offs and evidence.

## What it does

- Starts from a selected configuration and an editable workload profile.
- Separates mandatory capabilities from optional criteria and operational
  constraints.
- Compares candidates at a consistent snapshot and output-token length.
- Distinguishes **REJECT**, **EVALUATE**, **RECOMMEND**, and **KEEP** decisions.
- Shows estimated energy, carbon, water, and latency separately.
- Imports the official CSV through the sidebar or reads an authorized local
  copy; uses a clearly labelled fictional catalog when neither is available.
- Separates a candidate's potential savings from savings available under the
  decision; an unverified or rejected migration does not count as an
  accessible saving.
- Runs locally without requiring an LLM API key.

Recommendations are conditional on the measurements in the selected catalog.
Validate any proposed migration on representative application tasks before
deployment.

## Try it locally

Requirements: Python 3.12 and Git.

```powershell
git clone https://github.com/aminajarraya284/CogniBudget-AI.git
cd CogniBudget-AI
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.address 127.0.0.1 --browser.gatherUsageStats false
```

On Linux or macOS, activate the environment with
`source .venv/bin/activate`. Open the local address printed by Streamlit. With
neither an upload nor a local official CSV, the app uses a clearly labelled
fictional example catalog.
The fictional scenarios demonstrate rejection, recommendation, and a request
for more evidence; they are not scientific results.

To use an authorized copy of the official dataset, either upload it in the
sidebar (maximum 100 MB) or place it at
`data/raw/master_environmental_dataset.csv`. Uploaded data is processed through
a temporary server-side file that is deleted after loading; only the cleaned
data is cached in memory for up to 15 minutes. The original CSV is read-only
and is not added to GitHub. See [data documentation](data/README.md) before
obtaining or sharing any dataset copy.

## Decision flow

1. Select the exact reference configuration, snapshot, and output length.
2. Choose or edit a workload profile and mandatory capabilities.
3. Set applicable context-window, latency, and other constraints.
4. Inspect candidate verdicts, measured capability differences, and resource
   estimates.
5. Keep the current configuration when the evidence does not justify a change.
6. Validate any recommended candidate against the application's own tasks.

## Architecture

```mermaid
flowchart LR
    UI[Streamlit interface] --> ENGINE[Deterministic decision engine]
    UI --> CATALOG[Local official CSV or fictional example]
    CATALOG --> AUDIT[Data cleaning and scientific audit]
    AUDIT --> ENGINE
    ENGINE --> RESULTS[Verdicts, trade-offs, and workload projections]
```

The decision engine is deterministic and does not call an external LLM. The
application, scientific logic, and experiments are kept in separate modules:

- `app.py` — Streamlit user interface.
- `cognibudget/engine.py` — constrained candidate evaluation.
- `cognibudget/audit.py` — cleaning, comparison, and audit functions.
- `experiments/` — reproducible audit and bounded research scripts.
- `tests/` — unit and interface regression tests.

## Data science and reproducibility

The research workflow reads the organizer-provided CSV without modifying it.
The audit parses missing-value markers, converts measured fields, excludes
ambiguous configuration keys and invalid energy values, and records the
cleaning counts. It does not impute missing benchmark values. See
[`experiments/reproduce_audit.py`](experiments/reproduce_audit.py) and the
publication conditions in [data/README.md](data/README.md).

With an authorized copy of the source dataset:

```powershell
python experiments\reproduce_audit.py data\raw\master_environmental_dataset.csv --out outputs\audit
```

The script writes CSV tables and a JSON summary to the chosen output directory.
Those outputs are intentionally not committed by default: their publication
requires confirmation of redistribution rights for derived results.

## Tests

```powershell
python -m pip install -r requirements-dev.txt
python -m pytest -q
```

The public test suite uses the fictional example where possible and does not
require the official dataset.

## Research, demo, and presentation

- [Scientific results and report status](results/README.md)
- [Demo media and supporting materials](demo/README.md)
- [Presentation workspace](presentation/README.md)
- [Official MindShift 3.0 brief and data source](data/README.md)

The final presentation is being prepared by the team. No archived slide deck is
presented as the final support. The demo materials are local until their
publication rights are confirmed.

## External sources

No external benchmark dataset is included in this repository. External
references and any future usage declaration must identify the exact source,
version, license, and whether data were merged, used for independent
validation, or consulted only as documentation. The official dataset source is
listed in [data/README.md](data/README.md).

## License and attribution

The [MIT License](LICENSE) applies to the project code only. It does not grant
rights to the MindShift dataset, its transformed or derived data, external
benchmarks, or media. Each source retains its own terms; verify redistribution
permission before publishing copies or derived artifacts.

## Limitations

- Environmental impacts in the supplied catalog are estimates, not direct
  measurements of a user's deployment.
- Aggregate benchmark scores do not establish success on a particular
  application's tasks.
- Missing measurements remain unknown; they are not treated as proof of
  equivalence.
- Profiles are editable assumptions, not validated universal requirements.
- Migration, compatibility, contractual, privacy, and regulatory costs are
  outside the catalog and require separate review.
- A local recommendation is not a production migration instruction.

## MindShift 3.0

CogniBudget AI was prepared for **MindShift 3.0 — Towards Sustainable
Intelligence**, the data science and AI hackathon held on 5–6 December 2026 at
IIT Sfax. The project addresses the brief by using the supplied environmental
catalog to support decisions that consider resource impact, capability, and
performance together. See the [organizers' source materials](data/README.md).
