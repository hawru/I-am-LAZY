"""One-time targeted patch. Keep your edited app.py and engine.py."""
from pathlib import Path
import ast, re, shutil, os, tempfile
from datetime import datetime
from checkpoint_jobs import atomic_json
ROOT=Path(__file__).resolve().parent
MARK='# LAZY_RECOVERY_V1'

def once(s,a,b):
    if s.count(a)!=1: raise ValueError('Cannot uniquely match: '+a[:150])
    return s.replace(a,b,1)

def patch_engine(s):
    if MARK in s: return s
    # Keep original device handling, CUDA DLL setup and optional Bisaya inference.
    a=s.index("    log('Analyzing audio energy and reaction cues...')",s.index('def process('))
    b=s.index("\nif __name__",a)
    s=s[:a]+'''    # LAZY_RECOVERY_V1
    from checkpoint_jobs import pipeline
    return pipeline(video=video,output=output,count=count,length=length,model=model,
        language=language,translate=translate,layout=layout,height=height,ratio=ratio,
        style=style,offset=offset,precise=precise,font_size=font_size,caption_x=caption_x,
        caption_y=caption_y,infer=infer,audio_profile=audio_profile,extract_audio=extract_audio,
        select_clips=select_clips,make_srt=make_srt,render=render,log=log)
''' + s[b:]
    # Lazy model resolution: a fully analyzed job can render without loading an AI model.
    a=s.index('    bisaya = language',s.index('def process(')) if '    bisaya = language' in s else s.index('    model_path=resolve_model(model,cache',s.index('def process('))
    b=s.index("    chosen=",a)
    block=s[a:b]
    if 'BisayaRecognizer' in block:
        prefix="    bisaya = language == 'ceb'\n    if bisaya:\n        from bisaya_engine import prepare, BisayaRecognizer\n"
        body="        if bisaya:\n            log('Bisaya mode uses a dedicated speech model instead of the standard Whisper size selection.')\n            return prepare(cache or ROOT/'models',offline,translate,log)\n        return resolve_model(model,cache or ROOT/'models',offline,log)\n"
    else:
        if block.strip()!="model_path=resolve_model(model,cache or ROOT/'models',offline,log)": raise ValueError('Unknown model resolution block')
        prefix=''; body="        return resolve_model(model,cache or ROOT/'models',offline,log)\n"
    s=s[:a]+prefix+'    model_path=None\n    def prepare_path():\n'+body+s[b:]
    s=once(s,'        nonlocal wm,chosen\n        try:', '        nonlocal wm,chosen,model_path\n        if model_path is None: model_path=prepare_path()\n        try:')
    return s


