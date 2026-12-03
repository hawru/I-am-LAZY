"""Optional local system monitor and stage-based job progress for I am LAZY."""
import os
import queue
import re
import subprocess
import threading
import tkinter as tk


class JobProgress:
    def __init__(self):
        self.reset()

    def reset(self, download=False):
        self.percent = 0
        self.stage = 'Checking model' if download else 'Preparing video'
        self.download = download

    def update(self, line):
        value = None
        if line.startswith('Downloading public '):
            self.stage = 'Downloading model (download % unavailable)'
            value = 3
        elif line.startswith(('Using cached model', 'Using local model folder')):
            self.stage = 'Model available locally'
            value = 8
        elif line.startswith('Analyzing audio energy'):
            self.stage = 'Analyzing audio'; value = 10
        elif line.startswith('Extracting normalized audio'):
            self.stage = 'Extracting audio'; value = 15
        elif line.startswith('Analyzing speech locally'):
            self.stage = 'Analyzing speech'; value = 20
        elif line.startswith('Loading model on'):
            self.stage = line.rstrip('.')
        elif line.startswith('GPU failed:'):
            self.stage = 'GPU failed — retrying on CPU'
            if self.percent < 65:
                self.percent = 20
        elif (m := re.match(r'Speech processing: (\d+)%', line)):
            self.stage = 'Analyzing speech'
            value = 20 + 45 * min(100, int(m[1])) / 100
        elif line.startswith('Detected language:'):
            self.stage = 'Selecting highlights'; value = 65
        elif (m := re.match(r'(Clip|Rendering clip|EXPORTED) (\d+)/(\d+)', line)):
            action, i, n = m[1], int(m[2]), max(1, int(m[3]))
            fraction = {'Clip': 0, 'Rendering clip': .5, 'EXPORTED': 1}[action]
            value = 70 + 29 * (i - 1 + fraction) / n
            self.stage = {'Clip': 'Preparing captions', 'Rendering clip': 'Rendering', 'EXPORTED': 'Exported'}[action] + f' {i}/{n}'
        elif line.startswith(('Finished:', 'Model ready.')):
            self.stage = 'Finalizing'; value = 99
        if value is not None:
            self.percent = min(99, max(self.percent, int(value)))

    def finish(self, code, cancelled):
        if cancelled:
            self.stage = 'Cancelled'
        elif code == 0:
            self.percent = 100; self.stage = 'Finished'
        else:
            self.stage = 'Failed — see log'


def _pixel_sprites():
    """Small original sprites drawn once, at native pixel resolution."""
    from PIL import Image, ImageDraw
    ink = '#54382D'
    orange = '#E6A15B'
    light = '#FFE5B3'
    stripe = '#B97140'
    pink = '#F3979F'

    def cat(phase=0, pose='run'):
        im = Image.new('RGBA', (28, 22))
        d = ImageDraw.Draw(im)
        # Tail, body, and two triangular ears; the cat faces right.
        tail = [((1, 7), (3, 9), (7, 10)), ((1, 5), (3, 7), (7, 10)),
                ((1, 8), (4, 10), (7, 11)), ((2, 10), (4, 11), (7, 11))][phase % 4]
        d.line(tail, fill=ink, width=4)
        d.line(tail, fill=orange, width=2)
        d.rounded_rectangle((5, 9, 20, 16), radius=3, fill=ink)
        d.rectangle((7, 10, 19, 14), fill=orange)
        d.rectangle((10, 13, 18, 15), fill=light)
        d.rectangle((9, 10, 10, 12), fill=stripe)
        d.rectangle((13, 10, 14, 12), fill=stripe)
        # Alternating front/back paws; all edges remain pixel-crisp.
        legs = [(7, 17, 11, 19, 17, 17, 22, 18),
                (8, 16, 11, 19, 17, 16, 20, 20),
                (4, 17, 9, 18, 19, 17, 24, 18),
                (9, 17, 12, 20, 15, 17, 18, 19)][phase % 4]
        if pose != 'run':
            legs = (8, 15, 11, 19, 18, 15, 21, 19)
        for a in (legs[:4], legs[4:]):
            x1,y1,x2,y2=a
            d.rectangle(a,fill=ink)
            d.rectangle((x1+1,y1,x2-1,y2-1),fill=orange)
            if x2-x1>=2:d.point((x2-1,y2-1),fill=light)
        # Head and ears.
        d.polygon([(15,9),(15,3),(17,3),(19,6),(22,6),(24,3),(26,3),(26,9),(27,10),(27,13),(25,15),(17,15),(14,13),(14,10)], fill=ink)
        d.polygon([(16,9),(16,5),(18,7),(23,7),(25,5),(25,9),(26,10),(26,13),(24,14),(17,14),(15,12),(15,10)], fill=orange)
        d.point((17,6), fill=pink); d.point((24,6), fill=pink)
        d.rectangle((19,7,21,8), fill=stripe)
        d.rectangle((17,11,25,13), fill=light)
        if pose in ('happy','eat'):
            d.line([(17,11),(18,10),(19,11)],fill=ink)
            d.line([(23,11),(24,10),(25,11)],fill=ink)
        else:
            d.rectangle((18,10,18,11), fill=ink)
            d.rectangle((24,10,24,11), fill=ink)
        d.point((21,11), fill=pink)
        if pose == 'eat' and phase%2:
            d.rectangle((20,12,22,13),fill=ink)
        else:
            d.point((21,12),fill=ink)
        d.point((16,12), fill=pink); d.point((25,12),fill=pink)
        return im.resize((56,44), Image.Resampling.NEAREST)

    def fish(phase=0):
        im=Image.new('RGBA',(17,13));d=ImageDraw.Draw(im)
        border='#264D65'; blue='#63C6DF'; gleam='#C1F2F4'
        d.polygon([(1,6),(4,3),(10,3),(12,5),(15,2 if phase%2 else 3),(15,10 if phase%2 else 9),(12,7),(10,9),(4,9)], fill=border)
        d.polygon([(2,6),(5,4),(10,4),(12,6),(14,4),(14,8),(12,6),(10,8),(5,8)],fill=blue)
        d.line([(5,4),(9,4)],fill=gleam)
        d.point((4,6),fill=border)
        d.line([(7,5),(7,7)],fill='#3795B6')
        return im.resize((34,26),Image.Resampling.NEAREST)

    return {'run':[cat(i) for i in range(4)], 'idle':[cat(0,'idle')],
            'eat':[cat(i,'eat') for i in range(2)], 'happy':[cat(0,'happy')],
            'fish':[fish(i) for i in range(2)]}


