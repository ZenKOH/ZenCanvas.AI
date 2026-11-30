import tempfile,unittest,json,sqlite3
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import requirements_v7 as R
import certificate_v7 as C
from authority_v6 import connect
from contextlib import closing
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();self.db=Path(self.tmp.name)/"test.db"
        self.q={"entity":"Clinic A","metric":"walking speed","period":"2026-Q1","value":"0.8","unit":"m/s","polarity":"affirmed"}
        self.row=lambda ident,q:{"id":ident,"source":"synthetic:"+ident,"body":"Entity: {entity}; Metric: {metric}; Period: {period}; Value: {value}; Unit: {unit}; Polarity: {polarity}.".format(**q)}
        self.good=self.row("a",self.q);self.bad=self.row("b",{**self.q,"value":"1.2"})
    def tearDown(self):self.tmp.cleanup()
    def test_numeric_temporal_entity_polarity(self):
        self.assertTrue(R.assess([self.q],[self.good])["sufficient"])
        for patch in [{"entity":"Clinic B"},{"period":"2025-Q1"},{"unit":"km/h"},{"value":"1.2"},{"polarity":"negated"}]:
            self.assertFalse(R.assess([self.q],[self.row("b",{**self.q,**patch})])["sufficient"])
        self.assertEqual(R.assess([self.q],[self.good,self.bad])["requirements"][0]["status"],"conflict")
        self.assertTrue(R.assess([{**self.q,"value":"0.80"}],[self.good])["sufficient"])
        self.assertFalse(R.assess([self.q],[{**self.good,"source":""}])["sufficient"])
        with self.assertRaises(ValueError):R.assess([self.q],[self.good,self.good])
    def test_acquisition_budget_and_hidden_content(self):
        p=[{**self.bad,"catalogue":{"entity":"unrelated","metric":self.q["metric"],"period":self.q["period"]},"cost":1},{**self.good,"catalogue":{k:self.q[k] for k in ("entity","metric","period")},"cost":1}]
        self.assertFalse(R.acquire([self.q],[],p,0)["assessment"]["sufficient"])
        a=R.acquire([self.q],[],p,1);self.assertEqual(a["spent"],1);self.assertTrue(a["assessment"]["sufficient"])
    def test_certificate_stale_new_conflict_and_scope(self):
        C.create(self.db,[self.good]);t,cert=C.issue(self.db,[self.q],60,"APPROVE STRUCTURED REVIEW")
        self.assertEqual(C.retrieve_scope(self.db,t,["a"]),[self.good]);self.assertEqual(C.retrieve_scope(self.db,t,["b"]),[])
        self.assertFalse(C.replace(self.db,[self.good,self.bad],0));self.assertTrue(C.replace(self.db,[self.good,self.bad],1))
        self.assertFalse(C.consume(self.db,t));self.assertEqual(C.retrieve_scope(self.db,t,["a"]),[])
        with self.assertRaises(ValueError):C.issue(self.db,[self.q],60,"APPROVE STRUCTURED REVIEW")
    def test_one_shot_and_revocation(self):
        C.create(self.db,[self.good]);t,_=C.issue(self.db,[self.q],60,"APPROVE STRUCTURED REVIEW")
        with ThreadPoolExecutor(max_workers=2) as ex:results=list(ex.map(lambda _:C.consume(self.db,t),range(2)))
        self.assertEqual(sum(results),1)
        t,_=C.issue(self.db,[self.q],60,"APPROVE STRUCTURED REVIEW");C.revoke(self.db,t);self.assertFalse(C.consume(self.db,t))
    def test_concurrent_replace_consume_linearises(self):
        C.create(self.db,[self.good]);t,_=C.issue(self.db,[self.q],60,"APPROVE STRUCTURED REVIEW")
        with ThreadPoolExecutor(max_workers=2) as ex:
            a=ex.submit(C.replace,self.db,[self.good,self.bad],1);b=ex.submit(C.consume,self.db,t);self.assertTrue(a.result());success=b.result()
        with closing(connect(self.db)) as c:
            receipts=c.execute("SELECT certificate FROM receipts").fetchall()
        self.assertEqual(len(receipts),int(success))
        if success:self.assertEqual(json.loads(receipts[0][0])["generation"],1)
        self.assertFalse(C.consume(self.db,t))
    def test_expiry_after_check(self):
        C.create(self.db,[self.good]);t,_=C.issue(self.db,[self.q],60,"APPROVE STRUCTURED REVIEW");ticks=iter([0,10**15]);self.assertFalse(C.consume(self.db,t,clock=lambda:next(ticks)))
    def test_audit_decimal_precision(self):
        a={**self.q,"value":"1234567890123456789012345678901"}
        b={**a,"value":"1234567890123456789012345678902"}
        self.assertFalse(R.assess([a],[self.row("b",b)])["sufficient"])
    def test_audit_invalid_replace_preserves_generation(self):
        C.create(self.db,[self.good])
        with self.assertRaises(ValueError):C.replace(self.db,[self.good,self.good],1)
        with closing(connect(self.db)) as c:self.assertEqual(c.execute("SELECT generation FROM evidence").fetchone()[0],1)
    def test_audit_boolean_generation_rejected(self):
        C.create(self.db,[self.good])
        with self.assertRaises(ValueError):C.replace(self.db,[self.bad],True)
if __name__=="__main__":unittest.main(verbosity=2)