def patch_app(s):
    if MARK in s: return s
    s=once(s,'from engine import ffmpeg, output_size','from engine import ffmpeg, output_size\n# LAZY_RECOVERY_V1\nimport checkpoint_jobs as recovery')
    anchor="status=ctk.CTkLabel(p,text='Ready • local engine'"
    pos=s.index(anchor)
    s=s[:pos]+'''recovery_row=ctk.CTkFrame(p,fg_color='transparent');recovery_row.pack(fill='x',pady=(0,6))
pause_btn=ctk.CTkButton(recovery_row,text='Pause & save',state='disabled',fg_color='#454545',command=lambda:pause_job());pause_btn.pack(side='left',fill='x',expand=True,padx=(0,4))
resume_btn=ctk.CTkButton(recovery_row,text='Resume saved job',fg_color='#454545',command=lambda:choose_recovery());resume_btn.pack(side='left',fill='x',expand=True,padx=4)
reexport_btn=ctk.CTkButton(recovery_row,text='Re-export captions',fg_color='#454545',command=lambda:choose_recovery(True));reexport_btn.pack(side='left',fill='x',expand=True,padx=(4,0))
''' +s[pos:]
    s=once(s,'def start(download=False):\n    global proc,cancelled,dest,active_download', 'def start(download=False, saved_dir=None, reexport=False):\n    global proc,cancelled,dest,active_download,pause_path')
    a=s.index('        if not download and not Path(V[',s.index('def start(')); b=s.index('        save();cancelled=False;active_download=download',a)
    original=s[a:b]
    s=s[:a]+'''        if saved_dir is not None:
            if reexport:
                font_size,caption_x,caption_y=caption_numbers()
                offset=float(V['offset'].get())
                if not -10<=offset<=10: raise ValueError('Caption offset must be between -10 and 10 seconds.')
                dest=Path(V['out'].get()).resolve()/datetime.now().strftime('clips_%Y%m%d_%H%M%S_%f')
                tail=recovery.clone_for_captions(saved_dir,dest,{'--style':V['style'].get(),'--offset':offset,'--font-size':font_size,'--caption-x':caption_x,'--caption-y':caption_y})
            else:
                dest=Path(saved_dir).resolve();tail=recovery.load_job(dest)
            args=[sys.executable,'-u',str(ROOT/'engine.py'),*tail]
            V['video'].set(tail[0])
        else:
'''+''.join('    '+line if line.strip() else line for line in original.splitlines(keepends=True))+'''            if not download:
                dest=dest.resolve(); args[3:]=recovery.record_job(dest,args[3:])
'''+s[b:]
    s=once(s,"        kwargs={'creationflags'", "        pause_path=None if download else recovery.pause_file(dest)\n        if pause_path is not None: env['LAZY_PAUSE_FILE']=str(pause_path)\n        else: env.pop('LAZY_PAUSE_FILE',None)\n        kwargs={'creationflags'")
    s=once(s,"    def read():\n        for line in child.stdout", "    pause_btn.configure(state='disabled' if download else 'normal');resume_btn.configure(state='disabled');reexport_btn.configure(state='disabled')\n    def read():\n        for line in child.stdout")
    s=once(s,'def cancel():','''pause_path=None

def choose_recovery(reexport=False):
    if proc is not None:return
    latest=recovery.latest_job(V['out'].get())
    base=Path(V['out'].get())
    folder=filedialog.askdirectory(title='Select a saved clips folder (contains resume-job.json)',initialdir=str(latest or (base if base.is_dir() else ROOT)),mustexist=True)
    if folder:start(saved_dir=folder,reexport=reexport)

def pause_job():
    if proc is None or proc.poll() is not None or pause_path is None:return
    try:
        recovery.request_pause(pause_path)
        pause_btn.configure(state='disabled')
        status.configure(text='Pausing at the next safe checkpoint…')
        log('Pause requested. The current step will finish and be saved.')
    except OSError as e:messagebox.showerror('Cannot pause',str(e))

def cancel():''')
    s=once(s,"cancelled=True;cancel_btn.configure(state='disabled');", "cancelled=True;pause_btn.configure(state='disabled');cancel_btn.configure(state='disabled');")
    if 'monitor.finish(msg, cancelled)' in s:
        s=once(s,'monitor.finish(msg, cancelled)', 'monitor.finish(msg, cancelled or msg==recovery.PAUSED)')
        extra="                if msg==recovery.PAUSED and not cancelled:\n                    monitor.state.stage='Paused — checkpoint saved';monitor._draw()\n"
    elif "progress.set(1 if msg==0 and not cancelled else 0)" in s:
        extra=''
    else: raise ValueError('Unknown progress monitor integration')
    anchor='                if dest and dest.exists():'
    s=once(s,anchor,'''                pause_btn.configure(state='disabled');resume_btn.configure(state='normal');reexport_btn.configure(state='normal')
                if pause_path is not None:
                    try:pause_path.unlink(missing_ok=True)
                    except OSError:pass
'''+extra+anchor)
    s=once(s,"status.configure(text='Cancelled • completed clips kept' if cancelled else 'Finished' if msg==0 else 'Processing failed • see log above')", "status.configure(text='Cancelled • saved checkpoints kept' if cancelled else 'Paused • checkpoint saved' if msg==recovery.PAUSED else 'Finished' if msg==0 else 'Processing failed • saved checkpoints kept')")
    s=once(s,'if not cancelled and msg!=0:messagebox.showerror', 'if not cancelled and msg not in (0,recovery.PAUSED):messagebox.showerror')
    s=once(s,"root.protocol('WM_DELETE_WINDOW',close);show('Studio');root.after(100,poll);root.mainloop()", "root.protocol('WM_DELETE_WINDOW',close);show('Studio');root.after(100,poll)\nif recovery.latest_job(V['out'].get()):status.configure(text='Saved job found • click Resume saved job to continue.')\nroot.mainloop()")
    return s


def main():
    files=[ROOT/'app.py',ROOT/'engine.py']; old=[p.read_text(encoding='utf-8-sig') for p in files]
    new=[patch_app(old[0]),patch_engine(old[1])]
    for p,s in zip(files,new):compile(s,str(p),'exec')
    if old==new:print('Recovery already installed.');return
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    backups=[]
    for p in files:
        b=p.with_name(p.name+'.before-recovery-'+stamp);shutil.copy2(p,b);backups.append(b)
    try:
        for p,s in zip(files,new):
            t=p.with_name(p.name+'.recovery-tmp');t.write_text(s,encoding='utf-8');os.replace(t,p)
    except Exception:
        for p,b in zip(files,backups):shutil.copy2(b,p)
        raise
    print('Recovery installed. Backups:',*(p.name for p in backups))

if __name__=='__main__':
    try:main()
    except Exception as e:raise SystemExit('Update stopped: '+str(e))