class CatChaseProgress(tk.Canvas):
    """Lightweight pixel-art scene; position follows real estimated job progress."""
    def __init__(self, parent, accent):
        from PIL import ImageTk
        super().__init__(parent, height=64, bg='#252525', bd=0,
                         highlightthickness=0)
        self.accent = accent
        self.fraction = 0.0
        self.active = False
        self.phase = 0
        self.celebration = -1
        self.timer = None
        self.sprites = {key:[ImageTk.PhotoImage(img,master=self) for img in frames]
                        for key,frames in _pixel_sprites().items()}
        self.track = self.create_line(0,0,0,0,fill='#505050',width=4,capstyle='round')
        self.fill = self.create_line(0,0,0,0,fill=accent,width=4,capstyle='round',state='hidden')
        self.fish = self.create_image(0,0,image=self.sprites['fish'][0])
        self.cat = self.create_image(0,0,image=self.sprites['idle'][0])
        # A tiny pixel heart, not an emoji; independent of the installed fonts.
        self.heart = self.create_polygon(0,0,0,0,fill='#F3979F',outline='',state='hidden')
        self.bind('<Configure>', self._redraw, add='+')
        self.bind('<Destroy>', self._on_destroy, add='+')

    def set(self, fraction):
        self.fraction = max(0.0, min(1.0, float(fraction)))
        if self.fraction < 1 and self.celebration >= 0:
            self.celebration = -1
            if not self.active:
                self._stop_timer()
        self._redraw()

    def set_active(self, active):
        active = bool(active)
        if active == self.active:
            return
        self._stop_timer()
        self.active = active
        self.phase = 0
        self.celebration = 0 if not active and self.fraction == 1 else -1
        self._redraw()
        if active or self.celebration == 0:
            self.timer = self.after(130,self._tick)

    def _tick(self):
        self.timer = None
        if self.active:
            self.phase = (self.phase + 1) % 4
            self._redraw()
            self.timer = self.after(130, self._tick)
        elif 0 <= self.celebration < 8:
            self.celebration += 1
            self._redraw()
            if self.celebration < 8:
                self.timer = self.after(170,self._tick)

    def _stop_timer(self):
        if self.timer is not None:
            self.after_cancel(self.timer)
            self.timer = None

    def _on_destroy(self, event):
        if event.widget is self:
            self.active = False
            self._stop_timer()

    def _redraw(self, event=None):
        width = self.winfo_width()
        if width < 116:
            return
        height = max(64, self.winfo_height())
        left,right = 29,width-29
        track_y = height-8
        self.coords(self.track,left,track_y,right,track_y)
        self.coords(self.fill,left,track_y,left+(right-left)*self.fraction,track_y)
        self.itemconfigure(self.fill,state='normal' if self.fraction>0 else 'hidden')
        # The cat approaches the fish without overlapping it before completion.
        cat_x = left + max(0,right-left-44)*self.fraction
        eaten = self.fraction==1 and not self.active and self.celebration>=3
        if eaten:
            cat_x = right
        bob = (0,-2,0,-2)[self.phase] if self.active else 0
        cat_y = track_y-20+bob
        if self.active:
            cat_image = self.sprites['run'][self.phase]
        elif self.fraction==1 and not eaten:
            cat_image = self.sprites['eat'][max(0,self.celebration)%2]
        elif eaten:
            cat_image = self.sprites['happy'][0]
        else:
            cat_image = self.sprites['idle'][0]
        self.coords(self.cat,cat_x,cat_y)
        self.itemconfigure(self.cat,image=cat_image)
        self.coords(self.fish,right,track_y-15)
        self.itemconfigure(self.fish,image=self.sprites['fish'][self.phase%2],state='hidden' if eaten else 'normal')
        if eaten:
            x,y = cat_x-5, max(3,cat_y-24)
            self.coords(self.heart,x,y+3,x+3,y,x+6,y+3,x+9,y,x+12,y+3,x+12,y+7,x+6,y+13,x,y+7)
            self.itemconfigure(self.heart,state='normal')
        else:
            self.itemconfigure(self.heart,state='hidden')


