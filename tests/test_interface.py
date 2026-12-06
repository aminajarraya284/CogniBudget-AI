from pathlib import Path
import shutil
import tempfile
from unittest.mock import patch

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from cognibudget.audit import BENCHMARKS, INDEX_COL, KEY, RESOURCES
from cognibudget.example import example_catalog

def start(tmp_path):
    root = Path(__file__).resolve().parents[1]
    shutil.copyfile(root / "app.py", tmp_path / "app.py")
    return AppTest.from_file(str(tmp_path / "app.py")).run(timeout=25)

def widget(ui, kind, label):
    return next(w for w in getattr(ui, kind) if w.label == label)

def uploaded_schema_csv():
    rows = []
    for model, api_id, energy, terminal in [
        ("GPT-5 (medium)", "reference", 10.0, 70.0),
        ("Candidate safe", "safe", 6.0, 70.0),
        ("Candidate bad", "bad", 4.0, 60.0),
    ]:
        row = {
            "SnapshotDate": "11/18/2026",
            "Company": "Provider",
            "Query Length": 1500,
            INDEX_COL: 80.0,
            KEY[0]: model,
            KEY[1]: api_id,
            KEY[2]: "Provider API",
            KEY[3]: "Accelerator",
            "ContextWindow": "128000",
            "MedianTokens/s": 40.0,
        }
        row.update({column: 70.0 for column in BENCHMARKS.values()})
        row[BENCHMARKS["terminal"]] = terminal
        row.update({column: energy if name == "energy" else 1.0
                    for name, column in RESOURCES.items()})
        rows.append(row)
    return pd.DataFrame(rows).to_csv(index=False).encode("utf-8")

def test_public_journey(tmp_path):
    ui = start(tmp_path)
    assert not ui.exception
    assert any("Exemple fictif" in x.value for x in ui.warning)
    assert any("Source des données : Exemple fictif" in x.value for x in ui.text)
    choice = widget(ui, "selectbox", "Examiner une candidate")
    for i, label in enumerate(choice.options):
        verdict = label.split(" · ")[0]
        widget(ui, "selectbox", choice.label).select_index(i).run()
        assert not ui.exception
        assert any("Verdict candidate : " + verdict in m.value for m in ui.markdown)
    assert len(choice.options) == 3

def test_uploaded_csv_drives_source_and_decisions(tmp_path):
    ui = start(tmp_path)
    assert not ui.exception
    temp_root = Path(tempfile.gettempdir())
    before = {path.name for path in temp_root.glob("cognibudget-upload-*")}
    widget(ui, "file_uploader", "Importer le dataset officiel (CSV)") \
        .upload("master_environmental_dataset.csv", uploaded_schema_csv(), "text/csv").run()
    assert not ui.exception
    assert any("Source des données : Fichier CSV importé : master_environmental_dataset.csv" in item.value
               for item in ui.text)
    reference = widget(ui, "selectbox", "Configuration actuelle")
    reference.select_index(next(i for i, option in enumerate(reference.options)
                                if option.startswith("GPT-5 (medium) |"))).run()
    for verdict in ("RECOMMEND", "REJECT"):
        choice = widget(ui, "selectbox", "Examiner une candidate")
        index = next(i for i, option in enumerate(choice.options)
                     if option.split(" · ", 1)[0] == verdict)
        choice.select_index(index).run()
        assert not ui.exception
        assert any(f"Verdict candidate : {verdict}" in item.value for item in ui.markdown)
    after = {path.name for path in temp_root.glob("cognibudget-upload-*")}
    assert after == before

def test_invalid_uploaded_csv_shows_error(tmp_path):
    ui = start(tmp_path)
    widget(ui, "file_uploader", "Importer le dataset officiel (CSV)") \
        .upload("invalid.csv", b"not,a,valid\n1,2,3", "text/csv").run()
    assert not ui.exception
    assert any("Impossible de charger ce CSV" in item.value for item in ui.error)

@pytest.mark.parametrize("kind,label,value", [
    ("number_input","Régression tolérée (points)",20.),
    ("selectbox","Profil à confirmer","Support client"),
    ("selectbox","Contrainte de latence","Premier token"),
    ("selectbox","Contrainte de latence","Temps total approximatif"),
    ("checkbox","Carbone non supérieur",True),
    ("checkbox","Eau non supérieure",True),
])
def test_constraints_preserve_both_identities(tmp_path, kind, label, value):
    ui=start(tmp_path)
    reference=widget(ui,"selectbox","Configuration actuelle").value
    choice=widget(ui,"selectbox","Examiner une candidate")
    choice.select_index(next(i for i,s in enumerate(choice.options) if "Atelier C |" in s)).run()
    identity=widget(ui,"selectbox","Examiner une candidate").value
    widget(ui,kind,label).set_value(value).run()
    assert not ui.exception
    assert widget(ui,"selectbox","Configuration actuelle").value==reference
    assert widget(ui,"selectbox","Examiner une candidate").value==identity
    if label=="Régression tolérée (points)":
        assert any("Verdict candidate : RECOMMEND" in m.value for m in ui.markdown)

def test_reordered_catalog_preserves_identity(tmp_path):
    ui=start(tmp_path)
    reference=widget(ui,"selectbox","Configuration actuelle").value
    choice=widget(ui,"selectbox","Examiner une candidate")
    choice.select_index(2).run()
    identity=widget(ui,"selectbox",choice.label).value
    changed=example_catalog().iloc[::-1].reset_index(drop=True)
    with patch("cognibudget.example.example_catalog",return_value=changed):
        ui.run()
    assert not ui.exception
    assert widget(ui,"selectbox","Configuration actuelle").value==reference
    assert widget(ui,"selectbox",choice.label).value==identity

@pytest.mark.parametrize("target",["Configuration actuelle","Examiner une candidate"])
def test_disappearance_requires_explicit_selection(tmp_path,target):
    ui=start(tmp_path)
    identity=widget(ui,"selectbox",target).value
    catalog=example_catalog()
    changed=catalog[catalog.key!=identity].reset_index(drop=True)
    with patch("cognibudget.example.example_catalog",return_value=changed):
        ui.run()
        assert not ui.exception
        assert widget(ui,"selectbox",target).value is None
        assert any("indisponible" in x.value and identity in x.value for x in ui.warning)
        assert not any("Verdict candidate" in x.value for x in ui.markdown)
        widget(ui,"selectbox",target).select_index(0).run()
        assert widget(ui,"selectbox",target).value != identity
        assert not ui.exception
