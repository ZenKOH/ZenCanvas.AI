"""Retrospective empirical joint distributions with a hypothetical audit signal."""
import json
from pathlib import Path
from itertools import product
import numpy as np
from scipy.optimize import linprog
from minimax_rc import trees,eval_tree,static
from planning_v9 import W,A
GRID=(.5,.6,.7,.8,.9,.95,1.)
CELLS=list(product((0,1),repeat=3))
def lift(p,r):
    return np.array([p[CELLS.index((y,a,b))]*(r if c==y else 1-r) for y,a,b,c in W])
def metrics(v):
    u,c,t,f,k=map(float,v)
    return {"utility":u,"cost":c,"correct":t,"wrong":f,"coverage":k,"risk":f/k if k>1e-12 else None}
def main():
    f=json.loads(Path("benchmarks/rc2-observed-counts.json").read_text())
    counts={s:np.array([d.get("".join(map(str,k)),0) for k in CELLS]) for s,d in f["counts"].items()}
    q={s:n/n.sum() for s,n in counts.items()}
    T=trees(A,2);raw=np.array([[eval_tree(t,w) for w in W] for t in T]);n=len(T)
    fixed=[i for i,t in enumerate(T) if static(t)]
    idx={x:T.index(t) for x,t in {"none":"abstain","agreement":(0,"abstain",(1,"abstain","accept")),"audit_only":(2,"reject","accept")}.items()}
    rng=np.random.default_rng(20261130);draws={s:rng.dirichlet(c+.5,200) for s,c in counts.items()}
    out=[]
    for r in GRID:
        low=max(.5,r-.05)
        P=np.array([lift(q[s],a) for s in ("fever","vitaminc") for a in (low,r)])
        U=np.einsum("sw,tw->st",P,raw[:,:,0])
        m=len(P);pure=int(np.argmax(U.min(axis=0)));si=max(fixed,key=lambda i:U[:,i].min())
        lp=linprog(np.r_[np.zeros(n),-1],A_ub=np.c_[-U,np.ones(m)],b_ub=np.zeros(m),A_eq=[np.r_[np.ones(n),0]],b_eq=[1],bounds=[(0,None)]*n+[(None,None)],method="highs")
        dual=linprog(np.r_[np.zeros(m),1],A_ub=np.c_[U.T,-np.ones(n)],b_ub=np.zeros(n),A_eq=[np.r_[np.ones(m),0]],b_eq=[1],bounds=[(0,None)]*m+[(None,None)],method="highs")
        if not lp.success or not dual.success:raise ValueError("LP")
        gap=float(lp.fun+dual.fun);assert abs(gap)<=1e-7
        policy=np.einsum("t,twk->wk",lp.x[:-1],raw)
        stress=lift(q["anli"],low);design=P@policy;test=stress@policy
        gates={"design_utility":float(design[:,0].min())>=-1e-7,"design_coverage":float(design[:,4].min())>=.2-1e-7,"anli_utility":float(test[0])>=-1e-7,"anli_coverage":float(test[4])>=.2-1e-7,"gap":abs(gap)<=1e-7}
        baselines={name:{"design_worst":float((P@raw[i])[:,0].min()),"design_min_coverage":float((P@raw[i])[:,4].min()),"anli":metrics(stress@raw[i])} for name,i in {**idx,"pure":pure,"static":si}.items()}
        intervals={}
        for s,ds in draws.items():
            v=np.array([lift(d,low)@policy for d in ds]);risk=v[:,3]/np.maximum(v[:,4],1e-15)
            intervals[s]={"utility":np.quantile(v[:,0],[.025,.975]).tolist(),"coverage":np.quantile(v[:,4],[.025,.975]).tolist(),"risk":np.quantile(risk[v[:,4]>1e-12],[.025,.975]).tolist() if np.any(v[:,4]>1e-12) else None}
        out.append({"r":r,"lower_sensitivity":low,"primal":float(-lp.fun),"dual":float(dual.fun),"gap":gap,"support":[{"tree":T[i],"mass":float(v)} for i,v in enumerate(lp.x[:-1]) if v>1e-9],"design":[metrics(v) for v in design],"anli":metrics(test),"gates":gates,"baselines":baselines,"intervals":intervals})
    result={"source":f,"tree_count":n,"grid":out,"minimum_grid_accuracy":next((v["r"] for v in out if all(v["gates"].values())),None)}
    Path("rc2-necessity-results.json").write_text(json.dumps(result,indent=2));print("RC2_NECESSITY "+json.dumps({"minimum":result["minimum_grid_accuracy"],"grid":[{k:v[k] for k in ("r","lower_sensitivity","primal","gap","support","design","anli","gates","baselines","intervals")} for v in out]}))
if __name__=="__main__":main()
