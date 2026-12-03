"""I am LAZY desktop interface. Processing runs in a separate cancellable process."""
import customtkinter as ctk
import tkinter as tk
from tkinter import filedialog,messagebox
from pathlib import Path
from datetime import datetime
import subprocess, sys, os, json, queue, threading, signal, shutil, webbrowser, io
from PIL import Image, ImageTk, ImageSequence
from engine import ffmpeg, output_size
# LAZY_RECOVERY_V1
import checkpoint_jobs as recovery
from model_picker import model_picker

ROOT=Path(__file__).resolve().parent
PREF=ROOT/'preferences.json'
YELLOW='#FACC15'; DARK='#171717'; PANEL='#252525'; MUTED='#a3a3a3'
ctk.set_appearance_mode('dark'); ctk.set_default_color_theme('dark-blue')
LANG={'Auto detect':None,'Korean':'ko','English':'en','Japanese':'ja','Chinese':'zh','Filipino':'tl'}
DEVICE={'Auto (GPU if available)':'auto','CPU':'cpu','NVIDIA GPU (CUDA)':'cuda'}
DEFAULT={'video':'','out':str(ROOT/'output'),'cache':str(ROOT/'models'),'model':'small','local_model':'','language':'Auto detect','device':'Auto (GPU if available)','count':'3','length':'30','ratio':'9:16','layout':'Fit entire frame','resolution':'720p / 1280 long edge','style':'Yellow','offset':'0.0','font_size':'48','caption_x':'0.5','caption_y':'0.85','translate':True,'offline':False,'precise':True,'fallback':True}
try: saved=json.loads(PREF.read_text(encoding='utf-8'))
except Exception: saved={}
if not isinstance(saved,dict): saved={}
root=ctk.CTk();root.title('I am LAZY. | v0.4 Beta');root.geometry('1060x800');root.minsize(760,600);root.configure(fg_color=DARK)
try:
    root.iconbitmap(str(ROOT / "assets" / "icon.ico"))
except Exception as e:
    print("Icon could not be loaded:", e)
V={k:(tk.BooleanVar if isinstance(v,bool) else tk.StringVar)(value=saved.get(k,v)) for k,v in DEFAULT.items()}
V['video'].set('')

def save():
    try: PREF.write_text(json.dumps({k:v.get() for k,v in V.items() if k!='video'},indent=2),encoding='utf-8')
    except OSError: pass

def open_path(path):
    try:
        if os.name=='nt': os.startfile(str(path))
        elif sys.platform=='darwin': subprocess.Popen(['open',str(path)])
        else: subprocess.Popen(['xdg-open',str(path)])
    except Exception as e: messagebox.showerror('Could not open',str(e))

def choose_file():
    s=filedialog.askopenfilename(filetypes=[('Videos','*.mp4 *.mov *.mkv *.webm *.avi'),('All files','*.*')]);
    if s: V['video'].set(s)

def choose_dir(key):
    s=filedialog.askdirectory();
    if s: V[key].set(s);save()

root.grid_columnconfigure(1,weight=1);root.grid_rowconfigure(0,weight=1)
nav=ctk.CTkFrame(root,width=190,corner_radius=0,fg_color='#202020');nav.grid(row=0,column=0,sticky='ns');nav.grid_propagate(False)

logo_label = tk.Label(nav, bg='#202020', bd=0, highlightthickness=0)
logo_label.pack(pady=(18,0), padx=10)

try:
    with Image.open(ROOT / 'assets' / 'logo-sleep.gif') as gif:
        logo_frames = []
        for frame in ImageSequence.Iterator(gif):
            frame = frame.convert('RGBA')
            frame = frame.resize((160, 90))   # adjust size if needed
            logo_frames.append(ImageTk.PhotoImage(frame))

    def animate_logo(i=0):
        logo_label.configure(image=logo_frames[i])
        logo_label.image = logo_frames[i]
        root.after(180, animate_logo, (i + 1) % len(logo_frames))

    animate_logo()

except Exception as e:
    logo_label.configure(text='I am LAZY.', fg=YELLOW)
    print('Logo GIF failed to load:', e)

