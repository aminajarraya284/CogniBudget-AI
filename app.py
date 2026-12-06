from hashlib import sha256
from pathlib import Path
from tempfile import TemporaryDirectory
import pandas as pd
import streamlit as st
from cognibudget.engine import BENCHMARKS, PROFILES, alternatives, load_data, projection, total_seconds
from cognibudget.example import example_catalog

st.set_page_config(page_title="CogniBudget AI", page_icon="🌱", layout="wide")
st.title("CogniBudget AI")
st.caption("Conseiller de migration pour les équipes qui exploitent une application LLM")
st.info("Impacts estimés, non mesurés. Les scores publics ne remplacent pas les tests sur vos propres tâches. Confirmez le profil et validez toute migration.")
path = Path(__file__).parent / "data/raw/master_environmental_dataset.csv"
uploaded_file = st.sidebar.file_uploader(
    "Importer le dataset officiel (CSV)",
    type=["csv"],
    max_upload_size=100,
    help="Maximum 100 Mo. Une copie temporaire est supprimée après le nettoyage.",
)
official = uploaded_file is not None or path.is_file()

@st.cache_resource(show_spinner="Chargement et nettoyage du dataset officiel…")
def data_cached(path, modified):
    return load_data(path)

@st.cache_data(ttl=900, max_entries=1, show_spinner="Chargement et nettoyage du CSV importé…")
def uploaded_data_cached(content_hash: str, _content: memoryview):
    with TemporaryDirectory(prefix="cognibudget-upload-") as temp_dir:
        uploaded_path = Path(temp_dir) / f"{content_hash}.csv"
        with uploaded_path.open("wb") as temporary_file:
            temporary_file.write(_content)
        return load_data(uploaded_path)

def select_configuration(label, options, state_key, format_func, default=None):
    """Remember the configuration even when options or displayed verdicts change."""
    remembered = state_key + "_identity"
    if remembered not in st.session_state:
        st.session_state[remembered] = default
    previous = st.session_state[remembered]
    if previous is not None and previous not in options:
        st.warning(f"Configuration indisponible pour « {label} » dans cette comparaison : {previous}. Choisissez une configuration disponible.")
    st.session_state[state_key] = previous if previous in options else None
    def remember_selection():
        st.session_state[remembered] = st.session_state[state_key]
    selected = st.selectbox(label, options, index=None, key=state_key,
                            format_func=format_func, placeholder="Choisir une configuration",
                            on_change=remember_selection)
    if selected is not None:
        st.session_state[remembered] = selected
    return selected

if uploaded_file is not None:
    content = uploaded_file.getbuffer()
    content_hash = sha256(content).hexdigest()
    try:
        df, report = uploaded_data_cached(content_hash, content)
    except (KeyError, pd.errors.ParserError, UnicodeDecodeError, ValueError) as error:
        st.error(f"Impossible de charger ce CSV comme dataset officiel : {error}")
        st.stop()
    source = f"Fichier CSV importé : {uploaded_file.name}"
    source_version = f"uploaded:{content_hash}"
elif path.is_file():
    df, report = data_cached(str(path), path.stat().st_mtime_ns)
    source = "Dataset officiel MindShift 3.0 · fichier local"
    source_version = (str(path), path.stat().st_mtime_ns)
else:
    df = example_catalog()
    source = "Exemple fictif"
    source_version = source
    st.warning("Exemple fictif · Les modèles Atelier et leurs valeurs illustrent les verdicts. Pour une étude réelle, ajoutez le CSV officiel indiqué dans le README.")
