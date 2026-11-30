"""Explicit atomic requirements and a restricted record grammar.
Machine results are candidate certificates, never proof of real-world truth."""
import re,hashlib,json,math
from decimal import Decimal,InvalidOperation
from evidence_v6 import digest
FIELDS=("entity","metric","period","value","unit","polarity")
# Records are human-curated statements in a restricted grammar. No automatic arbitrary-text extraction claim.
PAT=re.compile(r"^Entity: ([^;\n]+); Metric: ([^;\n]+); Period: ([^;\n]+); Value: ([^;\n]+); Unit: ([^;\n]+); Polarity: (affirmed|negated)\.$",re.M)
def norm(s):return " ".join(s.casefold().split())
def value(s):
    try:
        d=Decimal(s)
        if d.is_finite():return ("number",str(d.normalize()))
    except InvalidOperation:pass
    return ("text",norm(s))
def validate_requirement(r):
    if not isinstance(r,dict) or set(r)!=set(FIELDS) or any(not isinstance(r[k],str) or not r[k].strip() or len(r[k])>120 for k in FIELDS) or r["polarity"] not in ("affirmed","negated"):raise ValueError("invalid requirement")
    return r
def extract(rows):
    if not isinstance(rows,list) or len(rows)>2000 or any(not isinstance(r,dict) or any(not isinstance(r.get(k),str) for k in ('id','body','source')) or not r['id'] or len(r['body'])>500000 for r in rows) or len({r['id'] for r in rows})!=len(rows):raise ValueError('invalid corpus')
    facts=[]
    for row in rows:
        if not row['source'].strip():continue
        for m in PAT.finditer(row["body"]):
            facts.append({"record":row["id"],"source":row["source"],"start":m.start(),"end":m.end(),"quote":m.group(0),"record_digest":digest(row),"fact":dict(zip(FIELDS,m.groups()))})
    return facts
def context(a,b):return all(norm(a[k])==norm(b[k]) for k in ("entity","metric","period","unit"))
def equivalent(a,b):return context(a,b) and value(a["value"])==value(b["value"]) and a["polarity"]==b["polarity"]
def assess(requirements,rows):
    if not isinstance(requirements,list) or not 1<=len(requirements)<=20:raise ValueError("invalid requirement list")
    facts=extract(rows);out=[]
    for r in requirements:
        validate_requirement(r);matches=[f for f in facts if context(f["fact"],r)]
        yes=[f for f in matches if equivalent(f["fact"],r)]
        no=[f for f in matches if value(f["fact"]["value"])==value(r["value"]) and f["fact"]["polarity"]!=r["polarity"] or r["polarity"]=="affirmed" and f["fact"]["polarity"]=="affirmed" and value(f["fact"]["value"])!=value(r["value"])]
        status="conflict" if yes and no else "contradicted" if no else "supported" if yes else "missing"
        out.append({"requirement":r,"status":status,"support":yes,"opposition":no})
    return {"requirements":out,"sufficient":all(r["status"]=="supported" for r in out),"meaning":"restricted grammar consistency only; not factual truth"}
def hypothesis(r):
    validate_requirement(r)
    return f'{r["entity"]} {r["metric"]} in {r["period"]} was '+("not " if r["polarity"]=="negated" else "")+f'{r["value"]} {r["unit"]}.'
def acquire(requirements,initial,pool,budget):
    if type(budget) is not int or not 0<=budget<=100:raise ValueError("invalid budget")
    rows=list(initial);remaining=list(pool);steps=[];spent=0
    if len({r["id"] for r in rows+remaining})!=len(rows)+len(remaining):raise ValueError("duplicate records")
    # Choose by public catalogue tags only, not unseen content or labels.
    while spent<budget and remaining:
        status=assess(requirements,rows);missing=[r["requirement"] for r in status["requirements"] if r["status"]=="missing"]
        if not missing:break
        def utility(r):
            return sum(all(norm(r.get("catalogue",{}).get(k,""))==norm(q[k]) for k in ("entity","metric","period")) for q in missing)
        candidates=[r for r in remaining if type(r.get("cost")) is int and 1<=r["cost"]<=budget-spent and utility(r)>0]
        if not candidates:break
        chosen=sorted(candidates,key=lambda r:(-utility(r)/r["cost"],r["id"]))[0];remaining.remove(chosen);spent+=chosen["cost"]
        rows.append({k:v for k,v in chosen.items() if k not in ("catalogue","cost")});steps.append({"id":chosen["id"],"cost":chosen["cost"]})
    return {"assessment":assess(requirements,rows),"spent":spent,"steps":steps,"rows":rows}
