# CogniBudget AI

## Application-aware sustainable LLM migration

**Scientific report · MindShift 3.0 · 6 December 2026**

> **Preserve what matters. Reduce what costs.**

### Abstract

Large language model (LLM) configurations differ in estimated energy, carbon,
water, latency, and benchmark scores. Selecting the lowest-energy option alone
can weaken capabilities needed by an application; selecting the highest
aggregate intelligence score can also increase energy without preventing
specialized regressions. CogniBudget AI is a local, deterministic migration
advisor that compares configurations at a common snapshot and output length,
filters candidates against explicit mandatory capabilities, and distinguishes
known violations from missing evidence.

The official catalog contains 59,926 records and 109 columns across 402
snapshots. The reproduced audit retained 58,901 rows after excluding
ambiguous configuration keys and invalid energy values, without imputing
missing benchmark scores. At a constant cohort of 37 configurations, the
share dominated falls from 59.5% for two measured capabilities to 10.8% for
thirteen. On the same cohort, 68 of 80 dominance relations from a five-score
panel are invalidated when the wider panel is checked. Under a common
workload of one billion requests per configuration, the five-score
energy-minimizing baseline reduces estimated total energy by 32.9%, while the
thirteen-score CogniBudget policy reduces it by 16.2%; the latter's advantage
is stricter evidence, not maximum energy savings.

Leave-one-capability-out testing does not show that a larger visible panel
predicts hidden capability regressions: the observed rates are 18.9% for the
five-score policy and 18.3% for the thirteen-score policy, with coverage
falling from 39.5% to 12.5%. Selective machine-learning experiments likewise
do not establish a useful advantage over a simple historical-frequency
baseline. The exact decision engine therefore remains deterministic, and
machine learning is not used to replace exhaustive final verification.

All environmental figures are model-based estimates, not direct measurements
of a customer's deployment. This report publishes aggregate findings and
team-produced media only; the official CSV and third-party task-level data are
not included.

**Keywords:** sustainable AI, LLM migration, environmental impact, decision
support, capability regression, selective evaluation

## 1. Context and objectives

LLMs impose environmental costs through electricity use, associated carbon
emissions, and water use. Application owners also face quality, latency,
context-window, compatibility, and operational constraints. A catalogue-level
energy minimum is not automatically an acceptable production substitute.

The MindShift 3.0 challenge asks for a solution that addresses a concrete
resource problem, uses the supplied environmental dataset, and demonstrates
an improvement against an explicit baseline. CogniBudget focuses on the
migration decision made by an AI Engineer or LLMOps Engineer:

1. Define the capabilities and operational conditions that must be preserved.
2. Compare candidate configurations using evidence at a consistent snapshot
   and generated-output length.
3. Reject known violations, abstain when mandatory evidence is missing, and
   recommend only when observed constraints are satisfied.
4. Show estimated energy, carbon, water, and latency separately.
5. Keep the current configuration when the evidence does not justify a
   migration.

The product is an advisory tool, not a production router, a guarantee of
application quality, or a substitute for customer-task validation. Profiles
are editable hypotheses rather than validated universal requirements.

## 2. Related work and positioning

The official MindShift brief describes a model-level environmental catalogue
and permits a range of approaches, including data science, routing,
optimization, simulation, and decision support [1]. CogniBudget uses the
catalogue to reason about constrained migration rather than automatically
routing live requests.

The audit methodology treats model benchmark regressions as changes in
aggregate capability scores. It explicitly distinguishes these from
instance-level *negative flips* used in task-level evaluations. The energy
estimation context is related to work such as *How Hungry is AI?* [2], but
the exact pipeline that produced the organizer CSV is not established by the
available documentation. We therefore treat its environmental fields as
provided estimates, not independently measured deployment values.

External routing and evaluation resources inspected during the project
include LLMRouterBench, R2-Bench, RouterBench, RouterArena, and
OptimalThinkingBench [3–7]. They differ in model coverage, task schemas,
licenses, and task-level outputs. None was merged into the official catalog.
R2-Bench was used for a bounded, independent task-level validation; the other
sources were documentation/schema inspections or no-go cases. RouteLLM and
EcoLogits are useful adjacent systems for routing and impact estimation, but
no comparative product benchmark was conducted [8, 9].

