import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog,messagebox
import subprocess, threading, queue, os, re, sys, time, pathlib, webbrowser, json, urllib.request, io
from PIL import Image
from tkinter import ttk
import dependencies as dep
import discovery, upgrade
from platforms import valid_url, platform_for, history_platform
from datetime import datetime
ctk.set_appearance_mode('System')
ctk.set_default_color_theme('blue')
q=queue.Queue()
if '--self-test' in sys.argv:
    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        assert pw.chromium.name == 'chromium'
    sys.exit(0)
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
_running_mutex=upgrade.create_mutex()
root=ctk.CTk(); root.title('Universal Media Downloader | '+dep.VERSION); root.geometry('1100x850'); root.minsize(720,650)
try:root.iconbitmap(str(pathlib.Path(__file__).parent/'app.ico'))
except Exception:pass
prefs=dep.load(); ctk.set_appearance_mode(prefs.get('theme','System'))
header=ctk.CTkFrame(root,fg_color='transparent'); header.pack(fill='x',padx=24,pady=(18,0))
ctk.CTkLabel(header,text='▶  Universal Media Downloader',font=ctk.CTkFont(size=26,weight='bold')).pack(side='left')
ctk.CTkLabel(header,text='v'+dep.VERSION).pack(side='right')
tabs=ctk.CTkTabview(root); tabs.pack(fill='both',expand=True,padx=18,pady=12)
for t in ('Download','Smart Detection','History','Settings','System Diagnostics'):tabs.add(t)
f=ctk.CTkScrollableFrame(tabs.tab('Download')); f.pack(fill='both',expand=True); f.columnconfigure(1,weight=1)
def var(k,default):return tk.BooleanVar(value=prefs.get(k,default)) if isinstance(default,bool) else tk.StringVar(value=prefs.get(k,default))
playlist=var('playlist',False); subtitles=var('subtitles',False); notify=var('notify',False); desktop_notify=var('desktop_notify',True); language=var('language','English'); url=tk.StringVar(); name=tk.StringVar(); cut=var('cut',False); start=var('start','00:00:00'); end=var('end','00:01:00'); fmt=var('fmt','MP4'); best=var('best',True); quality=var('quality','1080p'); compat=var('compat',True); folder=var('folder',str(pathlib.Path.home()/'Downloads')); auto=var('auto',True); check=var('check',True); paste=var('paste',True); theme=var('theme','System')
variables={k:globals()[k] for k in ('cut','start','end','fmt','best','quality','compat','folder','auto','check','paste','theme','playlist','subtitles','notify','desktop_notify','language')}
def desktop_notification(result,title):
    try:
        from windows_toasts import WindowsToaster, Toast
        toaster=WindowsToaster('YouTubeDownloader.rpanayi')
        toast=Toast()
        toast.text_fields=['Universal Media Downloader', 'Download completed' if result=='Completed' else 'Download failed', title[:180]]
        toaster.show_toast(toast)
    except Exception as e:
        q.put(('line',f'Windows notification unavailable: {e}\n'))
def persist():dep.save({k:v.get() for k,v in variables.items()})
def entry(label,v,r):
    ctk.CTkLabel(f,text=label).grid(row=r,column=0,sticky='w',padx=8,pady=5); ctk.CTkEntry(f,textvariable=v).grid(row=r,column=1,sticky='ew',padx=8,pady=5)
