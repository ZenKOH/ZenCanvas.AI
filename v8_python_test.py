import unittest,tempfile,os
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
import encrypted_v8 as E
from authority_v6 import connect
from planning_v8 import solve
import json
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"vault.db";self.key=os.urandom(32)
        self.q={"entity":"Clinic A","metric":"walking speed","period":"2026-Q1","value":"0.8","unit":"m/s","polarity":"affirmed"}
        self.rows=[{"id":"a","source":"synthetic:a","body":"Entity: {entity}; Metric: {metric}; Period: {period}; Value: {value}; Unit: {unit}; Polarity: {polarity}.".format(**self.q)}]
        E.create(self.db,self.key,self.rows)
    def tearDown(self):self.tmp.cleanup()
    def issue(self):return E.issue(self.db,self.key,[self.q],60,"APPROVE LOCAL RECEIPT")
    def test_ciphertext_no_plaintext_wrong_key_and_one_shot(self):
        t,_=self.issue();self.assertNotIn(b"Clinic A",self.db.read_bytes());self.assertFalse(E.consume(self.db,os.urandom(32),t))
        with ThreadPoolExecutor(max_workers=2) as ex:r=list(ex.map(lambda _:E.consume(self.db,self.key,t),range(2)))
        self.assertEqual(sum(r),1)
    def test_stale_certificate_and_revocation(self):
        t,_=self.issue();self.assertFalse(E.replace(self.db,self.key,[],2));self.assertTrue(E.replace(self.db,self.key,self.rows,1));self.assertFalse(E.consume(self.db,self.key,t))
        t,_=self.issue();E.revoke(self.db,self.key,t);self.assertFalse(E.consume(self.db,self.key,t))
    def test_authenticated_generation_and_ciphertext(self):
        t,_=self.issue()
        with closing(connect(self.db)) as c:c.execute("UPDATE state SET generation=generation+1")
        self.assertFalse(E.consume(self.db,self.key,t))
        with closing(connect(self.db)) as c:
            c.execute("UPDATE state SET generation=generation-1")
            b=c.execute("SELECT cipher FROM state").fetchone()[0];c.execute("UPDATE state SET cipher=?",(b[:-1]+bytes([b[-1]^1]),))
        self.assertFalse(E.consume(self.db,self.key,t))
    def test_forged_certificate(self):
        _,cert=self.issue();cert["assessment"]["sufficient"]=False
        with closing(connect(self.db)) as c:_,s=E.open_state(c,self.key)
        self.assertFalse(E.verify_certificate(s,cert))
    def test_exact_policy_and_ambiguity(self):
        f=json.loads(Path("benchmarks/planning-v8.json").read_text());r=[solve(s) for s in f]
        self.assertTrue(any(x["ambiguous_classes"] for x in r))
        self.assertTrue(all(x["policies"]["exact"]["utility"]>=x["policies"]["best_static"]["utility"]-1e-9 for x in r))
    def test_restricted_decomposition_requires_complete_coverage(self):
        from independent_v8 import decompose
        text="At Clinic A, walking speed was 0.8 m/s in 2026-Q1."
        result=decompose(text);self.assertTrue(result["complete"]);self.assertEqual(result["requirements"],[self.q])
        self.assertFalse(decompose(text+" AND it was better than usual care.")["complete"])
        self.assertFalse(decompose("The treatment was effective.")["complete"])
        self.assertTrue(decompose(text+" AND At Clinic A, grip strength was not 20 kg in 2026-Q1.")["complete"])
    def test_independent_checker_conflict_and_frozen_fixture(self):
        from independent_v8 import independent_support
        from requirements_v7 import assess
        self.assertTrue(independent_support(self.rows,[self.q]))
        bad={**self.rows[0],"id":"b","body":self.rows[0]["body"].replace("0.8","1.2")}
        self.assertFalse(independent_support(self.rows+[bad],[self.q]))
        f=json.loads(Path("benchmarks/sufficiency-fixture.json").read_text())
        for c in f["calibration"]+f["heldout"]:
            self.assertEqual(independent_support(c["initial"],c["requirements"]),assess(c["requirements"],c["initial"])["sufficient"],c["id"])
    def test_audit_missing_state_fails_closed(self):
        t,_=self.issue()
        with closing(connect(self.db)) as c:c.execute("DELETE FROM state")
        self.assertFalse(E.consume(self.db,self.key,t))
    def test_audit_invalid_token_fails_closed(self):
        self.assertFalse(E.consume(self.db,self.key,None))
    def test_audit_blank_entity_not_complete(self):
        from independent_v8 import decompose
        self.assertFalse(decompose("At  , walking speed was 0.8 m/s in 2026-Q1.")["complete"])
if __name__=="__main__":unittest.main(verbosity=2)