ctk.CTkLabel(nav,text='AI-powered content machine made with Python, powered by open-source Github repositories',text_color=MUTED,font=ctk.CTkFont(size=11),wraplength=165,justify='center').pack(pady=(0,28))
main=ctk.CTkFrame(root,fg_color=DARK,corner_radius=0);main.grid(row=0,column=1,sticky='nsew',padx=18,pady=14);main.grid_columnconfigure(0,weight=1);main.grid_rowconfigure(1,weight=1)
# Lightweight, original pixel-art GIF. Tk's event loop advances frames without blocking.
header=ctk.CTkFrame(main,fg_color=DARK,height=42);header.grid(row=0,column=0,sticky='ew');header.grid_columnconfigure(0,weight=1)
cat_label=tk.Label(header,bg=DARK,bd=0,highlightthickness=0);cat_label.grid(row=0,column=1,sticky='e')
try:
    from cat_buddy import start_cat
    start_cat(root, cat_label, ROOT/'assets'/'pixel-cat.gif')
except Exception:
    cat_label.configure(text='=^..^=',fg=YELLOW)
pages={}; navbuttons={}
for name in ['Studio','My Clips','Captions','Settings']:
    page=ctk.CTkScrollableFrame(main,fg_color=DARK,corner_radius=0);page.grid(row=1,column=0,sticky='nsew');page.grid_remove();pages[name]=page
    navbuttons[name]=ctk.CTkButton(nav,text=name,anchor='w',fg_color='transparent',hover_color='#383838',height=42,command=lambda n=name:show(n));navbuttons[name].pack(fill='x',padx=12,pady=4)
footer=ctk.CTkFrame(nav,fg_color='transparent');footer.pack(side='bottom',fill='x',padx=12,pady=15)
ctk.CTkLabel(footer,text='v0.3 • Local processing\nNo paid AI APIs',text_color=MUTED,font=ctk.CTkFont(size=11)).pack(pady=(0,8))
ctk.CTkLabel(footer,text='For bugs and improvement opportunities, shoot me a DM @celopant',text_color=MUTED,wraplength=155,justify='left',anchor='w',font=ctk.CTkFont(size=12)).pack(fill='x',pady=(4,9))
ctk.CTkButton(footer,text='Instagram ↗',fg_color='#383838',hover_color='#4b4b4b',text_color=YELLOW,command=lambda:webbrowser.open('https://www.instagram.com/celophant/')).pack(fill='x')

def heading(page,title,sub):
    ctk.CTkLabel(page,text=title,font=ctk.CTkFont(size=27,weight='bold'),anchor='w').pack(fill='x',pady=(5,0))
    ctk.CTkLabel(page,text=sub,text_color=MUTED,anchor='w',wraplength=550,justify='left').pack(fill='x',pady=(0,15))
def panel(page):
    f=ctk.CTkFrame(page,fg_color=PANEL,corner_radius=12);f.pack(fill='x',pady=6);return f

def select(parent,row,col,label,key,options):
    f=ctk.CTkFrame(parent,fg_color='transparent');f.grid(row=row,column=col,padx=10,pady=9,sticky='ew');parent.grid_columnconfigure(col,weight=1)
    ctk.CTkLabel(f,text=label,text_color=MUTED,anchor='w').pack(fill='x');ctk.CTkOptionMenu(f,variable=V[key],values=options,fg_color='#353535',button_color='#454545',button_hover_color='#555555',command=lambda _:save()).pack(fill='x')
def check(parent,text,key):
    ctk.CTkCheckBox(parent,text=text,variable=V[key],fg_color=YELLOW,hover_color='#EAB308',checkmark_color=DARK,command=save).pack(anchor='w',padx=12,pady=8)
def pathrow(parent,label,key,action):
    ctk.CTkLabel(parent,text=label,text_color=MUTED,anchor='w').pack(fill='x',padx=12,pady=(8,2));f=ctk.CTkFrame(parent,fg_color='transparent');f.pack(fill='x',padx=12,pady=(0,10));ctk.CTkEntry(f,textvariable=V[key]).pack(side='left',fill='x',expand=True);ctk.CTkButton(f,text='Browse',width=85,command=action,fg_color='#404040').pack(side='right',padx=(8,0))

p=pages['Studio'];heading(p,'Funny.. Where?','Finds the Funny haha from long videos into short-form content — entirely on your computer!')
u=panel(p);ctk.CTkLabel(u,text='DROP YOUR VIDEO HERE',font=ctk.CTkFont(size=19,weight='bold'),text_color=YELLOW).pack(pady=(15,0));ctk.CTkLabel(u,text='MP4 · MOV · MKV · WEBM',text_color=MUTED).pack();pathrow(u,'Video file','video',choose_file)
try:
    from tkinterdnd2 import TkinterDnD,DND_FILES
    root.TkdndVersion=TkinterDnD._require(root)
    def drop(e):
        files=root.tk.splitlist(e.data)
        if files: V['video'].set(files[0])
    u.drop_target_register(DND_FILES);u.dnd_bind('<<Drop>>',drop)