entry('Media URL',url,0)
info=ctk.CTkFrame(f); info.grid(row=0,column=2,rowspan=10,sticky='nsew',padx=12,pady=5)
f.columnconfigure(2,weight=1)
platform_label=ctk.CTkLabel(info,text='Platform: —',font=ctk.CTkFont(weight='bold'),wraplength=260); platform_label.pack(padx=10,pady=(10,0))
thumb=ctk.CTkLabel(info,text='Media preview',width=240,height=135); thumb.pack(padx=10,pady=10)
meta=ctk.CTkLabel(info,text='Load media details',wraplength=260,justify='left'); meta.pack(padx=10,pady=8)
ctk.CTkButton(info,text='Load preview',command=lambda:load_preview()).pack(pady=5)
ctk.CTkButton(info,text='Smart detection',command=lambda:tabs.set('Smart Detection')).pack(pady=5)
ctk.CTkCheckBox(info,text='Download playlist / collection',variable=playlist).pack(anchor='w',padx=10,pady=8)
ctk.CTkCheckBox(info,text='Download subtitles (EL / EN, if available)',variable=subtitles).pack(anchor='w',padx=10,pady=8)
queue_label=ctk.CTkLabel(info,text='Queue: 0'); queue_label.pack(pady=5)
ctk.CTkButton(info,text='Add to queue',command=lambda:enqueue()).pack(pady=5)
ctk.CTkButton(info,text='Clear queue',command=lambda:clear_queue()).pack(pady=5)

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
preview=ctk.CTkTextbox(f,height=75,wrap='word'); preview.grid(row=10,columnspan=3,sticky='ew',padx=8,pady=5)
buttons=ctk.CTkFrame(f,fg_color='transparent'); buttons.grid(row=11,columnspan=3,sticky='ew',padx=8,pady=5)
progress=ctk.CTkProgressBar(f); progress.grid(row=12,columnspan=3,sticky='ew',padx=8,pady=8); progress.set(0)
status=ctk.CTkLabel(f,text='Ready'); status.grid(row=13,columnspan=2,sticky='w',padx=8)
log=ctk.CTkTextbox(f,height=180,wrap='word'); log.grid(row=14,columnspan=3,sticky='ew',padx=8,pady=5)
def seconds(s):
    if not re.fullmatch(r'\d{1,3}:[0-5]\d:[0-5]\d',s): raise ValueError('Use HH:MM:SS for both times.')
    h,m,s=map(int,s.split(':')); return h*3600+m*60+s

def command(validate=False):
    ext=fmt.get().lower(); audio=ext in ('mp3','wav','m4a'); cap='' if best.get() or audio else '[height<='+quality.get().rstrip('p')+']'
    a=[str(dep.BIN/'yt-dlp.exe'),'--ffmpeg-location',str(dep.BIN),'--js-runtimes','deno:'+str(dep.BIN/'deno.exe'),'--ignore-config','--newline','--progress','--progress-template','download:PROGRESS|%(progress._percent_str)s|%(progress._speed_str)s|%(progress._eta_str)s','--yes-playlist' if playlist.get() else '--no-playlist','--encoding','utf-8','--print','after_move:FILE|%(filepath)s','--no-simulate','-P',folder.get()]
    if audio:
        a+=['-f','ba/b','-x','--audio-format',ext,'--audio-quality','0' if best.get() or ext=='wav' else quality.get()]
    else:
        if ext=='mp4' and compat.get():
            selector=(f'bv[vcodec~="^(avc1|h264)"]{cap}+ba[acodec~="^(mp4a|aac)"]/b[vcodec~="^(avc1|h264)"][acodec~="^(mp4a|aac)"]{cap}')
        elif ext=='webm': selector=f'bv[ext=webm]{cap}+ba[ext=webm]/b[ext=webm]{cap}/bv*{cap}+ba/b{cap}'
        else: selector=f'bv*{cap}+ba/b{cap}'
        a+=['-f',selector]
        if ext=='webm':
            a+=['--merge-output-format','webm/mkv','--recode-video','webm']
        else:
            a+=['--merge-output-format',ext,'--remux-video',ext]
    if subtitles.get() and not audio:a+=['--write-subs','--write-auto-subs','--sub-langs','el,en','--convert-subs','srt']
    if cut.get():
        if validate and seconds(end.get())<=seconds(start.get()): raise ValueError('End must be after start.')
        a+=['--download-sections','*'+start.get()+'-'+end.get(),'--force-keyframes-at-cuts']
        if not audio and ext in ('mp4','mkv'): a+=['--downloader-args','ffmpeg_o:-crf 16 -preset slow']
    if name.get().strip():
        n=name.get().strip()
        if validate and re.search(r'[<>:"/\\|?*]',n): raise ValueError('Invalid file name.')
        a+=['-o',n.replace('%','%%')+(' - %(autonumber)03d - %(id)s' if playlist.get() else '')+'.%(ext)s']
    if validate:
        if not valid_url(url.get()): raise ValueError('Enter a valid HTTP or HTTPS media URL.')
        if not folder.get().strip(): raise ValueError('Choose a save folder.')
    return a+['--',url.get().strip() or 'MEDIA_URL']