## 3. Data, provenance, and publication scope

### 3.1 Official dataset

The organizer-provided `master_environmental_dataset.csv` describes 59,926
records by 109 columns, covering 402 snapshots from 10 September 2025 to
18 November 2026, 82 model names, 62 API identifiers, and eight providers [1].
The record unit combines a snapshot, model/configuration, and generated
output-length category. `Query Length` is generated output tokens, not prompt
length. Environmental values are estimates per request; the file also
contains infrastructure, latency, benchmark, and projection fields.

| Field family | Columns | Examples |
|---|---:|---|
| Identification | 10 | Snapshot, model, API, host, hardware, context window, output length |
| Quality | 22 | Intelligence index, coding, reasoning, instruction following, tool use |
| Performance | 11 | First-answer-token latency and token-throughput percentiles |
| Infrastructure | 9 | GPU power, utilization, PUE, WUE, grid-carbon intensity |
| Impact per request | 30 | Energy, carbon, and water across Min/Max/Combined scenarios |
| Projections | 9 | Energy, carbon, and water for large request volumes |
| Equivalences | 18 | Household, transport, and water-use equivalents |

The source CSV was read locally and left unchanged. Its SHA-256 matched the
workspace manifest during reproduction. No copy of the official CSV, cleaned
records, feature tables, or row-level observations is included in this
submission. The official brief's appendix is the authoritative variable
dictionary; this report summarizes field groups rather than rehosting that
dictionary.

### 3.2 Cleaning and analysis population

The reproduced audit applies the following rules:

- Parse snapshot dates and numerical measures; convert configured missing
  markers such as `--` to missing values before coverage calculations.
- Do not impute benchmark values.
- Exclude the entire `(snapshot, configuration, output length)` group when
  its key is ambiguous because of duplicate rows with conflicting energy.
- Exclude rows with missing or non-positive energy; require latency for
  comparisons that include latency.
- Keep the original file separate from all generated outputs.

| Cleaning stage | Rows |
|---|---:|
| Raw input | 59,926 |
| Ambiguous-key groups excluded | 501 groups / 1,020 rows |
| Invalid energy excluded | 5 rows |
| Retained for audit | 58,901 |

These are cleaning counts, not a claim that omitted rows are erroneous source
records. The filtering makes configuration comparisons well-defined for this
audit.

### 3.3 External data and rights

The application does not require external datasets. A bounded R2-Bench
validation was performed separately. The report includes only aggregate
validation results; it does not reproduce prompts, expected answers,
completions, or task-level rows.

The team explicitly authorized publication of its report, recordings, and
aggregate findings, including results derived from the official catalogue
and R2-Bench. No separate organizer authorization document or license
reference was supplied with the workspace. The raw datasets remain excluded.
Third-party dataset terms remain source-specific and are not extended by the
project's MIT code license.

The local source audit observed: an MIT license file for R2-Bench and
LLMRouterBench; no license declared for RouterBench or RouterArena; and
CC BY-NC 4.0 for OptimalThinkingBench. Dataset-card licenses do not
automatically establish rights for every constituent benchmark or task.
Accordingly, no raw external records are redistributed. See References for
the inspected source versions and links.

| External source | Project use | Inspected license / status | Published from that source |
|---|---|---|---|
| R2-Bench | Bounded independent task-level validation | Dataset card declares MIT; task-level reuse terms are not independently established | Aggregate metrics only; no prompts, answers, or completions |
| LLMRouterBench | Bounded schema and model-pool inspection | MIT license file; constituent benchmark rights require separate review | No records or results |
| RouterBench | Bounded metadata and pickle-signature inspection; payload not deserialized | No license declared in inspected card | No records or results |
| RouterArena | Schema/sample inspection; no model generations performed | No license declared in inspected card | No records or results |
| OptimalThinkingBench | Metadata/schema inspection only | CC BY-NC 4.0 file observed | No records or results |

