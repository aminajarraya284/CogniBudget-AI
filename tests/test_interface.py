from pathlib import Path
import shutil
from streamlit.testing.v1 import AppTest

def test_public_journey(tmp_path):
    # Start the actual app in a directory with no official data, even on a research machine.
    root = Path(__file__).resolve().parents[1]
    shutil.copyfile(root / "app.py", tmp_path / "app.py")
    ui = AppTest.from_file(str(tmp_path / "app.py")).run(timeout=25)
    assert not ui.exception
    assert any("Exemple fictif" in x.value for x in ui.warning)
    choice = next(w for w in ui.selectbox if w.label == "Examiner une candidate")
    for i, label in enumerate(choice.options):
        verdict = label.split(" · ")[0]
        next(w for w in ui.selectbox if w.label == choice.label).select_index(i).run()
        assert not ui.exception
        assert any("Verdict candidate : " + verdict in m.value for m in ui.markdown)
    assert len(choice.options) == 3
