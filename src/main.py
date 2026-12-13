import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog,messagebox
import subprocess, threading, queue, os, re, sys, time, pathlib, webbrowser
import dependencies as dep
from datetime import datetime
ctk.set_appearance_mode('System')
ctk.set_default_color_theme('blue')
q=queue.Queue()
if '--repair' in sys.argv:
    w=ctk.CTk(); w.title('Installing dependencies'); w.geometry('520x170'); w.protocol('WM_DELETE_WINDOW',lambda:None)
    label=ctk.CTkLabel(w,text='Preparing dependencies…'); label.pack(pady=20)
    bar=ctk.CTkProgressBar(w,width=450); bar.pack(pady=10); bar.set(0)
    def work():
        try:dep.repair(lambda s,p:q.put((s,p))); q.put(('done',1))
        except Exception as e:q.put(('error',str(e)))
    def poll():
        while not q.empty():
            s,p=q.get()
            if s=='done':w.destroy(); return
            if s=='error':messagebox.showerror('Dependency installation failed',p); w.destroy(); sys.exit(1)
            label.configure(text=s); bar.stop(); bar.configure(mode='determinate' if p is not None else 'indeterminate')
            if p is None:bar.start()
            else:bar.set(p)
        w.after(100,poll)
    threading.Thread(target=work,daemon=True).start(); w.after(100,poll); w.mainloop(); sys.exit(0)
root=ctk.CTk(); root.title('YouTube Downloader | '+dep.VERSION); root.geometry('920x850'); root.minsize(720,650)
try:root.iconbitmap(str(pathlib.Path(__file__).parent/'app.ico'))
except Exception:pass
prefs=dep.load(); ctk.set_appearance_mode(prefs.get('theme','System'))
header=ctk.CTkFrame(root,fg_color='transparent'); header.pack(fill='x',padx=24,pady=(18,0))
ctk.CTkLabel(header,text='▶  YouTube Downloader',font=ctk.CTkFont(size=26,weight='bold')).pack(side='left')
ctk.CTkLabel(header,text='v'+dep.VERSION).pack(side='right')
tabs=ctk.CTkTabview(root); tabs.pack(fill='both',expand=True,padx=18,pady=12)
for t in ('Download','History','Settings','System Diagnostics'):tabs.add(t)
f=ctk.CTkScrollableFrame(tabs.tab('Download')); f.pack(fill='both',expand=True); f.columnconfigure(1,weight=1)
def var(k,default):return tk.BooleanVar(value=prefs.get(k,default)) if isinstance(default,bool) else tk.StringVar(value=prefs.get(k,default))
url=tk.StringVar(); name=tk.StringVar(); cut=var('cut',False); start=var('start','00:00:00'); end=var('end','00:01:00'); fmt=var('fmt','MP4'); best=var('best',True); quality=var('quality','1080p'); compat=var('compat',True); folder=var('folder',str(pathlib.Path.home()/'Downloads')); auto=var('auto',True); check=var('check',True); paste=var('paste',True); theme=var('theme','System')
variables={k:globals()[k] for k in ('cut','start','end','fmt','best','quality','compat','folder','auto','check','paste','theme')}
def persist():dep.save({k:v.get() for k,v in variables.items()})
def entry(label,v,r):
    ctk.CTkLabel(f,text=label).grid(row=r,column=0,sticky='w',padx=8,pady=5); ctk.CTkEntry(f,textvariable=v).grid(row=r,column=1,sticky='ew',padx=8,pady=5)
entry('YouTube URL',url,0)
ctk.CTkCheckBox(f,text='Download a section only',variable=cut).grid(row=1,columnspan=2,sticky='w',padx=8,pady=6)
section=ctk.CTkFrame(f); section.grid(row=2,columnspan=2,sticky='ew',padx=8)
for i,(label,v) in enumerate([('Start (HH:MM:SS)',start),('End (HH:MM:SS)',end)]):
    ctk.CTkLabel(section,text=label).grid(row=0,column=i*2,padx=6,pady=5); ctk.CTkEntry(section,textvariable=v,width=100).grid(row=0,column=i*2+1)
