"""Retrospective replay on exact pairs. All outputs derived from the CSV stay local."""
import hashlib
import itertools
import json
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
import psutil
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cognibudget.audit import BENCHMARKS, BENCHMARK_SETS
from cognibudget.engine import load_data
from experiments.hidden_regression import split_family

VISIBLE = BENCHMARK_SETS["S5"]
HIDDEN = [c for c in BENCHMARK_SETS["S13"] if c not in VISIBLE]
FEATURES = ["energy_ratio", "latency_delta", *["delta_" + c for c in VISIBLE]]
OUT = ROOT / "outputs/phase2"

def groups(data):
    """Unite every heuristic family sharing an API ID, using identity metadata only."""
    parent = {f: f for f in data.family.unique()}
    def root(f):
        while parent[f] != f:
            f = parent[f]
        return f
    for _, rows in data.groupby("API ID"):
        roots = sorted({root(f) for f in rows.family.unique()})
        for f in roots[1:]:
            parent[f] = roots[0]
    return {f: root(f) for f in parent}

def bucket(f):
    return int(hashlib.sha256(f.encode()).hexdigest()[:8], 16) % 4

def cross(s):
    return s.merge(s, how="cross", suffixes=("_a", "_b")).query("key_a != key_b").copy()

def old_funnel(s):
    s = s[s.family.map(split_family)]
    labeled = s.dropna(subset=["factual", "energy", "latency"])
    p = cross(labeled)
    steps = {"reserved_configurations":len(s), "with_target_resources":len(labeled), "ordered":len(p)}
    for criterion, condition in [
        ("lower_energy", p.energy_b < p.energy_a), ("latency_ok", p.latency_b <= p.latency_a),
        ("code_ok", p.code_b >= p.code_a), ("instructions_ok", p.instructions_b >= p.instructions_a)]:
        p = p[condition.loc[p.index]]
        steps[criterion] = len(p)
    steps.update(sources=p.key_a.nunique(), endpoints=len(set(p.key_a) | set(p.key_b)),
                 families=len(set(p.family_a) | set(p.family_b)), positives=int((p.factual_b < p.factual_a).sum()),
                 pair_ids=p[["key_a","key_b","family_a","family_b"]].values.tolist())
    return steps

def panel(s):
    complete = s.dropna(subset=[*VISIBLE, *HIDDEN, "energy", "latency"])
    p = cross(complete)
    p = p[(p.energy_b < p.energy_a) & (p.latency_b <= p.latency_a)].copy()
    for c in VISIBLE:
        p["delta_" + c] = p[c + "_b"] - p[c + "_a"]
        p = p[p["delta_" + c] >= 0].copy()
    p["energy_ratio"] = p.energy_b / p.energy_a
    p["latency_delta"] = p.latency_b - p.latency_a
    for c in HIDDEN:
        p[c] = (p[c + "_b"] < p[c + "_a"]).astype(int)
    return p.reset_index(drop=True)

def predictions(train, test):
    count = len(HIDDEN)
    truth = train[HIDDEN].to_numpy()
    prior = (truth.sum(axis=0) + 1) / (len(train) + 2)
    n = len(test)
    orders = {"historique": np.tile(prior,(n,1)), "fixe":np.tile(-np.arange(count),(n,1)),
              "factuel":np.tile([2 if c=="factual" else 1 if c=="nonhallu" else 0 for c in HIDDEN],(n,1))}
    # Stable per pair, independent of row order and of the labels.
    orders["aléatoire"] = np.stack([np.random.default_rng(int.from_bytes(hashlib.sha256(
        (a+"\n"+b).encode()).digest()[:8],"big")).random(count) for a,b in zip(test.key_a,test.key_b)])
    def design(frame):
        return np.column_stack((np.repeat(frame[FEATURES].to_numpy(), count, axis=0),
                                np.tile(np.eye(count), (len(frame),1))))
    models = {"logistique":make_pipeline(StandardScaler(),LogisticRegression(max_iter=500, random_state=7)),
              "arbres":ExtraTreesClassifier(n_estimators=48,min_samples_leaf=4,random_state=7,n_jobs=1)}
    fallback = np.unique(truth).size < 2
    for name, model in models.items():
        if fallback:
            orders[name] = orders["historique"]
        else:
            model.fit(design(train), truth.ravel())
            orders[name] = model.predict_proba(design(test))[:,1].reshape(n,count)
    return orders, fallback

