import unittest, json, os
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get("ZEN_URL","http://127.0.0.1:8000")
class V3Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=sync_playwright().start()
        cls.browser=cls.p.chromium.launch()
    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.p.stop()
    def setUp(self):
        self.context=self.browser.new_context(accept_downloads=True)
        self.page=self.context.new_page()
        self.errors=[]
        self.page.on("pageerror",lambda e:self.errors.append(str(e)))
        self.page.goto(BASE+"/v3.html")
        expect(self.page.locator("#save")).to_have_text("Saved locally")
    def tearDown(self):
        self.context.close()
        self.assertEqual(self.errors,[])
    def open_example(self):
        self.page.locator("#items").get_by_role("button",name="Welcome to ZenCanvas").click()
    def test_edit_persists_and_revision(self):
        p=self.page
        self.open_example()
        p.get_by_label("Block 1 text").fill("Transactional edit")
        expect(p.locator("#save")).to_have_text("Saved locally")
        p.reload()
        expect(p.locator("#save")).to_have_text("Saved locally")
        self.open_example()
        expect(p.get_by_label("Block 1 text")).to_have_value("Transactional edit")
        expect(p.get_by_role("button",name="Restore document revision")).to_have_count(1)
    def test_real_concurrent_cas_and_rollback(self):
        result=self.page.evaluate("""async()=>{let db=await ZenStore.open('test-cas'),other=await ZenStore.open('test-cas');let x=await ZenStore.commit(db,0,{a:1});let outcomes=await Promise.allSettled([ZenStore.commit(db,x.generation,{a:2}),ZenStore.commit(other,x.generation,{a:3})]);let before=await ZenStore.read(db);let aborted=false;try{await ZenStore.commit(db,before.generation,{a:99},{abort:true})}catch{aborted=true}let after=await ZenStore.read(other);db.close();other.close();return {wins:outcomes.filter(r=>r.status==='fulfilled').length,aborted,unchanged:JSON.stringify(before)===JSON.stringify(after)}}""")
        self.assertEqual(result,{"wins":1,"aborted":True,"unchanged":True})
    def test_cross_tab_stale_write_rejected(self):
        p=self.page
        other=self.context.new_page()
        other.goto(BASE+"/v3.html")
        expect(other.locator("#save")).to_have_text("Saved locally")
        self.open_example()
        p.get_by_label("Block 1 text").fill("Winner")
        expect(p.locator("#save")).to_have_text("Saved locally")
        other.locator("#items").get_by_role("button",name="Welcome to ZenCanvas").click()
        other.get_by_label("Block 1 text").fill("Stale")
        expect(other.locator("#save")).to_have_text("Saving paused")
        p.reload()
        expect(p.locator("#save")).to_have_text("Saved locally")
        self.open_example()
        expect(p.get_by_label("Block 1 text")).to_have_value("Winner")
    def test_graph_and_search(self):
        p=self.page
        p.locator('[data-view="graph"]').click()
        p.get_by_label("Relationship",exact=True).select_option("supports")
        p.get_by_role("button",name="Add typed relationship").click()
        expect(p.locator("#save")).to_have_text("Saved locally")
        expect(p.locator("svg line")).to_have_count(1)
        p.get_by_label("Knowledge search").fill("fictional")
        expect(p.locator("#content").get_by_text("This is a local-first workspace",exact=False)).to_be_visible()
    def test_v2_migration_preserves_storage(self):
        p=self.page
        p.goto(BASE)
        expect(p.locator("#save")).to_have_text("Saved locally")
        p.evaluate("""()=>{let e=JSON.parse(localStorage.getItem('zencanvas.v2'));e.workspace.items[0].body='Legacy marker';localStorage.setItem('zencanvas.v2',JSON.stringify(e))}""")
        raw=p.evaluate("localStorage.getItem('zencanvas.v2')")
        p.evaluate("""()=>new Promise((resolve,reject)=>{let r=indexedDB.deleteDatabase('ZenCanvas-v3');r.onsuccess=resolve;r.onerror=reject})""")
        p.goto(BASE+"/v3.html")
        expect(p.locator("#save")).to_have_text("Saved locally")
        self.open_example()
        expect(p.get_by_label("Block 1 text")).to_have_value("Legacy marker")
        self.assertEqual(p.evaluate("localStorage.getItem('zencanvas.v2')"),raw)
    def test_invalid_database_not_overwritten(self):
        p=self.page
        p.evaluate("""async()=>{let db=await ZenStore.open();let old=await ZenStore.read(db);await ZenStore.commit(db,old.generation,{bad:true});db.close()}""")
        p.reload()
        expect(p.locator("#save")).to_have_text("Saving paused")
        self.assertEqual(p.evaluate("async()=>{let db=await ZenStore.open();let x=await ZenStore.read(db);db.close();return x.data}"),{"bad":True})
    def test_deleted_record_recovery(self):
        p=self.page
        self.open_example()
        p.once("dialog",lambda d:d.accept())
        p.get_by_role("button",name="Delete item").click()
        expect(p.locator("#save")).to_have_text("Saved locally")
        p.locator("#history").click()
        p.once("dialog",lambda d:d.accept())
        p.get_by_role("button",name="Recover deleted record").click()
        expect(p.locator("#save")).to_have_text("Saved locally")
        self.open_example()
        self.assertIn("local-first",p.get_by_label("Block 1 text").input_value())
    def test_noncloneable_write_rolls_back(self):
        result=self.page.evaluate("""async()=>{let db=await ZenStore.open('clone-error');let a=await ZenStore.commit(db,0,{x:1});let rejected=false;try{await ZenStore.commit(db,a.generation,{fn:()=>1})}catch{rejected=true}let b=await ZenStore.read(db);db.close();return {rejected,unchanged:JSON.stringify(a)===JSON.stringify(b)}}""")
        self.assertEqual(result,{"rejected":True,"unchanged":True})
if __name__=="__main__":
    unittest.main(verbosity=2)
