import json,tempfile,unittest,subprocess,sys,os,threading
from pathlib import Path
import session_reader as S
import semantic_retrieval as R
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/"grant.db";self.snap=self.root/"approved.json"
        self.rows=[{"id":"a","title":"approved","body":"walking therapy","source":"test","kind":"document","status":"draft"}]
        self.snap.write_text(json.dumps({"format":"zencanvas-agent-snapshot-v1","authority":"read-only","records":self.rows}))
        self.token=S.issue(self.db,self.snap,60)
        self.req={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_approved","arguments":{"query":"walking"}}}
    def tearDown(self):self.tmp.cleanup()
    def test_scope_expiry_revocation(self):
        self.assertIn("approved",S.request(self.db,self.token,self.req)["result"]["content"][0]["text"])
        self.assertIn("error",S.request(self.db,"bad",self.req))
        self.assertIn("error",S.request(self.db,self.token,self.req,clock=lambda:10**15))
        S.revoke(self.db)
        self.assertIn("error",S.request(self.db,self.token,self.req))
    def test_actual_stdio_session_revocation(self):
        env={**os.environ,"ZENCANVAS_SESSION_TOKEN":self.token}
        p=subprocess.Popen([sys.executable,"session_reader.py","serve","--db",str(self.db)],stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE,text=True,env=env)
        try:
            def call():
                p.stdin.write(json.dumps(self.req)+"\n");p.stdin.flush()
                return json.loads(p.stdout.readline())
            self.assertIn("result",call());S.revoke(self.db);self.assertIn("error",call())
        finally:p.terminate();p.communicate(timeout=5)
    def test_bm25_and_fusion(self):
        rows=self.rows+[{"id":"b","title":"other","body":"quartz"}]
        self.assertEqual(R.bm25(rows,"walking")[0][0],"a")
        self.assertEqual(R.fuse(R.bm25(rows,"walking"),[("a",.9),("b",.1)])[0][0],"a")
    def test_audit_expiry_during_retrieval(self):
        ticks=iter([0,10**15])
        r=S.request(self.db,self.token,self.req,clock=lambda:next(ticks))
        self.assertIn("error",r)
    def test_audit_nonfinite_clock_denied(self):
        r=S.request(self.db,self.token,self.req,clock=lambda:float("nan"))
        self.assertIn("error",r)
if __name__=="__main__":unittest.main(verbosity=2)
