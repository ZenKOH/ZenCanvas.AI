"""Frozen synthetic requirement evaluation and separate natural-only ablation."""
import argparse,json,statistics,time
from pathlib import Path
from requirements_v7 import assess,acquire,hypothesis
from nli_v7 import NLI
def scores(model,case,natural=False):
    premises=[r["body"].split("\n")[-1] if natural else r["body"] for r in case["initial"]]
    pairs=[(p,hypothesis(q)) for q in case["requirements"] for p in premises]
    raw=model.predict(pairs);n=len(premises);return [{"entail":max(p["entailment"] for p in raw[i:i+n]),"contra":max(p["contradiction"] for p in raw[i:i+n])} for i in range(0,len(raw),n)]
def decide(scores,t):return all(s["entail"]>=t and s["contra"]<.5 for s in scores)
def counts(cases,decisions,key="expected_initial"):
    truth=[c[key] for c in cases];tp=sum(a and b for a,b in zip(truth,decisions));fp=sum(not a and b for a,b in zip(truth,decisions));fn=sum(a and not b for a,b in zip(truth,decisions));tn=len(cases)-tp-fp-fn
    return {"n":len(cases),"tp":tp,"fp":fp,"fn":fn,"tn":tn,"coverage":(tp+fp)/len(cases),"selective_risk":fp/(tp+fp) if tp+fp else None}
def choose(cases,results):
    feasible=[]
    for t in [.5,.7,.8,.9,.95]:
        m=counts(cases,[decide(s,t) for s in results])
        if m["fp"]==0 and m["tp"]:feasible.append((m["tp"],t))
    return max(feasible)[1] if feasible else 2
def main():
    p=argparse.ArgumentParser();p.add_argument("--model-dir",required=True);p.add_argument("--output",required=True);a=p.parse_args()
    f=json.loads(Path("benchmarks/sufficiency-fixture.json").read_text());model=NLI(a.model_dir);out={"description":f["description"],"thresholds":{},"cases":{},"summary":{}}
    for natural in (False,True):
        label="natural_only" if natural else "structured_plus_natural"
        raw={split:[scores(model,c,natural) for c in f[split]] for split in ("calibration","heldout")}
        t=choose(f["calibration"],raw["calibration"]);out["thresholds"][label]=t
        for split in ("calibration","heldout"):
            rows=[];cases=f[split]
            for c,s in zip(cases,raw[split]):
                initial=[{**r,"body":r["body"].split("\n")[-1]} for r in c["initial"]] if natural else c["initial"]
                assessed=assess(c["requirements"],initial);exact=all(r["support"] for r in assessed["requirements"]);full=assessed["sufficient"];nli=decide(s,t)
                rows.append({"id":c["id"],"kind":c["kind"],"expected_initial":c["expected_initial"],"scores":s,"statuses":[r["status"] for r in assessed["requirements"]],"decisions":{"always":True,"exact_no_veto":exact,"structured":full,"nli":nli,"conjunction":full and nli}})
            out["cases"][label+"_"+split]=rows
            out["summary"][label+"_"+split]={m:counts(cases,[r["decisions"][m] for r in rows]) for m in rows[0]["decisions"]}
    acq=[];cases=f["heldout"]
    for c in cases:
        guided=acquire(c["requirements"],c["initial"],c["pool"],c["budget"])
        first=assess(c["requirements"],c["initial"]+[ {k:v for k,v in c["pool"][0].items() if k not in ("cost","catalogue")} ])
        acq.append({"id":c["id"],"kind":c["kind"],"expected_after":c["expected_after"],"guided":guided["assessment"]["sufficient"],"first":first["sufficient"],"spent":guided["spent"],"steps":guided["steps"]})
    out["acquisition"]=acq;out["summary"]["acquisition"]={m:counts(cases,[r[m] for r in acq],"expected_after") for m in ("guided","first")}
    initial=out["cases"]["structured_plus_natural_heldout"];out["gates"]={}
    for m in initial[0]["decisions"]:
        x=out["summary"]["structured_plus_natural_heldout"][m];out["gates"][m]={"false_accept_le_2":x["fp"]<=2,"correct_accept_ge_12":x["tp"]>=12,"no_conflict_accept":not any(r["decisions"][m] for r in initial if r["kind"]=="conflict")}
    out["gates"]["structured"]["multi_missing_reported"]=sum("missing" in r["statuses"] for r in initial if r["kind"]=="multi_missing")==8
    recoverable={"wrong_entity","wrong_period","wrong_unit","missing","multi_missing"}
    out["gates"]["acquisition"]={"recovered_ge_24":sum(r["guided"] for r in acq if r["kind"] in recoverable)>=24,"no_opposition_accept":not any(r["guided"] for r in acq if r["kind"] in ("conflict","wrong_value","negated"))}
    Path(a.output).write_text(json.dumps(out,indent=2));print(json.dumps({"thresholds":out["thresholds"],"summary":out["summary"],"gates":out["gates"],"acquisition_cost":sum(r["spent"] for r in acq)},sort_keys=True))
if __name__=="__main__":main()
