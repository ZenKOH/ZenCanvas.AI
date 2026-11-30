"""Evidence candidates, exact citations and conservative human-review gate.
No entailment or truth classifier. No network calls."""
import hashlib,json,math
from semantic_retrieval import Index,bm25,overlap,fuse
def digest(x):
    return hashlib.sha256(json.dumps(x,sort_keys=True,separators=(",",":"),ensure_ascii=False).encode()).hexdigest()
def citations(rows,ids,query,encoder):
    lookup={r["id"]:r for r in rows};out=[]
    # Retrieve actual best passage rather than the document's first characters.
    v=encoder.encode([query])[0]
    for ident in ids:
        r=lookup[ident];body=r["body"];starts=list(range(0,len(body),500)) or [0];chunks=[body[i:i+600] for i in starts]
        scores=encoder.encode([r["title"][:200]+" "+c for c in chunks])@v
        j=int(scores.argmax());start=starts[j];end=start+len(chunks[j])
        out.append({"id":ident,"source":r["source"],"start":start,"end":end,"quote":body[start:end],"record_digest":digest(r),"score":float(scores[j])})
    return out
def check_span(rows,c):
    if not isinstance(c,dict):return False
    r=next((r for r in rows if r["id"]==c.get("id")),None)
    if not r:return False
    a,b=c.get("start"),c.get("end")
    return type(a) is int and type(b) is int and 0<=a<b<=len(r["body"]) and r["body"][a:b]==c.get("quote") and r["source"]==c.get("source") and bool(r["source"].strip()) and digest(r)==c.get("record_digest")
def retrieve(rows,relations,query,encoder,threshold,margin):
    if not rows or not math.isfinite(threshold) or not math.isfinite(margin) or margin<0:raise ValueError("Invalid retrieval policy or empty corpus")
    idx=Index(rows,encoder);dense=idx.rank(query);top=dense[0][1];gap=top-dense[1][1] if len(dense)>1 else 0
    selected=[i for i,_ in dense[:3]];scope={r["id"] for r in rows};conflicts=[]
    for r in relations:
        if r.get("type")!="contradicts":continue
        a,b=r.get("from"),r.get("to")
        if a in selected or b in selected:
            conflicts.append({"from":a if a in scope else None,"to":b if b in scope else None,"complete":a in scope and b in scope})
            for i in (a,b):
                if i in scope and i not in selected:selected.append(i)
    if len(selected)>30:raise ValueError("too many conflicting records; narrow scope")
    return {"query":query,"candidates":citations(rows,selected,query,encoder),"conflicts":conflicts,"retrieval_abstains":top<threshold or gap<margin,"top_score":top,"margin":gap,"authority":"none; candidates only"}
def review(rows,result,claim,citations_,confirmation):
    # Human binds explicit claim to exact current source spans; this is not automatic sufficiency.
    if confirmation!="REVIEW CLAIM" or not isinstance(claim,str) or not claim.strip() or len(claim)>2000:return {"accepted":False,"reason":"explicit review required"}
    if not isinstance(result,dict) or result.get("retrieval_abstains") is not False or result.get("conflicts")!=[] or not isinstance(result.get("candidates"),list):return {"accepted":False,"reason":"abstention or unresolved contradiction"}
    if not citations_ or len(citations_)>10 or any(not check_span(rows,c) for c in citations_):return {"accepted":False,"reason":"invalid or stale citation"}
    offered={digest(c) for c in result.get("candidates",[])}
    if any(digest(c) not in offered for c in citations_):return {"accepted":False,"reason":"citation not retrieved"}
    return {"accepted":True,"claim":claim,"citations":citations_,"evidence_digest":digest([claim,citations_]),"meaning":"human-reviewed exact spans; not proof of truth"}