except Exception: ctk.CTkLabel(u,text='Drag and drop unavailable; use Browse.',text_color=MUTED).pack(pady=4)
f=panel(p);select(f,0,0,'Source language','language',list(LANG));model_picker(f,0,1,V,save);select(f,1,0,'Number of clips','count',['1','3','5','10']);select(f,1,1,'Clip duration (seconds)','length',['15','30','45','60']);select(f,2,0,'Aspect ratio','ratio',['9:16','1:1','16:9']);select(f,2,1,'Framing','layout',['Fit entire frame','Center crop']);select(f,3,0,'Resolution','resolution',['720p / 1280 long edge','1080p / 1920 long edge']);select(f,3,1,'Processing device','device',list(DEVICE))
check(p,'Translate speech to English (unchecked: original language)','translate')
actions=ctk.CTkFrame(p,fg_color='transparent');actions.pack(fill='x',pady=7)
start_btn=ctk.CTkButton(actions,text='MAKE ME CONTENT RAHHH!!!',height=48,fg_color=YELLOW,hover_color='#EAB308',text_color=DARK,font=ctk.CTkFont(size=16,weight='bold'),command=lambda:start());start_btn.pack(side='left',fill='x',expand=True,padx=(0,8))
cancel_btn=ctk.CTkButton(actions,text='Cancel',height=48,fg_color='#454545',hover_color='#7f3030',state='disabled',command=lambda:cancel());cancel_btn.pack(side='right')
recovery_row=ctk.CTkFrame(p,fg_color='transparent');recovery_row.pack(fill='x',pady=(0,6))
pause_btn=ctk.CTkButton(recovery_row,text='Pause & save',state='disabled',fg_color='#454545',command=lambda:pause_job());pause_btn.pack(side='left',fill='x',expand=True,padx=(0,4))
resume_btn=ctk.CTkButton(recovery_row,text='Resume saved job',fg_color='#454545',command=lambda:choose_recovery());resume_btn.pack(side='left',fill='x',expand=True,padx=4)
reexport_btn=ctk.CTkButton(recovery_row,text='Re-export captions',fg_color='#454545',command=lambda:choose_recovery(True));reexport_btn.pack(side='left',fill='x',expand=True,padx=(4,0))
status=ctk.CTkLabel(p,text='Ready • local engine',anchor='w',text_color=MUTED);status.pack(fill='x')
from performance_monitor import PerformanceMonitor
monitor = PerformanceMonitor(main, accent=YELLOW)
logs=ctk.CTkTextbox(p,height=140,fg_color=PANEL);logs.pack(fill='x',pady=6);logs.configure(state='disabled')

p=pages['Captions'];heading(p,'Captions','Choose a style and correct timing before exporting.')
f=panel(p);select(f,0,0,'Caption style','style',['Yellow','White','Pink','Green'])
# A real frame can be loaded as the backdrop; the movable caption remains an editable overlay.
preview_panel=panel(p)
ctk.CTkLabel(preview_panel,text='Caption position & size',font=ctk.CTkFont(size=16,weight='bold'),anchor='w').pack(fill='x',padx=12,pady=(12,0))
ctk.CTkLabel(preview_panel,text='Drag the caption anywhere in the frame. Applies to all clips in the next export.',wraplength=500,justify='left',text_color=MUTED,anchor='w').pack(fill='x',padx=12,pady=(3,8))
size_row=ctk.CTkFrame(preview_panel,fg_color='transparent');size_row.pack(fill='x',padx=12,pady=4)
ctk.CTkLabel(size_row,text='Font size').pack(side='left')
size_value=ctk.CTkLabel(size_row,text='',width=55);size_value.pack(side='right')
size_slider=ctk.CTkSlider(size_row,from_=16,to=120,number_of_steps=104,progress_color=YELLOW,button_color=YELLOW,button_hover_color='#EAB308',command=lambda value:V['font_size'].set(str(round(value))));size_slider.pack(side='left',fill='x',expand=True,padx=12)
canvas=tk.Canvas(preview_panel,width=460,height=350,bg='#202020',highlightthickness=0,cursor='fleur');canvas.pack(fill='x',padx=12,pady=6)
preview_controls=ctk.CTkFrame(preview_panel,fg_color='transparent');preview_controls.pack(fill='x',padx=12,pady=(3,8))
preview_msg=ctk.CTkLabel(preview_panel,text='Sample preview • select a video in Studio to load a real frame.',text_color=MUTED,wraplength=500,justify='left',anchor='w');preview_msg.pack(fill='x',padx=12,pady=(0,10))
frame_image=None;frame_key=None;frame_photo=None;preview_rect=(0,0,1,1);drag=None;preview_request=0;preview_q=queue.Queue()
COLORS={'Yellow':YELLOW,'White':'#FFFFFF','Pink':'#F9A8D4','Green':'#85F554'}
def caption_numbers():
    try:
        size=max(16,min(120,float(V['font_size'].get()))); x=max(0,min(1,float(V['caption_x'].get()))); y=max(0,min(1,float(V['caption_y'].get())))
        return size,x,y
    except (ValueError,TypeError): return 48,.5,.85

