"""Run against a loopback server with Python Playwright installed."""
import json, os, unittest
from playwright.sync_api import sync_playwright, expect
BASE=os.environ.get("ZEN_URL","http://127.0.0.1:8000")
class BrowserTests(unittest.TestCase):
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
        self.page.on("pageerror",lambda err:self.errors.append(str(err)))
        self.page.goto(BASE)
        expect(self.page.locator("#heading")).to_have_text("Knowledge library")
    def tearDown(self):
        self.context.close()
        self.assertEqual(self.errors,[])
    def open_example(self):
        self.page.locator("#items").get_by_role("button",name="Welcome to ZenCanvas").click()
    def test_edit_preview_undo_reload(self):
        p=self.page
        self.open_example()
        p.get_by_label("Block 1 type").select_option("heading")
        p.get_by_label("Block 1 text").fill("A **bold** heading")
        p.get_by_role("button",name="Preview",exact=True).click()
        expect(p.locator(".markdown-preview h2 strong")).to_have_text("bold")
        p.locator("#undo").click()
        p.locator("#redo").click()
        p.reload()
        self.open_example()
        expect(p.get_by_label("Block 1 text")).to_have_value("A **bold** heading")
    def test_migration_does_not_overwrite_v1(self):
        p=self.page
        old=p.evaluate("JSON.stringify(JSON.parse(localStorage.getItem('zencanvas.v2')).workspace)")
        p.evaluate("(raw)=>{localStorage.removeItem('zencanvas.v2');localStorage.setItem('zencanvas.v1',raw)}",old)
        p.reload()
        expect(p.locator("#save")).to_have_text("Saved locally")
        self.assertEqual(p.evaluate("localStorage.getItem('zencanvas.v1')"),old)
        self.assertEqual(p.evaluate("JSON.parse(localStorage.getItem('zencanvas.v2')).workspace"),json.loads(old))
    def test_canvas_zoom_move(self):
        p=self.page
        p.locator('[data-view="canvas"]').click()
        p.get_by_role("button",name="Zoom in",exact=True).click()
        expect(p.locator(".toolbar")).to_contain_text("125%")
        header=p.get_by_label("Move Welcome to ZenCanvas")
        header.focus()
        before=p.locator(".node").first.evaluate("(el)=>parseFloat(el.style.left)")
        header.press("ArrowRight")
        self.assertEqual(p.locator(".node").first.evaluate("(el)=>parseFloat(el.style.left)"),before+10)
        p.locator("#undo").click()
        self.assertEqual(p.locator(".node").first.evaluate("(el)=>parseFloat(el.style.left)"),before)
    def test_checkpoint_restore(self):
        p=self.page
        p.locator("#history").click()
        p.get_by_label("Checkpoint label").fill("Baseline")
        p.get_by_role("button",name="Save checkpoint").click()
        expect(p.get_by_role("heading",name="Baseline")).to_be_visible()
        p.reload()
        p.locator("#history").click()
        expect(p.get_by_role("heading",name="Baseline")).to_be_visible()
        p.once("dialog",lambda d:d.accept())
        p.get_by_role("button",name="Restore",exact=True).click()
        expect(p.get_by_role("heading",name="Baseline")).to_be_visible()
    def test_external_tab_conflict(self):
        p=self.page
        other=self.context.new_page()
        other.goto(BASE)
        self.open_example()
        p.get_by_label("Block 1 text").fill("Changed in first tab")
        expect(other.locator("#save")).to_have_text("Saving paused")
    def test_untrusted_html_is_text(self):
        p=self.page
        self.open_example()
        p.get_by_role("button",name="Markdown source",exact=True).click()
        p.get_by_label("Markdown source").fill('<img src=x onerror="window.pwned=1">')
        p.get_by_role("button",name="Preview",exact=True).click()
        expect(p.locator(".markdown-preview")).to_contain_text("<img")
        self.assertEqual(p.locator(".markdown-preview img").count(),0)
        self.assertIsNone(p.evaluate("window.pwned"))
    def test_audit_noop_tab_open_does_not_pause(self):
        p=self.page
        other=self.context.new_page()
        other.goto(BASE)
        expect(other.locator("#save")).to_have_text("Saved locally")
        expect(p.locator("#save")).to_have_text("Saved locally")
    def test_audit_evidence_edit_invalidates_status(self):
        p=self.page
        p.locator("#items").get_by_role("button",name="Example evidence").click()
        p.get_by_label("Source reference / URL").fill("https://example.invalid/source")
        p.get_by_label("Status — manually assigned, not independently verified").select_option("verified")
        p.get_by_label("Source reference / URL").fill("")
        expect(p.get_by_label("Status — manually assigned, not independently verified")).to_have_value("unverified")
    def test_audit_checkpoint_actual_restore(self):
        p=self.page
        p.locator("#history").click()
        p.get_by_label("Checkpoint label").fill("Original")
        p.get_by_role("button",name="Save checkpoint").click()
        self.open_example()
        p.get_by_label("Block 1 text").fill("Changed after checkpoint")
        p.locator("#history").click()
        p.once("dialog",lambda d:d.accept())
        p.get_by_role("button",name="Restore",exact=True).click()
        self.open_example()
        expect(p.get_by_label("Block 1 text")).not_to_have_value("Changed after checkpoint")
        p.locator("#undo").click()
        expect(p.get_by_label("Block 1 text")).to_have_value("Changed after checkpoint")
    def test_audit_failed_storage_visible(self):
        p=self.page
        self.open_example()
        p.evaluate("() => { Storage.prototype.setItem = function(){throw new Error('quota test')}; }")
        p.get_by_label("Block 1 text").fill("Unsaved draft")
        expect(p.locator("#save")).to_have_text("Not saved")
        expect(p.locator("#notice")).to_contain_text("quota test")
    def test_audit_corrupt_storage_not_overwritten(self):
        p=self.page
        p.evaluate("localStorage.setItem('zencanvas.v2','corrupt')")
        p.reload()
        expect(p.locator("#save")).to_have_text("Saving paused")
        self.assertEqual(p.evaluate("localStorage.getItem('zencanvas.v2')"),"corrupt")
if __name__=="__main__":
    unittest.main(verbosity=2)
