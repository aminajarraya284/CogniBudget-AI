"""Tests unitaires de l'audit CogniBudget (donnees synthetiques, pas de CSV)."""
import numpy as np
import pandas as pd
import pytest

from cognibudget import audit as cb


def mk(rows):
    """Construit un instantane synthetique minimal."""
    df = pd.DataFrame(rows)
    for c in ("carbon", "water", "mwh_1b", "co2_1b"):
        if c not in df:
            df[c] = df["energy"] * 2.0
    for c in ("Host", "Company"):
        if c not in df:
            df[c] = "H"
    df["key"] = df["Model"]
    df["family"] = df["Model"].map(cb.model_family)
    return df


# --------------------------------------------------------------- dominance

def test_dominance_stricte_detecte_le_cas_evident():
    s = mk([
        {"Model": "cher",   "code": 50, "science": 50, "energy": 10.0, "latency": 5.0, "iq": 10},
        {"Model": "mieux",  "code": 60, "science": 60, "energy": 2.0,  "latency": 1.0, "iq": 20},
    ])
    t = cb.dominated_table(s, ["code", "science"], 0.0, ["latency"])
    assert len(t) == 1
    assert t.iloc[0]["config"] == "cher"
    assert t.iloc[0]["alternative"] == "mieux"
    assert t.iloc[0]["saving_pct"] == pytest.approx(80.0)


def test_pas_de_dominance_si_une_seule_capacite_regresse():
    """Une capacite inferieure suffit a annuler la dominance."""
    s = mk([
        {"Model": "a", "code": 50, "science": 50, "energy": 10.0, "latency": 5.0, "iq": 10},
        {"Model": "b", "code": 60, "science": 49, "energy": 2.0,  "latency": 1.0, "iq": 20},
    ])
    assert len(cb.dominated_table(s, ["code", "science"], 0.0, ["latency"])) == 0
    # ... mais la tolerance de 1 point la retablit
    assert len(cb.dominated_table(s, ["code", "science"], 1.0, ["latency"])) == 1


def test_latence_degradee_annule_la_dominance():
    s = mk([
        {"Model": "a", "code": 50, "energy": 10.0, "latency": 1.0, "iq": 10},
        {"Model": "b", "code": 60, "energy": 2.0,  "latency": 9.0, "iq": 20},
    ])
    assert len(cb.dominated_table(s, ["code"], 0.0, ["latency"])) == 0
    assert len(cb.dominated_table(s, ["code"], 0.0, [])) == 1


def test_energie_egale_nest_pas_une_dominance():
    """La condition sur l'energie est stricte."""
    s = mk([
        {"Model": "a", "code": 50, "energy": 5.0, "latency": 1.0, "iq": 10},
        {"Model": "b", "code": 60, "energy": 5.0, "latency": 1.0, "iq": 20},
    ])
    assert len(cb.dominated_table(s, ["code"], 0.0, ["latency"])) == 0


def test_ajouter_une_capacite_ne_peut_qureduire_la_dominance():
    """Monotonie : plus d'axes de capacite => ensemble domine inclus."""
    s = mk([
        {"Model": "a", "code": 50, "science": 50, "tools": 80, "energy": 10.0, "latency": 5.0, "iq": 10},
        {"Model": "b", "code": 60, "science": 60, "tools": 10, "energy": 2.0,  "latency": 1.0, "iq": 20},
    ])
    petit = set(cb.dominated_table(s, ["code", "science"], 0.0, ["latency"])["config"])
    grand = set(cb.dominated_table(s, ["code", "science", "tools"], 0.0, ["latency"])["config"])
    assert grand <= petit
    assert petit == {"a"} and grand == set()


def test_alternative_retenue_est_la_moins_energivore():
    s = mk([
        {"Model": "a",  "code": 50, "energy": 10.0, "latency": 5.0, "iq": 10},
        {"Model": "b1", "code": 60, "energy": 4.0,  "latency": 1.0, "iq": 20},
        {"Model": "b2", "code": 55, "energy": 1.0,  "latency": 1.0, "iq": 15},
    ])
    t = cb.dominated_table(s, ["code"], 0.0, ["latency"])
    assert t.iloc[0]["alternative"] == "b2"
    assert t.iloc[0]["n_dominators"] == 2


def test_economie_medianne_sur_les_dominees_seulement():
    s = mk([
        {"Model": "a", "code": 50, "energy": 10.0, "latency": 5.0, "iq": 10},
        {"Model": "c", "code": 50, "energy": 4.0,  "latency": 5.0, "iq": 10},
        {"Model": "b", "code": 60, "energy": 2.0,  "latency": 1.0, "iq": 20},
    ])
    r = cb.dominance_summary(s, ["code"], 0.0, ["latency"])
    assert r["n_configs"] == 3 and r["n_dominated"] == 2
    # economies : 80 % pour a, 50 % pour c -> mediane 65 %
    assert r["median_saving_pct"] == pytest.approx(65.0)