def current_frame_key():return (V['video'].get(),V['ratio'].get(),V['layout'].get())

def draw_preview(*_):
    global frame_photo,preview_rect
    size,x,y=caption_numbers();size_value.configure(text=f'{size:.0f} px');size_slider.set(size)
    cw=max(1,canvas.winfo_width());ch=max(1,canvas.winfo_height());ow,oh=output_size(1280,V['ratio'].get())
    scale=min(max(1,cw-20)/ow,max(1,ch-16)/oh);w=max(1,round(ow*scale));h=max(1,round(oh*scale));l=(cw-w)/2;t=(ch-h)/2
    preview_rect=(l,t,w,h);canvas.delete('all');canvas.create_rectangle(l,t,l+w,t+h,fill='#121212',outline='#686868')
    if frame_image is not None and frame_key==current_frame_key():
        frame_photo=ImageTk.PhotoImage(frame_image.resize((w,h),Image.Resampling.LANCZOS));canvas.create_image(l,t,image=frame_photo,anchor='nw')
    else:
        canvas.create_text(l+w/2,t+h*.34,text='VIDEO PREVIEW',fill='#777777',font=('Arial',9,'bold'))
    # Caption anchor matches ASS center alignment. Font uses the same 1280px reference scale.
    px=max(1,round(size*scale));tx=l+x*w;ty=t+y*h;wrap=max(px*2,round(2*min(x,1-x)*w-36*scale));sample='WHAT JUST HAPPENED?!'
    for dx,dy in [(-1,0),(1,0),(0,-1),(0,1)]:
        canvas.create_text(tx+dx,ty+dy,text=sample,fill='black',font=('Arial',-px,'bold'),width=wrap,justify='center',tags='caption')
    canvas.create_text(tx,ty,text=sample,fill=COLORS.get(V['style'].get(),YELLOW),font=('Arial',-px,'bold'),width=wrap,justify='center',tags='caption')
    # A dotted rectangle indicates the draggable area; not included in exports.
    b=canvas.bbox('caption')
    if b:canvas.create_rectangle(b[0]-3,b[1]-3,b[2]+3,b[3]+3,outline='#aaaaaa',dash=(3,3),tags='caption')

def drag_start(e):
    global drag
    b=canvas.bbox('caption');l,t,w,h=preview_rect;_,x,y=caption_numbers()
    if b and b[0]-10<=e.x<=b[2]+10 and b[1]-10<=e.y<=b[3]+10:drag=(e.x-(l+x*w),e.y-(t+y*h))
    elif l<=e.x<=l+w and t<=e.y<=t+h:drag=(0,0);drag_move(e)


