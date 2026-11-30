"""External published RTE pairs; calibration/heldout hash split fixed in protocol."""
import argparse,hashlib,json,math,re
from pathlib import Path
from nli_v7 import NLI
from semantic_retrieval import sha
REV="18a0931368205696fb56cdcacb83bc1da7ffcd6f"
FILE="rte/validation/0000.parquet"
GRID=[0,.25,.5,.65,.75,.85,.9,.95,.99,1.01]
def fetch(directory):
    from huggingface_hub import hf_hub_download
    return hf_hub_download("nyu-mll/glue",FILE,repo_type="dataset",revision=REV,local_dir=directory)
def tokens(s):return set(re.findall(r"\w+",s.casefold()))
def baseline(p,h):
    a,b=tokens(p),tokens(h)
    overlap=len(a&b)/max(1,len(b))
    numbers=lambda s:set(re.findall(r"\b\d+(?:\.\d+)?\b",s))
    neg={"not","no","never","neither","without"}
    veto=bool(numbers(h)-numbers(p)) or bool(b&neg)!=bool(a&neg)
    return overlap,0 if veto else overlap
def wilson(k,n):
    if not n:return None
    z=1.95996398454;p=k/n;den=1+z*z/n;center=(p+z*z/(2*n))/den;half=z*math.sqrt(p*(1-p)/n+z*z/(4*n*n))/den
    return [max(0,center-half),min(1,center+half)]
def metrics(rows,name,t):
    a=[r for r in rows if r[name]>=t];wrong=sum(not r["gold"] for r in a);correct=len(a)-wrong
    return {"n":len(rows),"accepted":len(a),"correct":correct,"wrong":wrong,"coverage":len(a)/len(rows),"risk":wrong/len(a) if a else None,"risk_wilson95":wilson(wrong,len(a)),"coverage_wilson95":wilson(len(a),len(rows))}
def main():
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--dataset-dir",required=True);p.add_argument("--setup",action="store_true");a=p.parse_args()
    if a.setup:print(fetch(a.dataset_dir));return
    import pyarrow.parquet as pq
    path=Path(a.dataset_dir)/FILE;rows=pq.read_table(path).to_pylist()
    if len(rows)!=277 or set(r["label"] for r in rows)!={0,1} or len({r["idx"] for r in rows})!=277:raise ValueError("unexpected RTE data")
    rows.sort(key=lambda r:hashlib.sha256(str(r["idx"]).encode()).hexdigest())
    model=NLI(a.model_dir);scores=model.predict([(r["sentence1"],r["sentence2"]) for r in rows])
    out=[]
    for r,s in zip(rows,scores):
        l,v=baseline(r["sentence1"],r["sentence2"]);out.append({"idx":r["idx"],"gold":r["label"]==0,"nli":s["entailment"],"lexical":l,"veto":v})
    cal,test=out[:100],out[100:];summary={}
    for name in ("nli","lexical","veto"):
        candidates=[]
        for t in GRID:
            m=metrics(cal,name,t)
            if m["accepted"]>=10 and m["risk"]<=.1:candidates.append((m["correct"],-m["wrong"],t))
        t=max(candidates)[2] if candidates else 1.01
        summary[name]={"threshold":t,"calibration":metrics(cal,name,t),"heldout":metrics(test,name,t),"curve":[{"threshold":t,**metrics(test,name,t)} for t in GRID]}
        m=summary[name]["heldout"];summary[name]["gate"]=m["correct"]>=20 and m["risk"] is not None and m["risk"]<=.2
    result={"dataset":"nyu-mll/glue RTE validation","revision":REV,"sha256":sha(path),"calibration":cal,"heldout":test,"summary":summary}
    Path("external-results.json").write_text(json.dumps(result,indent=2))
    print("EXTERNAL "+json.dumps({k:{x:y for x,y in v.items() if x!="curve"} for k,v in summary.items()}))
if __name__=="__main__":main()
