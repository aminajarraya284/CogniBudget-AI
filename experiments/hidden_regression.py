"""Bounded experiment: predict masked factual regression across unseen families and time.

This is a research experiment, not a production probability. The outcome and
global IQ are excluded from inputs. Both ends of every test pair belong to
families absent from training; the final snapshot is also later than training.
"""
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from sklearn.dummy import DummyClassifier
from sklearn.ensemble import ExtraTreesClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, brier_score_loss
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from cognibudget.engine import load_data  # noqa: E402

def split_family(name):
    return int(hashlib.sha256(name.encode()).hexdigest()[:8], 16) % 5 < 2

def pairs(frame):
    features, labels = [], []
    axes = ['code', 'science', 'instructions', 'math', 'longctx', 'scicode', 'terminal', 'tools']
    for _, s in frame.groupby('date'):
        s = s.dropna(subset=['factual', 'energy', 'latency']).reset_index(drop=True)
        for i, a in s.iterrows():
            for j, b in s.iterrows():
                if i == j or b.energy >= a.energy or b.latency > a.latency:
                    continue
                # Only candidates meeting observed code and instructions are evaluated.
                if any(pd.isna(a[k]) or pd.isna(b[k]) or b[k] < a[k] for k in ['code', 'instructions']):
                    continue
                features.append([b.energy / a.energy, b.latency - a.latency] + [b[k] - a[k] for k in axes])
                labels.append(int(b.factual < a.factual))
    return np.array(features), np.array(labels)

def main():
    data, _ = load_data(ROOT / 'data/raw/master_environmental_dataset.csv')
    data = data[data['Query Length'] == 1500].copy()
    dates = sorted(data.date.unique())
    # Three spaced historical snapshots; final held out by date and family.
    train_dates = [dates[len(dates)//4], dates[len(dates)//2], dates[3*len(dates)//4]]
    test_date = dates[-1]
    held = data.family.map(split_family)
    train, test = data[data.date.isin(train_dates) & ~held], data[(data.date == test_date) & held]
    x_train, y_train = pairs(train); x_test, y_test = pairs(test)
    result = {'train_dates': [str(pd.Timestamp(x).date()) for x in train_dates], 'test_date': str(pd.Timestamp(test_date).date()), 'train_families': int(train.family.nunique()), 'test_families': int(test.family.nunique()), 'n_train_pairs': len(y_train), 'n_test_pairs': len(y_test), 'train_positive': int(sum(y_train)), 'test_positive': int(sum(y_test)), 'models': {}}
    if len(set(y_train)) < 2 or len(set(y_test)) < 2:
        result['status'] = 'Insufficient classes; no performance claim.'
    else:
        models = {'frequency': DummyClassifier(strategy='prior'), 'logistic': make_pipeline(SimpleImputer(strategy='median'), StandardScaler(), LogisticRegression(max_iter=1000, random_state=42)), 'extra_trees': make_pipeline(SimpleImputer(strategy='median'), ExtraTreesClassifier(n_estimators=100, min_samples_leaf=5, random_state=42, n_jobs=1))}
        for name, model in models.items():
            model.fit(x_train, y_train)
            p = model.predict_proba(x_test)[:, 1]
            result['models'][name] = {'average_precision': float(average_precision_score(y_test, p)), 'brier': float(brier_score_loss(y_test, p))}
        result['status'] = 'Exploratory only; one small held-out split, no deployment.'
    out = ROOT / 'experiments/hidden_regression_results.json'
    out.write_text(json.dumps(result, indent=2, ensure_ascii=False), encoding='utf-8')
    print(json.dumps(result, indent=2))

if __name__ == '__main__': main()