The inspected LLMRouterBench sample model had no exact API-ID match in the
official catalogue; its candidate model pool had one exact string match out
of twelve, which is not sufficient to establish version, hosting, or
evaluation equivalence. R2-Bench likewise had no exact catalogue-ID match
among the ten inspected model paths. RouterArena contained questions and
answers but no model-evaluation outcomes in the inspected split;
OptimalThinkingBench contained 101 question/answer rows but no generated
model results. RouterBench's large pickle files were not deserialized, so
their payload schema and match rate remain unknown. No source was merged
with the official dataset.

## 4. Methodology

### 4.1 Configuration and comparison unit

A configuration is identified by `(Model, API ID, Host, Hardware)` and
compared at a fixed snapshot and generated-output length. This preserves
service and hosting distinctions. Missing benchmark scores remain unknown.
The benchmark panels are:

- **S2:** coding and scientific reasoning.
- **S5:** S2 plus instruction following, math, and long-context reasoning.
- **S10:** S5 plus HLE, physics, SciCode, Terminal-Bench, and tool use.
- **S13:** S10 plus factual accuracy, non-hallucination, and GDPval.

### 4.2 Dominance and savings

For capability set `K`, resource axes `A`, and capability tolerance `tau`,
candidate `j` dominates reference `i` when:

1. `score_j(k) >= score_i(k) - tau` for every measured capability `k` in `K`;
2. candidate resource values are no worse on each selected axis in `A`; and
3. candidate energy is strictly lower.

The reference audit uses zero capability tolerance, strict energy reduction,
and no latency degradation. The reported median saving is conditional on
dominated configurations only; it is not an achievable average saving for
all users.

### 4.3 Baselines and equal-workload comparison

The workload comparison treats each of 37 complete configurations as serving
one billion requests. Abstention means keeping the reference and therefore
assigning zero savings to that case. The four policies are:

- **B0:** keep the current configuration.
- **B1:** choose by the global intelligence index.
- **B2:** minimize energy over the five-score panel, with the workload
  comparison's latency constraint.
- **CogniBudget S13:** require dominance across thirteen measured
  capabilities and the selected resource constraints.

This is a common synthetic workload over the catalogue, not a customer
deployment forecast. A separate baseline table without the latency
constraint has different recommendation counts and is not mixed with these
totals.

### 4.4 Hidden-capability evaluation

The leave-one-capability-out (LOCO) evaluation removes one capability from a
policy's decision inputs and evaluates the resulting recommendation against
that hidden capability. There are 13 capabilities and 37 reference
configurations (481 possible decisions). Coverage is the share of those
decisions for which a policy recommends a change. The hidden-regression rate
is conditional on recommendations, not the share of all migrations that
fail in production.

### 4.5 Selective evaluation and ML

Selective evaluation orders capability checks and stops on a detected
failure; a candidate is accepted only after exhaustive final verification.
The target is a drop in a hidden benchmark score, not a customer-task
negative flip. Inputs exclude the global intelligence index, hidden scores,
and model identifiers. The temporal/grouped replay excludes endpoint
families and API groups from training and uses earlier observations where
available. Pair and benchmark-control observations overlap and are not
independent.

The evaluated ordering policies include smoothed historical frequency,
fixed, factual-first, deterministic random, logistic regression, and Extra
Trees. A later interaction-logistic evaluation uses fixed `C = 0.1` and
falls back to historical frequency when training data are insufficient.
Hyperparameters were not selected on the final replay. Model predictions
prioritize checks; they do not replace exact decision rules.

### 4.6 Independent task-level validation

The final R2-Bench replay compares Qwen2.5-Math-1.5B-Instruct with
Qwen2.5-Math-7B-Instruct at a 100-token output budget, using 128 paired
tasks from a later segment than the pilot. Success was preregistered as a
judge score of at least 0.8; the acceptance requirements included a maximum
5% negative-flip rate and no reduction in success rate. The benchmark tasks
are not joined to the official environmental catalogue, and no energy
estimate is transferred from that catalogue.