def drag_move(e):
    if drag is None:
        return

    l, t, w, h = preview_rect

    # Calculate caption position
    x = max(0, min(1, (e.x - drag[0] - l) / w))
    y = max(0, min(1, (e.y - drag[1] - t) / h))

    # Magnetic snapping distance in pixels
    SNAP_DISTANCE = 10

    # Hold Shift to temporarily disable snapping
    snapping = not bool(e.state & 0x0001)

    snap_x = snapping and abs(x - 0.5) * w <= SNAP_DISTANCE
    snap_y = snapping and abs(y - 0.5) * h <= SNAP_DISTANCE

    if snap_x:
        x = 0.5

    if snap_y:
        y = 0.5

    V['caption_x'].set(str(round(x, 4)))
    V['caption_y'].set(str(round(y, 4)))

    # Clear previous alignment guides
    canvas.delete('snap_guides')

    # Vertical center guideline
    if snap_x:
        canvas.create_line(
            l + w / 2, t,
            l + w / 2, t + h,
            fill='#00E5FF',
            width=1,
            dash=(5, 4),
            tags='snap_guides'
        )

    # Horizontal center guideline
    if snap_y:
        canvas.create_line(
            l, t + h / 2,
            l + w, t + h / 2,
            fill='#00E5FF',
            width=1,
            dash=(5, 4),
            tags='snap_guides'
        )

    # Keep guidelines behind the caption
    if snap_x or snap_y:
        canvas.tag_lower('snap_guides', 'caption')


def drag_end(e):
    global drag

    if drag is not None:
        save()

    drag = None
    canvas.delete('snap_guides')

def reset_position():
    V['caption_x'].set('0.5');V['caption_y'].set('0.85');save()

def load_frame():
    global preview_request
    key=current_frame_key();video,ratio,layout=key
    if not Path(video).is_file():preview_msg.configure(text='Choose a video in Studio first.');return
    preview_request+=1;request=preview_request;preview_msg.configure(text='Loading preview frame locally…');ow,oh=output_size(480,ratio)
    vf=(f'scale={ow}:{oh}:force_original_aspect_ratio=increase,crop={ow}:{oh}' if layout=='Center crop' else f'scale={ow}:{oh}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={ow}:{oh}:(ow-iw)/2:(oh-ih)/2:black')+',setsar=1'
    def work():
        try:
            kw={'creationflags':subprocess.CREATE_NO_WINDOW} if os.name=='nt' else {}
            result=subprocess.run([ffmpeg(),'-hide_banner','-loglevel','error','-i',video,'-map','0:v:0','-frames:v','1','-vf',vf,'-f','image2pipe','-vcodec','png','pipe:1'],capture_output=True,timeout=30,**kw)
            if result.returncode:raise RuntimeError(result.stderr.decode(errors='replace')[-200:])
            with Image.open(io.BytesIO(result.stdout)) as im:img=im.convert('RGB')
            preview_q.put((request,key,img,None))
        except Exception as exc:preview_q.put((request,key,None,str(exc)))
    threading.Thread(target=work,daemon=True).start()

def poll_preview():
    global frame_image,frame_key
    try:
        while True:
            request,key,img,error=preview_q.get_nowait()
            if request!=preview_request or key!=current_frame_key():continue
            frame_image=img;frame_key=key;preview_msg.configure(text='First video frame • drag the sample caption to position it.' if not error else 'Preview unavailable: '+error);draw_preview()
    except queue.Empty:pass
    root.after(150,poll_preview)

def invalidate_frame(*_):
    preview_msg.configure(text='Load the selected video frame to preview your current framing.');draw_preview()

ctk.CTkButton(preview_controls,text='Load video frame',fg_color='#454545',command=load_frame).pack(side='left',padx=(0,8))
ctk.CTkButton(preview_controls,text='Reset position',fg_color='#454545',command=reset_position).pack(side='left')
canvas.bind('<Configure>',draw_preview);canvas.bind('<Button-1>',drag_start);canvas.bind('<B1-Motion>',drag_move);canvas.bind('<ButtonRelease-1>',drag_end)
size_slider.bind('<ButtonRelease-1>',lambda _:save(),add='+')
for k in ['font_size','caption_x','caption_y','style']:V[k].trace_add('write',draw_preview)
for k in ['video','ratio','layout']:V[k].trace_add('write',invalidate_frame)
root.after(150,poll_preview);draw_preview()
f=panel(p);check(f,'Precise captions: re-analyze each selected clip (slower)','precise')
ctk.CTkLabel(f,text='Caption timing offset (seconds)',anchor='w').pack(fill='x',padx=12,pady=(5,0));ctk.CTkEntry(f,textvariable=V['offset'],width=100).pack(anchor='w',padx=12,pady=5);ctk.CTkLabel(f,text='Negative = earlier (try -0.3). Positive = later.\nApplies to exported clip captions, not the full transcript.',text_color=MUTED,justify='left').pack(anchor='w',padx=12,pady=(0,12))
ctk.CTkLabel(p,text='SRT files are exported beside every MP4. Edit them in your subtitle editor if needed; rerendering is required to change captions already burned into an MP4.',wraplength=530,justify='left',text_color=MUTED).pack(anchor='w',pady=12)

