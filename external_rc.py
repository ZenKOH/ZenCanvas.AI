"""Frozen out-of-corpus inference and correlated acceptance errors. No evaluation fitting."""
import argparse,json,hashlib,time,urllib.request,re
from pathlib import Path
from external_v9 import Deberta,MODEL,REV_D,FILES
from nli_v7 import NLI
from external_v8 import metrics
from semantic_retrieval import sha
ANLI_REV="4a5e87aecb907958813157ec5f15bd2aff6a184b"
ANLI_FILE="plain_text/anli-test_r1.parquet"
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"ZenCanvas-research"}),timeout=60) as r:return r.read(30_000_001)
def setup(root):
    from huggingface_hub import snapshot_download,hf_hub_download
    root.mkdir(parents=True,exist_ok=True);d=root/"deberta"
    snapshot_download(MODEL,revision=REV_D,allow_patterns=list(FILES),local_dir=d)
    (d/"manifest.json").write_text(json.dumps({"revision":REV_D,"files":{f:sha(d/f) for f in FILES}}))
    hf_hub_download("facebook/anli",ANLI_FILE,repo_type="dataset",revision=ANLI_REV,local_dir=root/"anli")
    commit="1fbc36364f5639d294299784958599fda0978472"
    (root/"source-commit.txt").write_text(commit)
    for name in ("fever","vitaminc"):
        b=fetch(f"https://raw.githubusercontent.com/copenlu/sufficient_facts/{commit}/data/sufficient_facts/{name}_sufficient_facts.jsonl")
        if len(b)>30_000_000:raise ValueError("source too large")
        expected={"fever":"c6b8910a3d4a358140ed0bd4fdbb5f94acf957c37b80b4732a1c0577e5979532","vitaminc":"be196f486a4cd0fbd63206c4d7b54ba3c6dbd5e5c1733a6ebc61b0d4986cde6d"}
        if hashlib.sha256(b).hexdigest()!=expected[name]:raise ValueError("historical corpus hash mismatch")
        (root/(name+".jsonl")).write_bytes(b)
def sample(rows,n):return sorted(rows,key=lambda r:hashlib.sha256(str(r[0]).encode()).hexdigest())[:n]
def load(root):
    import pyarrow.parquet as pq
    ap=root/"anli"/ANLI_FILE;raw=pq.read_table(ap).to_pylist()
    assert len(raw)==1000 and set(r["label"] for r in raw)=={0,1,2}
    out={"anli":sample([(r["uid"],r["premise"],r["hypothesis"],r["label"]==0) for r in raw],200)}
    meta={"anli":{"sha256":sha(ap),"total":len(raw)}}
    for name in ("fever","vitaminc"):
        p=root/(name+".jsonl");rows=[];labels={};malformed=0
        for i,line in enumerate(p.read_text().splitlines()):
            r=json.loads(line);label=r.get("label_after")
            label=label.strip().upper().replace(" ","_") if isinstance(label,str) else ""
            labels[label]=labels.get(label,0)+1
            if label not in ("ENOUGH_--_IRRELEVANT","ENOUGH_--_REPEATED","NOT_ENOUGH"):malformed+=1;continue
            before=r.get("label_before")
            if before not in ("SUPPORTS","REFUTES"):malformed+=1;continue
            evidence=r.get("evidence")
            if not isinstance(evidence,list) or not isinstance(r.get("claim"),str):malformed+=1;continue
            # Published evidence entries are [title, sentence] or lists of strings.
            pieces=[]
            for e in evidence:
                if isinstance(e,str):pieces.append(e)
                elif isinstance(e,list) and all(isinstance(x,str) for x in e):pieces.append(" ".join(e))
                else:raise ValueError("unexpected evidence shape")
            rows.append((i," ".join(pieces),r["claim"],label.startswith("ENOUGH_") and before=="SUPPORTS"))
        if len(rows)<150:raise ValueError(f"{name} insufficient valid annotated pairs: {len(rows)}, labels {labels}")
        out[name]=sample(rows,150);meta[name]={"sha256":sha(p),"labels":labels,"malformed":malformed,"valid":len(rows)}
    return out,meta
def numeric(p,h):
    pat=r"(?<!\w)\d+(?:[.,]\d+)*(?!\w)"
    return set(re.findall(pat,h))<=set(re.findall(pat,p))
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--minilm",required=True);p.add_argument("--setup",action="store_true");a=p.parse_args();root=Path(a.root)
    if a.setup:setup(root);return
    data,meta=load(root);models={"minilm":NLI(a.minilm),"deberta":Deberta(root/"deberta")};out={}
    for name,rows in data.items():
        pairs=[(p,h) for _,p,h,_ in rows];scores={};timing={}
        for m,model in models.items():
            t=time.perf_counter();scores[m]=model.predict(pairs);timing[m]=time.perf_counter()-t
        records=[]
        for j,(i,p,h,gold) in enumerate(rows):
            x=scores["minilm"][j]["entailment"];y=scores["deberta"][j]["entailment"];a1=x>=.5;a2=y>=.65;v=numeric(p,h)
            records.append({"id":i,"gold":gold,"minilm_score":x,"deberta_score":y,"minilm":a1,"deberta":a2,"and":a1 and a2,"or":a1 or a2,"grounded_and":a1 and a2 and v,"always":True,"never":False,"numeric_ok":v})
        summary={}
        for m in ("minilm","deberta","and","or","grounded_and","always","never"):
            r=metrics(records,m,1);r["fn"]=sum(x["gold"] and not x[m] for x in records);r["tn"]=sum(not x["gold"] and not x[m] for x in records);summary[m]=r
        r=summary["grounded_and"];gate=r["correct"]>=20 and r["risk"] is not None and r["risk"]<=.2 and r["risk_wilson95"][1]<=.3
        f1={x["id"] for x in records if not x["gold"] and x["minilm"]};f2={x["id"] for x in records if not x["gold"] and x["deberta"]}
        out[name]={"summary":summary,"gate":gate,"joint_false":len(f1&f2),"conditional_overlap":len(f1&f2)/len(f1) if f1 else None,"timing":timing,"rows":records}
    result={"metadata":meta,"sufficientfacts_commit":(root/"source-commit.txt").read_text(),"results":out}
    Path("external-rc-results.json").write_text(json.dumps(result,indent=2))
    print("EXTERNALRC "+json.dumps({n:{k:v for k,v in r.items() if k!="rows"} for n,r in out.items()}))
if __name__=="__main__":main()
