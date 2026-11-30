import unittest,tempfile,secrets,os,shutil
from pathlib import Path
from contextlib import closing
import recovery_rc as R
from authority_v6 import connect
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name);self.db=p/"vault.db";self.j=p/"anchor.json";self.key=os.urandom(32);self.vid=secrets.token_hex(32)
        self.req={"entity":"A","metric":"speed","period":"2026-Q1","value":"1","unit":"m/s","polarity":"affirmed"}
        self.rows=[{"id":"a","source":"synthetic","body":"Entity: A; Metric: speed; Period: 2026-Q1; Value: 1; Unit: m/s; Polarity: affirmed."}]
        R.create(self.db,self.j,self.key,self.vid,self.rows)
    def tearDown(self):self.tmp.cleanup()
    def issue(self):return R.issue(self.db,self.j,self.key,self.vid,[self.req],60,"APPROVE LOCAL RECEIPT")
    def consume(self,t,crash=None):return R.consume(self.db,self.j,self.key,self.vid,t,crash)
    def test_before_commit_recovery(self):
        t=self.issue()
        with self.assertRaises(RuntimeError):self.consume(t,"before")
        self.assertEqual(R.recover_only(self.db,self.j,self.key,self.vid)["receipt_count"],0)
        self.assertTrue(self.consume(t));self.assertIsNone(self.consume(t))
    def test_after_commit_recovery(self):
        t=self.issue()
        with self.assertRaises(RuntimeError):self.consume(t,"after")
        self.assertEqual(R.recover_only(self.db,self.j,self.key,self.vid)["receipt_count"],1)
        self.assertIsNone(self.consume(t))
    def test_finalized_rollback_and_foreign_identity(self):
        t=self.issue();old=self.db.with_name("old.db");shutil.copyfile(self.db,old);self.assertTrue(self.consume(t))
        shutil.copyfile(old,self.db)
        with self.assertRaises(ValueError):self.consume(t)
        with self.assertRaises(Exception):R.recover_only(self.db,self.j,self.key,secrets.token_hex(32))
    def test_journal_tamper(self):
        t=self.issue();s=self.j.read_text();self.j.write_text(s.replace('"final"','"pending"'))
        with self.assertRaises(ValueError):self.consume(t)
    def test_ciphertext_tamper(self):
        t=self.issue()
        with closing(connect(self.db)) as c:
            b=c.execute("SELECT cipher FROM state").fetchone()[0];c.execute("UPDATE state SET cipher=?",(b[:-1]+bytes([b[-1]^1]),))
        with self.assertRaises(Exception):self.consume(t)
    def test_pending_window_rollback_ambiguity_preserved(self):
        t=self.issue();old=self.db.with_name("old.db");shutil.copyfile(self.db,old)
        with self.assertRaises(RuntimeError):self.consume(t,"after")
        shutil.copyfile(old,self.db)
        # Pending old endpoint is indistinguishable from a precommit crash.
        self.assertEqual(R.recover_only(self.db,self.j,self.key,self.vid)["receipt_count"],0)
        self.assertTrue(self.consume(t))
if __name__=="__main__":unittest.main(verbosity=2)