class PerformanceMonitor:
    def __init__(self, parent, accent='#FACC15'):
        import customtkinter as ctk
        self.parent = parent
        self.state = JobProgress()
        self.state.stage = 'Ready'
        self.active = False
        self.stopping = threading.Event()
        self.samples = queue.Queue(maxsize=1)
        self.frame = ctk.CTkFrame(parent, fg_color='#252525', corner_radius=10)
        self.frame.grid(row=2, column=0, sticky='ew', padx=4, pady=(8, 0))
        self.frame.grid_columnconfigure(0, weight=1)
        self.title = ctk.CTkLabel(self.frame, text='Overall progress • 0% — Ready', anchor='w', font=ctk.CTkFont(size=13, weight='bold'))
        self.title.grid(row=0, column=0, sticky='ew', padx=12, pady=(8, 2))
        self.progress = CatChaseProgress(self.frame, accent)
        self.progress.grid(row=1, column=0, sticky='ew', padx=12, pady=(0, 7))
        self.progress.set(0)
        row = ctk.CTkFrame(self.frame, fg_color='transparent')
        row.grid(row=2, column=0, sticky='ew', padx=12, pady=(0, 8))
        self.metrics = []
        for i, name in enumerate(('CPU', 'GPU', 'RAM')):
            row.grid_columnconfigure(i, weight=1, uniform='metrics')
            cell = ctk.CTkFrame(row, fg_color='transparent')
            cell.grid(row=0, column=i, sticky='ew', padx=(0, 8) if i < 2 else 0)
            label = ctk.CTkLabel(cell, text=f'{name}  —', anchor='w', font=ctk.CTkFont(size=12))
            label.pack(fill='x')
            self.metrics.append((name, label))
        self.frame.bind('<Destroy>', self._destroy, add='+')
        threading.Thread(target=self._sample, daemon=True).start()
        self.frame.after(500, self._refresh)

    def _destroy(self, event):
        if event.widget is self.frame:
            self.stopping.set()

    def _sample(self):
        try:
            import psutil
            psutil.cpu_percent(interval=None)
        except ImportError:
            psutil = None
        while not self.stopping.wait(1):
            cpu = ram = gpu = None
            if psutil:
                try:
                    cpu = psutil.cpu_percent(interval=None)
                    ram = psutil.virtual_memory().percent
                except Exception:
                    pass
            try:
                result = subprocess.run(['nvidia-smi', '--query-gpu=utilization.gpu', '--format=csv,noheader,nounits', '-i', '0'], capture_output=True, text=True, timeout=3, check=True, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0) if os.name == 'nt' else 0)
                gpu = float(result.stdout.strip().splitlines()[0])
            except (OSError, subprocess.SubprocessError, ValueError, IndexError):
                pass
            try:
                self.samples.get_nowait()
            except queue.Empty:
                pass
            try:
                self.samples.put_nowait((cpu, gpu, ram))
            except queue.Full:
                pass

    def _refresh(self):
        if self.stopping.is_set():
            return
        try:
            values = self.samples.get_nowait()
            for (name, label), value in zip(self.metrics, values):
                if value is None:
                    label.configure(text=f'{name}  N/A')
                else:
                    value = max(0, min(100, value))
                    label.configure(text=f'{name}  {value:.0f}%')
        except queue.Empty:
            pass
        self.frame.after(500, self._refresh)

    def _draw(self):
        self.progress.set(self.state.percent / 100)
        self.progress.set_active(self.active)
        prefix = 'Overall progress (est.)' if self.active else 'Overall progress'
        self.title.configure(text=f'{prefix} • {self.state.percent}% — {self.state.stage}')

    def start(self, download=False):
        self.state.reset(download); self.active = True; self._draw()

    def update(self, line):
        if self.active:
            self.state.update(line); self._draw()

    def finish(self, code, cancelled):
        self.state.finish(code, cancelled); self.active = False; self._draw()
