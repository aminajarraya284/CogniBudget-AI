import pandas as pd
from experiments.selective import groups, panel, predictions, HIDDEN, FEATURES, VISIBLE

def test_shared_api_joins_families_transitively():
    d=pd.DataFrame({"family":["A","B","B","C","D"],"API ID":["u","u","v","v","w"]})
    g=groups(d)
    assert g["A"]==g["B"]==g["C"]
    assert g["A"]!=g["D"]

def test_hidden_labels_never_enter_predictors_and_empty_history_abstains_from_learning():
    s=pd.DataFrame([{"key":str(i),"energy":10-i,"latency":2,**dict.fromkeys(VISIBLE,55),
                     **dict.fromkeys(HIDDEN,30+i)} for i in range(3)])
    p=panel(s)
    assert len(p)==3
    assert all("delta_"+h not in FEATURES and h not in FEATURES for h in HIDDEN)
    score,fallback=predictions(p.head(0),p)
    assert fallback
    assert (score["arbres"]==0.5).all()