last_preview_url = None
def refresh(*_):
    global last_preview_url
    u=url.get().strip()
    key=(u,playlist.get())
    if key!=last_preview_url:
        last_preview_url=key
        platform_label.configure(text='Platform: '+(platform_for(u) or '—'))
        hint='Load media details'
        if platform_for(u) in ('SoundCloud','Bandcamp','Mixcloud'):hint+='\nAudio source: select MP3, M4A or WAV.'
        elif platform_for(u)=='Direct media':hint+='\nIf codecs are unknown, disable maximum compatibility.'
        meta.configure(text=hint)
        thumb.configure(image=None,text='Media preview')
    section.grid() if cut.get() else section.grid_remove()
    audio=fmt.get() in ('MP3','WAV','M4A'); vals=['320K','256K','192K','128K'] if audio else ['4320p','2160p','1440p','1080p','720p','480p','360p']
    qc.configure(values=vals)
    if quality.get() not in vals:quality.set(vals[0] if audio else '1080p')
    qr.grid_remove() if best.get() or fmt.get()=='WAV' else qr.grid()
    cc.configure(state='normal' if fmt.get()=='MP4' else 'disabled')
    preview.delete('1.0','end'); preview.insert('1.0',subprocess.list2cmdline(command()))
busy=False; proc=None; cancelled=threading.Event(); history=dep.read_json('history.json',[]); current={}; update_asset=None
pending=[]
scan_mode=var('scan_mode','Automatic')
if scan_mode.get() not in discovery.MODES:scan_mode.set('Automatic')
variables['scan_mode']=scan_mode
scan_results=[]
scan_tab=tabs.tab('Smart Detection')
ctk.CTkLabel(scan_tab,text='Find media on a webpage',font=ctk.CTkFont(size=22,weight='bold')).pack(anchor='w',padx=18,pady=(18,6))
ctk.CTkEntry(scan_tab,textvariable=url,placeholder_text='https://example.com/video').pack(fill='x',padx=18,pady=8)
scan_controls=ctk.CTkFrame(scan_tab); scan_controls.pack(fill='x',padx=18,pady=8)
ctk.CTkOptionMenu(scan_controls,variable=scan_mode,values=list(discovery.MODES),command=lambda _:persist()).pack(side='left',padx=8,pady=8)
scan_btn=ctk.CTkButton(scan_controls,text='Scan website',command=lambda:start_scan()); scan_btn.pack(side='left',padx=8)
scan_status=ctk.CTkLabel(scan_tab,text='Select a method and scan a page.',wraplength=730,justify='left'); scan_status.pack(anchor='w',padx=18,pady=8)
scan_table=ttk.Treeview(scan_tab,columns=('title','source','quality','duration','state'),show='headings',selectmode='browse')
for col,width in [('title',225),('source',150),('quality',150),('duration',75),('state',100)]:
    scan_table.heading(col,text=col.title()); scan_table.column(col,width=width,minwidth=60)
