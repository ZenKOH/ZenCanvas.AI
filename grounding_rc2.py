"""Context-bound verification for a deliberately narrow natural-sentence grammar."""
import json,re
from decimal import Decimal
from pathlib import Path
PAT=re.compile(r"In (\d{4}), ([^,.]+) recorded (not )?([+-]?\d+(?:\.\d+)?) ([a-z/]+) for ([a-z ]+)\.")
UNITS={"kilograms":"kg","metres/second":"m/s"}
def norm(s):return " ".join(s.casefold().split())
def unit(s):return UNITS.get(norm(s),norm(s))
def check(r,p):
    yes=False;no=False
    for m in PAT.finditer(p):
        y,e,neg,v,u,k=m.groups()
        if (int(y),norm(e),norm(k),unit(u))!=(r["year"],norm(r["entity"]),norm(r["metric"]),unit(r["unit"])):continue
        same=Decimal(v)==Decimal(r["value"])
        yes|=same and not neg
        no|=(same and bool(neg)) or (not same and not neg)
    return yes and not no
def tokens(s):return set(re.findall(r"\w+",s.casefold()))
def numbers(s):return set(re.findall(r"\d+(?:\.\d+)?",s))
def main():
    cases=json.loads(Path("benchmarks/rc2-grounding.json").read_text());rows=[]
    for c in cases:
        p,h=c["premise"],c["claim"];rows.append({**c,"decisions":{"containment":tokens(h)<=tokens(p),"numeric":numbers(h)<=numbers(p),"context":check(c["req"],p)}})
    summary={}
    for k in rows[0]["decisions"]:
        tp=sum(r["gold"] and r["decisions"][k] for r in rows);fp=sum(not r["gold"] and r["decisions"][k] for r in rows)
        summary[k]={"tp":tp,"fp":fp,"fn":sum(r["gold"] for r in rows)-tp,"tn":sum(not r["gold"] for r in rows)-fp,"coverage":(tp+fp)/len(rows),"risk":fp/(tp+fp) if tp+fp else None}
    gate=summary["context"]["tp"]>=20 and summary["context"]["fp"]<=2
    Path("rc2-grounding-results.json").write_text(json.dumps({"rows":rows,"summary":summary,"gate":gate},indent=2));print("RC2_GROUNDING "+json.dumps({"summary":summary,"gate":gate}))
if __name__=="__main__":main()
