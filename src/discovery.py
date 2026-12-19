"""Public media discovery: probe first, inspect HTML, then a fresh browser.
Never transfer browser credentials, cookies, DRM keys or referer overrides.
"""
from dataclasses import dataclass, replace
from html.parser import HTMLParser
from urllib.parse import urlsplit, urljoin, parse_qsl
import json
import subprocess
import urllib.request
from platforms import valid_url, platform_for

MEDIA = ('.mp4','.webm','.mov','.mkv','.m4v','.mp3','.m4a','.wav','.ogg','.opus','.flac','.m3u8','.mpd')
BROWSER_CHANNELS = ('msedge', 'chrome')
MODES = ('Automatic', 'yt-dlp only', 'Static HTML', 'Browser DOM / network')
PROTECTED = ('privacy settings','private video','private video.','not available in your country','geo-restricted','drm','login required','sign in','log in','password','authentication','http error 401','http error 403','forbidden','not authorized','access denied','not allowed')
# Avoid exporting browser-generated entitlement/session/signed links.
SENSITIVE_KEYS = {'token','access_token','auth','authorization','signature','sig','policy','key-pair-id','jwt','hdnts','hdnea','expires','expire','session','sessionid','x-amz-signature','x-amz-credential','x-amz-security-token','x-goog-signature'}

@dataclass(frozen=True)
class Candidate:
    url: str
    kind: str
    origin: str
    title: str = ''
    duration: str = ''
    quality: str = ''
    state: str = 'Unverified'

def public_candidate(url):
    if not valid_url(url):
        return False
    return not any(k.lower() in SENSITIVE_KEYS for k,_ in parse_qsl(urlsplit(url).query,keep_blank_values=True))

def media_url(url):
    return valid_url(url) and urlsplit(url).path.lower().endswith(MEDIA)

def supported_embed(url):
    return platform_for(url) in ('YouTube','Vimeo','Dailymotion','Twitch','SoundCloud','Facebook','Instagram','TikTok','X / Twitter','Rumble','Bilibili')

def dedupe(candidates):
    seen=set(); result=[]
    for c in candidates:
        if c.url not in seen:
            seen.add(c.url); result.append(c)
    return result

def make_candidate(value, base, kind, origin):
    if not value:
        return None
    u=urljoin(base,value.strip())
    if not public_candidate(u):
        return None
    if kind=='Embedded player' and not (supported_embed(u) or media_url(u)):
        return None
    return Candidate(u,kind,origin)

class MediaParser(HTMLParser):
    def __init__(self, base):
        super().__init__(convert_charrefs=True)
        self.base=base; self.candidates=[]
    def handle_starttag(self,tag,attributes):
        a=dict(attributes)
        values=[]
        if tag in ('video','audio','source'):
            values=[(a.get(k),'Direct media') for k in ('src','data-src','data-video')]
        elif tag in ('iframe','embed','object'):
            values=[(a.get(k),'Embedded player') for k in ('src','data-src','data')]
        elif tag=='meta' and (a.get('property') or a.get('name') or '').lower() in ('og:video','og:video:url','og:video:secure_url','og:audio','og:audio:secure_url','twitter:player','twitter:player:stream'):
            v=a.get('content')
            values=[(v,'Embedded player' if v and supported_embed(urljoin(self.base,v)) else 'Direct media')]
        elif tag=='a' and a.get('href') and media_url(urljoin(self.base,a['href'])):
            values=[(a['href'],'Direct media')]
        for v,kind in values:
            c=make_candidate(v,self.base,kind,'Static HTML')
            if c:self.candidates.append(c)

def from_html(html,base):
    p=MediaParser(base); p.feed(html); return dedupe(p.candidates)

def is_protected(message):
    return any(s in str(message).lower() for s in PROTECTED)

def static_scan(url):
    request=urllib.request.Request(url,headers={'User-Agent':'UniversalMediaDownloader/3.0'})
    with urllib.request.urlopen(request,timeout=12) as res:
        content_type=res.headers.get_content_type()
        if content_type not in ('text/html','application/xhtml+xml'):
            return []
        return from_html(res.read(2_000_000).decode(res.headers.get_content_charset() or 'utf-8',errors='replace'),res.geturl())

