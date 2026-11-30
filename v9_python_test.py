import tempfile,unittest,os,shutil,secrets
from pathlib import Path
from contextlib import closing
from authority_v6 import connect
import encrypted_v8 as E
import anchored_v9 as A
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.root=Path(self.tmp.name);self.db=self.root/"a.db";self.key=os.urandom(32);self.identity=secrets.token_hex(32)
        self.req={"entity":"A","metric":"speed","period":"2026-Q1","value":"1","unit":"m/s","polarity":"affirmed"}
        self.rows=[{"id":"a","source":"synthetic","body":"Entity: A; Metric: speed; Period: 2026-Q1; Value: 1; Unit: m/s; Polarity: affirmed."}]
        E.create(self.db,self.key,self.rows)
    def tearDown(self):self.tmp.cleanup()
    def issue(self,path):return E.issue(path,self.key,[self.req],60,"APPROVE LOCAL RECEIPT")[0]
    def test_v8_rollback_reproduced_and_anchor_detects(self):
        t=self.issue(self.db);old=self.root/"old.db";shutil.copyfile(self.db,old)
        anchor=A.checkpoint(self.db,self.key,self.identity)
        new=A.anchored_consume(self.db,self.key,t,anchor,self.identity);self.assertIsNotNone(new)
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,anchor,self.identity))
        shutil.copyfile(old,self.db)
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,new,self.identity))
        self.assertTrue(E.consume(self.db,self.key,t)) # historical vulnerability, not a fix
    def test_cross_vault_substitution(self):
        other=self.root/"b.db";E.create(other,self.key,self.rows);t=self.issue(other)
        anchor=A.checkpoint(self.db,self.key,self.identity)
        shutil.copyfile(other,self.db)
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,anchor,self.identity))
        self.assertTrue(E.consume(self.db,self.key,t))
    def test_wrong_anchor_identity_and_crash_window(self):
        t=self.issue(self.db);anchor=A.checkpoint(self.db,self.key,self.identity)
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,anchor,secrets.token_hex(32)))
        new=A.anchored_consume(self.db,self.key,t,anchor,self.identity);self.assertIsNotNone(new)
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,anchor,self.identity))
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,new,self.identity))
    def test_audit_anchor_boolean_generation(self):
        # generation 2 after issue; Python bool equality is exposed at generation 1
        anchor=A.checkpoint(self.db,self.key,self.identity)
        self.assertIs(type(anchor["generation"]),int)
        self.assertIsNone(A.anchored_consume(self.db,self.key,"x",{**anchor,"generation":True},self.identity))
    def test_audit_checkpoint_identity_hex(self):
        with self.assertRaises(ValueError):A.checkpoint(self.db,self.key,"z"*64)
    def test_audit_malformed_anchor_generation(self):
        t=self.issue(self.db);anchor=A.checkpoint(self.db,self.key,self.identity)
        self.assertIsNone(A.anchored_consume(self.db,self.key,t,{**anchor,"generation":float(anchor["generation"])},self.identity))
    def test_audit_nonfinite_policy_weights(self):
        from planning_v9 import policy
        with self.assertRaises(ValueError):policy([float("nan")]*16,"exact")
if __name__=="__main__":unittest.main(verbosity=2)
