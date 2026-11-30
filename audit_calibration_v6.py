"""Exploratory exhaustive observed calibration breakpoints, not a rewrite of v0.6."""
import argparse,json
from pathlib import Path
from benchmark_evidential import evaluate
def main():
    p=argparse.ArgumentParser();p.add_argument("--input",required=True);p.add_argument("--output",required=True);a=p.parse_args();data=json.loads(Path(a.input).read_text());out={}
    for method in ("dense","bm25","overlap","rrf"):
        def rows(split):
            return [{"id":r["id"],"relevant":r["relevant"],"score":r["ranks"][method][0][1],"gap":r["ranks"][method][0][1]-r["ranks"][method][1][1],"correct":r["ranks"][method][0][0] in r["relevant"]} for r in data["cases"][split]]
        cal,test=rows("calibration"),rows("heldout");feasible=[]
        for t in sorted({r["score"] for r in cal}):
            for m in sorted({0,*[r["gap"] for r in cal]}):
                res=evaluate(cal,t,m)
                if res["accepted"] and res["selective_risk"]<=.2:feasible.append((res["accepted"],-res["wrong"],t,m))
        if feasible:
            _,_,t,m=max(feasible);out[method]={"feasible":len(feasible),"threshold":t,"margin":m,"calibration":evaluate(cal,t,m),"heldout_exploratory":evaluate(test,t,m)}
        else:out[method]={"feasible":0}
    Path(a.output).write_text(json.dumps(out,indent=2));print("V6_EXPLORATORY "+json.dumps(out))
if __name__=="__main__":main()
