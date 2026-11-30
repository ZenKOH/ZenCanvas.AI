"""Fixed calibration grid, held-out evaluation; no post-test tuning."""
import argparse,json,math,statistics,time
from pathlib import Path
from semantic_retrieval import Encoder,Index,bm25,overlap,fuse
from benchmark_semantic import metrics
def evaluate(cases,threshold,margin):
    accepted=[r for r in cases if r["score"]>=threshold and r["gap"]>=margin]
    wrong=[r for r in accepted if not r["correct"]]
    no=[r for r in cases if not r["relevant"]]
    return {"n":len(cases),"accepted":len(accepted),"coverage":len(accepted)/len(cases),"wrong":len(wrong),"selective_risk":len(wrong)/len(accepted) if accepted else None,"unanswerable_accepted":sum(not r["relevant"] for r in accepted),"unanswerable_n":len(no),"correct_accepted":len(accepted)-len(wrong)}
def calibrate(cases):
    grid=[(t,m) for t in [-1e9,0,.1,.2,.3,.4,.5,.6,.7,.8,.9,1,2,3,4,6,10,100] for m in [0,.01,.03,.05,.1,.2,.5,1]]
    feasible=[]
    for t,m in grid:
        r=evaluate(cases,t,m)
        if r["accepted"] and r["selective_risk"]<=.2:feasible.append((r["accepted"],-r["wrong"],t,m))
    if not feasible:return (1e9,0)
    _,_,t,m=max(feasible);return t,m
def main():
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    fixture=json.loads(Path("benchmarks/evidential-fixture.json").read_text());rows=fixture["records"];idx=Index(rows,Encoder(a.model_dir));out={"description":fixture["description"],"protocol":"Select maximum calibration coverage with empirical selective risk <= .20, tie-break fewer wrong then stricter score/margin. No guarantee of heldout risk.","cases":{},"summary":{}}
    for split in ("calibration","heldout"):
        out["cases"][split]=[]
        for q in fixture[split]:
            t=time.perf_counter();d=idx.rank(q["query"]);elapsed=(time.perf_counter()-t)*1000;b=bm25(rows,q["query"]);ranks={"dense":d,"bm25":b,"overlap":overlap(rows,q["query"]),"rrf":fuse(b,d)}
            out["cases"][split].append({**q,"dense_ms":elapsed,"ranks":ranks})
    for method in ("dense","bm25","overlap","rrf"):
        def cases(split):
            return [{"id":r["id"],"relevant":r["relevant"],"score":r["ranks"][method][0][1],"gap":r["ranks"][method][0][1]-r["ranks"][method][1][1],"correct":r["ranks"][method][0][0] in r["relevant"]} for r in out["cases"][split]]
        cal=cases("calibration");test=cases("heldout");t,m=calibrate(cal);out["summary"][method]={"threshold":t,"margin":m,"calibration":evaluate(cal,t,m),"heldout":evaluate(test,t,m),"always":evaluate(test,-1e9,0),"top1_answerable":sum(r["correct"] for r in test)/sum(bool(r["relevant"]) for r in test)}
        for r in out["cases"]["heldout"]:
            c=next(c for c in test if c["id"]==r["id"]);r.setdefault("decisions",{})[method]={**c,"accepted":c["score"]>=t and c["gap"]>=m}
    Path(a.output).write_text(json.dumps(out,indent=2));print(json.dumps(out["summary"],sort_keys=True));assert len(out["cases"]["heldout"])==36
if __name__=="__main__":main()
