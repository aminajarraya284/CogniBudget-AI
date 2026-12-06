"""
CogniBudget — Audit de dominance et de regression de capacite.

Bibliotheque reproductible pour l'analyse du jeu de donnees officiel
MindShift 3.0 (master_environmental_dataset.csv).

Deux objets d'etude :
  1. DOMINANCE : une configuration est-elle dominee par une autre, c'est-a-dire
     existe-t-il une configuration au moins aussi bonne sur toutes les capacites
     retenues, pas plus lente, et strictement moins energivore ?
  2. TRANSITION : lorsqu'on passe a une configuration d'indice d'intelligence
     global superieur, perd-on une capacite specialisee (regression de capacite
     mesuree par benchmark) et paie-t-on davantage d'energie ?

Aucune hypothese probabiliste, aucun parametre libre non documente.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

import numpy as np
import pandas as pd

# --------------------------------------------------------------------------
# 1. Colonnes
# --------------------------------------------------------------------------

#: Cle d'identification d'une configuration (cf. METHODOLOGY.md §2).
KEY = ["Model", "API ID", "Host", "Hardware"]

#: Capacites (benchmarks) retenues, nom court -> nom de colonne du CSV.
#: La couverture est recalculee pour chaque cohorte.
BENCHMARKS = {
    "code":         "LiveCodeBench (Coding)",
    "science":      "GPQA Diamond (Scientific Reasoning)",
    "instructions": "IFBench (Instruction Following)",
    "math":         "AIME 2025 (Competition Math)",
    "longctx":      "AA-LCR (Long Context Reasoning)",
    "hle":          "Humanity's Last Exam (Reasoning & Knowledge)",
    "physics":      "CritPt (Physics Reasoning)",
    "visual":       "MMMU-Pro (Visual Reasoning)",
    "scicode":      "SciCode (Coding)",
    "terminal":     "Terminal-Bench Hard (Agentic Coding & Terminal Use)",
    "tools":        "τ²-Bench Telecom (Agentic Tool Use)",
    "agents":       "APEX-Agents-AA",
    "gdpval":       "GDPval-AA",
    "factual":      "AA-OmniscienceAccuracy",
    "nonhallu":     "AA-OmniscienceNon-HallucinationRate",
}

#: Marqueurs de valeur manquante presents dans le CSV officiel.
#: ATTENTION : le fichier code l'absence par la chaine "--", que pandas lit
#: comme du texte present. Un `notna()` naif surestime donc fortement la
#: couverture. Voir METHODOLOGY.md §4.
MISSING_MARKERS = {"--", "-", "", "nan", "NaN", "None", "N/A", "NA"}

#: Ensembles de capacites, du plus etroit au plus large (test de robustesse).
#: Le profil personnalise peut egalement demander les capacites hors panel.
BENCHMARK_SETS = {
    "S2":  ["code", "science"],
    "S5":  ["code", "science", "instructions", "math", "longctx"],
    "S10": ["code", "science", "instructions", "math", "longctx",
            "hle", "physics", "scicode", "terminal", "tools"],
    "S13": ["code", "science", "instructions", "math", "longctx",
            "hle", "physics", "scicode", "terminal", "tools",
            "factual", "nonhallu", "gdpval"],
}

#: Jeu de reference pour les chiffres publies.
REFERENCE_SET = "S5"

RESOURCES = {
    "energy":  "Mean Combined Energy (Wh)",
    "carbon":  "Mean Combined Carbon (gCO2e)",
    "water":   "Mean Combined Water (Site & Source, mL)",
    "latency": "First AnswerToken (s)",   # inclut la phase de raisonnement
    "mwh_1b":  "Energy Consumption of 1 Billion Prompts (MWh)",
    "co2_1b":  "Carbon Emissions of 1 Billion Prompts (TonsCO2e)",
}

INDEX_COL = "Artificial Analysis Intelligence Index"

#: Axes de ressources ou la configuration dominante doit etre "pas pire".
AXIS_PRESETS = {
    "energy":            [],
    "energy+latency":    ["latency"],
    "energy+lat+c+w":    ["latency", "carbon", "water"],
}


# --------------------------------------------------------------------------
# 2. Chargement et nettoyage
# --------------------------------------------------------------------------

@dataclass
class LoadReport:
    """Trace du nettoyage, pour la reproductibilite."""
    rows_raw: int = 0
    rows_bad_date: int = 0
    rows_ambiguous_key: int = 0
    groups_ambiguous: int = 0
    rows_bad_energy: int = 0
    rows_bad_latency: int = 0
    rows_final: int = 0
    notes: list = field(default_factory=list)

    def to_dict(self):
        return {k: v for k, v in self.__dict__.items()}


def resolve_columns(available) -> dict:
    """Associe chaque nom court au nom de colonne reellement present.

    Certains en-tetes du CSV contiennent des glyphes unicode particuliers
    (par exemple un tau mathematique). On apparie sur une forme normalisee :
    minuscules, caracteres non alphanumeriques retires.
    """
    def norm(x):
        return re.sub(r"[^a-z0-9]", "", str(x).lower())
    index = {norm(c): c for c in available}
    resolved, missing = {}, []
    for short, col in BENCHMARKS.items():
        hit = index.get(norm(col))
        if hit is None:
            cands = [c for k, c in index.items() if norm(col)[-20:] in k]
            hit = cands[0] if cands else None
        if hit is None:
            missing.append((short, col))
        else:
            resolved[short] = hit
    if missing:
        raise KeyError(f"colonnes de benchmark introuvables : {missing}")
    return resolved


def _pct_to_float(s: pd.Series) -> pd.Series:
    """'85%' -> 85.0 ; '--' -> NaN. Aucune imputation.

    Les marqueurs de MISSING_MARKERS sont explicitement convertis en NaN
    AVANT la conversion numerique, afin que la couverture reelle soit
    mesurable et non surestimee.
    """
    # Les scores se repetent : convertir chaque representation une seule fois.
    codes, values = pd.factorize(s)
    parsed = pd.to_numeric(pd.Series(values).astype(str).str.strip().str.rstrip("%"),
                           errors="coerce").to_numpy(dtype=float)
    return pd.Series(np.append(parsed, np.nan)[codes], index=s.index)


def load(path: str, extra_columns=()) -> tuple[pd.DataFrame, LoadReport]:
    """Charge et nettoie le CSV officiel selon les regles de METHODOLOGY.md §3.

    Le fichier d'origine n'est jamais modifie.
    """
    rep = LoadReport()
    header = pd.read_csv(path, nrows=0).columns
    bench_cols = resolve_columns(header)
    usecols = (["SnapshotDate", "Company", "Query Length", INDEX_COL]
               + KEY + list(bench_cols.values()) + list(RESOURCES.values()))
    usecols = list(dict.fromkeys(usecols + [c for c in extra_columns if c in header]))
    df = pd.read_csv(path, usecols=usecols, low_memory=False)
    rep.rows_raw = len(df)

    # R1 — dates : format americain MM/DD/YYYY.
    df["date"] = pd.to_datetime(df["SnapshotDate"], format="%m/%d/%Y", errors="coerce")
    rep.rows_bad_date = int(df["date"].isna().sum())
    df = df[df["date"].notna()]

    # R2 — conversions numeriques, sans imputation.
    for short, col in bench_cols.items():
        df[short] = _pct_to_float(df[col])
    for short, col in RESOURCES.items():
        df[short] = pd.to_numeric(df[col], errors="coerce")
    df["iq"] = _pct_to_float(df[INDEX_COL])
    df["Query Length"] = pd.to_numeric(df["Query Length"], errors="coerce")

    # R3 — cles ambigues : plusieurs lignes pour un meme
    # (date, Model, API ID, Host, Hardware, Query Length) avec des energies
    # potentiellement differentes : on exclut le groupe entier.
    gcols = ["date"] + KEY + ["Query Length"]
    dup = df.duplicated(gcols, keep=False)
    rep.rows_ambiguous_key = int(dup.sum())
    rep.groups_ambiguous = int(df[dup].groupby(gcols, dropna=False).ngroups)
    df = df[~dup]

    # R4 — energie exploitable : presente et strictement positive.
    bad_e = df["energy"].isna() | (df["energy"] <= 0)
    rep.rows_bad_energy = int(bad_e.sum())
    df = df[~bad_e]

    # R5 — latence presente (axe de dominance optionnel).
    rep.rows_bad_latency = int(df["latency"].isna().sum())

    df = df.copy()
    df["key"] = df[KEY[0]].astype(str).fillna("nan")
    for col in KEY[1:]:
        df["key"] = df["key"].str.cat(df[col].astype(str), sep=" | ", na_rep="nan")
    df["family"] = df["Model"].map({name: model_family(name) for name in df["Model"].unique()})
    rep.rows_final = len(df)
    rep.notes.append("Aucune valeur manquante de benchmark n'est imputee.")
    rep.notes.append("Le fichier source est lu en lecture seule.")
    return df, rep


_FAMILY_STRIP = re.compile(
    r"\s*\((high|low|medium|minimal|reasoning|thinking|standard|fast|vision|"
    r"ai studio|vertex|azure|aws|deepseek|nov|preview|exp|\d+k)\b[^)]*\)|"
    r"\s*\[[^\]]*\]|"
    r"\s+(standard|latency optimized|fast|thinking|reasoning|exp|vision)\b.*$",
    re.I,
)


def model_family(name: str) -> str:
    """Famille de modeles : nom de base, variantes et hebergements retires.

    'GPT-5 (high)' -> 'GPT-5' ; 'Llama 3.1 405B Standard' -> 'Llama 3.1 405B'
    'Gemini 2.5 Pro (AI Studio)' -> 'Gemini 2.5 Pro'
    Regle heuristique, documentee et verifiable ; utilisee uniquement pour
    distinguer transitions intra-famille et inter-familles.
    """
    s = str(name)
    prev = None
    while prev != s:
        prev = s
        s = _FAMILY_STRIP.sub("", s).strip()
    return s or str(name)


def last_snapshot_for_length(df: pd.DataFrame, length: int):
    """Dernier instantane ou cette longueur de sortie est observee.

    La derniere date disponible peut varier selon la longueur.
    """
    d = df.loc[df["Query Length"] == length, "date"]
    return d.max() if len(d) else None


def snapshot(df: pd.DataFrame, date=None, length: int = 1500,
             qcols: list[str] | None = None,
             require_latency: bool = True) -> pd.DataFrame:
    """Extrait un instantane : une ligne par configuration.

    Les configurations dont une capacite retenue est manquante sont exclues
    (pas d'imputation). Le nombre d'exclusions est traçable via
    `coverage_report`.
    """
    d = df[df["Query Length"] == length]
    d = d[d["date"] == (pd.Timestamp(date) if date is not None else d["date"].max())]  # noqa: E501
    d = d.drop_duplicates("key")
    if qcols:
        d = d.dropna(subset=qcols)
    if require_latency:
        d = d.dropna(subset=["latency"])
    return d.reset_index(drop=True)


def coverage_report(df: pd.DataFrame, date=None, length: int = 1500) -> pd.DataFrame:
    """Couverture de chaque capacite sur un instantane, et biais d'exclusion."""
    d = snapshot(df, date, length, qcols=None, require_latency=False)
    rows = []
    for short in BENCHMARKS:
        ok = d[short].notna()
        rows.append({
            "benchmark": short,
            "column": BENCHMARKS[short],
            "n_present": int(ok.sum()),
            "n_total": len(d),
            "coverage_pct": round(100 * ok.mean(), 1) if len(d) else 0.0,
            "mean_energy_present": round(d.loc[ok, "energy"].mean(), 3) if ok.any() else None,
            "mean_energy_missing": round(d.loc[~ok, "energy"].mean(), 3) if (~ok).any() else None,
        })
    rows.append({
        "benchmark": "iq (indice global)", "column": INDEX_COL,
        "n_present": int(d["iq"].notna().sum()), "n_total": len(d),
        "coverage_pct": round(100 * d["iq"].notna().mean(), 1) if len(d) else 0.0,
        "mean_energy_present": round(d.loc[d["iq"].notna(), "energy"].mean(), 3),
        "mean_energy_missing": round(d.loc[d["iq"].isna(), "energy"].mean(), 3)
                                if d["iq"].isna().any() else None,
    })
    return pd.DataFrame(rows)


# --------------------------------------------------------------------------
# 3. Dominance
# --------------------------------------------------------------------------

def dominance_matrix(s: pd.DataFrame, qcols: list[str], tol: float = 0.0,
                     leq_axes: list[str] | None = None) -> np.ndarray:
    """mask[i, j] = True si la configuration j domine la configuration i.

    j domine i si et seulement si :
      (a) pour toute capacite k retenue : score_j(k) >= score_i(k) - tol
      (b) pour tout axe de ressource dans `leq_axes` : valeur_j <= valeur_i
      (c) energie_j < energie_i  (strict)

    `tol` est la tolerance de capacite en points de benchmark. tol = 0 donne
    la dominance stricte. tol > 0 autorise une perte d'au plus `tol` points
    sur une capacite : la relation est alors plus permissive.
    """
    leq_axes = leq_axes or []
    S = s[qcols].to_numpy(dtype=float)                      # (n, k)
    E = s["energy"].to_numpy(dtype=float)                   # (n,)
    # [i, j, k] : score_j(k) >= score_i(k) - tol
    qok = (S[None, :, :] >= S[:, None, :] - tol).all(axis=2)
    mask = qok & (E[None, :] < E[:, None])
    for ax in leq_axes:
        V = s[ax].to_numpy(dtype=float)
        mask &= (V[None, :] <= V[:, None])
    np.fill_diagonal(mask, False)
    return mask


def dominated_table(s: pd.DataFrame, qcols: list[str], tol: float = 0.0,
                    leq_axes: list[str] | None = None) -> pd.DataFrame:
    """Une ligne par configuration dominee, avec sa meilleure alternative.

    L'alternative retenue est celle d'energie minimale parmi les dominantes.
    economie_pct = 100 * (1 - energie_alternative / energie_configuration).
    """
    mask = dominance_matrix(s, qcols, tol, leq_axes)
    E = s["energy"].to_numpy(dtype=float)
    rows = []
    for i in np.where(mask.any(axis=1))[0]:
        cand = np.where(mask[i])[0]
        j = cand[np.argmin(E[cand])]
        a, b = s.iloc[i], s.iloc[j]
        row = {
            "config": a["Model"], "config_key": a["key"], "config_family": a["family"],
            "config_host": a["Host"], "config_energy_wh": a["energy"],
            "config_latency_s": a["latency"],
            "alternative": b["Model"], "alternative_key": b["key"],
            "alternative_family": b["family"], "alternative_host": b["Host"],
            "alternative_energy_wh": b["energy"], "alternative_latency_s": b["latency"],
            "n_dominators": int(len(cand)),
            "saving_pct": 100.0 * (1.0 - b["energy"] / a["energy"]),
            "same_family": a["family"] == b["family"],
            "same_company": a.get("Company") == b.get("Company"),
            "mwh_saved_per_1b_prompts": a["mwh_1b"] - b["mwh_1b"],
            "tco2e_saved_per_1b_prompts": a["co2_1b"] - b["co2_1b"],
        }
        for q in qcols:
            row[f"delta_{q}"] = b[q] - a[q]
        rows.append(row)
    cols = (["config", "config_key", "config_family", "config_host", "config_energy_wh",
             "config_latency_s", "alternative", "alternative_key", "alternative_family",
             "alternative_host", "alternative_energy_wh", "alternative_latency_s",
             "n_dominators", "saving_pct", "same_family", "same_company",
             "mwh_saved_per_1b_prompts", "tco2e_saved_per_1b_prompts"]
            + [f"delta_{q}" for q in qcols])
    if not rows:                      # schema stable meme sans dominance
        return pd.DataFrame(columns=cols)
    return (pd.DataFrame(rows, columns=cols)
            .sort_values("saving_pct", ascending=False).reset_index(drop=True))


def dominance_summary(s: pd.DataFrame, qcols: list[str], tol: float = 0.0,
                      leq_axes: list[str] | None = None) -> dict:
    """Chiffres agreges : part dominee et economie medianne.

    L'economie medianne est la MEDIANE, sur les seules configurations dominees,
    de l'economie realisable en passant a l'alternative d'energie minimale.
    Ce n'est pas une economie moyenne sur le catalogue entier.
    """
    t = dominated_table(s, qcols, tol, leq_axes)
    n = len(s)
    return {
        "n_configs": n,
        "n_dominated": len(t),
        "dominated_pct": round(100 * len(t) / n, 1) if n else None,
        "median_saving_pct": round(float(t["saving_pct"].median()), 1) if len(t) else None,
        "mean_saving_pct": round(float(t["saving_pct"].mean()), 1) if len(t) else None,
        "max_saving_pct": round(float(t["saving_pct"].max()), 1) if len(t) else None,
    }


# --------------------------------------------------------------------------
# 4. Transitions (montees en gamme selon l'indice global)
# --------------------------------------------------------------------------

def transitions_table(s: pd.DataFrame, qcols: list[str],
                      margin: float = 0.0) -> pd.DataFrame:
    """Toutes les paires ordonnees (depart -> arrivee) avec iq_arrivee > iq_depart.

    Une capacite est comptee en regression si
        score_arrivee(k) < score_depart(k) - margin.
    `margin` est la marge de regression en points de benchmark : margin = 2
    signifie qu'une perte de 2 points ou moins n'est pas comptee.
    """
    d = s.dropna(subset=["iq"]).reset_index(drop=True)
    S = d[qcols].to_numpy(dtype=float)
    IQ = d["iq"].to_numpy(dtype=float)
    E = d["energy"].to_numpy(dtype=float)
    rows = []
    for i in range(len(d)):
        up = np.where(IQ > IQ[i])[0]
        for j in up:
            lost = [q for t, q in enumerate(qcols) if S[j, t] < S[i, t] - margin]
            gained = [q for t, q in enumerate(qcols) if S[j, t] > S[i, t] + margin]
            a, b = d.iloc[i], d.iloc[j]
            row = {
                "from_model": a["Model"], "to_model": b["Model"],
                "from_key": a["key"], "to_key": b["key"],
                "from_family": a["family"], "to_family": b["family"],
                "same_family": a["family"] == b["family"],
                "same_company": a.get("Company") == b.get("Company"),
                "iq_from": a["iq"], "iq_to": b["iq"], "iq_delta": b["iq"] - a["iq"],
                "energy_from_wh": a["energy"], "energy_to_wh": b["energy"],
                "energy_ratio": b["energy"] / a["energy"],
                "energy_increase": bool(b["energy"] > a["energy"]),
                "latency_from_s": a["latency"], "latency_to_s": b["latency"],
                "carbon_ratio": (b["carbon"] / a["carbon"]) if a["carbon"] else np.nan,
                "water_ratio": (b["water"] / a["water"]) if a["water"] else np.nan,
                "n_capabilities_lost": len(lost),
                "capabilities_lost": ";".join(lost),
                "n_capabilities_gained": len(gained),
                "has_regression": bool(lost),
                "regression_and_energy_increase": bool(lost) and bool(b["energy"] > a["energy"]),
            }
            for t, q in enumerate(qcols):
                row[f"delta_{q}"] = S[j, t] - S[i, t]
            rows.append(row)
    cols = (["from_model", "to_model", "from_key", "to_key", "from_family", "to_family",
             "same_family", "same_company", "iq_from", "iq_to", "iq_delta",
             "energy_from_wh", "energy_to_wh", "energy_ratio", "energy_increase",
             "latency_from_s", "latency_to_s", "carbon_ratio", "water_ratio",
             "n_capabilities_lost", "capabilities_lost", "n_capabilities_gained",
             "has_regression", "regression_and_energy_increase"]
            + [f"delta_{q}" for q in qcols])
    return pd.DataFrame(rows, columns=cols)


def transitions_summary(t: pd.DataFrame) -> dict:
    n = len(t)
    if not n:
        return {"n_transitions": 0}
    reg = t[t["has_regression"]]
    both = t[t["regression_and_energy_increase"]]
    return {
        "n_transitions": n,
        "n_with_regression": len(reg),
        "regression_pct": round(100 * len(reg) / n, 1),
        "n_regression_and_energy_increase": len(both),
        "regression_and_energy_pct": round(100 * len(both) / n, 1),
        "n_intra_family": int(t["same_family"].sum()),
        "regression_pct_intra_family": (round(100 * t[t["same_family"]]["has_regression"].mean(), 1)
                                        if t["same_family"].any() else None),
        "regression_pct_inter_family": (round(100 * t[~t["same_family"]]["has_regression"].mean(), 1)
                                        if (~t["same_family"]).any() else None),
        "median_energy_ratio_when_regression": (round(float(reg["energy_ratio"].median()), 2)
                                                if len(reg) else None),
    }


# --------------------------------------------------------------------------
# 5. Stabilite temporelle
# --------------------------------------------------------------------------

def stability(df: pd.DataFrame, qcols: list[str], length: int = 1500,
              n_snapshots: int = 120, tol: float = 0.0,
              leq_axes: list[str] | None = None,
              min_observations: int = 60) -> tuple[pd.DataFrame, dict]:
    """Part des instantanes ou chaque configuration est dominee.

    Porte sur les `n_snapshots` derniers instantanes afin de rester
    situe dans la fenetre historique retenue.
    """
    dates = sorted(df.loc[df["Query Length"] == length, "date"].unique())[-n_snapshots:]
    seen, dom = {}, {}
    for dt in dates:
        s = snapshot(df, dt, length, qcols)
        if len(s) < 2:
            continue
        mask = dominance_matrix(s, qcols, tol, leq_axes)
        for idx, k in enumerate(s["key"]):
            seen[k] = seen.get(k, 0) + 1
            dom[k] = dom.get(k, 0) + int(mask[idx].any())
    rows = [{"key": k, "n_snapshots_seen": seen[k], "n_snapshots_dominated": dom[k],
             "dominated_share": dom[k] / seen[k]}
            for k in seen if seen[k] >= min_observations]
    out = pd.DataFrame(rows).sort_values("dominated_share", ascending=False)
    if len(out):
        out["verdict"] = np.select(
            [out["dominated_share"] >= 0.9, out["dominated_share"] <= 0.0],
            ["dominee de maniere persistante", "jamais dominee"], "intermittente")
    summ = {
        "n_snapshots_used": len(dates),
        "date_min": str(pd.Timestamp(dates[0]).date()) if dates else None,
        "date_max": str(pd.Timestamp(dates[-1]).date()) if dates else None,
        "n_configs_tracked": len(out),
        "n_persistently_dominated": int((out["dominated_share"] >= 0.9).sum()) if len(out) else 0,
        "n_never_dominated": int((out["dominated_share"] <= 0).sum()) if len(out) else 0,
        "n_intermittent": int(((out["dominated_share"] > 0) & (out["dominated_share"] < 0.9)).sum()) if len(out) else 0,
    }
    return out, summ


# --------------------------------------------------------------------------
# 6. Detection de rupture methodologique
# --------------------------------------------------------------------------

def detect_breaks(df: pd.DataFrame, qcols: list[str] | None = None,
                  length: int = 1500, threshold: float = 0.05,
                  include_index: bool = True) -> pd.DataFrame:
    """Part des couples (configuration, capacite) dont le score change
    entre deux instantanes consecutifs.

    Un score de benchmark ne devrait pas bouger sans nouvelle evaluation.
    Une date ou une fraction elevee de couples change simultanement signale
    une re-evaluation ou un changement de barème, et non une evolution des
    modeles. Ces dates doivent etre exclues de toute analyse temporelle.
    """
    qcols = list(qcols or list(BENCHMARKS))
    if include_index and "iq" not in qcols:
        qcols = qcols + ["iq"]          # l'indice global est re-echelonne a part
    d = df[df["Query Length"] == length].drop_duplicates(["key", "date"])
    piv = {q: d.pivot(index="date", columns="key", values=q) for q in qcols}
    dates = sorted(d["date"].unique())
    rows = []
    for prev, cur in zip(dates[:-1], dates[1:]):
        chg = tot = 0
        per_col = {}
        for q, p in piv.items():
            if prev not in p.index or cur not in p.index:
                continue
            a, b = p.loc[prev], p.loc[cur]
            common = a.notna() & b.notna()
            tot += int(common.sum())
            c = int((a[common] != b[common]).sum())
            per_col[q] = c
            chg += c
        if tot:
            rows.append({"date": pd.Timestamp(cur).date(), "previous_date": pd.Timestamp(prev).date(),
                         "n_pairs_compared": tot, "n_pairs_changed": chg,
                         "changed_share": chg / tot,
                         "detail": "; ".join(f"{k}:{v}" for k, v in sorted(per_col.items()) if v)})
    out = pd.DataFrame(rows)
    if len(out):
        out["flagged_as_break"] = out["changed_share"] >= threshold
    return out.sort_values("changed_share", ascending=False).reset_index(drop=True)


def detect_transient_episodes(df: pd.DataFrame, cols: list[str] | None = None,
                              length: int = 1500, max_run: int = 40) -> pd.DataFrame:
    """Episodes transitoires : une valeur change, puis revient a l'identique.

    Un score de benchmark qui baisse puis retrouve exactement sa valeur
    anterieure n'est pas une evolution du modele : c'est un artefact de
    mesure ou de publication. Cette signature est detectable sans hypothese.
    Les episodes detectes doivent etre exclus de toute analyse temporelle.
    """
    cols = list(cols or (list(BENCHMARKS) + ["iq"]))
    d = df[df["Query Length"] == length].drop_duplicates(["key", "date"]).sort_values("date")
    rows = []
    for key, grp in d.groupby("key"):
        grp = grp.reset_index(drop=True)
        for c in cols:
            v = grp[[c, "date", "Model"]].dropna(subset=[c]).reset_index(drop=True)
            if len(v) < 3:
                continue
            i = 1
            while i < len(v) - 1:
                if v.loc[i, c] != v.loc[i - 1, c]:
                    base = v.loc[i - 1, c]
                    j = i
                    while j < len(v) and v.loc[j, c] != base:
                        j += 1
                    if j < len(v) and (j - i) <= max_run:
                        rows.append({
                            "key": key, "model": v.loc[i, "Model"], "column": c,
                            "baseline_value": base, "episode_value": v.loc[i, c],
                            "start_date": v.loc[i, "date"].date(),
                            "end_date": v.loc[j - 1, "date"].date(),
                            "resumed_date": v.loc[j, "date"].date(),
                            "n_snapshots": int(j - i),
                            "delta": float(v.loc[i, c] - base),
                        })
                        i = j
                        continue
                i += 1
    return (pd.DataFrame(rows).sort_values("n_snapshots", ascending=False).reset_index(drop=True)
            if rows else pd.DataFrame())


# --------------------------------------------------------------------------
# 7. Angles morts cognitifs
# --------------------------------------------------------------------------
# Analyse proposee par l'equipe CogniBudget : etudier les RELATIONS de
# dominance, et non seulement les configurations dominees, a population
# constante, puis identifier quelle capacite supplementaire invalide chaque
# relation. Ce module implemente cette analyse.

def constant_population(df: pd.DataFrame, reference_set: str = "S13",
                        date=None, length: int = 1500) -> pd.DataFrame:
    """Population commune a tous les ensembles : les configurations qui
    disposent de toutes les capacites de `reference_set`.

    Necessaire car, sans cela, elargir le panel change simultanement le
    critere ET la population etudiee : les deux effets sont confondus.
    """
    ref = snapshot(df, date, length, BENCHMARK_SETS[reference_set])
    base = snapshot(df, date, length, None)
    return base[base["key"].isin(set(ref["key"]))].reset_index(drop=True)


def sensitivity_constant_population(df: pd.DataFrame, date=None,
                                    length: int = 1500, tol: float = 0.0,
                                    leq_axes: list[str] | None = None,
                                    reference_set: str = "S13") -> pd.DataFrame:
    """Part dominee par ensemble de capacites, a population constante."""
    base = constant_population(df, reference_set, date, length)
    rows = []
    for name, q in BENCHMARK_SETS.items():
        r = dominance_summary(base, q, tol, leq_axes)
        r.update({"benchmark_set": name, "n_benchmarks": len(q),
                  "population": len(base), "constant_population": True})
        rows.append(r)
    return pd.DataFrame(rows)


def blind_spots(df: pd.DataFrame, narrow_set: str = "S5", wide_set: str = "S13",
                date=None, length: int = 1500, tol: float = 0.0,
                leq_axes: list[str] | None = None) -> tuple[pd.DataFrame, pd.DataFrame, dict]:
    """Relations de dominance invalidees par l'elargissement du panel.

    Renvoie :
      - `by_benchmark` : pour chaque capacite ajoutee *prise separement*, le
        nombre de relations du panel etroit qu'elle invalide. Les categories
        se recoupent : une relation peut etre invalidee par plusieurs
        capacites.
      - `relations` : une ligne par relation du panel etroit, avec son statut
        sous le panel large et les capacites qui l'invalident.
      - un resume.
    """
    base = constant_population(df, wide_set, date, length)
    qn, qw = BENCHMARK_SETS[narrow_set], BENCHMARK_SETS[wide_set]
    extra = [q for q in qw if q not in qn]
    mn = dominance_matrix(base, qn, tol, leq_axes)
    mw = dominance_matrix(base, qw, tol, leq_axes)

    per_bench = {}
    for q in extra:
        mq = dominance_matrix(base, qn + [q], tol, leq_axes)
        per_bench[q] = mn & ~mq                     # invalidees par q seul

    n_narrow = int(mn.sum())
    by_bench = pd.DataFrame([
        {"added_benchmark": q, "column": BENCHMARKS[q],
         "n_relations_invalidated": int(m.sum()),
         "share_of_narrow_relations_pct": round(100 * m.sum() / n_narrow, 1) if n_narrow else None}
        for q, m in per_bench.items()
    ]).sort_values("n_relations_invalidated", ascending=False).reset_index(drop=True)

    rows = []
    for i, j in zip(*np.where(mn)):
        culprits = [q for q, m in per_bench.items() if m[i, j]]
        a, b = base.iloc[i], base.iloc[j]
        rows.append({
            "dominated_config": a["Model"], "dominating_config": b["Model"],
            "dominated_key": a["key"], "dominating_key": b["key"],
            "energy_saving_pct": 100.0 * (1.0 - b["energy"] / a["energy"]),
            "still_valid_on_wide_set": bool(mw[i, j]),
            "n_invalidating_benchmarks": len(culprits),
            "invalidating_benchmarks": ";".join(culprits),
            **{f"delta_{q}": b[q] - a[q] for q in extra},
        })
    relations = pd.DataFrame(rows).sort_values(
        ["still_valid_on_wide_set", "energy_saving_pct"], ascending=[True, False]
    ).reset_index(drop=True) if rows else pd.DataFrame()

    summ = {
        "population": len(base), "narrow_set": narrow_set, "wide_set": wide_set,
        "n_relations_narrow": n_narrow, "n_relations_wide": int(mw.sum()),
        "n_narrow_relations_still_valid": int((mn & mw).sum()),
        "invalidated_pct": round(100 * (1 - (mn & mw).sum() / n_narrow), 1) if n_narrow else None,
        "top_blind_spot": by_bench.iloc[0]["added_benchmark"] if len(by_bench) else None,
    }
    return by_bench, relations, summ


def carbon_energy_inversions(df: pd.DataFrame, date=None,
                             length: int = 1500) -> tuple[pd.DataFrame, dict]:
    """Paires ou l'ordre du carbone contredit l'ordre de l'energie.

    PUE, WUE et CIF sont constants par hebergeur : a l'interieur d'un
    hebergeur, carbone et eau sont proportionnels a l'energie et n'ajoutent
    aucune information d'ordre. ENTRE hebergeurs, l'intensite carbone du
    reseau differe, donc l'ordre peut s'inverser. Une optimisation portant
    sur la seule energie peut alors augmenter les emissions : c'est un
    deplacement d'impact.
    """
    s = snapshot(df, date, length, None)
    rows, tot = [], 0
    idx = list(range(len(s)))
    for i in idx:
        for j in idx[i + 1:]:
            a, b = s.iloc[i], s.iloc[j]
            lo, hi = (a, b) if a["energy"] < b["energy"] else (b, a)
            if lo["energy"] == hi["energy"]:
                continue
            tot += 1
            if lo["carbon"] > hi["carbon"]:
                rows.append({
                    "lower_energy_model": lo["Model"], "lower_energy_host": lo["Host"],
                    "lower_energy_wh": lo["energy"], "lower_energy_carbon_g": lo["carbon"],
                    "higher_energy_model": hi["Model"], "higher_energy_host": hi["Host"],
                    "higher_energy_wh": hi["energy"], "higher_energy_carbon_g": hi["carbon"],
                })
    out = pd.DataFrame(rows)
    return out, {"n_comparable_pairs": tot, "n_inversions": len(out),
                 "inversion_pct": round(100 * len(out) / tot, 1) if tot else None}


# --------------------------------------------------------------------------
# 8. Mission 3 du cahier des charges : comparaison aux baselines
# --------------------------------------------------------------------------
# La section 2.1 du cahier des charges exige de montrer une amelioration des
# decisions OU une reduction de l'impact estime, par rapport a une reference
# clairement definie. La reference est B0 : la configuration actuelle de
# l'utilisateur. Chaque configuration du catalogue est tour a tour traitee
# comme configuration actuelle.

def baseline_comparison(df: pd.DataFrame, date=None, length: int = 1500,
                        narrow_set: str = "S5", wide_set: str = "S13",
                        leq_axes: list[str] | None = None) -> pd.DataFrame:
    """Compare quatre politiques de recommandation sur la meme population.

    B0  — statu quo : ne rien changer.
    B1  — meilleur indice d'intelligence global (la pratique courante).
    B2  — energie minimale respectant le panel etroit (optimisation verte naive).
    CogniBudget — ne recommander que si la dominance tient sur le panel large,
                  s'abstenir sinon.

    Metriques : couverture (part des configurations pour lesquelles une
    recommandation est emise), economie d'energie medianne, et part des
    recommandations qui degradent au moins une capacite du panel large.
    """
    leq_axes = leq_axes or ["latency"]
    base = constant_population(df, wide_set, date, length)
    qn, qw = BENCHMARK_SETS[narrow_set], BENCHMARK_SETS[wide_set]
    E = base["energy"].to_numpy(dtype=float)
    IQ = base["iq"].to_numpy(dtype=float)
    SN, SW = base[qn].to_numpy(dtype=float), base[qw].to_numpy(dtype=float)
    m_wide = dominance_matrix(base, qw, 0.0, leq_axes)
    best_iq = (int(np.nanargmax(np.where(~np.isnan(IQ), IQ, -np.inf)))
               if not np.isnan(IQ).all() else None)

    def pick(policy, i):
        if policy == "B0":
            return None
        if policy == "B1":
            return best_iq
        if policy == "B2":
            c = np.where((SN >= SN[i]).all(axis=1) & (E < E[i]))[0]
            return int(c[np.argmin(E[c])]) if len(c) else None
        c = np.where(m_wide[i])[0]
        return int(c[np.argmin(E[c])]) if len(c) else None

    labels = {"B0": "B0 statu quo",
              "B1": f"B1 meilleur indice global",
              "B2": f"B2 energie minimale sur {narrow_set}",
              "CB": f"CogniBudget : dominance {wide_set} + abstention"}
    rows = []
    for policy in ("B0", "B1", "B2", "CB"):
        savings, n_reg, worst, n_rec = [], 0, [], 0
        for i in range(len(base)):
            j = pick(policy, i)
            if j is None or j == i:
                continue
            n_rec += 1
            savings.append(100.0 * (1.0 - E[j] / E[i]))
            lost = [t for t in range(len(qw)) if SW[j, t] < SW[i, t]]
            if lost:
                n_reg += 1
                worst.append(max(SW[i, t] - SW[j, t] for t in lost))
        rows.append({
            "policy": labels[policy], "population": len(base),
            "n_recommendations": n_rec,
            "coverage_pct": round(100 * n_rec / len(base), 1),
            "median_energy_saving_pct": round(float(np.median(savings)), 1) if savings else 0.0,
            "n_with_capability_regression": n_reg,
            "regression_rate_pct": round(100 * n_reg / n_rec, 1) if n_rec else 0.0,
            "worst_capability_loss_points": round(float(np.max(worst)), 0) if worst else 0.0,
        })
    return pd.DataFrame(rows)


def unjustified_savings(df: pd.DataFrame, date=None, length: int = 1500,
                        narrow_set: str = "S5", wide_set: str = "S13",
                        leq_axes: list[str] | None = None) -> dict:
    """Part de l'economie apparente d'un panel etroit qui n'est pas justifiee.

    Convertit le resultat d'angle mort en grandeur environnementale, ce que le
    cahier des charges demande : une economie annoncee sur un panel restreint
    mais invalidee par le panel large n'est pas une economie realisable sans
    perte de capacite.
    """
    leq_axes = leq_axes or ["latency"]
    base = constant_population(df, wide_set, date, length)
    E = base["energy"].to_numpy(dtype=float)
    out = {}
    for tag, qs in (("narrow", BENCHMARK_SETS[narrow_set]), ("wide", BENCHMARK_SETS[wide_set])):
        m = dominance_matrix(base, qs, 0.0, leq_axes)
        wh = mwh = co2 = 0.0
        for i in range(len(base)):
            c = np.where(m[i])[0]
            if len(c):
                j = c[np.argmin(E[c])]
                wh += E[i] - E[j]
                mwh += base["mwh_1b"].iloc[i] - base["mwh_1b"].iloc[j]
                co2 += base["co2_1b"].iloc[i] - base["co2_1b"].iloc[j]
        out[tag] = {"set": narrow_set if tag == "narrow" else wide_set,
                    "n_relations": int(m.sum()), "cumulated_wh_per_request": round(wh, 2),
                    "mwh_per_1b_prompts": round(mwh, 0), "tco2e_per_1b_prompts": round(co2, 0)}
    n, w = out["narrow"]["mwh_per_1b_prompts"], out["wide"]["mwh_per_1b_prompts"]
    out["unjustified_share_pct"] = round(100 * (1 - w / n), 1) if n else None
    out["population"] = len(base)
    return out


# --------------------------------------------------------------------------
# 9. Tests non tautologiques
# --------------------------------------------------------------------------
# Objection soulevee par l'equipe CogniBudget : un taux de regression nul sur
# les 13 capacites est tautologique, puisque la regle interdit precisement
# toute regression sur ces 13 capacites. Les deux fonctions ci-dessous
# repondent a cette objection : la premiere compare les politiques sur une
# charge de travail commune, la seconde mesure la regression sur une capacite
# que la politique n'a PAS vue.

def workload_comparison(df: pd.DataFrame, date=None, length: int = 1500,
                        narrow_set: str = "S5", wide_set: str = "S13",
                        requests_col: str = "mwh_1b") -> pd.DataFrame:
    """Energie totale sous chaque politique, sur une charge de travail commune.

    Hypothese explicite : chaque configuration de la population est en
    service avec le meme volume de requetes (celui des colonnes de projection
    du CSV, un milliard de requetes). Les abstentions comptent comme un
    maintien de la configuration actuelle, donc une economie nulle. C'est la
    seule maniere de comparer des politiques de couvertures differentes.
    """
    base = constant_population(df, wide_set, date, length)
    E = base["energy"].to_numpy(dtype=float)
    W = base[requests_col].to_numpy(dtype=float)
    L = base["latency"].to_numpy(dtype=float)
    IQ = base["iq"].to_numpy(dtype=float)
    best_iq = (int(np.nanargmax(np.where(~np.isnan(IQ), IQ, -np.inf)))
               if not np.isnan(IQ).all() else None)

    def choose(kind, i, axes):
        if kind == "B0":
            return None
        if kind == "B1":
            return best_iq
        S = base[axes].to_numpy(dtype=float)
        c = np.where((S >= S[i]).all(axis=1) & (E < E[i]) & (L <= L[i]))[0]
        return int(c[np.argmin(E[c])]) if len(c) else None

    total0 = float(W.sum())
    rows = []
    for label, kind, axes in (
        ("B0 statu quo", "B0", BENCHMARK_SETS[wide_set]),
        ("B1 meilleur indice global", "B1", BENCHMARK_SETS[wide_set]),
        (f"B2 energie minimale sur {narrow_set}", "DOM", BENCHMARK_SETS[narrow_set]),
        (f"CogniBudget dominance {wide_set}", "DOM", BENCHMARK_SETS[wide_set]),
    ):
        total, n_rec = 0.0, 0
        for i in range(len(base)):
            j = choose(kind, i, axes)
            if j is None or j == i:
                total += W[i]
            else:
                total += W[j]
                n_rec += 1
        rows.append({"policy": label, "population": len(base),
                     "n_changes": n_rec,
                     "total_mwh_per_1b_prompts_each": round(total, 0),
                     "change_vs_B0_pct": round(100 * (total / total0 - 1), 1)})
    return pd.DataFrame(rows)


def leave_one_capability_out(df: pd.DataFrame, date=None, length: int = 1500,
                             narrow_set: str = "S5", wide_set: str = "S13") -> pd.DataFrame:
    """Chaque politique decide SANS voir une capacite, on mesure la regression DESSUS.

    C'est le test non tautologique : il repond a la question « elargir le
    panel mesure protege-t-il les capacites qu'on n'a pas mesurees ? ».
    Chaque capacite du panel large est retiree a tour de role ; les politiques
    decident sur les capacites restantes ; la regression est mesuree sur la
    capacite retiree uniquement.
    """
    base = constant_population(df, wide_set, date, length)
    qw, qn = BENCHMARK_SETS[wide_set], BENCHMARK_SETS[narrow_set]
    E = base["energy"].to_numpy(dtype=float)
    L = base["latency"].to_numpy(dtype=float)
    IQ = base["iq"].to_numpy(dtype=float)
    best_iq = (int(np.nanargmax(np.where(~np.isnan(IQ), IQ, -np.inf)))
               if not np.isnan(IQ).all() else None)
    acc: dict = {}
    for h in qw:
        v = base[h].to_numpy(dtype=float)
        variants = (
            ("B1 indice global", None),
            (f"B2 panel {narrow_set} prive de la capacite", [q for q in qn if q != h]),
            (f"CogniBudget panel {wide_set} prive de la capacite", [q for q in qw if q != h]),
        )
        for label, axes in variants:
            a = acc.setdefault(label, {"rec": 0, "reg": 0, "sav": [], "loss": [], "opp": 0})
            for i in range(len(base)):
                a["opp"] += 1
                if axes is None:
                    j = best_iq
                else:
                    S = base[axes].to_numpy(dtype=float) if axes else None
                    if S is None or not len(axes):
                        j = None
                    else:
                        c = np.where((S >= S[i]).all(axis=1) & (E < E[i]) & (L <= L[i]))[0]
                        j = int(c[np.argmin(E[c])]) if len(c) else None
                if j is None or j == i:
                    continue
                a["rec"] += 1
                a["sav"].append(100.0 * (1.0 - E[j] / E[i]))
                if v[j] < v[i]:
                    a["reg"] += 1
                    a["loss"].append(v[i] - v[j])
    return pd.DataFrame([{
        "policy": k,
        "n_decisions_possible": a["opp"],
        "n_recommendations": a["rec"],
        "coverage_pct": round(100 * a["rec"] / a["opp"], 1) if a["opp"] else 0.0,
        "regression_rate_on_hidden_capability_pct": round(100 * a["reg"] / a["rec"], 1) if a["rec"] else 0.0,
        "median_loss_points_on_hidden": round(float(np.median(a["loss"])), 1) if a["loss"] else 0.0,
        "median_energy_saving_pct": round(float(np.median(a["sav"])), 1) if a["sav"] else 0.0,
    } for k, a in acc.items()])
