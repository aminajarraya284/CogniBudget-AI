"""Measure one fresh interpreter per build with the same official CSV."""
import json,statistics,sys,time
from pathlib import Path
import psutil
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,sys.argv[1] if len(sys.argv)>1 else str(ROOT))
from cognibudget.engine import load_data,alternatives,PROFILES
path=ROOT/'data/raw/master_environmental_dataset.csv'
proc=psutil.Process()
start=time.perf_counter()
cpu=time.process_time()
df,report=load_data(path)
wall=time.perf_counter()-start
cpu_load=time.process_time()-cpu
s=df[(df.date==df.date.max())&(df['Query Length']==1500)]
ref=s.index[s.Model=='GPT-5 (medium)'][0]
dur=[]
cpu=time.process_time()
for _ in range(30):
    start=time.perf_counter()
    alternatives(s,ref,PROFILES['Programmation'])
    dur.append(time.perf_counter()-start)
print(json.dumps(dict(rows=len(df),load_s=wall,load_cpu_s=cpu_load,median_decision_ms=statistics.median(dur)*1000,cpu_ms_per_decision=(time.process_time()-cpu)*1000/len(dur),rss_mb=proc.memory_info().rss/1e6,peak_rss_mb=getattr(proc.memory_info(),'peak_wset',0)/1e6,LLM_calls=0)))