scan_table.pack(fill='both',expand=True,padx=18,pady=8)
def render_scan(items,note):
    scan_results[:]=items
    scan_table.delete(*scan_table.get_children())
    for i,c in enumerate(items):
        scan_table.insert('','end',iid=str(i),values=(c.title or platform_for(c.url) or c.kind,c.origin,c.quality or '—',c.duration or '—',c.state))
    available=sum(c.state=='Available' for c in items)
    scan_status.configure(text=f'{available} independently available source(s). {note}')
    use_btn.configure(state='disabled')
def select_scan(*_):
    selection=scan_table.selection()
    use_btn.configure(state='normal' if not busy and selection and scan_results[int(selection[0])].state=='Available' else 'disabled')
def use_source():
    selection=scan_table.selection()
    if busy or not selection:return
    c=scan_results[int(selection[0])]
    if c.state!='Available':return
    url.set(c.url); tabs.set('Download')
    status.configure(text='Source selected. Review quality and start download.')
use_btn=ctk.CTkButton(scan_tab,text='Use selected source',command=use_source,state='disabled'); use_btn.pack(anchor='e',padx=18,pady=10)
scan_table.bind('<<TreeviewSelect>>',select_scan)
def start_scan():
    if busy:return
    u=url.get().strip()
    if not valid_url(u):messagebox.showerror('Smart Detection','Enter a valid HTTP(S) URL.'); return
    if not (dep.BIN/'yt-dlp.exe').exists():messagebox.showerror('Smart Detection','Repair dependencies first.'); return
    mode=scan_mode.get(); persist(); render_scan([],'Scanning…'); set_busy(True)
    def work():
        try:
            items,note=discovery.discover(u,mode,dep.BIN,dep.FLAGS,lambda msg:q.put(('scan_progress',msg)))
            q.put(('scan_done',(items,note)))
        except Exception as e:q.put(('scan_done',([],str(e))))
    threading.Thread(target=work,daemon=True).start()

search=tk.StringVar()
ctk.CTkEntry(tabs.tab('History'),textvariable=search,placeholder_text='Search history').pack(fill='x',padx=12,pady=8)
hist=ttk.Treeview(tabs.tab('History'),columns=('date','title','platform','format','result'),show='headings',selectmode='browse')
for col,w in [('date',150),('title',300),('platform',130),('format',65),('result',100)]:hist.heading(col,text=col.title()); hist.column(col,width=w)
hist.pack(fill='both',expand=True,padx=12,pady=8)
def show_history(*_):
    hist.delete(*hist.get_children())
    for i in reversed(range(len(history))):
        h=history[i]
        if search.get().casefold() in (str(h)+' '+history_platform(h)).casefold():hist.insert('', 'end',iid=str(i),values=(h.get('date',''),h.get('title') or h.get('url',''),history_platform(h),h.get('format',''),h.get('result','')))
def selected():return history[int(hist.selection()[0])] if hist.selection() else None
def open_history():
    h=selected()
    if h:
        p=h.get('file') or h.get('folder')
        if p and os.path.exists(p):os.startfile(p)
        else:messagebox.showerror('History','File not found')
def retry():
    h=selected()
    if h and not busy:
        for k,v in h.get('options',{}).items():
            if k in ('cut','start','end','fmt','best','quality','compat','folder','playlist','subtitles'):variables[k].set(v)
        url.set(h['url']); fmt.set(h['format']); folder.set(h['folder']); name.set(h.get('name','')); tabs.set('Download'); download()
def clear_history():
    if messagebox.askyesno('History','Clear download history?'):
        history.clear(); dep.write_json('history.json',history); show_history()
