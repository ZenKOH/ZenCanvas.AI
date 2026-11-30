"""Encrypted evidence, grants and receipts in a single authenticated SQLite state.
External 256-bit key; caller is trusted operator. Not a live browser vault."""
import os,json,sqlite3,secrets,time,math,hashlib
from contextlib import closing
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from authority_v6 import connect,tokenhash
from requirements_v7 import assess,extract
from evidence_v6 import digest
from independent_v8 import independent_support
MAX=20_000_000
def keycheck(key):
    if not isinstance(key,bytes) or len(key)!=32:raise ValueError("32-byte external key required")
def seal(key,g,state):
    keycheck(key);raw=json.dumps(state,ensure_ascii=False,allow_nan=False).encode()
    if len(raw)>MAX:raise ValueError("capacity exceeded")
    nonce=os.urandom(12)
    return nonce+AESGCM(key).encrypt(nonce,raw,("zencanvas-v8:"+str(g)).encode())
def open_state(c,key):
    keycheck(key);row=c.execute("SELECT generation,cipher FROM state WHERE id=1").fetchone()
    if row is None:raise ValueError("missing state")
    g,b=row
    if type(g) is not int or g<1 or not isinstance(b,bytes) or not 28<=len(b)<=MAX+28:raise ValueError("invalid state")
    return g,json.loads(AESGCM(key).decrypt(b[:12],b[12:],("zencanvas-v8:"+str(g)).encode()))
def save(c,key,g,s):
    c.execute("UPDATE state SET generation=?,cipher=? WHERE id=1",(g+1,seal(key,g+1,s)))
def create(path,key,rows):
    extract(rows);b=seal(key,1,{"evidence_generation":1,"rows":rows,"grants":{},"receipts":[]})
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with closing(connect(path)) as c:
        c.execute("CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),generation INTEGER,cipher BLOB)")
        c.execute("INSERT INTO state VALUES(1,1,?)",(b,))
def cert(s,req):
    return {"version":1,"evidence_generation":s["evidence_generation"],"corpus_digest":digest(s["rows"]),"requirements":req,"assessment":assess(req,s["rows"]),"purpose":"local receipt only"}
def verify_certificate(s,candidate):
    # Separate verifier compares full recomputed representation, not a caller success flag.
    if not isinstance(candidate,dict) or "requirements" not in candidate:return False
    actual=cert(s,candidate["requirements"])
    return actual["assessment"]["sufficient"] and independent_support(s["rows"],candidate["requirements"]) and digest(actual)==digest(candidate)
def replace(path,key,rows,expected):
    extract(rows)
    if type(expected) is not int or expected<1:raise ValueError("invalid generation")
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");g,s=open_state(c,key)
        if s["evidence_generation"]!=expected:c.rollback();return False
        s["rows"]=rows;s["evidence_generation"]+=1;save(c,key,g,s);c.commit();return True
def issue(path,key,req,ttl,confirmation):
    if confirmation!="APPROVE LOCAL RECEIPT" or type(ttl) is not int or not 1<=ttl<=900:raise ValueError("approval required")
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");g,s=open_state(c,key);candidate=cert(s,req)
        if not verify_certificate(s,candidate):raise ValueError("insufficient evidence")
        if len(s["grants"])>=1000:raise ValueError("grant capacity")
        t=secrets.token_urlsafe(32);s["grants"][tokenhash(t)]={"expires":time.time()+ttl,"used":False,"revoked":False,"certificate":candidate}
        save(c,key,g,s);c.commit();return t,candidate
def revoke(path,key,t):
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");g,s=open_state(c,key)
        if tokenhash(t) not in s["grants"]:c.rollback();return False
        s["grants"][tokenhash(t)]["revoked"]=True;save(c,key,g,s);c.commit();return True
def consume(path,key,t,clock=time.time):
    from cryptography.exceptions import InvalidTag
    if not isinstance(t,str) or not 1<=len(t)<=256:return False
    try:
        with closing(connect(path)) as c:
            c.execute("BEGIN IMMEDIATE");g,s=open_state(c,key);k=tokenhash(t);r=s["grants"].get(k);now=clock()
            if not r or r["used"] or r["revoked"] or not math.isfinite(now) or now>=r["expires"] or not verify_certificate(s,r["certificate"]):c.rollback();return False
            t2=clock()
            if not math.isfinite(t2) or t2<now or t2>=r["expires"]:c.rollback();return False
            r["used"]=True;s["receipts"].append({"token":k,"certificate":r["certificate"],"at":t2});save(c,key,g,s);c.commit();return True
    except (InvalidTag,ValueError,TypeError,KeyError,sqlite3.Error,OSError):return False
