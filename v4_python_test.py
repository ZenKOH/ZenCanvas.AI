import json, tempfile, unittest, zipfile, subprocess, sys
from pathlib import Path
import mcp_reader as m
import notion_import as n
class Tests(unittest.TestCase):
    def test_mcp_scope(self):
        rows=[{"id":"a","title":"selected","body":"walking","source":"demo","kind":"document","status":"draft"}]
        req=lambda method,params={}:{"jsonrpc":"2.0","id":1,"method":method,"params":params}
        self.assertEqual(len(m.dispatch(req("tools/list"),rows)["result"]["tools"]),1)
        self.assertIn("error",m.dispatch(req("tools/call",{"name":"write"}),rows))
        self.assertIn("error",m.dispatch(req("tools/call",{"name":"search_approved","arguments":{"query":"walking","path":"/etc/passwd"}}),rows))
        self.assertIn("selected",m.dispatch(req("tools/call",{"name":"search_approved","arguments":{"query":"walking"}}),rows)["result"]["content"][0]["text"])
    def test_stdio_actual_process(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"snapshot.json"
            p.write_text(json.dumps({"format":"zencanvas-agent-snapshot-v1","authority":"read-only","records":[{"id":"a","title":"selected","body":"walking","source":"demo","kind":"document","status":"draft"}]}))
            req={"jsonrpc":"2.0","id":1,"method":"tools/list"}
            r=subprocess.run([sys.executable,"mcp_reader.py","--snapshot",str(p),"--approve-read-only"],input=json.dumps(req)+"\n",text=True,capture_output=True,check=True)
            self.assertEqual(json.loads(r.stdout)["result"]["tools"][0]["name"],"search_approved")
            r=subprocess.run([sys.executable,"mcp_reader.py","--snapshot",str(p)],capture_output=True)
            self.assertNotEqual(r.returncode,0)
    def test_notion_manifest(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"n.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("Page.md","# Page\n")
                z.writestr("Data.csv","name,value\nx,1")
                z.writestr("image.png",b"fake")
            w,mf=n.read_archive(p)
            self.assertEqual(len(w["items"]),2)
            self.assertEqual(len(mf),3)
            self.assertFalse(mf[2]["imported"])
    def test_zip_traversal_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"n.zip"
            with zipfile.ZipFile(p,"w") as z:z.writestr("../evil.md","x")
            with self.assertRaises(ValueError):n.read_archive(p)
    def test_audit_snapshot_nonobject_fails_cleanly(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"bad.json"
            p.write_text("[]")
            with self.assertRaises(ValueError):m.load_snapshot(p)
    def test_audit_alias_paths_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p=Path(tmp)/"n.zip"
            with zipfile.ZipFile(p,"w") as z:
                z.writestr("Folder/Page.md","one")
                z.writestr("Folder/./Page.md","two")
            with self.assertRaises(ValueError):n.read_archive(p)
    def test_audit_malformed_rpc_id(self):
        r=m.dispatch({"jsonrpc":"2.0","id":{},"method":"tools/list"},[])
        self.assertEqual(r["error"]["code"],-32600)
if __name__=="__main__":unittest.main(verbosity=2)
