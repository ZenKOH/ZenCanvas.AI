"""Finite deterministic-observation planning. Exact uniform prior; no hidden truth passed to policy."""
from functools import lru_cache
from itertools import permutations
from collections import defaultdict
import json,math
from pathlib import Path
def terminal(worlds,ids):
    p=sum(worlds[i]["truth"] for i in ids)/len(ids)
    return max([(0,"abstain"),(3*p-2,"accept"),(1-3*p,"reject")],key=lambda t:(t[0],t[1]=="abstain"))
def groups(worlds,ids,a):
    g=defaultdict(list)
    for i in ids:g[worlds[i]["obs"][a]].append(i)
    return [tuple(v) for v in g.values()]
def solve(s):
    worlds=s["worlds"];cost=s["cost"];acts=tuple(sorted(cost));root=tuple(range(len(worlds)));h=2
    def expect(ids,a,fn):return sum(len(g)/len(ids)*fn(g) for g in groups(worlds,ids,a))
    @lru_cache(None)
    def exact(ids,remaining,k):
        best,d=terminal(worlds,ids)
        if k:
            for a in remaining:
                v=expect(ids,a,lambda g:exact(g,tuple(x for x in remaining if x!=a),k-1)[0])-cost[a]
                if v>best+1e-10:best,d=v,a
        return best,d
    @lru_cache(None)
    def fixed(ids,seq):
        if not seq:return terminal(worlds,ids)[0]
        a=seq[0];return expect(ids,a,lambda g:fixed(g,seq[1:]))-cost[a]
    seq=max([p for k in range(min(h,len(acts))+1) for p in permutations(acts,k)],key=lambda p:fixed(root,p))
    def greedy(ids,remaining,k):
        best,d=terminal(worlds,ids)
        if k:
            for a in remaining:
                v=expect(ids,a,lambda g:terminal(worlds,g)[0])-cost[a]
                if v>best+1e-10:best,d=v,a
        return d
    def replay(policy):
        results=[]
        for i,w in enumerate(worlds):
            ids=root;remaining=acts;k=h;spent=0;steps=[]
            while True:
                d=policy(ids,remaining,k,steps)
                if d in ("accept","reject","abstain"):break
                assert d in remaining and k>0
                spent+=cost[d];steps.append(d);ids=next(g for g in groups(worlds,ids,d) if i in g)
                remaining=tuple(a for a in remaining if a!=d);k-=1
            right=(d=="accept" and w["truth"]==1) or (d=="reject" and w["truth"]==0)
            wrong=d!="abstain" and not right
            results.append({"world":i,"decision":d,"truth":w["truth"],"steps":steps,"cost":spent,"correct":right,"wrong":wrong,"utility":int(right)-2*int(wrong)-spent})
        n=len(results)
        return {"utility":sum(r["utility"] for r in results)/n,"cost":sum(r["cost"] for r in results)/n,"correct":sum(r["correct"] for r in results),"wrong":sum(r["wrong"] for r in results),"abstain":sum(r["decision"]=="abstain" for r in results),"worlds":results}
    def static(p):return lambda ids,rem,k,steps:p[len(steps)] if len(steps)<len(p) else terminal(worlds,ids)[1]
    policies={"none":static(()),"forced":static(acts[:h]),"best_static":static(seq),"greedy":lambda ids,rem,k,steps:greedy(ids,rem,k),"exact":lambda ids,rem,k,steps:exact(ids,rem,k)[1]}
    results={n:replay(p) for n,p in policies.items()}
    assert abs(results["exact"]["utility"]-exact(root,acts,h)[0])<1e-9
    assert all(results["exact"]["utility"]>=r["utility"]-1e-9 for r in results.values())
    classes=defaultdict(list)
    for i,w in enumerate(worlds):classes[tuple(w["obs"][a] for a in acts)].append(i)
    ambiguous=[v for v in classes.values() if len({worlds[i]["truth"] for i in v})>1]
    first={a:expect(root,a,lambda g:terminal(worlds,g)[0])-cost[a]-terminal(worlds,root)[0] for a in acts}
    return {"id":s["id"],"first_net_value":first,"ambiguous_classes":ambiguous,"best_static_sequence":seq,"policies":results}
def main():
    f=json.loads(Path("benchmarks/planning-v8.json").read_text());results=[solve(s) for s in f]
    signs={0 if abs(v)<1e-9 else 1 if v>0 else -1 for r in results for v in r["first_net_value"].values()}
    assert signs=={-1,0,1};assert any(r["ambiguous_classes"] for r in results)
    Path("planning-results.json").write_text(json.dumps(results,indent=2))
    print("PLANNING "+json.dumps([{**{k:v for k,v in r.items() if k!="policies"},"policies":{n:{k:v for k,v in p.items() if k!="worlds"} for n,p in r["policies"].items()}} for r in results]))
if __name__=="__main__":main()
