import os
from pathlib import Path
import sys
import unittest
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
import discovery as d
import upgrade

class DiscoveryTests(unittest.TestCase):
    def test_dom_trailer_and_embed(self):
        html='<video src="/assets/trailer.mp4"></video><iframe id="videoPlayerIframe" src="https://player.vimeo.com/video/1234"></iframe>'
        rows=d.from_html(html,'https://example.org/view')
        self.assertEqual(len(rows),2)
        self.assertEqual(rows[0].url,'https://example.org/assets/trailer.mp4')
        self.assertEqual(rows[1].kind,'Embedded player')
    def test_reject_unsafe_and_auth(self):
        html='<video src="blob:https://example.org/1"></video><source src="file:///C:/test.mp4"><source src="https://example.org/video.mp4?token=secret"><iframe src="https://example.org/login"></iframe>'
        self.assertEqual(d.from_html(html,'https://example.org'),[])
    def test_meta_and_dedup(self):
        html='<meta property="og:video" content="/v.mp4"><video src="/v.mp4"><source data-src="/a.mp3"></video>'
        self.assertEqual(len(d.from_html(html,'https://example.org')),2)
    def test_native_success_no_fallback(self):
        from dataclasses import replace
        with patch.object(d,'probe',side_effect=lambda c,*a:replace(c,state='Available')),patch.object(d,'static_scan') as static,patch.object(d,'browser_scan') as browser:
            rows,_=d.discover('https://vimeo.com/1','Automatic',Path('bin'))
        self.assertEqual(rows[0].state,'Available'); static.assert_not_called(); browser.assert_not_called()
    def test_restricted_native_stops_even_browser_mode(self):
        from dataclasses import replace
        with patch.object(d,'probe',side_effect=lambda c,*a:replace(c,state='Restricted')),patch.object(d,'static_scan') as static,patch.object(d,'browser_scan') as browser:
            rows,note=d.discover('https://vimeo.com/1','Browser DOM / network',Path('bin'))
        self.assertEqual(rows[0].state,'Restricted'); self.assertIn('restricted',note); static.assert_not_called(); browser.assert_not_called()
    def test_native_unsupported_static_then_browser(self):
        from dataclasses import replace
        c=d.Candidate('https://example.org/movie.mp4','Direct media','Browser network')
        with patch.object(d,'probe',side_effect=lambda x,*a:replace(x,state='Available' if x.url==c.url else 'Unsupported')), patch.object(d,'static_scan',return_value=[]),patch.object(d,'browser_scan',return_value=([c],'')):
            rows,_=d.discover('https://example.org/page','Automatic',Path('bin'))
        self.assertEqual([x.state for x in rows],['Unsupported','Available'])
    def test_static_restricted_embed_stops_browser(self):
        from dataclasses import replace
        c=d.Candidate('https://player.vimeo.com/video/1','Embedded player','Static HTML')
        with patch.object(d,'probe',side_effect=lambda x,*a:replace(x,state='Restricted' if x.url==c.url else 'Unsupported')),patch.object(d,'static_scan',return_value=[c]),patch.object(d,'browser_scan') as browser:
            rows,_=d.discover('https://example.org/page','Automatic',Path('bin'))
        self.assertEqual(rows[-1].state,'Restricted'); browser.assert_not_called()
    def test_browser_restricted_no_candidate_probe(self):
        from dataclasses import replace
        c=d.Candidate('https://example.org/movie.mp4','Direct media','Browser network')
        with patch.object(d,'probe',side_effect=lambda x,*a:replace(x,state='Unsupported')) as probe,patch.object(d,'static_scan',return_value=[]),patch.object(d,'browser_scan',return_value=([c],'Encrypted media detected')):
            rows,note=d.discover('https://example.org/page','Automatic',Path('bin'))
        self.assertEqual(probe.call_count,1); self.assertIn('Encrypted',note)

class UpgradeTests(unittest.TestCase):
    def test_environment_reset(self):
        env={'_PYI_APPLICATION_HOME_DIR':'old','_PYI_ARCHIVE_FILE':'old.exe','_MEIPASS2':'old','PATH':'system'}
        clean=upgrade.restart_env(env)
        self.assertEqual(clean,{'PATH':'system','PYINSTALLER_RESET_ENVIRONMENT':'1'})
        self.assertIn('_PYI_APPLICATION_HOME_DIR',env)
    def test_waits_not_kills(self):
        s=upgrade.powershell_script()
        self.assertIn('Get-Process -Name YouTubeDownloader',s)
        self.assertIn('Start-Process -FilePath $env:UMD_SETUP_PATH',s)
        self.assertNotIn('Stop-Process',s)
        self.assertIn('AppMutex='+upgrade.MUTEX_NAME,(ROOT/'installer/setup.iss').read_text())
    def test_ci_smoke_and_identity(self):
        s=(ROOT/'.github/workflows/release.yml').read_text()
        self.assertIn('--self-test',s)
        self.assertIn('--collect-all playwright',s)
        self.assertIn('YouTubeDownloader_Setup.exe',s)

if __name__=='__main__':unittest.main()
