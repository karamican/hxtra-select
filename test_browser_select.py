"""Optional Chromium integration tests with an original HXF. No device needed."""
import os,unittest
from pathlib import Path
from tempfile import TemporaryDirectory
import selector

@unittest.skipUnless(os.getenv('HX_STOMP_HXF') and os.getenv('HX_TEST_WEB'),'opt-in browser build')
class BrowserTest(unittest.TestCase):
    def test_browser(self):
        from playwright.sync_api import sync_playwright
        stock=Path(os.environ['HX_STOMP_HXF']).resolve()
        with sync_playwright() as pw, TemporaryDirectory() as work:
            browser=pw.chromium.launch(executable_path=os.getenv('CHROME_BIN'))
            page=browser.new_page(accept_downloads=True)
            page.goto((selector.PROJECT/'docs/index.html').as_uri())
            self.assertEqual(page.locator('input[type=checkbox]').count(),len(selector.FLAGS))
            page.set_input_files('#file',dict(name='wrong.hxf',mimeType='application/octet-stream',buffer=b'bad'))
            page.click('#go')
            self.assertIn('original',page.inner_text('#warning'))
            page.set_input_files('#file',stock)
            for preset in ('clear','five','all'):
                page.click('#'+preset)
                config=page.evaluate('cfg()')
                with page.expect_download(timeout=300000) as download:
                    page.click('#go')
                    page.wait_for_function("!document.querySelector('#form').disabled",timeout=300000)
                    self.assertTrue(page.is_visible('#report'),page.inner_text('#warning'))
                if preset=='clear':
                    self.assertFalse(page.is_visible('#ramLink'))
                else:
                    self.assertTrue(page.is_visible('#ramLink'),page.inner_text('#ramStatus'))
                    self.assertTrue(page.evaluate("ramPlan.checks.length>0 && ramPlan.regions.every(r=>r.bytes.length>0)"))
                    page.click('#ramLink')
                    self.assertTrue(page.is_visible('#ramStart'))
                    page.click('#clear')
                    self.assertTrue(page.evaluate("ramPlan===null"))
                    self.assertFalse(page.is_visible('#ramStart'))
                out=Path(work)/'result.hxf'
                download.value.save_as(out)
                expected=selector.create(stock.read_bytes(),config)
                self.assertTrue(expected==out.read_bytes(),preset)
            browser.close()