def browser_scan(url,report=lambda s:None):
    from playwright.sync_api import sync_playwright
    candidates=[]; restrictions=[]
    with sync_playwright() as p:
        browser=None
        for channel in BROWSER_CHANNELS:
            try:
                browser=p.chromium.launch(channel=channel,headless=True,timeout=10000)
                break
            except Exception:
                continue
        if browser is None:
            raise RuntimeError('Browser scan requires Microsoft Edge or Google Chrome installed.')
        try:
            context=browser.new_context(accept_downloads=False)
            page=context.new_page()
            # Detect EME use in the main page. Do not inspect cross-origin player internals.
            page.add_init_script("""window.__umdEncrypted=false;
              document.addEventListener('encrypted',()=>{window.__umdEncrypted=true},true);""")
            def response_seen(response):
                try:
                    if response.request.frame != page.main_frame: return
                    ct=response.headers.get('content-type','').split(';')[0].lower()
                    u=response.url
                    is_media=ct.startswith(('video/','audio/')) or ct in ('application/vnd.apple.mpegurl','application/x-mpegurl','application/dash+xml') or media_url(u)
                    if not is_media:return
                    if response.status in (401,403):
                        restrictions.append('Media access restricted'); return
                    if response.status not in (200,206) or not public_candidate(u):return
                    if urlsplit(u).path.lower().endswith(('.m4s','.ts','.key')):return
                    candidates.append(Candidate(u,'Direct media','Browser network'))
                except Exception:
                    pass
            page.on('response',response_seen)
            report('Rendering page in a fresh browser…')
            nav=page.goto(url,wait_until='domcontentloaded',timeout=20000)
            if nav and nav.status in (401,403):return [],'Page access restricted'
            # Allow sites to render embeds. No auto-clicks, sign-in or replay of browser requests.
            page.wait_for_timeout(6000)
            if page.evaluate('Boolean(window.__umdEncrypted)'):
                return [],'Encrypted media detected; browser discovery stopped.'
            if restrictions:
                return [],restrictions[0]
            text=page.locator('body').inner_text(timeout=3000)
            if 'because of its privacy settings' in text.lower():
                return [],'Player privacy restriction'
            dom=from_html(page.content(),page.url)
            dom=[replace(c,origin='Browser DOM') for c in dom]
            return dedupe(dom+candidates), ''
        finally:
            browser.close()

def probe(candidate,bin_path,flags=0):
    """Confirm independently, with no browser session or spoofed headers."""
    a=[str(bin_path/'yt-dlp.exe'),'--ignore-config','--no-playlist','--skip-download','--dump-single-json','--encoding','utf-8','--socket-timeout','8','--retries','0','--extractor-retries','0','--js-runtimes','deno:'+str(bin_path/'deno.exe'),'--',candidate.url]
    try:
        r=subprocess.run(a,capture_output=True,encoding='utf-8',errors='replace',timeout=22,creationflags=flags)
        if r.returncode:
            msg=r.stderr or r.stdout
            state='Restricted' if is_protected(msg) else 'Unsupported' if 'unsupported url' in msg.lower() else 'Unavailable'
            return replace(candidate,state=state)
        d=json.loads(r.stdout)
        formats=[x for x in d.get('formats',[]) if not x.get('has_drm')]
        if d.get('has_drm'):return replace(candidate,state='Restricted')
        if not formats and not d.get('url') and d.get('_type') not in ('playlist','multi_video'):
            return replace(candidate,state='Unavailable')
        heights=sorted({x['height'] for x in formats if isinstance(x.get('height'),int)},reverse=True)
        return replace(candidate,state='Available',title=str(d.get('title') or platform_for(candidate.url)),duration=str(d.get('duration_string') or d.get('duration') or '—'),quality=', '.join(str(h)+'p' for h in heights) or 'Not reported')
    except (OSError,ValueError,subprocess.TimeoutExpired):
        return replace(candidate,state='Unavailable')

def discover(url,mode,bin_path,flags=0,report=lambda s:None):
    if not valid_url(url): raise ValueError('Enter an HTTP(S) URL.')
    if mode not in MODES: raise ValueError('Unknown discovery method.')
    results=[]; tried=set(); note=''
    def verify(items):
        for c in dedupe(items):
            if c.url in tried or len(tried)>=9:continue
            tried.add(c.url)
            report('Checking '+c.origin+' candidate…')
            results.append(probe(c,bin_path,flags))
    # Always check source access first, even for explicitly requested fallback modes.
    verify([Candidate(url,'Page','yt-dlp')])
    if results[0].state=='Restricted':
        return results,'Source access is restricted; no fallback attempted.'
    if mode=='yt-dlp only' or (mode=='Automatic' and results[0].state=='Available'):
        return results,'Native scan complete.'
    if mode in ('Automatic','Static HTML'):
        report('Scanning static HTML…')
        try:verify(static_scan(url))
        except Exception as e:
            if is_protected(e):return results,'Page access is restricted.'
            note='Static HTML scan unavailable.'
        if mode=='Static HTML' or any(c.state=='Available' for c in results) or any(c.state=='Restricted' for c in results):
            return results,note or 'Static scan complete.'
    if mode in ('Automatic','Browser DOM / network'):
        try:
            items,note=browser_scan(url,report)
            if not note:verify(items)
        except Exception as e:
            note='Browser scan unavailable: '+str(e)[:180]
    return results,note or 'Scan complete. Only independently available sources can be selected.'
