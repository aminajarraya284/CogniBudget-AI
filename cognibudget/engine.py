"""Deterministic, conservative migration decisions on the official audit data."""
from __future__ import annotations

import math
import re
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
from cognibudget.audit import BENCHMARKS, BENCHMARK_SETS, KEY, load

PROFILES = {
    "Support client": ["instructions", "longctx", "factual", "nonhallu"],
    "Programmation": ["code", "scicode", "terminal", "instructions"],
    "Recherche": ["science", "physics", "hle", "math"],
    "Agent outillé": ["tools", "terminal", "instructions"],
    "Général": BENCHMARK_SETS["S13"],
}

EXTRA = ["ContextWindow", "MedianTokens/s"] + [
    f"{stat} {scenario} {metric}" for stat in ("Mean", "Std")
    for scenario in ("Min", "Max", "Combined")
    for metric in ("Energy (Wh)", "Carbon (gCO2e)", "Water (Site & Source, mL)")
]


def load_data(path: str | Path):
    """Keep scores, identities and scenario estimates from the same cleaned rows."""
    data, report = load(str(path), EXTRA)
    keep = ["date", "Query Length", *KEY, "Company", "key", "family", *BENCHMARKS,
            "energy", "carbon", "water", "latency", "iq", *EXTRA]
    return data[[col for col in keep if col in data]], report


def context_tokens(value):
    if pd.isna(value):
        return None
    match = re.fullmatch(r"\s*([\d,.]+)\s*([km]?)\s*", str(value), re.I)
    if not match:
        return None
    return float(match.group(1).replace(",", "")) * {"": 1, "k": 1000, "m": 1000000}[match.group(2).lower()]


def total_seconds(row, length):
    try:
        tps = float(str(row.get("MedianTokens/s", "")).replace(",", ""))
        ttft = float(row["latency"])
        if not math.isfinite(tps) or tps <= 0 or not math.isfinite(ttft) or ttft < 0:
            return None
        return ttft + length / tps
    except (TypeError, ValueError):
        return None


def compare(reference, candidate, required, tolerance=0.0, min_context=0,
            latency_mode="none", protect_carbon=False, protect_water=False, thresholds=None):
    """Known violations reject; missing mandatory evidence abstains, never recommend."""
    if not required or tolerance < 0 or min_context < 0:
        raise ValueError("At least one required capability and nonnegative constraints are required")
    thresholds = thresholds or {}
    violations, unknowns, details = [], [], []
    for name in required:
        if name not in BENCHMARKS:
            raise ValueError(f"Unknown capability: {name}")
        a, b = reference.get(name), candidate.get(name)
        if pd.isna(a) or pd.isna(b):
            unknowns.append(name)
            below_floor = pd.notna(b) and name in thresholds and float(b) < float(thresholds[name])
            if below_floor:
                violations.append(name)
            details.append({"capacité": name, "référence": a, "candidate": b, "delta": None, "statut": "échec" if below_floor else "inconnu"})
            continue
        delta = float(b) - float(a)
        floor = max(float(a) - tolerance, float(thresholds.get(name, float('-inf'))))
        status = "échec" if float(b) < floor else "conforme"
        if status == "échec":
            violations.append(name)
        details.append({"capacité": name, "référence": float(a), "candidate": float(b), "delta": delta, "statut": status})
    if min_context:
        context = context_tokens(candidate.get("ContextWindow"))
        if context is None:
            unknowns.append("fenêtre de contexte")
        elif context < min_context:
            violations.append("fenêtre de contexte")
    for name, enabled in (("carbon", protect_carbon), ("water", protect_water)):
        if enabled:
            a, b = reference.get(name), candidate.get(name)
            if pd.isna(a) or pd.isna(b):
                unknowns.append(name)
            elif b > a:
                violations.append(name)
    if latency_mode != "none":
        if latency_mode == "ttft":
            a, b = reference.get("latency"), candidate.get("latency")
        elif latency_mode == "total":
            a = total_seconds(reference, int(reference["Query Length"]))
            b = total_seconds(candidate, int(candidate["Query Length"]))
        else:
            raise ValueError("Unknown latency mode")
        if a is None or b is None or pd.isna(a) or pd.isna(b):
            unknowns.append("latence")
        elif b > a:
            violations.append("latence")
    if pd.isna(reference.get("energy")) or pd.isna(candidate.get("energy")):
        unknowns.append("énergie")
    elif candidate["energy"] >= reference["energy"]:
        violations.append("énergie non réduite")
    verdict = "REJECT" if violations else "EVALUATE" if unknowns else "RECOMMEND"
    return {"verdict": verdict, "violations": violations, "unknowns": unknowns, "details": details}


def alternatives(snapshot, ref_index, required, **constraints):
    ref = snapshot.loc[ref_index]
    results = []
    for idx, candidate in snapshot.iterrows():
        if idx == ref_index:
            continue
        result = compare(ref, candidate, required, **constraints)
        result.update(index=idx, energy=float(candidate["energy"]), model=candidate["Model"], key=candidate["key"])
        results.append(result)
    return sorted(results, key=lambda x: ({"RECOMMEND": 0, "EVALUATE": 1, "REJECT": 2}[x["verdict"]], x["energy"]))


def projection(reference, candidate, requests):
    if requests < 0:
        raise ValueError("Volume must be nonnegative")
    # Wh→kWh, g→kg, mL→L. Negative savings identify impact shifts.
    return {name: (float(reference[col]) - float(candidate[col])) * requests / divisor
            if pd.notna(reference.get(col)) and pd.notna(candidate.get(col)) else None
            for name, col, divisor in (("énergie kWh", "energy", 1000), ("carbone kgCO2e", "carbon", 1000), ("eau L", "water", 1000))}
