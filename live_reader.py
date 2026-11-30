"""Read a fresh encrypted file per request. Not a live browser IndexedDB bridge."""
import argparse,hashlib,json,math,os,subprocess,sys,time,sqlite3
from contextlib import closing
from pathlib import Path
from session_reader import connect
from mcp_reader import dispatch,MAX_LINE
def read_current(vault,anchor,passphrase,ids):
    cmd=["node",str(Path(__file__).with_name("vault_bridge.js")),str(vault),str(anchor)]
    r=subprocess.run(cmd,input=json.dumps({"pass":passphrase,"ids":ids}),text=True,capture_output=True,timeout=20,check=True)
    return json.loads(r.stdout)["records"]
def request(db,token,msg,vault,anchor,passphrase,clock=time.time):
    ident=msg.get("id") if isinstance(msg,dict) else None
    deny=lambda:{"jsonrpc":"2.0","id":ident if type(ident) in (str,int,type(None)) else None,"error":{"code":-32001,"message":"Vault session not authorised"}}
    try:
        with closing(connect(db)) as c:
            c.execute("BEGIN IMMEDIATE")
            row=c.execute("SELECT expires,revoked,records FROM grant_state WHERE token_hash=?",(hashlib.sha256(token.encode()).hexdigest(),)).fetchone()
            t=clock()
            if not row or row[1] or not math.isfinite(t) or t>=row[0]:c.rollback();return deny()
            ids=[r["id"] for r in json.loads(row[2])]
            rows=read_current(vault,anchor,passphrase,ids)
            reply=dispatch(msg,rows);t2=clock()
            if not math.isfinite(t2) or t2<t or t2>=row[0]:c.rollback();return deny()
            c.commit();return reply
    except (OSError,ValueError,sqlite3.Error,subprocess.SubprocessError,KeyError):return deny()
def main():
    p=argparse.ArgumentParser();p.add_argument("--db",required=True);p.add_argument("--vault",required=True);p.add_argument("--anchor",required=True);a=p.parse_args()
    token=os.environ.get("ZENCANVAS_SESSION_TOKEN","");passphrase=os.environ.get("ZENCANVAS_VAULT_PASSPHRASE","")
    if not token or not passphrase:p.error("explicit session token and vault passphrase required")
    while True:
        line=sys.stdin.buffer.readline(MAX_LINE+1)
        if not line:break
        if len(line)>MAX_LINE:
            while line and not line.endswith(b"\n"):line=sys.stdin.buffer.readline(MAX_LINE+1)
            continue
        try:r=request(a.db,token,json.loads(line),a.vault,a.anchor,passphrase)
        except (ValueError,TypeError):r={"jsonrpc":"2.0","id":None,"error":{"code":-32700,"message":"Invalid JSON"}}
        if r is not None:print(json.dumps(r),flush=True)
if __name__=="__main__":main()
