"""Externally human-rated candidate decompositions; no training or automatic generation."""
import json,csv,urllib.request,hashlib,re,argparse,time
from pathlib import Path
from scipy.stats import spearmanr
from nli_v7 import NLI
def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url,headers={"User-Agent":"ZenCanvas-research"}),timeout=60) as r:
        b=r.read(20_000_001)
    if len(b)>20_000_000:raise ValueError("source too large")
    return b
def setup(root):
    root.mkdir(parents=True,exist_ok=True)
    commit="835bc5e4754aa86c27eab5764649e796900eb7c8"
    tree=json.loads(fetch(f"https://api.github.com/repos/megagonlabs/factlens/git/trees/{commit}?recursive=1"))["tree"]
    paths=[x["path"] for x in tree if x["type"]=="blob" and x["path"].startswith("synthetic/") and x["path"].endswith((".json",".jsonl",".csv"))]
    if not paths:raise ValueError("no supported data paths")
    manifest={"commit":commit,"files":{}}
    for i,p in enumerate(paths):
        b=fetch(f"https://raw.githubusercontent.com/megagonlabs/factlens/{commit}/{p}");name=str(i)+Path(p).suffix;(root/name).write_bytes(b);manifest["files"][name]={"source":p,"sha256":hashlib.sha256(b).hexdigest()}
    (root/"manifest.json").write_text(json.dumps(manifest,indent=2))
def records(p):
    if p.suffix==".csv":
        with p.open() as f:return list(csv.DictReader(f))
    if p.suffix==".jsonl":return [json.loads(l) for l in p.read_text().splitlines() if l.strip()]
    x=json.loads(p.read_text())
    if isinstance(x,list):return x
    if isinstance(x,dict) and all(isinstance(v,dict) for v in x.values()):return list(x.values())
    raise ValueError("unexpected JSON shape")
def tok(s):return set(re.findall(r"\w+",s.casefold()))
def corr(x,y):
    if len(set(x))<2 or len(set(y))<2:return None
    return float(spearmanr(x,y).statistic)
def main():
    p=argparse.ArgumentParser();p.add_argument("--root",required=True);p.add_argument("--model-dir",required=True);p.add_argument("--setup",action="store_true");a=p.parse_args();root=Path(a.root)
    if a.setup:setup(root);return
    manifest=json.loads((root/"manifest.json").read_text());rows=[];pairs=[];schema={};skipped=0
    keys=[f"{m}_human{i}" for m in ("coverage","sufficiency","atomicity") for i in (1,2)]
    for name,m in manifest["files"].items():
        path=root/name
        if hashlib.sha256(path.read_bytes()).hexdigest()!=m["sha256"]:raise ValueError("source hash")
        data=records(path);schema[name]={"n":len(data),"keys":sorted(set().union(*(r.keys() for r in data if isinstance(r,dict))))}
        for i,r in enumerate(data):
            if not isinstance(r,dict) or not all(k in r for k in ["claim","sub_claims",*keys]):skipped+=1;continue
            c=r["claim"];sub=r["sub_claims"]
            if isinstance(sub,str):
                try:sub=json.loads(sub)
                except ValueError:
                    import ast
                    try:sub=ast.literal_eval(sub)
                    except (ValueError,SyntaxError):sub=None
            if not isinstance(c,str) or not isinstance(sub,list) or not sub or any(not isinstance(s,str) for s in sub):skipped+=1;continue
            try:
                ratings={}
                for k in keys:
                    if k.startswith("coverage"):ratings[k]=float(r[k])
                    else:
                        values=json.loads(r[k]) if isinstance(r[k],str) else r[k]
                        if not isinstance(values,list) or len(values)!=len(sub) or not values:raise ValueError("rating alignment")
                        ratings[k]=sum(map(float,values))/len(values)
            except (ValueError,TypeError):skipped+=1;continue
            if not all(__import__("math").isfinite(v) for v in ratings.values()):skipped+=1;continue
            h=" ".join(sub);ct,ht=tok(c),tok(h);overlap=len(ct&ht)
            rows.append({"id":f"{name}:{i}","group":hashlib.sha256(c.encode()).hexdigest(),"n_subclaims":len(sub),"ratings":ratings,"recall":overlap/max(1,len(ct)),"f1":2*overlap/max(1,len(ct)+len(ht))})
            pairs.extend([(h,c),(c,h)])
    print("RC2_SCHEMA "+json.dumps({"manifest":manifest,"schema":schema,"valid":len(rows),"skipped":skipped}))
    if not rows:raise ValueError("no rated candidates")
    model=NLI(a.model_dir);t=time.perf_counter();scores=model.predict(pairs);elapsed=time.perf_counter()-t
    for i,r in enumerate(rows):r["nli"]=min(scores[2*i]["entailment"],scores[2*i+1]["entailment"])
    summary={m:{k:corr([r[m] for r in rows],[r["ratings"][k] for r in rows]) for k in keys} for m in ("recall","f1","nli")}
    inter={k:corr([r["ratings"][k+"_human1"] for r in rows],[r["ratings"][k+"_human2"] for r in rows]) for k in ("coverage","sufficiency","atomicity")}
    groups=len({r["group"] for r in rows});gate=len(rows)>=60 and groups>=10 and all((summary["nli"][k] or 0)>=.5 for k in keys if not k.startswith("atomicity"))
    result={"manifest":manifest,"schema":schema,"rows":rows,"skipped":skipped,"groups":groups,"summary":summary,"interrater":inter,"seconds":elapsed,"gate":gate}
    Path("rc2-annotation-results.json").write_text(json.dumps(result,indent=2));print("RC2_ANNOTATION "+json.dumps({k:v for k,v in result.items() if k!="rows"}))
if __name__=="__main__":main()
