"""Enumerate horizon-two deterministic trees; solve exact finite convex-hull maximin LP."""
from itertools import product
from functools import lru_cache
import json
from pathlib import Path
import numpy as np
from scipy.optimize import linprog
from planning_v9 import W,A,C,distribution,replay
TERMS=("accept","reject","abstain")
@lru_cache(None)
def trees(remaining,h):
    out=list(TERMS)
    if h:
        for a in remaining:
            children=trees(tuple(x for x in remaining if x!=a),h-1)
            out.extend((a,l,r) for l,r in product(children,repeat=2))
    return tuple(out)
def eval_tree(t,w):
    cost=0;steps=[]
    while not isinstance(t,str):
        a,l,r=t;cost+=C[a];steps.append(a);t=r if w[a+1] else l
    correct=t=="accept" and w[0]==1 or t=="reject" and w[0]==0
    wrong=t!="abstain" and not correct
    return (int(correct)-4*int(wrong)-cost,cost,int(correct),int(wrong),int(t!="abstain"))
def static(t):
    if isinstance(t,str):return True
    a,l,r=t
    return (isinstance(l,str) or isinstance(r,str) or l[0]==r[0]) and static(l) and static(r)
def greedy_tree(weights,h=(),remaining=A,k=2):
    def mass(hist):return sum(p for w,p in zip(W,weights) if all(w[a+1]==b for a,b in hist))
    def terminal(hist):
        z=mass(hist)
        if not z:return 0,"abstain"
        p=sum(p for w,p in zip(W,weights) if w[0] and all(w[a+1]==b for a,b in hist))/z
        return max((0,"abstain"),(5*p-4,"accept"),(1-5*p,"reject"),key=lambda x:(x[0],x[1]=="abstain"))
    best,d=terminal(h)
    if k and mass(h):
        for a in remaining:
            v=-C[a]+sum(mass(h+((a,b),))/mass(h)*terminal(h+((a,b),))[0] for b in (0,1))
            if v>best+1e-12:best,d=v,a
    if isinstance(d,str):return d
    return (d,*(greedy_tree(weights,h+((d,b),),tuple(a for a in remaining if a!=d),k-1) for b in (0,1)))
def main():
    models={"nominal":distribution((.85,.85,.95)),"dependent":distribution((.85,.85,.95),copy=True),"inverted":distribution((.15,.15,.95)),"degraded":distribution((.6,.6,.7)),"unseen":distribution((.1,.1,.55)),"prior_shift":distribution((.7,.7,.9),.8)}
    T=trees(A,2);P=np.array(list(models.values()));raw=np.array([[eval_tree(t,w) for w in W] for t in T]);M=np.einsum("sw,twk->stk",P,raw);U=M[:4,:,0]
    n=len(T);pure=int(np.argmax(U.min(axis=0)));mix=int(np.argmax(U.mean(axis=0)));nom=int(np.argmax(U[0]));fixed=[i for i,t in enumerate(T) if static(t)];sidx=max(fixed,key=lambda i:U[:,i].min())
    # primal: maximize v with U p >= v, sum p=1. dual: minimize z with U.T q <= z.
    lp=linprog(np.r_[np.zeros(n),-1.],A_ub=np.c_[-U,np.ones(4)],b_ub=np.zeros(4),A_eq=[np.r_[np.ones(n),0]],b_eq=[1],bounds=[(0,None)]*n+[(None,None)],method="highs")
    dual=linprog(np.r_[np.zeros(4),1.],A_ub=np.c_[U.T,-np.ones(n)],b_ub=np.zeros(n),A_eq=[np.r_[np.ones(4),0]],b_eq=[1],bounds=[(0,None)]*4+[(None,None)],method="highs")
    if not lp.success or not dual.success:raise RuntimeError("LP solver failure")
    p=lp.x[:-1];gap=float(dual.fun+lp.fun)
    assert abs(gap)<=1e-7 and np.min(U@p)>=U[:,pure].min()-1e-7
    simple=(2,"reject","accept");greedy=greedy_tree(P[0])
    ids={"none":T.index("abstain"),"reliable_sensor":T.index(simple),"nominal_greedy":T.index(greedy),"nominal_exact":nom,"mixture_exact":mix,"pure_minimax":pure,"static_minimax":sidx}
    policies={name:M[:,i,:] for name,i in ids.items()};policies["randomized_minimax"]=np.einsum("stk,t->sk",M,p);policies["oracle"]=np.array([M[s,np.argmax(M[s,:,0])] for s in range(len(P))])
    cols=("utility","cost","correct","wrong","coverage");out={}
    for name,a in policies.items():
        out[name]={s:{**dict(zip(cols,map(float,row))),"risk":float(row[3]/row[4]) if row[4]>1e-12 else None} for s,row in zip(models,a)}
    a=policies["randomized_minimax"];gates={"lp_gap":abs(gap)<=1e-7,"design_worst_nonnegative":float(a[:4,0].min())>=-1e-7,"heldout_worst_nonnegative":float(a[4:,0].min())>=-1e-7,"design_nonzero_coverage":float(a[:4,4].mean())>1e-7}
    # Stopping regret at root, per model; not a logical sufficiency certificate.
    regret={s:float(M[i,:,0].max()-M[i,T.index("abstain"),0]) for i,s in enumerate(models)}
    result={"tree_count":n,"static_count":len(fixed),"gap":gap,"primal":float(-lp.fun),"dual":float(dual.fun),"support":[{"tree":T[i],"probability":float(v)} for i,v in enumerate(p) if v>1e-9],"policies":out,"gates":gates,"root_abstain_regret":regret}
    Path("minimax-results.json").write_text(json.dumps(result,indent=2));print("MINIMAX "+json.dumps({"tree_count":n,"static_count":len(fixed),"gap":gap,"value":-lp.fun,"support":result["support"],"gates":gates,"summary":{name:{"design_worst":min(v[s]["utility"] for s in list(models)[:4]),"heldout_worst":min(v[s]["utility"] for s in list(models)[4:]),"mean":sum(x["utility"] for x in v.values())/6,"cost":sum(x["cost"] for x in v.values())/6,"wrong":sum(x["wrong"] for x in v.values())/6,"coverage":sum(x["coverage"] for x in v.values())/6} for name,v in out.items()}}))
if __name__=="__main__":main()