st.text(f"Source des données : {source}")
with st.sidebar:
    st.header("Cadre de comparaison")
    lengths = sorted(df["Query Length"].dropna().unique().astype(int))
    length = st.selectbox("Tokens de sortie", lengths, index=lengths.index(1500) if 1500 in lengths else 0)
    available = sorted(df.loc[df["Query Length"] == length, "date"].dropna().unique(), reverse=True)
    date = st.selectbox("Instantané", available, format_func=lambda x: pd.Timestamp(x).strftime("%Y-%m-%d"))
    snap = df[(df["Query Length"] == length) & (df["date"] == date)].copy()
    identities = dict(zip(snap["key"], snap.index))
    default_ref = next((row["key"] for _, row in snap.iterrows() if row["Model"] == "GPT-5 (medium)"),
                       next(iter(identities), None))
    ref_key = select_configuration("Configuration actuelle", list(identities), "reference",
                                   str, default_ref)
    if ref_key is None:
        st.stop()
    ref_idx = identities[ref_key]
    profile = st.selectbox("Profil à confirmer", list(PROFILES) + ["Personnalisé"], index=1)
    required = st.multiselect("Capacités obligatoires", list(BENCHMARKS), default=PROFILES.get(profile, ["code"]),
                              key=f"capacites_{profile}", format_func=lambda name: BENCHMARKS[name].split(" (")[0])
    tolerance = st.number_input("Régression tolérée (points)", min_value=0.0, max_value=100.0, value=0.0, step=1.0)
    with st.expander("Seuils minimaux par capacité"):
        use_thresholds = st.checkbox("Fixer des seuils absolus")
        thresholds = {name: st.number_input(f"Minimum : {name}", min_value=0.0, value=0.0, step=1.0, key=f"floor_{name}") for name in required} if use_thresholds else {}
    min_context = st.number_input("Fenêtre de contexte minimale (tokens)", min_value=0, value=0, step=1000)
    latency = st.selectbox("Contrainte de latence", ["Aucune", "Premier token", "Temps total approximatif"])
    carbon = st.checkbox("Carbone non supérieur")
    water = st.checkbox("Eau non supérieure")
    volume = st.number_input("Requêtes sur la période", min_value=0, value=1000000, step=100000)

if not required:
    st.warning("Choisissez au moins une capacité obligatoire pour comparer.")
    st.stop()
ref = snap.loc[ref_idx]
mode = {"Aucune": "none", "Premier token": "ttft", "Temps total approximatif": "total"}[latency]
@st.cache_data(max_entries=96, show_spinner=False)
def ranked(snapshot, source_version, date, length, ref_idx, required, **constraints):
    return alternatives(snapshot, ref_idx, required, **constraints)

results = ranked(snap, source_version, date, length, ref_idx, required,
                 tolerance=tolerance, min_context=min_context,
                 latency_mode=mode, protect_carbon=carbon, protect_water=water, thresholds=thresholds)
admissible = [r for r in results if r["verdict"] == "RECOMMEND"]
pending = [r for r in results if r["verdict"] == "EVALUATE"]
st.subheader("Décision sur les critères observés")
if admissible:
    st.success(f"RECOMMEND : {len(admissible)} alternative(s) conforme(s) aux critères observés. Une validation client reste nécessaire.")
else:
    st.warning(f"KEEP : aucune alternative démontrée conforme ; {len(pending)} option(s) nécessitent des mesures complémentaires.")
by_identity = {r["key"]: r for r in results}
choice = select_configuration("Examiner une candidate", list(by_identity), "candidate",
                              lambda key: f"{by_identity[key]['verdict']} · {key} · {by_identity[key]['energy']:.3f} Wh",
                              next(iter(by_identity), None))
if choice is None:
    st.stop()
result = by_identity[choice]
cand = snap.loc[result["index"]]
st.write(f"**Verdict candidate : {result['verdict']}**")
if result["violations"]: st.error("Contraintes violées : " + ", ".join(result["violations"]))
if result["unknowns"]: st.warning("Preuves manquantes : " + ", ".join(result["unknowns"]))
next_action = {"REJECT": "Conservez la référence pour cette comparaison. Les critères en échec bloquent la migration.",
               "EVALUATE": "Mesurez les critères inconnus sur les deux configurations dans les mêmes conditions, puis relancez la comparaison.",
               "RECOMMEND": "Rejouez un échantillon de vos tâches sur les deux configurations avant le déploiement."}
