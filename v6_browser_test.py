import json,os,unittest
from playwright.sync_api import sync_playwright,expect
BASE=os.environ.get("ZEN_URL","http://127.0.0.1:8000")
class V6(unittest.TestCase):
    def test_encrypted_block_canvas_reload(self):
        with sync_playwright() as p:
            b=p.chromium.launch();page=b.new_page();errors=[]
            page.on("pageerror",lambda e:errors.append(str(e)))
            page.goto(BASE+"/v6.html");expect(page.locator("#notice")).to_have_text("Locked")
            data=page.evaluate("ZenModel.seed()")
            page.locator("#backup").set_input_files({"name":"seed.json","mimeType":"application/json","buffer":json.dumps(data).encode()})
            page.locator("#pass").fill("fictional passphrase");page.locator("#import").click()
            expect(page.locator("#notice")).to_have_text("Encrypted commit saved",timeout=15000)
            page.locator("#block-text").fill("fictional secret block");page.locator("#save-block").click()
            expect(page.locator("#notice")).to_have_text("Encrypted commit saved")
            page.locator("#x").fill("123");page.locator("#y").fill("456");page.locator("#move").click()
            expect(page.locator("#notice")).to_have_text("Encrypted commit saved")
            self.assertEqual(page.locator("#canvas rect").first.count(),1)
            raw=page.evaluate("async()=>{let db=await ZenStore.open('ZenCanvas-v6-encrypted');let r=await ZenStore.read(db);db.close();return r.data}")
            self.assertNotIn("fictional secret block",json.dumps(raw))
            page.reload();expect(page.locator("#notice")).to_have_text("Locked");page.locator("#pass").fill("fictional passphrase");page.locator("#unlock").click()
            expect(page.locator("#block-text")).to_have_value("fictional secret block",timeout=15000)
            expect(page.locator("#x")).to_have_value("123")
            self.assertEqual(errors,[]);b.close()
    def test_private_paths_not_served(self):
        with sync_playwright() as p:
            req=p.request.new_context()
            for path in ["/.git/config","/README.md","/package.json","/workspace.json","/grant.db","/benchmarks/evidential-fixture.json"]:
                self.assertEqual(req.get(BASE+path).status,404)
            req.dispose()
if __name__=="__main__":unittest.main(verbosity=2)
