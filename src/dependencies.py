import os, sys, pathlib, tempfile, subprocess, urllib.request, zipfile, shutil, json
VERSION='1.0.0'
REPO='rpanayi/YouTubeDownloader'
BASE=pathlib.Path(sys.executable if getattr(sys,'frozen',False) else __file__).resolve().parent
BIN=BASE/'bin'
DATA=pathlib.Path(os.environ.get('LOCALAPPDATA',str(pathlib.Path.home())))/'YouTubeDownloader'
DATA.mkdir(parents=True,exist_ok=True)
FLAGS=getattr(subprocess,'CREATE_NO_WINDOW',0)
URLS={'yt-dlp':'https://github.com/yt-dlp/yt-dlp/releases/latest/download/yt-dlp.exe','ffmpeg':'https://github.com/GyanD/codexffmpeg/releases/latest/download/ffmpeg-release-essentials.zip','deno':'https://github.com/denoland/deno/releases/latest/download/deno-x86_64-pc-windows-msvc.zip'}
def fetch(url,path):
    with urllib.request.urlopen(urllib.request.Request(url,headers={'User-Agent':'YouTubeDownloader'}),timeout=90) as r, open(path,'wb') as f: shutil.copyfileobj(r,f)
def repair():
    BIN.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=BIN) as tmp:
        t=pathlib.Path(tmp)
        for key,names in [('yt-dlp',['yt-dlp.exe']),('ffmpeg',['ffmpeg.exe','ffprobe.exe']),('deno',['deno.exe'])]:
            if all((BIN/n).is_file() for n in names): continue
            p=t/(key+'.download'); fetch(URLS[key],p)
            if key=='yt-dlp': os.replace(p,BIN/names[0]); continue
            with zipfile.ZipFile(p) as z:
                for n in names:
                    member=next(x for x in z.namelist() if x.rsplit('/',1)[-1]==n)
                    with z.open(member) as r,open(t/n,'wb') as f: shutil.copyfileobj(r,f)
                    os.replace(t/n,BIN/n)
def update_ytdlp():
    subprocess.run([str(BIN/'yt-dlp.exe'),'-U'],check=True,creationflags=FLAGS,timeout=120)
def latest():
    with urllib.request.urlopen(urllib.request.Request('https://api.github.com/repos/'+REPO+'/releases/latest',headers={'User-Agent':'YouTubeDownloader'}),timeout=15) as r: return json.load(r)['tag_name']
def load():
    try:return json.loads((DATA/'settings.json').read_text(encoding='utf-8'))
    except (OSError,ValueError):return {}
def save(d):
    p=DATA/'settings.tmp'; p.write_text(json.dumps(d),encoding='utf-8'); os.replace(p,DATA/'settings.json')
if __name__=='__main__': repair()
