"""Independent process-termination tests for RC journal-first receipt handling.
The trusted journal, database and key remain local; no external side effects."""
import os,sys,tempfile,unittest,subprocess,secrets,shutil,json
from pathlib import Path
from contextlib import closing
from unittest.mock import patch
import recovery_rc as R
import rollforward_rc as F
from authority_v6 import connect,tokenhash
def status(db,journal,key,vid,t):
    if not isinstance(t,str):return "unknown"
    with R.locked(journal),closing(connect(db)) as c:
        c.execute("PRAGMA synchronous=FULL");c.execute("BEGIN IMMEDIATE")
        _,_,s=F.recover(c,journal,key,vid);c.commit()
        k=tokenhash(t);r=s["grants"].get(k)
        if any(x["token"]==k for x in s["receipts"]):return "committed"
        if r and not r["used"]:return "unused"
        return "unknown"
def worker():
    # Inputs are ephemeral synthetic test secrets, never production keys.
    a=json.loads(sys.stdin.read());key=bytes.fromhex(a["key"]);mode=a["mode"]
    db,j,vid,t=a["db"],a["journal"],a["vid"],a["token"]
    if mode=="before_db":
        original=R.write_j
        def crash(path,key,obj):
            original(path,key,obj)
            if obj["phase"]=="pending":os._exit(71)
        with patch.object(R,"write_j",crash):F.consume(db,j,key,vid,t)
    elif mode=="after_db":
        original=R.write_j
        def crash(path,key,obj):
            if obj["phase"]=="final":os._exit(72)
            original(path,key,obj)
        with patch.object(R,"write_j",crash):F.consume(db,j,key,vid,t)
    else:print(json.dumps(F.consume(db,j,key,vid,t)))
class Tests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory();p=Path(self.tmp.name)
        self.db=p/"vault.db";self.j=p/"anchor.json";self.key=os.urandom(32);self.vid=secrets.token_hex(32)
        req={"entity":"A","metric":"speed","period":"2026-Q1","value":"1","unit":"m/s","polarity":"affirmed"}
        R.create(self.db,self.j,self.key,self.vid,[{"id":"a","source":"synthetic","body":"Entity: A; Metric: speed; Period: 2026-Q1; Value: 1; Unit: m/s; Polarity: affirmed."}])
        self.t=R.issue(self.db,self.j,self.key,self.vid,[req],60,"APPROVE LOCAL RECEIPT")
    def tearDown(self):self.tmp.cleanup()
    def payload(self,mode):return json.dumps({"db":str(self.db),"journal":str(self.j),"key":self.key.hex(),"vid":self.vid,"token":self.t,"mode":mode})
    def proc(self,mode):return subprocess.run([sys.executable,__file__,"--worker"],input=self.payload(mode),text=True,capture_output=True,timeout=20)
    def status(self):return status(self.db,self.j,self.key,self.vid,self.t)
    def test_real_exit_after_stage(self):
        self.assertEqual(self.proc("before_db").returncode,71);self.assertEqual(self.status(),"committed");self.assertIsNone(F.consume(self.db,self.j,self.key,self.vid,self.t))
    def test_real_exit_after_db(self):
        self.assertEqual(self.proc("after_db").returncode,72);self.assertEqual(self.status(),"committed");self.assertIsNone(F.consume(self.db,self.j,self.key,self.vid,self.t))
    def test_concurrent_processes(self):
        from concurrent.futures import ThreadPoolExecutor
        with ThreadPoolExecutor(max_workers=2) as ex:r=list(ex.map(lambda _:self.proc("normal"),range(2)))
        self.assertEqual([x.returncode for x in r],[0,0]);self.assertEqual(sum(json.loads(x.stdout) is True for x in r),1);self.assertEqual(self.status(),"committed")
    def test_wrong_key(self):
        with self.assertRaises(Exception):status(self.db,self.j,os.urandom(32),self.vid,self.t)
        self.assertEqual(self.status(),"unused")
    def test_malformed_journal(self):
        self.j.write_text("{invalid")
        with self.assertRaises(ValueError):self.status()
    def test_both_file_rollback_negative_control(self):
        old=self.db.with_name("old.db");oldj=self.j.with_name("old.json");shutil.copyfile(self.db,old);shutil.copyfile(self.j,oldj)
        self.assertTrue(F.consume(self.db,self.j,self.key,self.vid,self.t));self.assertEqual(self.status(),"committed")
        shutil.copyfile(old,self.db);shutil.copyfile(oldj,self.j);self.assertEqual(self.status(),"unused")
        self.assertTrue(F.consume(self.db,self.j,self.key,self.vid,self.t))
    def test_unknown_token(self):
        self.assertEqual(status(self.db,self.j,self.key,self.vid,"not-issued"),"unknown");self.assertEqual(self.status(),"unused")
if __name__=="__main__":
    if "--worker" in sys.argv:worker()
    else:unittest.main(verbosity=2)