hr=ctk.CTkFrame(tabs.tab('History')); hr.pack(pady=8)
for label,fn in [('Open file / folder',open_history),('Retry',retry),('Clear history',clear_history)]:ctk.CTkButton(hr,text=label,command=fn).pack(side='left',padx=5)
search.trace_add('write',show_history)
def load_preview():
    u=url.get().strip()
    if not valid_url(u):
        messagebox.showerror('Preview','Enter a valid HTTP or HTTPS media URL.'); return
    meta.configure(text='Loading…'); thumb.configure(image=None,text='Media preview')
    want_playlist=playlist.get()
    def work():
        try:
            r=subprocess.run([str(dep.BIN/'yt-dlp.exe'),'--ignore-config','--js-runtimes','deno:'+str(dep.BIN/'deno.exe'),'--yes-playlist' if want_playlist else '--no-playlist','--flat-playlist' if want_playlist else '--no-flat-playlist','--skip-download','--dump-single-json','--encoding','utf-8','--',u],capture_output=True,encoding='utf-8',errors='replace',creationflags=dep.FLAGS,timeout=90,check=True)
            d=json.loads(r.stdout); im=None
            if valid_url(d.get('thumbnail')):
                try:
                    with urllib.request.urlopen(d['thumbnail'],timeout=10) as res:im=Image.open(io.BytesIO(res.read(5000000))).convert('RGB'); im.thumbnail((260,150))
                except Exception:pass
            q.put(('preview',(u,want_playlist,d,im)))
        except Exception as e:q.put(('preview_error',(u,want_playlist,str(e))))
    threading.Thread(target=work,daemon=True).start()
def enqueue():
    try:a=command(True)
    except Exception as e:messagebox.showerror('Queue',str(e));return
    pending.append((a,snapshot())); queue_label.configure(text=f'Queue: {len(pending)}')
    if not busy:next_job()
def clear_queue():pending.clear(); queue_label.configure(text='Queue: 0')
def next_job():
    if pending and not busy:
        a,h=pending.pop(0); queue_label.configure(text=f'Queue: {len(pending)}'); download((a,h))
def snapshot():return {'date':datetime.now().isoformat(timespec='seconds'),'url':url.get(),'platform':platform_for(url.get()),'format':fmt.get(),'folder':folder.get(),'name':name.get(),'options':{k:v.get() for k,v in variables.items()}}
def set_busy(v):
    global busy
    busy=v; scan_btn.configure(state='disabled' if v else 'normal'); select_scan(); go.configure(state='disabled' if v else 'normal'); repair_btn.configure(state='disabled' if v else 'normal'); update_btn.configure(state='normal' if not v and update_asset else 'disabled')