ctk.CTkLabel(f,text='Format').grid(row=3,column=0,sticky='w',padx=8); ctk.CTkComboBox(f,variable=fmt,values=['MP4','MKV','WebM','MP3','WAV','M4A'],state='readonly').grid(row=3,column=1,sticky='ew',padx=8)
ctk.CTkCheckBox(f,text='Maximum available quality',variable=best).grid(row=4,columnspan=2,sticky='w',padx=8,pady=6)
qr=ctk.CTkFrame(f,fg_color='transparent'); qr.grid(row=5,columnspan=2,sticky='ew',padx=8); ctk.CTkLabel(qr,text='Quality').pack(side='left'); qc=ctk.CTkComboBox(qr,variable=quality,state='readonly'); qc.pack(side='left',padx=12)
cc=ctk.CTkCheckBox(f,text='Maximum compatibility (H.264 / AAC, MP4)',variable=compat); cc.grid(row=6,columnspan=2,sticky='w',padx=8,pady=6)
entry('Save folder',folder,7); ctk.CTkButton(f,text='Browse',command=lambda:folder.set(filedialog.askdirectory() or folder.get())).grid(row=8,column=1,sticky='e',padx=8)
entry('File name (optional)',name,9)
preview=ctk.CTkTextbox(f,height=75,wrap='word'); preview.grid(row=10,columnspan=2,sticky='ew',padx=8,pady=5)
buttons=ctk.CTkFrame(f,fg_color='transparent'); buttons.grid(row=11,columnspan=2,sticky='ew',padx=8,pady=5)
progress=ctk.CTkProgressBar(f); progress.grid(row=12,columnspan=2,sticky='ew',padx=8,pady=8); progress.set(0)
status=ctk.CTkLabel(f,text='Ready'); status.grid(row=13,columnspan=2,sticky='w',padx=8)
log=ctk.CTkTextbox(f,height=180,wrap='word'); log.grid(row=14,columnspan=2,sticky='ew',padx=8,pady=5)
def seconds(s):
    if not re.fullmatch(r'\d{1,3}:[0-5]\d:[0-5]\d',s): raise ValueError('Use HH:MM:SS for both times.')
    h,m,s=map(int,s.split(':')); return h*3600+m*60+s

def command(validate=False):
    ext=fmt.get().lower(); audio=ext in ('mp3','wav','m4a'); cap='' if best.get() or audio else '[height<='+quality.get().rstrip('p')+']'
    a=[str(dep.BIN/'yt-dlp.exe'),'--ffmpeg-location',str(dep.BIN),'--js-runtimes','deno:'+str(dep.BIN/'deno.exe'),'--newline','--progress','--progress-template','download:PROGRESS|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s','--no-playlist','-P',folder.get()]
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
    audio=fmt.get() in ('MP3','WAV','M4A'); vals=['320K','256K','192K','128K'] if audio else ['4320p','2160p','1440p','1080p','720p','480p','360p']
    qc.configure(values=vals)
    if quality.get() not in vals:quality.set(vals[0] if audio else '1080p')
    qr.grid_remove() if best.get() or fmt.get()=='WAV' else qr.grid()
    cc.configure(state='normal' if fmt.get()=='MP4' else 'disabled')
    preview.delete('1.0','end'); preview.insert('1.0',subprocess.list2cmdline(command()))
busy=False; proc=None; cancelled=threading.Event(); history=dep.read_json('history.json',[]); current={}; update_asset=None
hist=ctk.CTkTextbox(tabs.tab('History')); hist.pack(fill='both',expand=True,padx=12,pady=12)
def show_history():
    hist.configure(state='normal'); hist.delete('1.0','end')
    for h in reversed(history):hist.insert('end',f"{h['date']} | {h['result']} | {h['format']}\n{h['url']}\n{h['folder']}\n\n")
    hist.configure(state='disabled')