## 5. System and decision architecture

CogniBudget is a local Streamlit application backed by a deterministic Python
decision engine. It needs no external LLM call or API key. The data audit,
decision engine, interface, and experiments are separate modules.

```text
Authorized local CSV or fictional example
                   |
                   v
       Read-only loading and audit
                   |
                   v
  Snapshot + length + configuration cohort
                   |
                   v
  Profile, mandatory capabilities, limits
                   |
                   v
   Exact candidate filtering and scoring
                   |
                   v
 REJECT / EVALUATE / RECOMMEND / KEEP
                   |
                   v
 Separate energy, carbon, water, latency,
     uncertainty, and volume projections
```

`REJECT` marks a known mandatory-capability violation. `EVALUATE` marks
missing required evidence. `RECOMMEND` means the candidate meets the
explicitly observed constraints and has lower energy; it is not a production
guarantee. `KEEP` retains the reference when no alternative is justified.
The UI distinguishes potential savings from accessible savings and keeps
carbon, water, energy, and latency separate.

## 6. Scientific results

### 6.1 Dominance depends on measured capabilities

At 18 November 2026 and 1,500 output tokens, the S5 reference cohort has 43
complete configurations; 20 are dominated (46.5%), with a 65.0% median
conditional saving. This is panel-specific. Restricting the population to
the same 37 configurations with complete S13 scores yields the sensitivity
shown below.

![Dominated configurations on the constant population](figures/constant_population.png)

On that constant population, 80 directed S5 dominance relations are checked
under S13; only 12 remain valid. Thus 68/80 (85.0%) are invalidated by
additional observed capabilities. This is a proportion of catalogue
relations, not an 85% real-world migration failure rate. Non-hallucination
invalidates 59 of those relations when considered individually; overlap
between invalidating capabilities is allowed.

### 6.2 Common workload and baselines

![Estimated energy under the common workload](figures/workload_baselines.png)

The B1 index policy raises estimated energy by 250.9% relative to B0. B2
reduces it by 32.9%; CogniBudget S13 reduces it by 16.2%. B2 saves more
energy under this shared workload. CogniBudget's trade-off is lower
recommendation coverage with more measured capability constraints; the data
do not support claiming maximum energy savings.

### 6.3 Hidden regressions

![Coverage and hidden-capability regression rates](figures/loco_hidden.png)

The wider-panel policy's hidden-regression rate (18.3%) is close to the
five-panel policy's rate (18.9%), while its coverage falls from 39.5% to
12.5%. B1 has a lower hidden-regression rate (8.1%) but recommends in 97.3%
of possible cases and has negative median energy savings. More measured
benchmarks improve the justification of accepted recommendations but do not
demonstrate generalization to unseen capabilities.

### 6.4 Profiles and factual safeguards

The archived profile evaluation at 18 November 2026, 1,500 tokens, and total
response-time constraint compares each profile over the 37-configuration
cohort. Results are profile-dependent:

| Profile | Changes (of 37) | Hidden axes | Changes with another known-axis regression | Conditional median saving | Global energy saving |
|---|---:|---:|---:|---:|---:|
| Customer support | 7 | 9 | 2 | 42.6% | 20.9% |
| Programming | 16 | 9 | 15 | 48.1% | 33.7% |
| Research | 24 | 9 | 23 | 59.7% | 48.3% |
| Tool-using agent | 16 | 10 | 14 | 56.6% | 36.8% |
| General | 5 | 0 | n/a | 58.5% | 18.5% |

“Hidden axes” here means measured dimensions outside the selected profile;
the regression count is not the LOCO target and its denominator must not be
conflated with LOCO.

Protecting factual accuracy and non-hallucination in the archived profile
guard reduced recommendations from 60 to 45 in the strict-TTFT case and
reduced reported outside-profile regressions from 11 to 1. The 25% relative
coverage reduction is a retrospective, post-observation comparison; the
guard removes the protected axes from some hidden-target tasks. It does not
prove improved prediction at equal coverage or generalization to a fixed
hidden target.

