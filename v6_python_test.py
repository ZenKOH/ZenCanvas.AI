import json,tempfile,unittest,subprocess,threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import evidence_v6 as E
import authority_v6 as A
import live_reader as L
import session_reader as S
class Test(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name)
        self.rows=[{"id":"a","title":"test","body":"exact source text","source":"synthetic:a","kind":"document","status":"draft"}]
        self.c={"id":"a","source":"synthetic:a","start":0,"end":5,"quote":"exact","record_digest":E.digest(self.rows[0]),"score":.9}
        self.result={"candidates":[self.c],"conflicts":[],"retrieval_abstains":False}
        self.review=E.review(self.rows,self.result,"claim",[self.c],"REVIEW CLAIM")
    def tearDown(self):self.tmp.cleanup()
    def test_exact_citation_conflicts_and_abstention(self):
        self.assertTrue(self.review["accepted"])
        for result in ({**self.result,"conflicts":[{"from":"a","to":None}]},{**self.result,"retrieval_abstains":True}):
            self.assertFalse(E.review(self.rows,result,"claim",[self.c],"REVIEW CLAIM")["accepted"])
        self.assertFalse(E.check_span([{**self.rows[0],"body":"changed"}],self.c))
        self.assertFalse(E.check_span(self.rows,{**self.c,"quote":"fabricated"}))
    def test_authority_one_shot_race_revocation_stale_evidence(self):
        db=self.root/"authority.db";A.create(db)
        issue=lambda:A.issue(db,self.review,60,"AUTHORISE LOCAL REVIEW RECEIPT")
        t=issue()
        self.assertFalse(A.execute(db,t,self.review,[{**self.rows[0],"body":"changed"}]))
        with ThreadPoolExecutor(max_workers=2) as ex:
            results=list(ex.map(lambda _:A.execute(db,t,self.review,self.rows),range(2)))
        self.assertEqual(sum(results),1)
        self.assertFalse(A.execute(db,t,self.review,self.rows))
        t=issue();A.revoke(db,t);self.assertFalse(A.execute(db,t,self.review,self.rows))
    def test_encrypted_file_reader_scope_and_revocation(self):
        vault=self.root/"vault.json";anchor=self.root/"anchor.json";snapshot=self.root/"scope.json";db=self.root/"session.db"
        script="""const fs=require('fs'),M=require('./core.js'),G=require('./v3.js'),V=require('./v5.js'),X=require('./v6.js');globalThis.crypto??=require('node:crypto').webcrypto;(async()=>{let x=await X.change(X.init(V.init(G.migrate(M.seed()))),{},'Import');let k=await V.session('fictional passphrase');fs.writeFileSync(process.argv[1],JSON.stringify(await X.seal(x,k,1)));fs.writeFileSync(process.argv[2],JSON.stringify(X.anchor(x)));let r=x.state.graph.legacy.workspace.items[0];fs.writeFileSync(process.argv[3],JSON.stringify({format:'zencanvas-agent-snapshot-v1',authority:'read-only',records:[r]}))})().catch(e=>{console.error(e);process.exit(1)})"""
        subprocess.run(["node","-e",script,str(vault),str(anchor),str(snapshot)],check=True)
        token=S.issue(db,snapshot,60)
        req={"jsonrpc":"2.0","id":1,"method":"tools/call","params":{"name":"search_approved","arguments":{"query":"workspace"}}}
        r=L.request(db,token,req,vault,anchor,"fictional passphrase")
        self.assertIn("result",r)
        self.assertIn("Welcome to ZenCanvas",r["result"]["content"][0]["text"])
        self.assertIn("error",L.request(db,token,req,vault,anchor,"incorrect passphrase"))
        S.revoke(db);self.assertIn("error",L.request(db,token,req,vault,anchor,"fictional passphrase"))
    def test_audit_missing_review_flags(self):
        result={"candidates":[self.c]}
        self.assertFalse(E.review(self.rows,result,"claim",[self.c],"REVIEW CLAIM")["accepted"])
    def test_audit_malformed_citation_fails_closed(self):
        self.assertFalse(E.check_span(self.rows,None))
    def test_audit_malformed_review_rejected_at_issue(self):
        db=self.root/"bad.db";A.create(db)
        bad={"accepted":True,"claim":"claim","citations":[],"evidence_digest":E.digest(["claim",[]])}
        with self.assertRaises(ValueError):A.issue(db,bad,60,"AUTHORISE LOCAL REVIEW RECEIPT")
if __name__=="__main__":unittest.main(verbosity=2)
