from pathlib import Path
import shutil
from unittest.mock import patch

import pandas as pd
import pytest
from streamlit.testing.v1 import AppTest
from cognibudget.example import example_catalog

def start(tmp_path):
    root = Path(__file__).resolve().parents[1]
    shutil.copyfile(root / "app.py", tmp_path / "app.py")
    return AppTest.from_file(str(tmp_path / "app.py")).run(timeout=25)

def widget(ui, kind, label):
    return next(w for w in getattr(ui, kind) if w.label == label)

def test_public_journey(tmp_path):
    ui = start(tmp_path)
    assert not ui.exception
    assert any("Exemple fictif" in x.value for x in ui.warning)
    choice = widget(ui, "selectbox", "Examiner une candidate")
    for i, label in enumerate(choice.options):
        verdict = label.split(" · ")[0]
        widget(ui, "selectbox", choice.label).select_index(i).run()
        assert not ui.exception
        assert any("Verdict candidate : " + verdict in m.value for m in ui.markdown)
    assert len(choice.options) == 3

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