### 6.5 Temporal and environmental observations

The reproduced time-series audit identifies 360 transient score episodes
across 32 models, defined by a value changing and returning exactly to its
prior value. The signature is incompatible with a simple monotonic model
evolution but does not establish a cause; no collection error or global
methodological break is inferred. The detector's most active date changes
6.6% of comparable configuration-capability pairs, not a majority.

For the 120 latest available snapshots in the S5 analysis, 43 configurations
were followed: 20 were dominated in more than 90% of snapshots, 23 were
never dominated, and none was classified as intermittent under that rule.
These are historical catalog observations, not forward guarantees.
The 2,000-token category ends on 7 July 2026, so its final snapshot is not
comparable to the November 2026 reference used for shorter output lengths.

Carbon and energy can rank alternatives differently. In the reference
snapshot, 32 of 1,326 comparable pairs (2.4%) had opposite carbon and energy
ordering. Therefore, lower energy does not imply lower carbon; water is also
reported separately. The provided Min/Max/Combined scenarios are not treated
as confidence intervals.

### 6.6 Application counterexamples

At the 18 November snapshot and 1,500 output tokens, GPT-5 Medium to GPT-5
Low reduces estimated energy from 13.730077 Wh to 6.377630 Wh (53.5%).
Under a strict programming profile it is **REJECTED**: LiveCodeBench rises
by 6 points, but Terminal-Bench falls by 11, IFBench by 4, SciCode by 2,
and factual accuracy by 2. Non-hallucination rises by 4. The energy gain
does not override a mandatory regression.

The final demo also presents a **RECOMMEND** case (GPT-5 Low to o3 on the
observed profile) and an **EVALUATE** case (Mistral Medium 3 to o3-mini,
with required instruction-following evidence missing). All three verdicts
are conditional on catalog measurements and require customer-task
validation before migration.

## 7. Machine-learning experiments

### 7.1 Ordering capability checks

The main selective replay contains 80 ordered candidate pairs and 640
correlated benchmark-control outcomes, including 107 positive regressions.
The same 68 incompatible pairs can be detected by historical frequency,
factual-first ordering, or logistic regression in two checks; Extra Trees
detects 45, deterministic random ordering 23, and fixed ordering 4. Check
count is not an energy unit.

| Ordering policy | Checks | Regressions found within 2 checks | Average precision | Brier score |
|---|---:|---:|---:|---:|
| Historical frequency | 193 | 68 | 0.4760 | 0.1119 |
| Fixed | 506 | 4 | 0.1370 | n/a |
| Factual first | 211 | 68 | 0.3694 | n/a |
| Deterministic random | 366 | 23 | 0.1662 | n/a |
| Logistic regression | 193 | 68 | 0.3324 | 0.1393 |
| Extra Trees | 293 | 45 | 0.4526 | 0.1167 |

![Selective-evaluation replay](figures/selective_evaluation.png)

On this replay, the learned models do not improve on the historical
baseline. The policies ultimately make the same exhaustive decisions; the
experiment evaluates check ordering only. Average precision and Brier
scores are based on correlated controls and are not independently calibrated.
No ML model is integrated into the decision engine.

### 7.2 Personalized interaction model

A later fixed-parameter logistic model added interactions and used the same
group/time exclusions, with a historical-frequency fallback. On the
1,500-token, 18 November cohort it used 195 checks, found 68 regressions
within two checks, and had AP 0.3424 / Brier 0.1420; the historical baseline
used 193 checks, AP 0.4760 / Brier 0.1119. Across 78 blocks the ordering
varied within 40; 21 blocks used fallback. This establishes that the ranking
can be personalized, not that it is more accurate or useful. The groups
overlap across blocks and calibration is not independent.

### 7.3 Independent R2-Bench task replay

On 128 paired tasks at the preregistered judge threshold, the reference had
8 successes and the candidate had 6. Seven reference successes were lost,
giving a negative-flip rate of 7/8 = 87.5%. The candidate failed the
predefined 5% maximum and no-lower-success requirement. The small,
contiguous sample and low reference-success count preclude generalization.
No task text or raw model response is included, and task energy is unknown.