# -------------------------------------------------------------- transitions

def test_transition_detecte_la_regression_et_la_hausse_energetique():
    s = mk([
        {"Model": "depart",  "code": 70, "science": 60, "energy": 1.0,  "latency": 1.0, "iq": 10},
        {"Model": "arrivee", "code": 60, "science": 80, "energy": 10.0, "latency": 1.0, "iq": 20},
    ])
    t = cb.transitions_table(s, ["code", "science"], margin=0.0)
    assert len(t) == 1
    row = t.iloc[0]
    assert row["iq_from"] == 10 and row["iq_to"] == 20
    assert row["capabilities_lost"] == "code"
    assert row["n_capabilities_gained"] == 1
    assert bool(row["has_regression"]) is True
    assert bool(row["regression_and_energy_increase"]) is True
    assert row["energy_ratio"] == pytest.approx(10.0)


def test_marge_de_regression_absorbe_les_petits_ecarts():
    s = mk([
        {"Model": "depart",  "code": 70, "energy": 1.0, "latency": 1.0, "iq": 10},
        {"Model": "arrivee", "code": 68, "energy": 2.0, "latency": 1.0, "iq": 20},
    ])
    assert cb.transitions_table(s, ["code"], 0.0).iloc[0]["has_regression"]
    assert cb.transitions_table(s, ["code"], 2.0).iloc[0]["has_regression"] == False  # noqa: E712
    assert cb.transitions_table(s, ["code"], 5.0).iloc[0]["has_regression"] == False  # noqa: E712


def test_transitions_ne_garde_que_les_montees_en_gamme():
    s = mk([
        {"Model": "bas",   "code": 10, "energy": 1.0, "latency": 1.0, "iq": 10},
        {"Model": "haut",  "code": 90, "energy": 2.0, "latency": 1.0, "iq": 20},
        {"Model": "egal",  "code": 50, "energy": 3.0, "latency": 1.0, "iq": 20},
    ])
    t = cb.transitions_table(s, ["code"], 0.0)
    assert len(t) == 2                        # bas->haut et bas->egal
    assert (t["iq_to"] > t["iq_from"]).all()


def test_iq_manquant_exclut_la_configuration_des_transitions():
    s = mk([
        {"Model": "a", "code": 50, "energy": 1.0, "latency": 1.0, "iq": 10},
        {"Model": "b", "code": 60, "energy": 2.0, "latency": 1.0, "iq": np.nan},
    ])
    assert len(cb.transitions_table(s, ["code"], 0.0)) == 0


# ------------------------------------------------- nettoyage et utilitaires

def test_marqueurs_de_valeur_manquante():
    """Le CSV code l'absence par '--' : il doit devenir NaN, pas du texte."""
    s = pd.Series(["85%", "--", "", "N/A", "7", "nan", "-"])
    out = cb._pct_to_float(s)
    assert out.tolist()[0] == 85.0
    assert out.tolist()[4] == 7.0
    assert out.isna().sum() == 5


def test_famille_de_modeles():
    assert cb.model_family("GPT-5 (high)") == "GPT-5"
    assert cb.model_family("Gemini 2.5 Pro (AI Studio)") == "Gemini 2.5 Pro"
    assert cb.model_family("Llama 3.1 405B Standard") == "Llama 3.1 405B"
    assert cb.model_family("Llama 3.1 405B Latency Optimized") == "Llama 3.1 405B"
    assert cb.model_family("o3") == "o3"


def test_episode_transitoire_detecte_le_retour_a_lidentique():
    df = pd.DataFrame({
        "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03", "2026-01-04"]),
        "Model": ["m"] * 4, "key": ["m"] * 4, "Query Length": [1500] * 4,
        "code": [64.0, 54.0, 54.0, 64.0],
    })
    ep = cb.detect_transient_episodes(df, ["code"], 1500)
    assert len(ep) == 1
    assert ep.iloc[0]["baseline_value"] == 64.0
    assert ep.iloc[0]["episode_value"] == 54.0
    assert ep.iloc[0]["n_snapshots"] == 2


def test_aucun_episode_si_la_valeur_ne_revient_pas():
    df = pd.DataFrame({
        "date": pd.to_datetime(["2026-01-01", "2026-01-02", "2026-01-03"]),
        "Model": ["m"] * 3, "key": ["m"] * 3, "Query Length": [1500] * 3,
        "code": [64.0, 54.0, 54.0],
    })
    assert len(cb.detect_transient_episodes(df, ["code"], 1500)) == 0