def clear_history():
    if messagebox.askyesno('History','Clear download history?'):
        history.clear(); dep.write_json('history.json',history); show_history()
ctk.CTkButton(tabs.tab('History'),text='Clear history',command=clear_history).pack(pady=8)
def set_busy(v):
    global busy
    busy=v; go.configure(state='disabled' if v else 'normal'); repair_btn.configure(state='disabled' if v else 'normal'); update_btn.configure(state='normal' if not v and update_asset else 'disabled')
def download():
    global current
    if busy:return
    try:
        a=command(True)
        if any(not (dep.BIN/(n+'.exe')).is_file() for n in ('yt-dlp','ffmpeg','ffprobe','deno')):raise ValueError('Missing dependencies. Open System Diagnostics and repair.')
        pathlib.Path(folder.get()).mkdir(parents=True,exist_ok=True); persist()
    except Exception as e:messagebox.showerror('Download',str(e)); return
    current={'date':datetime.now().isoformat(timespec='seconds'),'url':url.get(),'format':fmt.get(),'folder':folder.get()}; cancelled.clear(); set_busy(True); cancel_btn.configure(state='normal'); progress.set(0); status.configure(text='Starting…'); log.delete('1.0','end')
    def work():
        global proc
        try:
            proc=subprocess.Popen(a,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=dep.FLAGS,env={**os.environ,'PYTHONIOENCODING':'utf-8'})
            if cancelled.is_set():kill_tree(proc)
            for line in proc.stdout:q.put(('line',line))
            code=proc.wait(); q.put(('download_done','Cancelled' if cancelled.is_set() else 'Completed' if code==0 else 'Failed'))
        except Exception as e:q.put(('line',str(e)+'\n')); q.put(('download_done','Failed'))
        finally:proc=None
    threading.Thread(target=work,daemon=True).start()
def kill_tree(p):
    if p and p.poll() is None:subprocess.run(['taskkill','/PID',str(p.pid),'/T','/F'],creationflags=dep.FLAGS,capture_output=True)
def cancel():
    cancelled.set(); cancel_btn.configure(state='disabled'); threading.Thread(target=lambda:kill_tree(proc),daemon=True).start()
go=ctk.CTkButton(buttons,text='Download',command=download); go.pack(side='left',padx=4)
cancel_btn=ctk.CTkButton(buttons,text='Cancel',command=cancel,state='disabled',fg_color='#a33c3c'); cancel_btn.pack(side='left',padx=4)
def copy():root.clipboard_clear(); root.clipboard_append(preview.get('1.0','end-1c'))
ctk.CTkButton(buttons,text='Copy command',command=copy).pack(side='left',padx=4)
ctk.CTkButton(buttons,text='Open folder',command=lambda:os.startfile(folder.get()) if os.path.isdir(folder.get()) else messagebox.showerror('Folder','Folder not found')).pack(side='right',padx=4)
settings=tabs.tab('Settings')
for text,v in [('Automatically update yt-dlp',auto),('Check for application updates at startup',check),('Automatically paste YouTube URL from clipboard',paste)]:ctk.CTkCheckBox(settings,text=text,variable=v,command=persist).pack(anchor='w',padx=24,pady=14)
ctk.CTkLabel(settings,text='Appearance').pack(anchor='w',padx=24)
ctk.CTkOptionMenu(settings,variable=theme,values=['System','Light','Dark'],command=lambda v:(ctk.set_appearance_mode(v),persist())).pack(anchor='w',padx=24,pady=10)
diag=tabs.tab('System Diagnostics'); diag_text=ctk.CTkTextbox(diag,height=240); diag_text.pack(fill='x',padx=12,pady=12)
def diagnostics():
    diag_text.delete('1.0','end'); diag_text.insert('end',f'Application version: {dep.VERSION}\nInstallation: {dep.BASE}\n\n')
    for n in ('yt-dlp','ffmpeg','ffprobe','deno'):
        p=dep.BIN/(n+'.exe'); diag_text.insert('end',f'{n}: '+('Installed' if p.is_file() else 'Missing')+'\n')
