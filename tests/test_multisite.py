import ast
import importlib
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from platforms import valid_url, platform_for, history_platform

class PlatformTests(unittest.TestCase):
    def test_known_providers(self):
        for url, expected in {
            'https://youtu.be/abc': 'YouTube',
            'https://www.youtube.com/watch?v=abc': 'YouTube',
            'https://fb.watch/abc': 'Facebook',
            'https://www.instagram.com/reel/abc/': 'Instagram',
            'https://vm.tiktok.com/abc': 'TikTok',
            'https://player.vimeo.com/video/123': 'Vimeo',
            'https://x.com/user/status/123': 'X / Twitter',
            'https://clips.twitch.tv/abc': 'Twitch',
            'https://v.redd.it/abc': 'Reddit',
            'https://soundcloud.com/user/song': 'SoundCloud',
            'https://www.ted.com/talks/test': 'TED',
            'https://archive.org/details/test': 'Internet Archive',
        }.items():
            with self.subTest(url=url):
                self.assertTrue(valid_url(url))
                self.assertEqual(platform_for(url), expected)

    def test_generic_and_direct(self):
        self.assertEqual(platform_for('https://media.example.org/lecture.mp4?token=abc'), 'Direct media')
        self.assertEqual(platform_for('https://media.example.org/stream.m3u8'), 'Direct media')
        self.assertEqual(platform_for('https://university.example.org/lecture'), 'university.example.org')
        self.assertEqual(platform_for('https://youtube.com.example.org/video'), 'youtube.com.example.org')

    def test_invalid_urls(self):
        for url in ('', 'abc', 'file:///C:/test.mp4', 'ftp://example.org/a', 'https://', 'https://user:pass@example.org/a', 'https://example.org:bogus/a', 'https://example.org/a b', 'https://example.org/a\n--exec', 'https://-bad.example/a', 'https://example.org\\@youtube.com/x', '--exec', 'https://example.org:99999'):
            with self.subTest(url=url):
                self.assertFalse(valid_url(url))

    def test_history_backwards_compatible(self):
        old={'url':'https://youtu.be/abc','format':'MP4','result':'Completed'}
        self.assertEqual(history_platform(old),'YouTube')
        self.assertNotIn('platform',old)
        self.assertEqual(history_platform({'url':'invalid'}),'Unknown')

class Value:
    def __init__(self, value): self.value=value
    def get(self): return self.value

class CommandTests(unittest.TestCase):
    def setUp(self):
        tree=ast.parse((ROOT/'src/main.py').read_text())
        definitions=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name in ('seconds','command')]
        defaults={'fmt':'MP4','best':True,'quality':'1080p','compat':True,'playlist':False,'folder':'C:/Users/test/Downloads','subtitles':False,'cut':False,'start':'00:00:10','end':'00:00:20','name':'','url':'https://vimeo.com/123'}
        import re
        self.ns={k:Value(v) for k,v in defaults.items()}
        self.ns.update(dep=SimpleNamespace(BIN=Path('bin')),re=re,valid_url=valid_url)
        exec(compile(ast.Module(body=definitions,type_ignores=[]),'command','exec'),self.ns)
    def command(self, **kw):
        for k,v in kw.items(): self.ns[k].value=v
        return self.ns['command'](True)
    def test_multisite_command(self):
        for u in ('https://youtu.be/test','https://vimeo.com/123','https://example.org/video.mp4','https://example.org/live.m3u8'):
            a=self.command(url=u)
            self.assertEqual(a[-2:],['--',u])
            self.assertIn('--no-playlist',a)
            self.assertIn('--ffmpeg-location',a)
    def test_quality_compatibility_and_cut(self):
        a=self.command(best=False,quality='720p',cut=True,subtitles=True)
        self.assertIn('[height<=720]',a[a.index('-f')+1])
        self.assertIn('h264',a[a.index('-f')+1])
        self.assertIn('aac',a[a.index('-f')+1])
        self.assertIn('*00:00:10-00:00:20',a)
        self.assertIn('--write-subs',a)
    def test_audio_and_playlists(self):
        a=self.command(url='https://soundcloud.com/user/sets/test',fmt='MP3',best=False,quality='192K',playlist=True,name='Lecture')
        self.assertIn('--yes-playlist',a)
        self.assertIn('--audio-format',a)
        self.assertIn('192K',a)
        self.assertIn('%(autonumber)03d',a[a.index('-o')+1])
    def test_webm_fallback(self):
        a=self.command(fmt='WebM')
        self.assertIn('--recode-video',a)
        self.assertEqual(a[a.index('--recode-video')+1],'webm')
    def test_incorrect_url_and_interval(self):
        with self.assertRaises(ValueError): self.command(url='file:///test.mp4')
        with self.assertRaises(ValueError): self.command(url='https://vimeo.com/123',cut=True,end='00:00:05')

class UpgradeTests(unittest.TestCase):
    def test_preferences_and_history_reused(self):
        with tempfile.TemporaryDirectory() as d, patch.dict(os.environ, {'LOCALAPPDATA':d}):
            import dependencies as dep
            importlib.reload(dep)
            self.assertEqual(dep.VERSION,'3.0.0')
            self.assertEqual(dep.REPO,'rpanayi/YouTubeDownloader')
            self.assertEqual(dep.DATA,Path(d)/'YouTubeDownloader')
            dep.save({'theme':'Dark','desktop_notify':False,'fmt':'MP3'})
            dep.write_json('history.json',[{'url':'https://youtu.be/abc'}])
            self.assertEqual(dep.load()['theme'],'Dark')
            self.assertFalse(dep.load()['desktop_notify'])
            self.assertEqual(len(dep.read_json('history.json',[])),1)
    def test_installer_and_release_identities(self):
        setup=(ROOT/'installer/setup.iss').read_text()
        workflow=(ROOT/'.github/workflows/release.yml').read_text()
        for value in ('AppId=YouTubeDownloader.rpanayi','DefaultDirName={localappdata}\\Programs\\YouTubeDownloader','OutputBaseFilename=YouTubeDownloader_Setup','PrivilegesRequired=lowest','AppUserModelID: "YouTubeDownloader.rpanayi"'):
            self.assertIn(value,setup)
        self.assertIn('dist/YouTubeDownloader.exe release/YouTubeDownloader_Setup.exe',workflow)

if __name__=='__main__': unittest.main()
