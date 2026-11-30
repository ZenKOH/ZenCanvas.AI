"""Independent restricted-grammar consistency and bounded claim decomposition.
Not a general semantic parser or proof of source authenticity."""
import re
from decimal import Decimal,InvalidOperation
from evidence_v6 import digest
FIELDS=("entity","metric","period","value","unit","polarity")
# Explicit narrow language. Every clause must match; no unparsed suffix is accepted.
CLAUSE=re.compile(r"At ([^,;\n]+), ([^,;\n]+) (was not|was) ([+-]?\d+(?:\.\d+)?) ([A-Za-z%/]+) in (\d{4}-Q[1-4])\.")
def decompose(text):
    if not isinstance(text,str) or not text.strip() or len(text)>4000:raise ValueError("invalid claim")
    parts=text.strip().split(" AND ");out=[];missing=[]
    for i,part in enumerate(parts):
        m=CLAUSE.fullmatch(part)
        if not m:missing.append({"clause":i,"text":part});continue
        entity,metric,verb,value,unit,period=m.groups()
        if not entity.strip() or not metric.strip() or any(len(v)>120 for v in (entity,metric,value,unit)):
            missing.append({"clause":i,"text":part});continue
        out.append(dict(zip(FIELDS,(entity,metric,period,value,unit,"negated" if verb=="was not" else "affirmed"))))
    return {"requirements":out,"unparsed":missing,"complete":not missing and 1<=len(out)<=20,"scope":"restricted explicit claim language only"}
def norm(x):return " ".join(x.casefold().split())
def val(x):
    try:
        v=Decimal(x)
        if v.is_finite():return ("number",v)
    except InvalidOperation:pass
    return ("text",norm(x))
def parse(rows):
    for row in rows:
        if not row["source"].strip():continue
        for line in row["body"].split("\n"):
            if not line.endswith("."):continue
            chunks=line[:-1].split("; ")
            if len(chunks)!=6:continue
            result={}
            for field,chunk in zip(FIELDS,chunks):
                prefix=field.capitalize()+": "
                if not chunk.startswith(prefix) or not chunk[len(prefix):].strip() or ";" in chunk[len(prefix):]:break
                result[field]=chunk[len(prefix):]
            if len(result)==6 and result["polarity"] in ("affirmed","negated"):yield result
def independent_support(rows,requirements):
    if not isinstance(requirements,list) or not 1<=len(requirements)<=20:return False
    facts=list(parse(rows))
    for req in requirements:
        if not isinstance(req,dict) or set(req)!=set(FIELDS) or any(not isinstance(req[k],str) or not req[k].strip() for k in FIELDS) or req["polarity"] not in ("affirmed","negated"):return False
        support=False
        for fact in facts:
            if any(norm(fact[k])!=norm(req[k]) for k in ("entity","metric","period","unit")):continue
            same=val(fact["value"])==val(req["value"])
            if same and fact["polarity"]!=req["polarity"]:return False
            if not same and fact["polarity"]==req["polarity"]=="affirmed":return False
            if same and fact["polarity"]==req["polarity"]:support=True
        if not support:return False
    return True
