import unittest,tempfile,secrets,os,shutil,json
from pathlib import Path
import recovery_rc as R
import rollforward_rc as F
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name);self.db=p/"vault.db";self.j=p/"anchor.json";self.key=os.urandom(32);self.vid=secrets.token_hex(32)
        self.req={"entity":"A","metric":"speed","period":"2026-Q1","value":"1","unit":"m/s","polarity":"affirmed"}
        R.create(self.db,self.j,self.key,self.vid,[{"id":"a","source":"synthetic","body":"Entity: A; Metric: speed; Period: 2026-Q1; Value: 1; Unit: m/s; Polarity: affirmed."}])
        self.t=R.issue(self.db,self.j,self.key,self.vid,[self.req],60,"APPROVE LOCAL RECEIPT")
    def tearDown(self):self.tmp.cleanup()
    def consume(self,crash=None):return F.consume(self.db,self.j,self.key,self.vid,self.t,crash)
    def recover(self):return F.recover_only(self.db,self.j,self.key,self.vid)
    def test_before_stage(self):
        with self.assertRaises(RuntimeError):self.consume("before_stage")
        self.assertEqual(self.recover()["receipt_count"],0);self.assertTrue(self.consume());self.assertIsNone(self.consume())
    def test_before_db_commit(self):
        with self.assertRaises(RuntimeError):self.consume("before")
        self.assertEqual(self.recover()["receipt_count"],1);self.assertIsNone(self.consume())
    def test_after_db_commit_and_pending_rollback(self):
        old=self.db.with_name("old.db");shutil.copyfile(self.db,old)
        with self.assertRaises(RuntimeError):self.consume("after")
        shutil.copyfile(old,self.db);self.assertEqual(self.recover()["receipt_count"],1);self.assertIsNone(self.consume())
        shutil.copyfile(old,self.db)
        with self.assertRaises(ValueError):self.recover()
    def test_after_commit_no_rollback(self):
        with self.assertRaises(RuntimeError):self.consume("after")
        self.assertEqual(self.recover()["receipt_count"],1);self.assertIsNone(self.consume())
    def test_tamper_pending(self):
        with self.assertRaises(RuntimeError):self.consume("before")
        j=json.loads(self.j.read_text());j["body"]["cipher"]="AAAA";self.j.write_text(json.dumps(j))
        with self.assertRaises(ValueError):self.recover()
    def test_audit_legacy_recovery_cannot_discard_durable_intent(self):
        with self.assertRaises(RuntimeError):self.consume("before")
        with self.assertRaises(ValueError):R.recover_only(self.db,self.j,self.key,self.vid)
        self.assertEqual(self.recover()["receipt_count"],1)
        self.assertIsNone(self.consume())
    def test_audit_reject_invalid_crash_selector(self):
        with self.assertRaises(ValueError):self.consume("typo")
        self.assertEqual(self.recover()["receipt_count"],0)
    def test_audit_concurrent_consumers(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as ex:results=list(ex.map(lambda _:self.consume(),range(2)))
        self.assertEqual(results.count(True),1)
        self.assertEqual(self.recover()["receipt_count"],1)
if __name__=="__main__":unittest.main(verbosity=2)