p=pages['Settings'];heading(p,'Settings','Local models, GPU preferences and storage.')
f=panel(p);pathrow(f,'Output folder','out',lambda:choose_dir('out'));pathrow(f,'Model cache (reuse your old models folder)','cache',lambda:choose_dir('cache'));pathrow(f,'Optional local CTranslate2 model folder (overrides size)','local_model',lambda:choose_dir('local_model'))
f=panel(p);check(f,'Offline mode (never download models)','offline');check(f,'Fall back to CPU if NVIDIA GPU fails','fallback')
ctk.CTkLabel(f,text='GPU selection is in Studio. CUDA requires compatible NVIDIA drivers, CUDA 12 and cuDNN 9. Rendering uses CPU. No API token is required; first-time public model downloads may be rate limited.',wraplength=520,justify='left',text_color=MUTED).pack(anchor='w',padx=12,pady=10)
download_btn=ctk.CTkButton(p,text='Download / verify selected model',fg_color='#454545',command=lambda:start(True));download_btn.pack(anchor='w',pady=8)
ctk.CTkButton(p,text='Save preferences',fg_color='#454545',command=save).pack(anchor='w',pady=8)

p=pages['My Clips'];heading(p,'My clips','Open completed videos or their subtitle files.')
ctk.CTkButton(p,text='Open output folder',fg_color='#454545',command=lambda:open_path(Path(V['out'].get()))).pack(anchor='w',pady=5)
ctk.CTkButton(p,text='Refresh clips',fg_color='#454545',command=lambda:refresh()).pack(anchor='w',pady=5)
gallery=ctk.CTkFrame(p,fg_color='transparent');gallery.pack(fill='x',pady=8)
def refresh():
    # LAZY_CLIP_MANAGER_V1
    from clip_manager import render_gallery
    render_gallery(gallery, base=lambda:V['out'].get(), source=lambda:V['video'].get(),
        busy=lambda:proc is not None, refresh=refresh, open_path=open_path,
        panel=panel, muted=MUTED, accent=YELLOW)

def show(name):
    for n,w in pages.items():
        w.grid() if n==name else w.grid_remove();navbuttons[n].configure(fg_color='#383838' if n==name else 'transparent',text_color=YELLOW if n==name else '#FFFFFF')
    if name=='My Clips':refresh()

q=queue.Queue(); proc=None; cancelled=False; dest=None; closing=False; active_download=False

def log(s):
    logs.configure(state='normal');logs.insert('end',s+'\n');logs.see('end');logs.configure(state='disabled')