def maintain(force=False):
    if busy:return
    set_busy(True); status.configure(text='Checking dependencies…'); do_auto=auto.get() or force; do_check=check.get() or force
    def work():
        try:
            dep.repair(lambda s,p:q.put(('maintenance_progress',(s,p))))
            if do_auto:dep.update_ytdlp(); q.put(('line','yt-dlp update check completed.\n'))
        except Exception as e:q.put(('line','Maintenance: '+str(e)+'\n'))
        if do_check:
            try:
                r=dep.release(); tag=r['tag_name']; newer=tuple(map(int,tag.lstrip('v').split('.')))>tuple(map(int,dep.VERSION.split('.')))
                if newer:q.put(('update',next(a['browser_download_url'] for a in r['assets'] if a['name']=='YouTubeDownloader_Setup.exe')))
                else:q.put(('line','Application is up to date.\n'))
            except Exception as e:q.put(('line','Update check: '+str(e)+'\n'))
        q.put(('maintenance_done',None))
    threading.Thread(target=work,daemon=True).start()
repair_btn=ctk.CTkButton(diag,text='Repair / check updates',command=lambda:maintain(True)); repair_btn.pack(pady=8)
def install_update():
    if busy or not update_asset:return
    if not messagebox.askyesno('Update','Download update and close the application to install it?'):return
    set_busy(True)
    def work():
        try:
            p=dep.DATA/'YouTubeDownloader_Setup.exe'; dep.fetch(update_asset,p,lambda s,v:q.put(('maintenance_progress',(s,v)))); q.put(('install',p))
        except Exception as e:q.put(('line',str(e)+'\n')); q.put(('maintenance_done',None))
    threading.Thread(target=work,daemon=True).start()
update_btn=ctk.CTkButton(diag,text='Install available update',command=install_update,state='disabled'); update_btn.pack(pady=8)
def poll():
    global update_asset
    while not q.empty():
        k,v=q.get()
        if k=='line':
            if v.startswith('PROGRESS|'):
                parts=v.strip().split('|'); m=re.search(r'[\d.]+',parts[1]);
                if m:progress.set(min(1,float(m.group())/100))
                status.configure(text=' | '.join(parts[1:]))
            else:log.insert('end',v); log.see('end')
        elif k=='download_done':
            current['result']=v; history.append(current.copy()); dep.write_json('history.json',history[-500:]); show_history(); set_busy(False); cancel_btn.configure(state='disabled'); status.configure(text=v)
            if v=='Completed':progress.set(1)
        elif k=='maintenance_progress':
            s,p=v; status.configure(text=s)
            if p is not None:progress.set(p)
        elif k=='maintenance_done':set_busy(False); diagnostics(); status.configure(text='Ready')
        elif k=='update':update_asset=v; log.insert('end','New version available in System Diagnostics.\n')
        elif k=='install':
            persist(); subprocess.Popen(['powershell.exe','-NoProfile','-NonInteractive','-Command',f"Wait-Process -Id {os.getpid()} -ErrorAction SilentlyContinue; Start-Process -FilePath '{str(v).replace(chr(39),chr(39)*2)}'"],creationflags=dep.FLAGS); root.destroy(); return
    root.after(100,poll)
last_clip=None
def clipboard():
    global last_clip
    try:
        s=root.clipboard_get().strip()
        if paste.get() and not busy and s!=last_clip and re.match(r'^https?://(?:[\w-]+\.)?(?:youtube\.com|youtu\.be)/',s,re.I):url.set(s)
        last_clip=s
    except tk.TclError:pass
    root.after(1200,clipboard)
def close():
    if busy:messagebox.showinfo('Busy','Cancel the download or wait for maintenance to finish.'); return
    persist(); root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
for v in (url,cut,start,end,fmt,best,quality,compat,folder,name):v.trace_add('write',refresh)
refresh(); show_history(); diagnostics(); root.after(100,poll); root.after(200,maintain); root.after(500,clipboard); root.mainloop()