The ML findings are negative in an important respect: neither the broader
panel nor the learned check ordering establishes reliable prediction of
unmeasured application behavior. The exact deterministic engine remains the
appropriate default.

## 8. Sustainability of the CogniBudget system

Decision-making runs locally and makes zero mandatory LLM API calls. This
avoids external model inference as a product dependency; it does **not** mean
the software consumes zero energy. The energy and carbon footprint of the
development machine and public CI were not measured.

The archived loader/decision microbenchmark reported load time changing from
5.58 s to 1.63 s and median decision time from 3.11 ms to 2.80 ms. Final
RSS rose from 154.9 MB to 168.5 MB, while peak RSS was similar (315.8 MB vs
315.5 MB). These are single-run measurements on one machine; ambient load
and OS cache can affect them. A later 78-call instrumented replay recorded
6.641 s wall time, 5.703 s CPU time, and 276.6 MB maximum observed RSS,
including baseline fitting. No local electricity use, water, emissions,
monetary cost, or lifecycle break-even point was measured.

Potential net benefit must account for the advisor, customer checks,
migration, and ongoing operation. The project makes no net-energy-saving or
payback claim.

## 9. Limitations and threats to validity

1. **Estimated impacts:** energy, carbon, and water are model outputs from
   the supplied catalog, not measurements of a user's live workload.
2. **Benchmark transfer:** aggregate scores are not application success
   rates; small score differences may not be meaningful for a customer.
3. **Incomplete capabilities:** missing values cause abstention or
   cohort-exclusion. The coverage change also changes the population unless
   the constant-cohort sensitivity is used.
4. **Low strict coverage:** S13 dominance changes only 4 of 37 configurations
   in the constant population.
5. **Hidden regression:** observing more capabilities does not guarantee
   safety on unmeasured capabilities; LOCO does not show that it does.
6. **Dependence:** pairs share configurations, families, dates, and benchmark
   values. They are not independent statistical observations.
7. **Latency and energy:** latency contributes to the energy estimate; they
   are not independent dimensions.
8. **Service identity:** identical benchmark scores do not prove identical
   model weights, serving stack, or responses across hosts.
9. **External task validation:** R2-Bench results use only 128 tasks, eight
   reference successes, and an external judge; task-level energy is absent.
10. **Operational constraints:** price, contracts, reliability, data
    residency, safety, multimodality, and migration costs are not fully
    represented in the catalog.
11. **Customer evidence:** no customer interviews, adoption, willingness to
    pay, or production migration outcomes have been established.
12. **Environmental trade-offs:** lower energy may coincide with higher
    carbon or water; each metric must be evaluated separately.

## 10. Future work

The next evidence-gathering steps are bounded and do not change the current
decision engine:

- Validate workload profiles against customer-owned task sets, with explicit
  capability thresholds and a fixed, held-out evaluation plan.
- Measure the advisor's electricity use and operational costs before making
  any net-sustainability or break-even claim.
- Revisit external datasets only when exact model/version matching, task
  provenance, and redistribution terms are established.
- Evaluate hidden-capability prediction at equal coverage and under
  family/time-separated tests; keep simple baselines and negative results.
- Treat context, price, service reliability, privacy, and regulatory
  constraints as explicit product requirements when evidence is available.

## 11. Conclusion

CogniBudget operationalizes a cautious migration decision: describe required
capabilities, compare like-for-like catalog entries, reject known
regressions, abstain on missing evidence, and keep environmental dimensions
separate. Reproduced results show that apparent dominance is sensitive to
which capabilities are measured and that broader panels do not solve the
hidden-capability problem. The equal-workload comparison also shows that a
less constrained baseline can save more estimated energy.

Machine learning did not demonstrate a dependable advantage over a simple
historical ordering baseline, and independent task replay rejected the
studied migration. The shipped product therefore keeps exact, explainable
rules; it treats its recommendations as hypotheses for customer-specific
validation, not guarantees.

## Reproduction and artifacts

