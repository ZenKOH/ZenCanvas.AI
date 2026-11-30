"""Journal-first commit; trusted journal is authoritative for pending local receipts."""
import os,json,hmac,base64
from pathlib import Path
from contextlib import closing
import recovery_rc as R
from authority_v6 import connect,tokenhash
import time
MAX_JOURNAL=28_000_000
def read_j(path,key,vid):
    p=Path(path)
    if p.is_symlink() or p.stat().st_mode&0o077 or p.stat().st_size>MAX_JOURNAL:raise ValueError("private bounded journal")
    j=json.loads(p.read_text());b=j["body"]
    if not hmac.compare_digest(j["mac"],R.mac(key,b)) or b["vault"]!=vid:raise ValueError("journal authentication")
    return b
def recover(c,journal,key,vid):
    g,b,s=R.state(c,key,vid);j=read_j(journal,key,vid);p=R.point(g,b)
    if j["phase"]=="final" and p==j["current"]:return g,b,s
    if j["phase"]!="pending" or p not in (j["old"],j["new"]):raise ValueError("rollback or foreign state")
    new=base64.b64decode(j["cipher"],validate=True);ng=j["new"]["generation"]
    if R.point(ng,new)!=j["new"] or ng!=j["old"]["generation"]+1:raise ValueError("staged state")
    s=R.dec(key,vid,ng,new)
    if p==j["old"]:c.execute("UPDATE state SET generation=?,cipher=? WHERE id=1",(ng,new))
    c.commit()
    R.write_j(journal,key,{"vault":vid,"phase":"final","current":j["new"]})
    c.execute("BEGIN IMMEDIATE");return ng,new,s
def transact(db,journal,key,vid,change,crash=None):
    if crash not in (None,"before_stage","before","after"):raise ValueError("invalid crash selector")
    with R.locked(journal),closing(connect(db)) as c:
        c.execute("PRAGMA synchronous=FULL");c.execute("BEGIN IMMEDIATE")
        g,b,s=recover(c,journal,key,vid);result=change(s)
        if result is None:c.rollback();return None
        if crash=="before_stage":raise RuntimeError("injected before durable intent")
        new=R.enc(key,vid,g+1,s);p=R.point(g+1,new)
        R.write_j(journal,key,{"vault":vid,"phase":"pending","old":R.point(g,b),"new":p,"cipher":base64.b64encode(new).decode("ascii")})
        if crash=="before":raise RuntimeError("injected after durable intent")
        c.execute("UPDATE state SET generation=?,cipher=? WHERE id=1",(g+1,new));c.commit()
        if crash=="after":raise RuntimeError("injected after DB commit")
        R.write_j(journal,key,{"vault":vid,"phase":"final","current":p});return result
def consume(db,journal,key,vid,t,crash=None):
    if not isinstance(t,str):return None
    def change(s):
        k=tokenhash(t);r=s["grants"].get(k)
        if not r or r["used"] or r["revoked"] or time.time()>=r["expires"] or not R.verify_certificate(s,r["certificate"]) or time.time()>=r["expires"]:return None
        r["used"]=True;s["receipts"].append({"token":k,"certificate":r["certificate"]});return True
    return transact(db,journal,key,vid,change,crash)
def recover_only(db,journal,key,vid):
    with R.locked(journal),closing(connect(db)) as c:
        c.execute("PRAGMA synchronous=FULL");c.execute("BEGIN IMMEDIATE");g,b,s=recover(c,journal,key,vid);c.commit();return {"generation":g,"receipt_count":len(s["receipts"])}
