import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import subprocess, threading, queue, shutil, os, re, sys, time, webbrowser
import dependencies as dep
if "--repair" in sys.argv:
    try: dep.repair()
    except Exception: sys.exit(1)
    sys.exit(0)
os.environ["PATH"]=str(dep.BIN)+os.pathsep+os.environ.get("PATH","")
from pathlib import Path

root=tk.Tk(); root.title('YouTube Downloader'); root.geometry('780x760'); root.minsize(650,650)
root.columnconfigure(0,weight=1); root.rowconfigure(1,weight=1)
f=ttk.Frame(root,padding=18); f.grid(sticky='nsew'); f.columnconfigure(1,weight=1)
url=tk.StringVar(); cut=tk.BooleanVar(); start=tk.StringVar(value='00:00:00'); end=tk.StringVar(value='00:01:00'); fmt=tk.StringVar(value='MP4'); best=tk.BooleanVar(value=True); quality=tk.StringVar(value='1080p'); compat=tk.BooleanVar(value=True); folder=tk.StringVar(value=str(Path.home()/'Downloads')); name=tk.StringVar(); q=queue.Queue(); running=False

def entry(label,var,row):
    ttk.Label(f,text=label).grid(row=row,column=0,sticky='w',pady=5); ttk.Entry(f,textvariable=var).grid(row=row,column=1,sticky='ew',pady=5)
entry('YouTube URL',url,0)
ttk.Checkbutton(f,text='Download a section only',variable=cut).grid(row=1,columnspan=2,sticky='w')
section=ttk.Frame(f); section.grid(row=2,columnspan=2,sticky='ew',pady=5)
for i,(label,var) in enumerate([('Start (HH:MM:SS)',start),('End (HH:MM:SS)',end)]):
    ttk.Label(section,text=label).grid(row=0,column=i*2,padx=4); ttk.Entry(section,textvariable=var,width=12).grid(row=0,column=i*2+1)
ttk.Label(f,text='Format').grid(row=3,column=0,sticky='w'); ttk.Combobox(f,textvariable=fmt,values=['MP4','MKV','WebM','MP3','WAV'],state='readonly').grid(row=3,column=1,sticky='ew')
ttk.Checkbutton(f,text='Maximum available quality',variable=best).grid(row=4,columnspan=2,sticky='w',pady=5)
qr=ttk.Frame(f); qr.grid(row=5,columnspan=2,sticky='ew'); ttk.Label(qr,text='Quality').pack(side='left'); qc=ttk.Combobox(qr,textvariable=quality,state='readonly'); qc.pack(side='left',padx=12)
cc=ttk.Checkbutton(f,text='PowerPoint compatibility (H.264 / AAC, MP4)',variable=compat); cc.grid(row=6,columnspan=2,sticky='w',pady=5)
entry('Save folder',folder,7); ttk.Button(f,text='Browse',command=lambda: folder.set(filedialog.askdirectory() or folder.get())).grid(row=8,column=1,sticky='e')
entry('File name (optional)',name,9)
ttk.Label(f,text='Generated command').grid(row=10,columnspan=2,sticky='w'); preview=tk.Text(f,height=5,wrap='word'); preview.grid(row=11,columnspan=2,sticky='ew')
buttons=ttk.Frame(f); buttons.grid(row=12,columnspan=2,sticky='ew',pady=8)
log=tk.Text(root,height=12,wrap='word'); log.grid(row=1,column=0,sticky='nsew',padx=18,pady=(0,18))

def seconds(s):
    if not re.fullmatch(r'\d{1,3}:[0-5]\d:[0-5]\d',s): raise ValueError('Use HH:MM:SS for both times.')
    h,m,s=map(int,s.split(':')); return h*3600+m*60+s

def command(validate=False):
    ext=fmt.get().lower(); audio=ext in ('mp3','wav'); cap='' if best.get() or audio else '[height<='+quality.get().rstrip('p')+']'
    a=[str(dep.BIN/'yt-dlp.exe'),'--ffmpeg-location',str(dep.BIN),'--js-runtimes','deno:'+str(dep.BIN/'deno.exe'),'--newline','--no-playlist','-P',folder.get()]
    if audio:
        a+=['-f','ba/b','-x','--audio-format',ext,'--audio-quality','0' if best.get() or ext=='wav' else quality.get()]
    else:
        if ext=='mp4' and compat.get(): selector=f'bv[vcodec^=avc1]{cap}+ba[ext=m4a]/b[vcodec^=avc1][ext=mp4]{cap}'
        elif ext=='webm': selector=f'bv[ext=webm]{cap}+ba[ext=webm]/b[ext=webm]{cap}'
        else: selector=f'bv*{cap}+ba/b{cap}'
        a+=['-f',selector,'--merge-output-format',ext,'--remux-video',ext]
    if cut.get():
        if validate and seconds(end.get())<=seconds(start.get()): raise ValueError('End must be after start.')
        a+=['--download-sections','*'+start.get()+'-'+end.get(),'--force-keyframes-at-cuts']
        if not audio and ext in ('mp4','mkv'): a+=['--downloader-args','ffmpeg_o:-crf 16 -preset slow']
    if name.get().strip():
        n=name.get().strip()
        if validate and re.search(r'[<>:"/\\|?*]',n): raise ValueError('Invalid file name.')
        a+=['-o',n.replace('%','%%')+'.%(ext)s']
    if validate:
        if not re.match(r'^https?://(?:[\w-]+\.)?(?:youtube\.com|youtu\.be)/',url.get().strip(),re.I): raise ValueError('Enter a valid YouTube URL.')
        if not folder.get().strip(): raise ValueError('Choose a save folder.')
    return a+['--',url.get().strip() or 'YOUTUBE_URL']