The official CSV is intentionally not included. With a separately obtained
authorized copy, reproduce the core audit from the repository root:

```powershell
python experiments\reproduce_audit.py data\raw\master_environmental_dataset.csv --out outputs\audit
```

The resulting `summary.json` and CSV tables include the cleaning trace,
constant-population sensitivity, workload baselines, LOCO, temporal
stability, and carbon/energy inversions. The bounded ML and profile code is
in [`experiments/`](../experiments/). The ML/profile values in this report
come from the final archived validation records; no new model training or
research experiment was run for this publication task.

To regenerate the report figures and PDF from the audit output:

```powershell
python -m pip install matplotlib reportlab
python docs\build_report.py --audit-dir outputs\audit
```

The PDF builder formats this Markdown and creates charts from the audit CSVs
and the selective-evaluation table above; it does not train a model or
recompute an experiment.

The videos use locally generated French narration (Microsoft Hortense
Desktop), English burned-in subtitles, and real application captures. They
contain no music or stock footage. The report's figures are generated from
the audit result tables or documented validation aggregates; no third-party
charts, task text, or raw benchmark rows are reproduced.

## References

1. **MindShift 3.0 organizers.** *Cahier des charges: Vers une intelligence
   durable* (2026), official dataset description and variable appendix.
   [Organizer folder](https://drive.google.com/drive/folders/1yGnxNMN06pxZGgIQu22h3X6-oS3PShjI).
   [French brief](https://drive.google.com/file/d/1vDvJrQV82L1mIJcj5fTspcI4dAiG7s78/view).
2. **Jegham et al.** *How Hungry is AI?* (2025), arXiv:2505.09598.
   [arXiv](https://arxiv.org/abs/2505.09598). Consulted as related
   environmental-estimation methodology; the CSV's exact provenance is not
   established.
3. **LLMRouterBench.** Dataset card and repository:
   [Hugging Face](https://huggingface.co/datasets/NPULH/LLMRouterBench),
   [GitHub](https://github.com/ynulihao/LLMRouterBench). The inspected
   revision was `b95870f9e60c589e82f7972c91ffa8de9ca89f85`; card/file
   declared MIT, but constituent benchmark rights require separate review.
4. **R2-Bench.** Dataset card:
   [Hugging Face](https://huggingface.co/datasets/JiaqiXue/R2-Bench).
   Inspected revision `1b6234647a21705da4c220f339e44fbe72c69bb2`; card
   declared MIT. No raw tasks are redistributed.
5. **RouterBench.** Dataset card:
   [Hugging Face](https://huggingface.co/datasets/withmartian/routerbench).
   No license was declared in the inspected card; pickle payloads were not
   deserialized and the source was not used for results.
6. **RouterArena.** Dataset card:
   [Hugging Face](https://huggingface.co/datasets/RouteWorks/RouterArena).
   No license was declared in the inspected card; the source was not used
   for results.
7. **OptimalThinkingBench.** Dataset card:
   [Hugging Face](https://huggingface.co/datasets/facebook/optimal_thinking_bench).
   Inspected license file stated CC BY-NC 4.0; the source was not used for
   results.
8. **RouteLLM.** LMSYS, routing research and implementation.
   [GitHub](https://github.com/lm-sys/RouteLLM). No comparative benchmark
   was run.
9. **EcoLogits.** Environmental impact estimation framework.
   [Project site](https://ecologits.ai/). No comparative benchmark was run.
10. **CogniBudget AI source and reproduction code.**
    [Repository](https://github.com/aminajarraya284/CogniBudget-AI);
    [audit implementation](../cognibudget/audit.py);
    [audit reproduction entry point](../experiments/reproduce_audit.py).

---

**Data statement:** The official CSV and external benchmark records are not
distributed with this report. Aggregate findings and team-produced media are
published under the team's explicit release authorization. The MIT project
license applies to code only and does not license third-party data. The report
and videos remain team-authored deliverables. The team confirms that the
Microsoft Hortense Desktop narration output is cleared for public release.
Third-party benchmark names are identified above; no third-party media or
task-record text is reproduced.