def replay(train, test):
    if test.empty:
        return {"pairs":0, "folds":[], "policies":{}}
    left, right = test.group_a.map(bucket), test.group_b.map(bucket)
    folds, parts = [], []
    for i,j in itertools.combinations_with_replacement(range(4),2):
        block = test[(np.minimum(left,right)==i) & (np.maximum(left,right)==j)]
        if block.empty:
            continue
        held = {i,j}
        fit = train[~train.group_a.map(bucket).isin(held) & ~train.group_b.map(bucket).isin(held)]
        assert not ((set(fit.group_a)|set(fit.group_b)) & (set(block.group_a)|set(block.group_b)))
        assert not ((set(fit["API ID_a"])|set(fit["API ID_b"])) & (set(block["API ID_a"])|set(block["API ID_b"])))
        assert fit.empty or fit.date_a.max() < block.date_a.min()
        scores, fallback = predictions(fit, block)
        folds.append(dict(buckets=[i,j],train=len(fit),test=len(block),fallback=fallback))
        parts.append((block, scores))
    cases=pd.concat([b for b,_ in parts])
    assert len(cases)==len(test) and cases.index.is_unique
    y=cases[HIDDEN].to_numpy()
    bad=y.any(axis=1)
    metrics={}
    for name in parts[0][1]:
        score=np.concatenate([pred[name] for _,pred in parts])
        ranked=np.take_along_axis(y, np.argsort(-score,axis=1,kind="stable"),axis=1)
        checks=np.where(bad,ranked.argmax(axis=1)+1,len(HIDDEN))
        assert np.array_equal(ranked.any(axis=1),bad)
        metrics[name] = dict(checks=int(checks.sum()),caught_at_2=int(ranked[:,:2].any(axis=1).sum()),
                             average_precision=float(average_precision_score(y.ravel(),score.ravel())) if bad.any() else None,
                             brier=float(brier_score_loss(y.ravel(),score.ravel())) if name in ("historique","logistique","arbres") else None)
    safe=cases[~bad].sort_values("energy_b").drop_duplicates("key_a")
    return dict(pairs=len(cases),sources=cases.key_a.nunique(),endpoints=len(set(cases.key_a)|set(cases.key_b)),
                groups=len(set(cases.group_a)|set(cases.group_b)),unsafe=int(bad.sum()),positive_checks=int(y.sum()),
                exhaustive=y.size,reference_changes=len(safe),accessible_Wh_one_query_per_source=float((safe.energy_a-safe.energy_b).sum()),
                folds=folds,policies=metrics)

def main():
    start=time.perf_counter()
    cpu=time.process_time()
    data,_=load_data(ROOT/"data/raw/master_environmental_dataset.csv")
    data["group"]=data.family.map(groups(data))
    by_length={}
    cover=[]
    for length, frame in data.groupby("Query Length"):
        dates=sorted(frame.date.unique())
        prior=None
        periods=[]
        for position in (len(dates)//4,len(dates)//2,3*len(dates)//4,len(dates)-1):
            date=dates[position]
            s=frame[frame.date==date]
            p=panel(s)
            for c in BENCHMARKS:
                cover.append(dict(length=int(length),date=str(pd.Timestamp(date).date()),capability=c,observed=int(s[c].count()),total=len(s)))
            periods.append(dict(date=str(pd.Timestamp(date).date()),configs=len(s),full_panel=len(s.dropna(subset=[*VISIBLE,*HIDDEN,"latency"])),
                                eligible=len(p),replay=replay(prior,p) if prior is not None else None))
            prior=p
        by_length[int(length)]=dict(first=str(pd.Timestamp(dates[0]).date()),snapshots=len(dates),periods=periods)
    last=data[(data.date==data.date.max())&(data["Query Length"]==1500)]
    result=dict(visible=VISIBLE,hidden=HIDDEN,features=FEATURES,original=old_funnel(last),by_length=by_length,
                cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-start,
                rss_MB=psutil.Process().memory_info().rss/1e6,LLM_calls=0)
    OUT.mkdir(parents=True,exist_ok=True)
    (OUT/"selective.json").write_text(json.dumps(result,indent=2,ensure_ascii=False),encoding="utf-8")
    pd.DataFrame(cover).to_csv(OUT/"coverage.csv",index=False)

if __name__=="__main__":
    main()
