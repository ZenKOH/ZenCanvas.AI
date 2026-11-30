"""Local revocable session reader. Plaintext approved scope; no live vault access."""
import argparse, json, os, secrets, sqlite3, sys, time, math
from pathlib import Path
from contextlib import closing
from mcp_reader import load_snapshot,dispatch,MAX_LINE
def connect(path):
    p=Path(path)
    if not p.is_file() or p.is_symlink():raise ValueError("session database missing or unsafe")
    if os.name=="posix" and p.stat().st_mode&0o077:raise ValueError("session database must be private (0600)")
    c=sqlite3.connect(p,timeout=5,isolation_level=None)
    return c
def issue(path,snapshot,ttl):
    if type(ttl) is not int or not 1<=ttl<=3600:raise ValueError("TTL must be 1–3600 seconds")
    rows=load_snapshot(snapshot);p=Path(path);fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
    token=secrets.token_urlsafe(32)
    import hashlib
    with closing(connect(p)) as c:
        c.execute("CREATE TABLE grant_state (token_hash TEXT PRIMARY KEY, expires REAL, revoked INTEGER, records TEXT)")
        c.execute("INSERT INTO grant_state VALUES (?,?,0,?)",(hashlib.sha256(token.encode()).hexdigest(),time.time()+ttl,json.dumps(rows)))
    return token
def revoke(path):
    with closing(connect(path)) as c:
        c.execute("BEGIN IMMEDIATE")
        c.execute("UPDATE grant_state SET revoked=1, records='[]'")
        c.commit()
def request(path,token,msg,clock=time.time):
    import hashlib
    ident=msg.get("id") if isinstance(msg,dict) else None
    def deny():return {"jsonrpc":"2.0","id":ident if type(ident) in (str,int,type(None)) else None,"error":{"code":-32001,"message":"Session not authorised"}}
    try:
        with closing(connect(path)) as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT expires,revoked,records FROM grant_state WHERE token_hash=?",(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
            t=clock()
            if not row or row[1] or not math.isfinite(t) or t>=row[0]:c.rollback();return deny()
            reply=dispatch(msg,json.loads(row[2]))
            t2=clock()
            if not math.isfinite(t2) or t2<t or t2>=row[0]:c.rollback();return deny()
            c.commit()
            return reply
    except (OSError,ValueError,sqlite3.Error):return deny()
def main():
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest="cmd",required=True)
    i=sub.add_parser("issue");i.add_argument("--db",required=True);i.add_argument("--snapshot",required=True);i.add_argument("--ttl",type=int,default=900);i.add_argument("--approve-read-only",action="store_true")
    r=sub.add_parser("revoke");r.add_argument("--db",required=True)
    s=sub.add_parser("serve");s.add_argument("--db",required=True)
    a=p.parse_args()
    if a.cmd=="issue":
        if not a.approve_read_only:p.error("explicit approval required")
        print(issue(a.db,a.snapshot,a.ttl));return
    if a.cmd=="revoke":revoke(a.db);return
    token=os.environ.get("ZENCANVAS_SESSION_TOKEN","")
    if not token:p.error("session token required in environment")
    while True:
        line=sys.stdin.buffer.readline(MAX_LINE+1)
        if not line:break
        if len(line)>MAX_LINE:
            while line and not line.endswith(b"\n"):line=sys.stdin.buffer.readline(MAX_LINE+1)
            continue
        try:reply=request(a.db,token,json.loads(line))
        except (ValueError,TypeError):reply={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid JSON"}}
        if reply is not None:print(json.dumps(reply,ensure_ascii=False),flush=True)
if __name__=="__main__":main()