# ------------------------------------------------------- angles morts

def test_blind_spot_une_capacite_cachee_invalide_la_relation():
    """Monotonie des relations : elargir le panel ne peut qu'en retirer."""
    s = mk([
        {"Model": "ref",  "code": 50, "science": 50, "nonhallu": 90,
         "energy": 10.0, "latency": 5.0, "iq": 10},
        {"Model": "cand", "code": 60, "science": 60, "nonhallu": 10,
         "energy": 2.0,  "latency": 1.0, "iq": 20},
    ])
    m_narrow = cb.dominance_matrix(s, ["code", "science"], 0.0, ["latency"])
    m_wide = cb.dominance_matrix(s, ["code", "science", "nonhallu"], 0.0, ["latency"])
    assert m_narrow.sum() == 1          # cand domine ref sur 2 capacites
    assert m_wide.sum() == 0            # la non-hallucination l'invalide
    assert (m_wide & ~m_narrow).sum() == 0


def test_tolerance_est_monotone_a_population_constante():
    """Augmenter la tolerance ne peut JAMAIS reduire le nombre de dominees.

    Ce test verrouille la propriete que l'equipe a utilisee pour detecter
    une erreur dans la table de sensibilite de METHODOLOGY.md.
    """
    rng = np.random.default_rng(7)
    s = mk([{"Model": f"m{i}", "code": float(rng.integers(0, 100)),
             "science": float(rng.integers(0, 100)),
             "energy": float(rng.integers(1, 50)),
             "latency": float(rng.integers(1, 30)), "iq": float(i)}
            for i in range(25)])
    counts = [cb.dominance_summary(s, ["code", "science"], tol, ["latency"])["n_dominated"]
              for tol in (0.0, 1.0, 2.0, 5.0, 10.0)]
    assert counts == sorted(counts), counts


def test_inversion_carbone_energie_est_detectee():
    s = mk([
        {"Model": "propre", "code": 50, "energy": 10.0, "latency": 1.0, "iq": 1, "carbon": 1.0},
        {"Model": "sale",   "code": 50, "energy": 20.0, "latency": 1.0, "iq": 2, "carbon": 0.5},
    ])
    s["date"] = pd.Timestamp("2026-11-18")
    s["Query Length"] = 1500
    inv, summ = cb.carbon_energy_inversions(s, pd.Timestamp("2026-11-18"), 1500)
    assert summ["n_inversions"] == 1
    assert inv.iloc[0]["lower_energy_model"] == "propre"


def test_cognibudget_ne_recommande_jamais_de_regression():
    """Propriete structurelle : taux de regression nul par construction."""
    rng = np.random.default_rng(3)
    recs = []
    for i in range(30):
        recs.append({"Model": f"m{i}", "key": f"m{i}",
                     **{q: float(rng.integers(0, 100)) for q in cb.BENCHMARK_SETS["S13"]},
                     "energy": float(rng.integers(1, 60)),
                     "latency": float(rng.integers(1, 40)), "iq": float(rng.integers(1, 60))})
    s = mk(recs)
    s["date"] = pd.Timestamp("2026-11-18")
    s["Query Length"] = 1500
    bl = cb.baseline_comparison(s, pd.Timestamp("2026-11-18"), 1500)
    cog = bl[bl.policy.str.startswith("CogniBudget")].iloc[0]
    assert cog["regression_rate_pct"] == 0.0
    b2 = bl[bl.policy.str.startswith("B2")].iloc[0]
    assert cog["coverage_pct"] <= b2["coverage_pct"]


def test_charge_commune_compte_les_abstentions_comme_nulles():
    """Une politique qui ne recommande rien doit egaler B0 sur charge commune."""
    recs = [{"Model": f"m{i}", "key": f"m{i}",
             **{q: 50.0 for q in cb.BENCHMARK_SETS["S13"]},
             "energy": 10.0, "latency": 5.0, "iq": 10.0, "mwh_1b": 10000.0}
            for i in range(5)]
    s = mk(recs)
    s["date"] = pd.Timestamp("2026-11-18")
    s["Query Length"] = 1500
    wl = cb.workload_comparison(s, pd.Timestamp("2026-11-18"), 1500)
    # tout est identique : aucune dominance stricte en energie possible
    cog = wl[wl.policy.str.startswith("CogniBudget")].iloc[0]
    assert cog["n_changes"] == 0
    assert cog["change_vs_B0_pct"] == 0.0
