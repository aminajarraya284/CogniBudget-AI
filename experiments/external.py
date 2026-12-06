"""Bounded, revision-pinned inspection. Results and samples stay on this machine."""
import csv
import io
import itertools
import json
from pathlib import Path
import re
import tarfile

import pandas as pd
import pyarrow.parquet as pq
import requests

ROOT = Path(__file__).resolve().parents[1]
SOURCES = {
    "JiaqiXue/R2-Bench":"1b6234647a21705da4c220f339e44fbe72c69bb2",
    "RouteWorks/RouterArena":"a4a062ce3313b56bb09c042e1bc37b61d34e3bd8",
    "facebook/optimal_thinking_bench":"949ee6b5dc7960928dab98704cb380ded43c7636",
    "withmartian/routerbench":"784021482c3f320c6619ed4b3bb3b41a21424fcb",
    "NPULH/LLMRouterBench":"b95870f9e60c589e82f7972c91ffa8de9ca89f85",
}
POOL = "https://raw.githubusercontent.com/ynulihao/LLMRouterBench/811df08b1b37646064eeb8cb6acfd498bf99885a/config/data_collector_proprietary_model_config.yaml"

def fetch(url, cap, partial=False):
    headers = {"Range":f"bytes=0-{cap-1}"} if partial else {}
    with requests.get(url, headers=headers, stream=True, timeout=(12,45)) as r:
        r.raise_for_status()
        data = r.raw.read(cap if partial else cap+1, decode_content=True)
        if len(data)>cap:
            raise ValueError("File exceeds inspection limit")
        return data

def matching(ids, official):
    ids=sorted(set(ids))
    exact=sorted(set(ids)&official)
    return dict(identifiers=ids, exact=exact, denominator=len(ids), official_ids=len(official),
                pct_external=100*len(exact)/len(ids) if ids else None)

def r2(base, files, entry, official):
    paths=[x for x in files if x.endswith(".csv")]
    entry["model_paths"]=matching(["/".join(x.split("/")[1:-1]) for x in paths],official)
    samples=[]
    entry["sample_files"]=[]
    for model in ["Qwen2.5-Math-1.5B-Instruct","Qwen2.5-Math-7B-Instruct"]:
        name=next(x for x in paths if x.endswith("/"+model+"/100_judge.csv"))
        # Only accept complete parsed answers. A truncation inside a quoted field raises.
        prefix=fetch(base+name,2*1024**2,partial=True)
        reader=csv.DictReader(io.StringIO(prefix.decode("utf-8",errors="ignore")),strict=True)
        rows=list(itertools.islice(reader,128))
        assert len(rows)==128 and all(row["correctness_score"] and row["actual_token_count"] for row in rows)
        entry["schema"]=reader.fieldnames
        entry["sample_files"].append(dict(file=name,bytes_read=len(prefix),rows=len(rows)))
        samples.append(pd.DataFrame(rows))
    p=samples[0].merge(samples[1],on="key",validate="one_to_one",suffixes=("_a","_b"))
    assert (p.original_prompt_a==p.original_prompt_b).all() and (p.golden_answer_a==p.golden_answer_b).all()
    result=[]
    for threshold in (0.5,0.8,1.0):
        a=pd.to_numeric(p.correctness_score_a)>=threshold
        b=pd.to_numeric(p.correctness_score_b)>=threshold
        result.append(dict(threshold=threshold,paired=len(p),source_success=int(a.sum()),
                           candidate_success=int(b.sum()),negative_flips=int((a&~b).sum()),positive_flips=int((~a&b).sum()),
                           source_tokens=int(pd.to_numeric(p.actual_token_count_a).sum()),
                           candidate_tokens=int(pd.to_numeric(p.actual_token_count_b).sum())))
    entry["pilot"]=result

def inspect(source,rev,official):
    url="https://huggingface.co/datasets/"+source
    base=url+"/resolve/"+rev+"/"
    meta=json.loads(fetch("https://huggingface.co/api/datasets/"+source+"/revision/"+rev+"?blobs=true",1024**2))
    assert meta["sha"]==rev
    files={x["rfilename"]:x["size"] for x in meta["siblings"]}
    entry=dict(url=url,revision=rev,bytes=sum(files.values()),files=len(files),
               card_license=(meta.get("cardData") or {}).get("license"))
    if "LICENSE" in files:
        entry["license_file"]=fetch(base+"LICENSE",64000).decode().splitlines()[0]
    if source.endswith("R2-Bench"):
        r2(base,files,entry,official)
    elif source.endswith("RouterArena"):
        name=next(n for n in files if "sub_10" in n)
        table=pq.read_table(io.BytesIO(fetch(base+name,2*1024**2)))
        entry.update(file=name,rows=table.num_rows,schema=table.column_names)
    elif source.endswith("thinking_bench"):
        buf=fetch(base+"otl_bench.jsonl",32000,partial=True)
        rows=[json.loads(x) for x in buf.splitlines()[:-1]]
        entry.update(rows=len(rows),schema=list(rows[0]))
    elif source.endswith("/routerbench"):
        name="routerbench_0shot.pkl"
        signature=fetch(base+name,64,partial=True)
        entry.update(file=name,bytes_read=len(signature),pickle_protocol=signature[1] if signature[0]==128 else None,
                     filesizes=files,rows=0,schema=None)
    else:
        packed=fetch(base+"bench-release.tar.gz",4*1024**2,partial=True)
        with tarfile.open(fileobj=io.BytesIO(packed),mode="r|gz") as tar:
            member=next(m for m in tar if m.isfile() and m.name.endswith(".json"))
            if member.size>16*1024**2:
                raise ValueError("Member exceeds inspection limit")
            real=json.load(tar.extractfile(member))
        config=fetch(POOL,1024**2).decode()
        entry.update(member=member.name,sample_model=real["model_name"],sample_model_match=matching([real["model_name"]],official),
                     top_fields=list(real),record_fields=list(real["records"][0]),rows=len(real["records"]),
                     pool_source=POOL,pool_match=matching(re.findall(r"^\s*api_model_name:\s*(\S+)",config,re.M),official))
    return entry

def main():
    official=set(pd.read_csv(ROOT/"data/raw/master_environmental_dataset.csv",usecols=["API ID"])["API ID"].dropna())
    out={}
    for source,revision in SOURCES.items():
        try:
            out[source]=inspect(source,revision,official)
        except (OSError, ValueError, AssertionError, StopIteration, csv.Error, tarfile.TarError) as err:
            out[source]=dict(revision=revision,error=type(err).__name__+": "+str(err).split("?")[0][:250])
    dest=ROOT/"outputs/phase2/external.json"
    dest.parent.mkdir(parents=True,exist_ok=True)
    dest.write_text(json.dumps(out,indent=2,ensure_ascii=False),encoding="utf-8")
    if any("error" in rec for rec in out.values()):
        raise SystemExit("Partial inspection; see local JSON")

if __name__=="__main__":
    main()
