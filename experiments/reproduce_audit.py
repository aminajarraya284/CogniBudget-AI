"""
Produit l'ensemble des resultats de l'audit CogniBudget.

    python experiments/reproduce_audit.py data/raw/master_environmental_dataset.csv --out outputs

Ecrit dans --out : les tables CSV demandees, la matrice de robustesse,
l'analyse de stabilite, la detection de rupture et summary.json.
Le CSV source est lu en lecture seule.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cognibudget import audit as cb

REF_LENGTH = 1500
REF_SET = cb.REFERENCE_SET          # "S5"
REF_TOL = 0.0
REF_AXES = ["latency"]              # energie stricte + latence non degradee


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("csv")
    ap.add_argument("--out", default="outputs")
    ap.add_argument("--snapshots", type=int, default=120)
    args = ap.parse_args()

    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)
    df, rep = cb.load(args.csv)
    summary: dict = {"cleaning": rep.to_dict()}

    last = df["date"].max()
    summary["reference_point"] = {
        "snapshot": str(last.date()), "output_tokens": REF_LENGTH,
        "benchmark_set": REF_SET, "benchmarks": cb.BENCHMARK_SETS[REF_SET],
        "capability_tolerance_points": REF_TOL,
        "resource_axes": ["energy (strict)"] + REF_AXES,
    }

    # ---- couverture et biais d'exclusion -------------------------------
    cov = cb.coverage_report(df, last, REF_LENGTH)
    cov.to_csv(out / "benchmark_coverage.csv", index=False)

    # ---- point de reference : dominance --------------------------------
    q5 = cb.BENCHMARK_SETS[REF_SET]
    s = cb.snapshot(df, last, REF_LENGTH, q5)
    dom = cb.dominated_table(s, q5, REF_TOL, REF_AXES)
    dom.to_csv(out / "dominated_configurations.csv", index=False)
    summary["dominance_reference"] = cb.dominance_summary(s, q5, REF_TOL, REF_AXES)

    # ---- point de reference : transitions ------------------------------
    tr = cb.transitions_table(s, q5, margin=0.0)
    tr.to_csv(out / "transitions_all.csv", index=False)
    tr[tr.has_regression].to_csv(out / "transitions_with_regression.csv", index=False)
    tr[tr.regression_and_energy_increase].to_csv(
        out / "transitions_regression_and_energy_increase.csv", index=False)
    summary["transitions_reference"] = cb.transitions_summary(tr)

    # ---- robustesse : longueur x ensemble x tolerance x axes -----------
    rob = []
    for length in sorted(df["Query Length"].dropna().unique()):
        dl = cb.last_snapshot_for_length(df, int(length))
        for set_name, qcols in cb.BENCHMARK_SETS.items():
            sx = cb.snapshot(df, dl, int(length), qcols)
            if len(sx) < 3:
                rob.append({"output_tokens": int(length), "benchmark_set": set_name,
                            "n_benchmarks": len(qcols), "n_configs": len(sx),
                            "snapshot": str(pd.Timestamp(dl).date()),
                            "note": "trop peu de configurations"})
                continue
            for tol in (0.0, 1.0, 2.0, 5.0):
                for ax_name, ax in cb.AXIS_PRESETS.items():
                    r = cb.dominance_summary(sx, qcols, tol, ax)
                    r.update({"output_tokens": int(length), "benchmark_set": set_name,
                              "n_benchmarks": len(qcols), "tolerance_points": tol,
                              "resource_axes": ax_name,
                              "snapshot": str(pd.Timestamp(dl).date())})
                    rob.append(r)
    rob = pd.DataFrame(rob)
    rob.to_csv(out / "robustness_dominance.csv", index=False)

    # ---- robustesse : transitions --------------------------------------
    rt = []
    for length in sorted(df["Query Length"].dropna().unique()):
        dl = cb.last_snapshot_for_length(df, int(length))
        for set_name, qcols in cb.BENCHMARK_SETS.items():
            sx = cb.snapshot(df, dl, int(length), qcols)
            if len(sx) < 3:
                continue
            for margin in (0.0, 1.0, 2.0, 5.0):
                t = cb.transitions_table(sx, qcols, margin)
                r = cb.transitions_summary(t)
                r.update({"output_tokens": int(length), "benchmark_set": set_name,
                          "n_benchmarks": len(qcols), "regression_margin_points": margin,
                          "snapshot": str(pd.Timestamp(dl).date())})
                rt.append(r)
    rt = pd.DataFrame(rt)
    rt.to_csv(out / "robustness_transitions.csv", index=False)

    # ---- population constante et angles morts --------------------------
    scp = cb.sensitivity_constant_population(df, last, REF_LENGTH, REF_TOL, REF_AXES)
    scp.to_csv(out / "constant_population_sensitivity.csv", index=False)
    summary["constant_population_sensitivity"] = scp.to_dict("records")

    bb, rel, bs = cb.blind_spots(df, "S5", "S13", last, REF_LENGTH, REF_TOL, REF_AXES)
    bb.to_csv(out / "blind_spots_by_benchmark.csv", index=False)
    rel.to_csv(out / "dominance_relations_S5_vs_S13.csv", index=False)
    summary["blind_spots"] = bs
    summary["blind_spots_by_benchmark"] = bb.to_dict("records")

    bl = cb.baseline_comparison(df, last, REF_LENGTH, "S5", "S13", REF_AXES)
    bl.to_csv(out / "baseline_comparison.csv", index=False)
    summary["baseline_comparison"] = bl.to_dict("records")
    summary["unjustified_savings"] = cb.unjustified_savings(df, last, REF_LENGTH, "S5", "S13", REF_AXES)

    wl = cb.workload_comparison(df, last, REF_LENGTH, "S5", "S13")
    wl.to_csv(out / "workload_comparison.csv", index=False)
    summary["workload_comparison"] = wl.to_dict("records")

    loo = cb.leave_one_capability_out(df, last, REF_LENGTH, "S5", "S13")
    loo.to_csv(out / "leave_one_capability_out.csv", index=False)
    summary["leave_one_capability_out"] = loo.to_dict("records")

    inv, inv_sum = cb.carbon_energy_inversions(df, last, REF_LENGTH)
    inv.to_csv(out / "carbon_energy_inversions.csv", index=False)
    summary["carbon_energy_inversions"] = inv_sum

    # ---- stabilite temporelle ------------------------------------------
    st, st_sum = cb.stability(df, q5, REF_LENGTH, args.snapshots, REF_TOL, REF_AXES)
    st.to_csv(out / "stability_last_snapshots.csv", index=False)
    summary["stability"] = st_sum

    # ---- rupture methodologique ----------------------------------------
    br = cb.detect_breaks(df, list(cb.BENCHMARKS), REF_LENGTH, include_index=True)
    br.to_csv(out / "methodology_breaks.csv", index=False)
    ep = cb.detect_transient_episodes(df, None, REF_LENGTH)
    ep.to_csv(out / "transient_episodes.csv", index=False)
    summary["transient_episodes"] = {
        "n_episodes": len(ep),
        "n_models_affected": int(ep["model"].nunique()) if len(ep) else 0,
        "examples": ep.head(6).to_dict("records") if len(ep) else [],
    }
    summary["methodology_breaks"] = {
        "n_transitions_compared": len(br),
        "n_flagged": int(br["flagged_as_break"].sum()) if len(br) else 0,
        "top_dates": br.head(8)[["date", "changed_share", "n_pairs_changed",
                                 "n_pairs_compared"]].to_dict("records") if len(br) else [],
    }

    with open(out / "summary.json", "w", encoding="utf-8") as fh:
        json.dump(summary, fh, indent=2, ensure_ascii=False, default=str)
    print(json.dumps(summary, indent=2, ensure_ascii=False, default=str))


if __name__ == "__main__":
    main()