def download(job=None):
    global current
    if busy:return
    try:
        a,h=job if job else (command(True),snapshot())
        if any(not (dep.BIN/(n+'.exe')).is_file() for n in ('yt-dlp','ffmpeg','ffprobe','deno')):raise ValueError('Missing dependencies. Open System Diagnostics and repair.')
        pathlib.Path(h['folder']).mkdir(parents=True,exist_ok=True); persist()
    except Exception as e:messagebox.showerror('Download',str(e)); return
    current=h; cancelled.clear(); set_busy(True); cancel_btn.configure(state='normal'); progress.set(0); status.configure(text='Starting…'); log.delete('1.0','end')
    def work():
        global proc
        try:
            proc=subprocess.Popen(a,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',creationflags=dep.FLAGS,env={**os.environ,'PYTHONIOENCODING':'utf-8','PYTHONUTF8':'1'})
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
for text,v in [('Automatically update yt-dlp',auto),('Check for application updates at startup',check),('Automatically paste Media URL from clipboard',paste),('Play completion sound',notify),('Show Windows desktop notifications',desktop_notify)]:ctk.CTkCheckBox(settings,text=text,variable=v,command=persist).pack(anchor='w',padx=24,pady=14)
ctk.CTkButton(settings,text='Supported websites (yt-dlp)',command=lambda:webbrowser.open('https://github.com/yt-dlp/yt-dlp/blob/master/supportedsites.md')).pack(anchor='w',padx=24,pady=10)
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
    if pending:messagebox.showinfo('Update','Finish or clear the download queue before updating.'); return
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
            if v.startswith('FILE|'):
                current['file']=v.strip()[5:]; current['title']=pathlib.Path(current['file']).stem
            elif v.startswith('PROGRESS|'):
                parts=v.strip().split('|'); m=re.search(r'[\d.]+',parts[1]);
                if m:progress.set(min(1,float(m.group())/100))
                status.configure(text=' | '.join(parts[1:]))
            else:log.insert('end',v); log.see('end')
        elif k=='download_done':
            current['result']=v; history.append(current.copy()); dep.write_json('history.json',history[-500:]); show_history(); set_busy(False); cancel_btn.configure(state='disabled'); status.configure(text=v)
            if v=='Completed':progress.set(1)
            elif v=='Failed':
                status.configure(text='Failed — see logs. For unsupported sites, try Smart Detection.')
                log.grid()
            if notify.get():root.bell()
            if desktop_notify.get() and v in ('Completed','Failed'):
                title = str(current.get('title') or current.get('file') or current.get('url') or 'Media download')
                threading.Thread(target=desktop_notification,args=(v,title),daemon=True).start()
            root.after(100,next_job)
        elif k=='scan_progress':scan_status.configure(text=v)
        elif k=='scan_done':
            set_busy(False); render_scan(*v); root.after(100,next_job)
        elif k=='maintenance_progress':
            s,p=v; status.configure(text=s)
            if p is not None:progress.set(p)
        elif k=='maintenance_done':set_busy(False); diagnostics(); status.configure(text='Ready'); root.after(100,next_job)
        elif k=='preview':
            u,want_playlist,d,im=v
            if u==url.get().strip() and want_playlist==playlist.get():
                heights=sorted({x['height'] for x in d.get('formats',[]) if isinstance(x.get('height'),int)},reverse=True)
                extractor=d.get('extractor_key') or d.get('extractor') or 'Unknown'
                platform_label.configure(text='Platform: '+(platform_for(u) or 'Unknown')+' | '+extractor)
                detail=str(d.get('title') or 'Untitled media')
                if d.get('_type') in ('playlist','multi_video'):
                    detail+='\nItems: '+str(d.get('playlist_count') or len(d.get('entries') or []))
                else:
                    detail+='\nDuration: '+str(d.get('duration_string') or d.get('duration') or 'Unknown')
                    detail+='\nResolutions: '+(', '.join(str(x)+'p' for x in heights) if heights else 'Not reported / audio only')
                meta.configure(text=detail)
                if im:thumb.configure(image=ctk.CTkImage(im,size=im.size),text='')
        elif k=='preview_error':
            if v[0]==url.get().strip() and v[1]==playlist.get():meta.configure(text='Preview unavailable: '+v[2][:160])
        elif k=='update':update_asset=v; log.insert('end','New version available in System Diagnostics.\n')
        elif k=='install':
            try:
                persist(); upgrade.launch_installer(v,dep.FLAGS)
            except Exception as e:
                set_busy(False); messagebox.showerror('Update',str(e)); continue
            root.destroy(); return
    root.after(100,poll)
last_clip=None
def clipboard():
    global last_clip
    try:
        s=root.clipboard_get().strip()
        if paste.get() and not busy and s!=last_clip and valid_url(s):
            url.set(s)
        if not busy:last_clip=s
    except tk.TclError:pass
    root.after(1200,clipboard)
def close():
    if busy:messagebox.showinfo('Busy','Cancel the download or wait for maintenance to finish.'); return
    persist(); root.destroy()
root.protocol('WM_DELETE_WINDOW',close)
for v in (url,cut,start,end,fmt,best,quality,compat,folder,name,playlist,subtitles):v.trace_add('write',refresh)
def toggle_advanced():
    if preview.winfo_manager():preview.grid_remove(); log.grid_remove()
    else:preview.grid(); log.grid()
ctk.CTkButton(info,text='Show / hide advanced logs',command=toggle_advanced).pack(pady=8)
refresh(); show_history(); diagnostics(); root.after(100,poll); root.after(200,maintain); root.after(500,clipboard); root.mainloop()