st.caption(next_action[result["verdict"]])
details = pd.DataFrame(result["details"])
details["capacité"] = details["capacité"].map(BENCHMARKS)
st.dataframe(details, hide_index=True, width="stretch")
other = [x for x in BENCHMARKS if x not in required and (pd.notna(ref.get(x)) or pd.notna(cand.get(x)))]
with st.expander("Autres capacités observées : régressions et inconnues"):
    st.dataframe(pd.DataFrame([{"capacité": x, "référence": ref.get(x), "candidate": cand.get(x), "delta": cand.get(x) - ref.get(x) if pd.notna(ref.get(x)) and pd.notna(cand.get(x)) else None} for x in other]), hide_index=True, width="stretch")
st.subheader("Compromis et simulation")
metrics = [("Énergie", "energy", "Wh/requête"), ("Carbone", "carbon", "gCO2e/requête"), ("Eau", "water", "mL/requête"), ("Premier token", "latency", "s")]
cols = st.columns(4)
for col, (label, key, unit) in zip(cols, metrics):
    a, b = ref.get(key), cand.get(key)
    col.metric(label, f"{b:.3f} {unit}" if pd.notna(b) else "Inconnu", f"{b-a:+.3f}" if pd.notna(a) and pd.notna(b) else None, delta_color="inverse")
relative = {label: 100 * (cand[key] / ref[key] - 1) for label, key, _ in metrics[:3]
            if pd.notna(ref.get(key)) and ref[key] > 0 and pd.notna(cand.get(key))}
if relative:
    st.write("Variation par requête par rapport à la configuration actuelle (%)")
    st.bar_chart(pd.DataFrame({"Variation (%)": relative}), horizontal=True, height=175)
duration = [total_seconds(row, length) for row in (ref, cand)]
st.caption("Temps total estimé (premier token + longueur / débit) : " + " → ".join("inconnu" if x is None else f"{x:.1f} s" for x in duration))
potential = projection(ref, cand, volume)
accessible = potential if result["verdict"] == "RECOMMEND" else dict.fromkeys(potential, 0.0)
st.markdown(f"**Projection pour {volume:,} requêtes**")
st.dataframe(pd.DataFrame({"Gain potentiel": potential, "Gain accessible selon le verdict": accessible}).round(2), width="stretch")
st.caption("Gain accessible pour cette candidate avec le profil choisi. Une valeur négative indique une hausse. Les gains recommandés restent à confirmer sur les tâches réelles.")
with st.expander("Scénarios et dispersion du dataset"):
    names = [c for c in snap.columns if c.startswith(("Mean Min ", "Mean Max ", "Std Combined ")) and any(x in c for x in ["Energy (Wh)", "Carbon (gCO2e)", "Water (Site & Source, mL)"])]
    st.dataframe(pd.DataFrame({"référence": ref[names], "candidate": cand[names]}), width="stretch")
    st.caption("Les scénarios et écarts-types ne sont pas des intervalles de confiance.")
export = details.assign(source=source, instantané=str(pd.Timestamp(date).date()), tokens=length,
                        profil=profile, configuration=ref["key"], alternative=cand["key"],
                        verdict=result["verdict"], volume=volume, tolerance=tolerance,
                        seuils=str(thresholds), contexte_min=min_context, latence=mode,
                        protéger_carbone=carbon, protéger_eau=water,
                        violations=", ".join(result["violations"]), inconnues=", ".join(result["unknowns"]))
for unit in potential:
    export[f"potentiel {unit}"] = potential[unit]
    export[f"accessible {unit}"] = accessible[unit]
st.download_button("Exporter la comparaison CSV", export.to_csv(index=False).encode("utf-8-sig"), "comparaison_cognibudget.csv", "text/csv")
with st.expander("Provenance et nettoyage"):
    st.write(source, "·", str(pd.Timestamp(date).date()), "·", ref["key"])
    if official:
        st.json(report.to_dict())