def refresh(*_):
    section.grid() if cut.get() else section.grid_remove()
    audio=fmt.get() in ('MP3','WAV'); vals=['320K','256K','192K','128K'] if audio else ['2160p','1440p','1080p','720p','480p','360p']
    qc.configure(values=vals)
    if quality.get() not in vals: quality.set(vals[0] if audio else '1080p')
    if best.get() or fmt.get()=='WAV': qr.grid_remove()
    else: qr.grid()
    cc.configure(state='normal' if fmt.get()=='MP4' else 'disabled')
    preview.delete('1.0','end'); preview.insert('1.0',subprocess.list2cmdline(command()))

def download():
    global running
    if running:return
    try:
        a=command(True)
        for tool in ('yt-dlp','ffmpeg','ffprobe','deno'):
            if not (dep.BIN/(tool+'.exe')).is_file(): raise ValueError(tool+' missing. Use Repair installation.')
        Path(folder.get()).mkdir(parents=True,exist_ok=True)
    except (ValueError,OSError) as e: messagebox.showerror('Error',str(e)); return
    running=True; go.configure(state='disabled'); log.delete('1.0','end')
    def worker():
        try:
            env=os.environ.copy(); env['PYTHONIOENCODING']='utf-8'
            p=subprocess.Popen(a,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env=env,creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
            for line in p.stdout:q.put(line)
            q.put(('done',p.wait()))
        except Exception as e:q.put(str(e)+'\n'); q.put(('done',1))
    threading.Thread(target=worker,daemon=True).start()

def poll():
    global running, maintenance
    while not q.empty():
        item=q.get()
        if isinstance(item,tuple) and item[0]=='update':
            if messagebox.askyesno('Update available',item[1]+' available. Open release page?'): webbrowser.open('https://github.com/'+dep.REPO+'/releases/latest')
        elif isinstance(item,tuple) and item[0]=='maintenance':
            maintenance=False; go.configure(state='normal')
        elif isinstance(item,tuple):
            running=False; go.configure(state='normal'); log.insert('end','\nCompleted successfully.\n' if item[1]==0 else '\nDownload failed. See log above.\n')
        else: log.insert('end',item)
        log.see('end')
    root.after(100,poll)

def copy():root.clipboard_clear(); root.clipboard_append(preview.get('1.0','end-1c'))
go=ttk.Button(buttons,text='Download',command=download); go.pack(side='left'); ttk.Button(buttons,text='Copy command',command=copy).pack(side='left',padx=8); ttk.Button(buttons,text='Open folder',command=lambda: os.startfile(folder.get()) if os.path.isdir(folder.get()) else messagebox.showerror('Error','Folder does not exist.')).pack(side='right')
for v in (url,cut,start,end,fmt,best,quality,compat,folder,name):v.trace_add('write',refresh)
prefs=dep.load()
variables={'cut':cut,'start':start,'end':end,'fmt':fmt,'best':best,'quality':quality,'compat':compat,'folder':folder}
for k,v in variables.items():
    if k in prefs: v.set(prefs[k])
auto=tk.BooleanVar(value=prefs.get('auto',True)); check=tk.BooleanVar(value=prefs.get('check',True))
maintenance=False
def persist():
    dep.save({**{k:v.get() for k,v in variables.items()},'auto':auto.get(),'check':check.get()})
def close():
    if running or maintenance: messagebox.showinfo('Busy','Wait for the current operation.'); return
    persist(); root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
def maintain(force=False):
    global maintenance
    if running or maintenance:return
    maintenance=True; go.configure(state='disabled'); persist()
    do_update=auto.get() or force; do_check=check.get() or force
    def work():
        try:
            dep.repair(); q.put('Dependencies ready.\n')
            if do_update: dep.update_ytdlp(); q.put('yt-dlp update check completed.\n')
        except Exception as e:q.put('Maintenance: '+str(e)+'\n')
        if do_check:
            try:
                tag=dep.latest()
                if tuple(map(int,tag.lstrip('v').split('.')))>tuple(map(int,dep.VERSION.split('.'))): q.put(('update',tag))
            except Exception as e:q.put('Release check: '+str(e)+'\n')
        q.put(('maintenance',0))
    threading.Thread(target=work,daemon=True).start()
menu=tk.Menu(root); settings=tk.Menu(menu,tearoff=False); menu.add_cascade(label='Settings',menu=settings)
settings.add_checkbutton(label='Automatically update yt-dlp',variable=auto,command=persist)
settings.add_checkbutton(label='Check for app updates',variable=check,command=persist)
settings.add_command(label='Repair installation / check updates',command=lambda:maintain(True)); root.config(menu=menu)
refresh(); poll(); root.after(100,maintain); root.mainloop()
