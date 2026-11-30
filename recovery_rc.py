"""Recoverable encrypted local receipt sandbox. POSIX trusted journal, no external actions."""
import os,json,hashlib,hmac,sqlite3,secrets,time,math,fcntl
from contextlib import contextmanager,closing
from pathlib import Path
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from authority_v6 import connect,tokenhash
from encrypted_v8 import cert,verify_certificate
from requirements_v7 import extract
from evidence_v6 import digest
MAX=20_000_000
def enc(key,vid,g,s):
    if len(key)!=32:raise ValueError("key")
    raw=json.dumps(s,allow_nan=False).encode()
    if len(raw)>MAX:raise ValueError("capacity")
    n=os.urandom(12);return n+AESGCM(key).encrypt(n,raw,f"zen-rc:{vid}:{g}".encode())
def dec(key,vid,g,b):
    if not isinstance(b,bytes) or not 28<=len(b)<=MAX+28:raise ValueError("cipher")
    return json.loads(AESGCM(key).decrypt(b[:12],b[12:],f"zen-rc:{vid}:{g}".encode()))
def point(g,b):return {"generation":g,"digest":hashlib.sha256(b).hexdigest()}
def mac(key,j):return hmac.new(key,b"zen-rc-journal:"+json.dumps(j,sort_keys=True,separators=(",",":")).encode(),hashlib.sha256).hexdigest()
def write_j(path,key,j):
    path=Path(path);tmp=path.with_name(path.name+"."+secrets.token_hex(8))
    fd=os.open(tmp,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,"w") as f:json.dump({"body":j,"mac":mac(key,j)},f);f.flush();os.fsync(f.fileno())
    os.replace(tmp,path);fd=os.open(path.parent,os.O_RDONLY)
    try:os.fsync(fd)
    finally:os.close(fd)
def read_j(path,key,vid):
    p=Path(path)
    if p.is_symlink() or p.stat().st_mode&0o077 or p.stat().st_size>4096:raise ValueError("private journal")
    j=json.loads(p.read_text());body=j["body"]
    if not hmac.compare_digest(j["mac"],mac(key,body)) or body["vault"]!=vid:raise ValueError("journal authentication")
    return body
@contextmanager
def locked(journal):
    p=str(journal)+".lock";fd=os.open(p,os.O_CREAT|os.O_RDWR|os.O_NOFOLLOW,0o600)
    try:fcntl.flock(fd,fcntl.LOCK_EX);yield
    finally:os.close(fd)
def state(c,key,vid):
    row=c.execute("SELECT generation,cipher FROM state WHERE id=1").fetchone()
    if not row or type(row[0]) is not int or row[0]<1:raise ValueError("state")
    g,b=row;return g,b,dec(key,vid,g,b)
def recover(c,journal,key,vid):
    g,b,s=state(c,key,vid);j=read_j(journal,key,vid);p=point(g,b)
    if j["phase"]=="final" and p==j["current"]:return g,b,s
    if j["phase"]=="pending" and "cipher" in j:raise ValueError("journal-first recovery required")
    if j["phase"]=="pending" and p in (j["old"],j["new"]):
        write_j(journal,key,{"vault":vid,"phase":"final","current":p});return g,b,s
    raise ValueError("rollback or foreign state")
def create(db,journal,key,vid,rows):
    extract(rows)
    if not isinstance(vid,str) or len(vid)!=64 or any(x not in "0123456789abcdef" for x in vid):raise ValueError("identity")
    with locked(journal):
        if Path(journal).exists():raise ValueError("journal exists")
        b=enc(key,vid,1,{"evidence_generation":1,"rows":rows,"grants":{},"receipts":[]})
        fd=os.open(db,os.O_CREAT|os.O_EXCL|os.O_WRONLY,0o600);os.close(fd)
        with closing(connect(db)) as c:
            c.execute("CREATE TABLE state(id INTEGER PRIMARY KEY CHECK(id=1),generation INTEGER,cipher BLOB)");c.execute("INSERT INTO state VALUES(1,1,?)",(b,))
        write_j(journal,key,{"vault":vid,"phase":"final","current":point(1,b)})
def transact(db,journal,key,vid,change,crash=None):
    with locked(journal),closing(connect(db)) as c:
        c.execute("PRAGMA synchronous=FULL");c.execute("BEGIN IMMEDIATE")
        g,b,s=recover(c,journal,key,vid);result=change(s)
        if result is None:c.rollback();return None
        new=enc(key,vid,g+1,s);p=point(g+1,new)
        write_j(journal,key,{"vault":vid,"phase":"pending","old":point(g,b),"new":p})
        if crash=="before":raise RuntimeError("injected before commit")
        c.execute("UPDATE state SET generation=?,cipher=? WHERE id=1",(g+1,new));c.commit()
        if crash=="after":raise RuntimeError("injected after commit")
        write_j(journal,key,{"vault":vid,"phase":"final","current":p})
        return result
def issue(db,journal,key,vid,req,ttl,confirmation):
    if confirmation!="APPROVE LOCAL RECEIPT" or type(ttl) is not int or not 1<=ttl<=900:raise ValueError("approval")
    def change(s):
        candidate=cert(s,req)
        if not verify_certificate(s,candidate):raise ValueError("insufficient")
        if len(s["grants"])>=1000:raise ValueError("capacity")
        t=secrets.token_urlsafe(32);s["grants"][tokenhash(t)]={"expires":time.time()+ttl,"used":False,"revoked":False,"certificate":candidate};return t
    return transact(db,journal,key,vid,change)
def consume(db,journal,key,vid,t,crash=None):
    if not isinstance(t,str):return None
    def change(s):
        k=tokenhash(t);r=s["grants"].get(k)
        if not r or r["used"] or r["revoked"] or time.time()>=r["expires"] or not verify_certificate(s,r["certificate"]) or time.time()>=r["expires"]:return None
        r["used"]=True;s["receipts"].append({"token":k,"certificate":r["certificate"]});return True
    return transact(db,journal,key,vid,change,crash)
def recover_only(db,journal,key,vid):
    with locked(journal),closing(connect(db)) as c:
        c.execute("BEGIN IMMEDIATE");g,b,s=recover(c,journal,key,vid);c.commit();return {"generation":g,"receipt_count":len(s["receipts"])}
