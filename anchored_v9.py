"""External checkpoint verification for v8 encrypted store.
Anchor is independently retained by trusted operator. No atomic two-file commit."""
import hashlib,json,re
from contextlib import closing
from authority_v6 import connect
from encrypted_v8 import open_state,consume
def fingerprint(c):
    g,b=c.execute("SELECT generation,cipher FROM state WHERE id=1").fetchone()
    return {"generation":g,"cipher_sha256":hashlib.sha256(b).hexdigest()}
def checkpoint(path,key,vault_id):
    if not isinstance(vault_id,str) or not re.fullmatch(r"[0-9a-f]{64}",vault_id):raise ValueError("independent vault identity required")
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE");open_state(c,key);a={"vault_id":vault_id,**fingerprint(c)};c.commit();return a
def anchored_consume(path,key,token,anchor,vault_id,clock=None):
    """Atomic anchor comparison + receipt. Caller must independently replace anchor after success."""
    import time,math,sqlite3
    from cryptography.exceptions import InvalidTag
    from encrypted_v8 import verify_certificate,save
    from authority_v6 import tokenhash
    clock=clock or time.time
    if not isinstance(token,str) or not isinstance(anchor,dict) or not isinstance(vault_id,str) or len(vault_id)!=64:return None
    if type(anchor.get("generation")) is not int or not isinstance(anchor.get("cipher_sha256"),str):return None
    try:
        with closing(connect(path)) as c:
            c.execute("BEGIN IMMEDIATE");g,s=open_state(c,key)
            if anchor!={"vault_id":vault_id,**fingerprint(c)}:return None
            k=tokenhash(token);r=s["grants"].get(k);t=clock()
            if not r or r["used"] or r["revoked"] or not math.isfinite(t) or t>=r["expires"] or not verify_certificate(s,r["certificate"]):return None
            t2=clock()
            if not math.isfinite(t2) or t2<t or t2>=r["expires"]:return None
            r["used"]=True;s["receipts"].append({"token":k,"certificate":r["certificate"],"at":t2});save(c,key,g,s)
            new={"vault_id":vault_id,**fingerprint(c)};c.commit();return new
    except (InvalidTag,ValueError,TypeError,KeyError,sqlite3.Error,OSError):return None
