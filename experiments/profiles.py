"""Matched reference decisions and leave-one-capability-out guard at equal coverage."""
import json
from pathlib import Path
import sys
import numpy as np
import pandas as pd

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from cognibudget.audit import BENCHMARK_SETS, constant_population
from cognibudget.engine import PROFILES, load_data, total_seconds

def decisions(s, axes, latency):
    energy=s.energy.to_numpy()
    score=s[axes].to_numpy()
    choices=[]
    for i in range(len(s)):
        eligible=np.flatnonzero((energy<energy[i]) & (latency<=latency[i]) & (score>=score[i]).all(axis=1))
        if len(eligible):
            j=eligible[np.argmin(energy[eligible])]
            choices.append((i,int(j)))
    return choices

def main():
    data,_=load_data(ROOT/"data/raw/master_environmental_dataset.csv")
    dates=sorted(data.loc[data["Query Length"]==1500,"date"].unique())
    records=[]
    guards=[]
    panel=BENCHMARK_SETS["S13"]
    for date in [dates[len(dates)//2], dates[3*len(dates)//4], dates[-1]]:
        s=constant_population(data,"S13",date,1500)
        for mode, latency in [("TTFT",s.latency.to_numpy()),("total",np.array([total_seconds(r,1500) for _,r in s.iterrows()],dtype=float))]:
            for name,axes in PROFILES.items():
                rec=decisions(s,axes,latency)
                hidden=[c for c in panel if c not in axes]
                regress=sum(any(s.loc[j,c]<s.loc[i,c] for c in hidden) for i,j in rec)
                records.append(dict(date=str(pd.Timestamp(date).date()),latency=mode,profile=name,total=len(s),
                                    changes=len(rec),hidden_axes=len(hidden),with_hidden_regression=regress if hidden else None,
                                    conditional_median_saving_pct=float(np.median([100*(1-s.energy[j]/s.energy[i]) for i,j in rec])) if rec else None,
                                    global_energy_saving_pct=float(100*sum(s.energy[i]-s.energy[j] for i,j in rec)/s.energy.sum()) if len(s) else None))
            masked=[]
            for h in panel:
                for i,j in decisions(s,[a for a in panel if a!=h],latency):
                    masked.append((h, s.loc[j,h]<s.loc[i,h], i,j))
            for protect in [["factual"],["factual","nonhallu"]]:
                kept=[row for row in masked if row[0] not in protect]
                bad=sum(int(x[1]) for x in masked)
                guards.append(dict(date=str(pd.Timestamp(date).date()),latency=mode,protected=protect,
                                   possible=len(s)*len(panel),base=len(masked),base_bad=bad,kept=len(kept),
                                   kept_bad=sum(int(x[1]) for x in kept),
                                   random_bad_at_equal_coverage=bad*len(kept)/len(masked) if masked else None))
    out=ROOT/"outputs/phase2/profiles.json"
    out.parent.mkdir(parents=True,exist_ok=True)
    out.write_text(json.dumps(dict(profiles=records,guards=guards),indent=2),encoding="utf-8")

if __name__=="__main__":
    main()
