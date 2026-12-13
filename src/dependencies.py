import os, sys, pathlib, tempfile, subprocess, urllib.request, zipfile, shutil, json
VERSION='1.2.1'
REPO='rpanayi/YouTubeDownloader'
BASE=pathlib.Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
BIN=BASE/'bin'
DATA=pathlib.Path(os.environ.get('LOCALAPPDATA',str(pathlib.Path.home())))/'YouTubeDownloader'
DATA.mkdir(parents=True,exist_ok=True)
FLAGS=getattr(subprocess,'CREATE_NO_WINDOW',0)
URLS={'yt-dlp':'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe','ffmpeg':'https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip','deno':'https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip'}
def fetch(url,path,report=lambda s,p:None):
    try:
        with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'YouTubeDownloader'}),timeout=90) as r, open(path,'wb') as f:
            total=int(r.headers.get('Content-Length') or 0); n=0
            while True:
                chunk=r.read(262144)
                if not chunk:break
                f.write(chunk); n+=len(chunk)
                report(f'Downloading {n/1e6:.1f} MB'+(f' / {total/1e6:.1f} MB' if total else ''),n/total if total else None)
    except Exception as e: raise RuntimeError(f'{url}: {e}') from e
def repair(report=lambda s,p:None):
    BIN.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BIN) as tmp:
        t=pathlib.Path(tmp)
        for key,names in [('yt-dlp',['yt-dlp.exe']),('ffmpeg',['ffmpeg.exe','ffprobe.exe']),('deno',['deno.exe'])]:
            if all((BIN/n).is_file() for n in names): continue
            report('Preparing '+key,0)
            p=t/(key+'.download'); fetch(URLS[key],p,lambda s,v:report(key+': '+s,v))
            if key=='yt-dlp': os.replace(p,BIN/names[0]); continue
            report('Extracting '+key,None)
            with zipfile.ZipFile(p) as z:
                for n in names:
                    member=next(x for x in z.namelist() if x.rsplit('/',1)[-1]==n)
                    with z.open(member) as r,open(t/n,'wb') as f: shutil.copyfileobj(r,f)
                    os.replace(t/n,BIN/n)
    report('Dependencies ready',1)
def update_ytdlp():
    subprocess.run([str(BIN/'yt-dlp.exe'),'-U'],check=True,creationflags=FLAGS,timeout=120)
def release():
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/'+REPO+'/releases/latest',headers={'User-Agent':'YouTubeDownloader'}),timeout=15) as r:return json.load(r)
def latest():return release()['tag_name']
def read_json(name,default):
    try:return json.loads((DATA/name).read_text(encoding='utf-8'))
    except (OSError,ValueError):return default
def write_json(name,d):
    p=DATA/(name+'.tmp'); p.write_text(json.dumps(d,ensure_ascii=False),encoding='utf-8'); os.replace(p,DATA/name)
def load():return read_json('settings.json',{})
def save(d):write_json('settings.json',d)