def start(download=False, saved_dir=None, reexport=False):
    global proc,cancelled,dest,active_download,pause_path
    if proc is not None:return
    try:
        if saved_dir is not None:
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
            if not download and not Path(V['video'].get()).is_file(): raise ValueError('Choose a local video first.')
            offset=float(V['offset'].get());
            font_size,caption_x,caption_y=caption_numbers()
            if not -10<=offset<=10:raise ValueError('Caption offset must be between -10 and 10 seconds.')
            if not V['out'].get().strip() or not V['cache'].get().strip():raise ValueError('Choose output and cache directories.')
            model=V['local_model'].get().strip() or V['model'].get()
            if V['local_model'].get().strip() and not Path(model).is_dir():raise ValueError('Local model folder does not exist.')
            dest=None if download else Path(V['out'].get())/datetime.now().strftime('clips_%Y%m%d_%H%M%S_%f')
            args=[sys.executable,'-u',str(ROOT/'engine.py'),V['video'].get() or '.',str(dest or ROOT),'--model',model,'--cache',V['cache'].get(),'--device',DEVICE[V['device'].get()],'--count',V['count'].get(),'--length',V['length'].get(),'--ratio',V['ratio'].get(),'--layout','crop' if V['layout'].get()=='Center crop' else 'fit','--height','1920' if V['resolution'].get().startswith('1080') else '1280','--style',V['style'].get(),'--offset',str(offset),'--font-size',str(font_size),'--caption-x',str(caption_x),'--caption-y',str(caption_y)]
            if LANG[V['language'].get()]:args+=['--language',LANG[V['language'].get()]]
            for flag,enabled in [('--original',not V['translate'].get()),('--offline',V['offline'].get()),('--fast-captions',not V['precise'].get()),('--no-fallback',not V['fallback'].get()),('--download-only',download)]:
                if enabled:args.append(flag)
            if not download:
                dest=dest.resolve(); args[3:]=recovery.record_job(dest,args[3:])
        save();cancelled=False;active_download=download
        env=dict(os.environ,PYTHONIOENCODING='utf-8',HF_HUB_DISABLE_IMPLICIT_TOKEN='1',HF_HUB_DISABLE_TELEMETRY='1');env.pop('HF_HUB_OFFLINE',None)
        pause_path=None if download else recovery.pause_file(dest)
        if pause_path is not None: env['LAZY_PAUSE_FILE']=str(pause_path)
        else: env.pop('LAZY_PAUSE_FILE',None)
        kwargs={'creationflags':subprocess.CREATE_NO_WINDOW|subprocess.CREATE_NEW_PROCESS_GROUP} if os.name=='nt' else {'start_new_session':True}
        proc=subprocess.Popen(args,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',env=env,**kwargs)
    except Exception as e:messagebox.showerror('Cannot start',str(e));return
    show('Studio');start_btn.configure(state='disabled');download_btn.configure(state='disabled');cancel_btn.configure(state='normal');logs.configure(state='normal');logs.delete('1.0','end');logs.configure(state='disabled');status.configure(text='Working locally…');monitor.start(download);child=proc
    pause_btn.configure(state='disabled' if download else 'normal');resume_btn.configure(state='disabled');reexport_btn.configure(state='disabled')
    def read():
        for line in child.stdout:q.put(('log',line.rstrip()))
        q.put(('done',child.wait()))
    threading.Thread(target=read,daemon=True).start()

pause_path=None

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

def cancel():
    global cancelled
    if proc is None or proc.poll() is not None:return
    cancelled=True;pause_btn.configure(state='disabled');cancel_btn.configure(state='disabled');status.configure(text='Cancelling…');child=proc
    def stop():
        try:
            if os.name=='nt':
                r=subprocess.run(['taskkill','/PID',str(child.pid),'/T','/F'],capture_output=True,creationflags=subprocess.CREATE_NO_WINDOW)
                if r.returncode and child.poll() is None:child.kill()
            else:os.killpg(child.pid,signal.SIGKILL)
        except ProcessLookupError:pass
        except Exception:
            if child.poll() is None:child.kill()
    threading.Thread(target=stop,daemon=True).start()

def poll():
    global proc
    try:
        while True:
            kind,msg=q.get_nowait()
            if kind=='log':log(msg);status.configure(text=msg[:120] or 'Working…');monitor.update(msg)
            else:
                proc=None;monitor.finish(msg, cancelled or msg==recovery.PAUSED);start_btn.configure(state='normal');download_btn.configure(state='normal');cancel_btn.configure(state='disabled')
                pause_btn.configure(state='disabled');resume_btn.configure(state='normal');reexport_btn.configure(state='normal')
                if pause_path is not None:
                    try:pause_path.unlink(missing_ok=True)
                    except OSError:pass
                if msg==recovery.PAUSED and not cancelled:
                    monitor.state.stage='Paused — checkpoint saved';monitor._draw()
                if dest and dest.exists():
                    for t in dest.glob('lazy-*'):
                        if t.is_dir():shutil.rmtree(t,ignore_errors=True)
                status.configure(text='Cancelled • saved checkpoints kept' if cancelled else 'Paused • checkpoint saved' if msg==recovery.PAUSED else 'Finished' if msg==0 else 'Processing failed • saved checkpoints kept')
                if not cancelled and msg not in (0,recovery.PAUSED):messagebox.showerror('Processing failed','See the processing log for the error. For GPU issues try CPU or enable fallback. For download errors try again or use a cached model.')
                if closing:root.destroy();return
    except queue.Empty:pass
    root.after(100,poll)

def close():
    global closing
    save()
    if proc is not None:
        if not messagebox.askyesno('Cancel processing?','Stop the current operation and close the application?'):return
        closing=True;cancel()
    else:root.destroy()
root.protocol('WM_DELETE_WINDOW',close);show('Studio');root.after(100,poll)
if recovery.latest_job(V['out'].get()):status.configure(text='Saved job found • click Resume saved job to continue.')
root.mainloop()
