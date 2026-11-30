"""Exact finite Bayesian planning under joint-distribution misspecification."""
from itertools import product,permutations
from functools import lru_cache
import json,math
from pathlib import Path
A=(0,1,2);C=(.04,.04,.15)
W=list(product((0,1),repeat=4))
def distribution(rel,prior=.5,copy=False):
    weights=[]
    for y,a,b,c in W:
        p=prior if y else 1-prior
        p*=rel[0] if a==y else 1-rel[0]
        p*=(float(b==a) if copy else rel[1] if b==y else 1-rel[1])
        p*=rel[2] if c==y else 1-rel[2];weights.append(p)
    assert abs(sum(weights)-1)<1e-9
    return tuple(weights)
def policy(weights,mode,order=()):
    if len(weights)!=len(W) or any(not math.isfinite(p) or p<0 for p in weights) or abs(sum(weights)-1)>1e-9:raise ValueError('invalid probability model')
    if mode not in ('none','forced','fixed','greedy','exact'):raise ValueError('invalid policy mode')
    def mass(h):return sum(p for w,p in zip(W,weights) if all(w[a+1]==v for a,v in h))
    def stop(h):
        z=mass(h)
        if z<=0:return 0,"abstain"
        p=sum(p for w,p in zip(W,weights) if w[0] and all(w[a+1]==v for a,v in h))/z
        return max([(0,"abstain"),(5*p-4,"accept"),(1-5*p,"reject")],key=lambda x:(x[0],x[1]=="abstain"))
    @lru_cache(None)
    def dp(h):
        best,d=stop(h);remaining=[a for a in A if a not in dict(h)]
        if not remaining or mass(h)<=0 or mode=="none":return best,d
        if mode in ("fixed","forced"):remaining=[a for a in order if a in remaining][:1]
        if not remaining:return best,d
        for a in remaining:
            v=-C[a]+sum(mass(h+((a,b),))/mass(h)*(stop(h+((a,b),))[0] if mode=="greedy" else dp(h+((a,b),))[0]) for b in (0,1))
            if mode=="forced" or v>best+1e-12:best,d=v,a
        return best,d
    return dp
def best_fixed(weights):
    return max((policy(weights,"fixed",o) for o in permutations(A)),key=lambda f:f(())[0])
def replay(f,weights):
    rows=[]
    for w,p in zip(W,weights):
        if p<=0:continue
        h=();cost=0
        while True:
            _,d=f(h)
            if isinstance(d,str):break
            h+=((d,w[d+1]),);cost+=C[d]
        correct=d=="accept" and w[0]==1 or d=="reject" and w[0]==0
        wrong=d!="abstain" and not correct
        rows.append({"world":w,"mass":p,"decision":d,"observations":h,"cost":cost,"correct":correct,"wrong":wrong,"utility":int(correct)-4*int(wrong)-cost})
    def avg(k):return sum(r["mass"]*r[k] for r in rows)
    correct,wrong=avg("correct"),avg("wrong")
    return {"utility":avg("utility"),"cost":avg("cost"),"correct":correct,"wrong":wrong,"coverage":correct+wrong,"risk":wrong/(correct+wrong) if correct+wrong else None,"worlds":rows}
def main():
    models={"nominal":distribution((.85,.85,.95)),"dependent":distribution((.85,.85,.95),copy=True),"inverted":distribution((.15,.15,.95)),"degraded":distribution((.6,.6,.7)),"unseen":distribution((.1,.1,.55)),"prior_shift":distribution((.7,.7,.9),.8)}
    nominal=models["nominal"];mixture=tuple(sum(x)/4 for x in zip(*(models[k] for k in ("nominal","dependent","inverted","degraded"))))
    policies={"none":policy(nominal,"none"),"forced":policy(nominal,"forced",A),"greedy":policy(nominal,"greedy"),"nominal_exact":policy(nominal,"exact"),"nominal_static_stop":best_fixed(nominal),"mixture_exact":policy(mixture,"exact"),"mixture_static_stop":best_fixed(mixture)}
    out={}
    for name,truth in models.items():
        out[name]={n:replay(f,truth) for n,f in {**policies,"oracle":policy(truth,"exact")}.items()}
        assert all(out[name]["oracle"]["utility"]>=r["utility"]-1e-9 for r in out[name].values())
    summary={n:{k:sum(out[s][n][k] for s in out)/len(out) for k in ("utility","cost","correct","wrong","coverage")} for n in (*policies,"oracle")}
    for n in summary:summary[n]["worst"]=min(out[s][n]["utility"] for s in out)
    gates={"oracle_bound":True,"wrong_present":any(r["wrong"]>0 for s in out.values() for r in s.values()),"positive_negative":min(r["utility"] for s in out.values() for r in s.values())<0<max(r["utility"] for s in out.values() for r in s.values()),"mixture_mean":summary["mixture_exact"]["utility"]>=summary["nominal_exact"]["utility"],"mixture_worst":summary["mixture_exact"]["worst"]>=summary["nominal_exact"]["worst"]}
    Path("robust-planning-results.json").write_text(json.dumps({"models":models,"results":out,"summary":summary,"gates":gates},indent=2))
    print("ROBUST "+json.dumps({"summary":summary,"gates":gates,"scenario_utility":{s:{n:r["utility"] for n,r in v.items()} for s,v in out.items()}}))
if __name__=="__main__":main()
