"""Transaction-bound evidence certificates in an isolated local SQLite sandbox.
Trusted operator installs evidence and reviews claims; no external action tools."""
import json,sqlite3,time,math,secrets,hashlib,os
from contextlib import closing
from authority_v6 import connect,tokenhash
from evidence_v6 import digest
from requirements_v7 import assess,extract
def create(path,rows):
    extract(rows)
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with closing(connect(path)) as c:
        c.executescript("CREATE TABLE evidence(id INTEGER PRIMARY KEY CHECK(id=1),generation INTEGER,rows TEXT);CREATE TABLE grants(token TEXT PRIMARY KEY,expires REAL,used INTEGER,revoked INTEGER,certificate TEXT);CREATE TABLE receipts(id INTEGER PRIMARY KEY,token TEXT UNIQUE,certificate TEXT);")
        c.execute("INSERT INTO evidence VALUES(1,1,?)",(json.dumps(rows),))
def replace(path,rows,expected):
    if type(expected) is not int or expected<1:raise ValueError("invalid generation")
    extract(rows)
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");r=c.execute("SELECT generation FROM evidence").fetchone()
        if r[0]!=expected:c.rollback();return False
        c.execute("UPDATE evidence SET generation=?,rows=?",(expected+1,json.dumps(rows)));c.commit();return True
def certificate(c,req):
    gen,raw=c.execute("SELECT generation,rows FROM evidence").fetchone();rows=json.loads(raw)
    a=assess(req,rows)
    return {"version":1,"generation":gen,"corpus_digest":digest(rows),"requirements":req,"assessment":a,"purpose":"local review receipt only"}
def issue(path,req,ttl,confirmation):
    if confirmation!="APPROVE STRUCTURED REVIEW" or type(ttl) is not int or not 1<=ttl<=900:raise ValueError("explicit approval required")
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");cert=certificate(c,req)
        if not cert["assessment"]["sufficient"]:c.rollback();raise ValueError("insufficient evidence")
        token=secrets.token_urlsafe(32);c.execute("INSERT INTO grants VALUES(?,?,0,0,?)",(tokenhash(token),time.time()+ttl,json.dumps(cert)));c.commit()
    return token,cert
def revoke(path,token):
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");c.execute("UPDATE grants SET revoked=1 WHERE token=?",(tokenhash(token),));c.commit()
def consume(path,token,clock=time.time):
    try:
        with closing(connect(path)) as c:
            c.execute("BEGIN IMMEDIATE");key=tokenhash(token);r=c.execute("SELECT expires,used,revoked,certificate FROM grants WHERE token=?",(key,)).fetchone();t=clock()
            if not r or r[1] or r[2] or not math.isfinite(t) or t>=r[0]:c.rollback();return False
            old=json.loads(r[3]);new=certificate(c,old["requirements"]);t2=clock()
            if not new["assessment"]["sufficient"] or digest(new)!=digest(old) or not math.isfinite(t2) or t2<t or t2>=r[0]:c.rollback();return False
            c.execute("INSERT INTO receipts(token,certificate) VALUES(?,?)",(key,r[3]));c.execute("UPDATE grants SET used=1 WHERE token=?",(key,));c.commit();return True
    except (sqlite3.Error,ValueError,TypeError,OSError):return False
def retrieve_scope(path,token,ids,clock=time.time):
    """Grant only exact evidence records in certificate; recheck current evidence."""
    if not isinstance(ids,list) or len(ids)>20 or any(not isinstance(i,str) for i in ids):return []
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");r=c.execute("SELECT expires,used,revoked,certificate FROM grants WHERE token=?",(tokenhash(token),)).fetchone();t=clock()
        if not r or r[1] or r[2] or not math.isfinite(t) or t>=r[0]:c.rollback();return []
        old=json.loads(r[3]);new=certificate(c,old["requirements"])
        allowed={f["record"] for v in old["assessment"]["requirements"] for f in v["support"]}
        if digest(old)!=digest(new) or not set(ids)<=allowed:c.rollback();return []
        rows=json.loads(c.execute("SELECT rows FROM evidence").fetchone()[0]);out=[r for r in rows if r["id"] in ids];t2=clock()
        if not math.isfinite(t2) or t2<t or t2>=r[0]:c.rollback();return []
        c.commit();return out
