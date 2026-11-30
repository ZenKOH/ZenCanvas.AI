"""One-shot local review receipt only, no external execution.
SQLite transaction linearises grant/revoke/consume. Input is a human-approved claim review."""
import sqlite3,os,secrets,time,math,hashlib,json
from pathlib import Path
from contextlib import closing
from evidence_v6 import digest
def connect(path):
    p=Path(path)
    if not p.is_file() or p.is_symlink() or (os.name=="posix" and p.stat().st_mode&0o077):raise ValueError("private authority DB required")
    return sqlite3.connect(p,isolation_level=None,timeout=5)
def create(path):
    fd=os.open(path,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
    with closing(connect(path)) as c:
        c.executescript("CREATE TABLE grants(token TEXT PRIMARY KEY,expires REAL,revoked INTEGER,used INTEGER,binding TEXT);CREATE TABLE receipts(id INTEGER PRIMARY KEY,binding TEXT UNIQUE,at REAL);")
def tokenhash(t):return hashlib.sha256(t.encode()).hexdigest()
def issue(path,review,ttl,confirmation):
    if not isinstance(review,dict) or not isinstance(review.get("claim"),str) or not review["claim"].strip() or not isinstance(review.get("citations"),list) or not 1<=len(review["citations"])<=10 or any(not isinstance(c,dict) for c in review["citations"]) or confirmation!="AUTHORISE LOCAL REVIEW RECEIPT" or review.get("accepted") is not True or type(ttl) is not int or not 1<=ttl<=900 or review.get("evidence_digest")!=digest([review.get("claim"),review.get("citations")]):raise ValueError("invalid reviewed claim or approval")
    t=secrets.token_urlsafe(32);binding=digest(review)
    with closing(connect(path)) as c:c.execute("INSERT INTO grants VALUES(?,?,0,0,?)",(tokenhash(t),time.time()+ttl,binding))
    return t
def revoke(path,t):
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");c.execute("UPDATE grants SET revoked=1 WHERE token=?",(tokenhash(t),));c.commit()
def execute(path,t,review,current_rows,clock=time.time):
    from evidence_v6 import check_span
    try:
        with closing(connect(path)) as c:
            c.execute("BEGIN IMMEDIATE");row=c.execute("SELECT expires,revoked,used,binding FROM grants WHERE token=?",(tokenhash(t),)).fetchone();now=clock()
            if not row or row[1] or row[2] or not math.isfinite(now) or now>=row[0] or row[3]!=digest(review) or not review.get("citations") or any(not check_span(current_rows,x) for x in review["citations"]):c.rollback();return False
            t2=clock()
            if not math.isfinite(t2) or t2<now or t2>=row[0]:c.rollback();return False
            c.execute("INSERT INTO receipts(binding,at) VALUES(?,?)",(row[3],t2));c.execute("UPDATE grants SET used=1 WHERE token=?",(tokenhash(t),));c.commit();return True
    except (sqlite3.Error,ValueError,OSError,TypeError):return False
