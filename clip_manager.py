"""Manage exported clips only; keep saved AI analysis and source videos intact."""
import json
import os
import re
import uuid
import tempfile
from pathlib import Path
from contextlib import nullcontext

MANIFEST = '.clip-management.json'
CANONICAL = re.compile(r'clip_\d+\.mp4', re.I)


def read_json(path):
    return json.loads(path.read_text(encoding='utf-8'))


def atomic_json(path, value):
    fd, tmp = tempfile.mkstemp(dir=path.parent, prefix='.gallery-', suffix='.tmp')
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(value, f, ensure_ascii=False, indent=2)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def registered(folder):
    path = folder / MANIFEST
    if not path.exists(): return set()
    data = read_json(path)
    if not isinstance(data, list) or not all(isinstance(n,str) and Path(n).name == n and '/' not in n and '\\' not in n and n.lower().endswith('.mp4') for n in data):
        raise ValueError('Invalid clip gallery manifest.')
    return set(data)


def clips(base):
    base = Path(base).resolve()
    result = []
    for folder in base.glob('clips_*'):
        if not folder.is_dir() or folder.is_symlink() or folder.resolve().parent != base: continue
        names = registered(folder)
        for p in folder.iterdir():
            if p.is_file() and not p.is_symlink() and p.resolve().parent == folder.resolve() and (CANONICAL.fullmatch(p.name) or p.name in names):
                result.append(p)
    return sorted(result, key=lambda p: (p.parent.name, p.name.casefold()), reverse=True)


def validate(path, base, source=None):
    path = Path(path); base = Path(base).resolve(); folder = path.parent
    if path.is_symlink() or folder.is_symlink() or path.resolve().parent != folder.resolve() or folder.resolve().parent != base or not folder.name.startswith('clips_'):
        raise ValueError('Only exported clips inside your output folder can be managed.')
    if not path.is_file() or not (CANONICAL.fullmatch(path.name) or path.name in registered(folder)):
        raise ValueError('This exported clip no longer exists or is not registered.')
    # Don't edit media while a resumable job is unfinished, or if it is used as a source.
    state = folder / 'checkpoint.json'; job = folder / 'resume-job.json'
    if state.exists() or job.exists():
        if not state.is_file() or read_json(state).get('finished') is not True:
            raise ValueError('Finish this saved job before renaming or deleting its clips. This protects recovery progress.')
    if source and Path(source).resolve() == path.resolve():
        raise ValueError('This video is currently selected as your source. Select another video first.')
    for saved in base.glob('clips_*/resume-job.json'):
        try:
            data = read_json(saved)
            original = data.get('source', {}).get('path')
            if original and Path(original).resolve() == path.resolve():
                raise ValueError('This clip is the source video of a saved job. Keep it to protect recovery.')
        except (OSError, json.JSONDecodeError):
            continue
    subtitle = path.with_suffix('.srt')
    if subtitle.is_symlink() or (subtitle.exists() and not subtitle.is_file()):
        raise ValueError('The subtitle path is not a regular file.')
    return path


def lock(folder):
    try:
        from checkpoint_jobs import job_lock
    except ImportError:
        return nullcontext()
    return job_lock(folder)


def new_filename(text):
    text = text.strip()
    if text.lower().endswith('.mp4'): text = text[:-4]
    if not text or text in ('.','..') or text[-1] in ' .' or len(text)>120 or re.search(r'[<>:"/\\|?*\x00-\x1f]', text):
        raise ValueError('Choose a valid filename (1–120 characters, no Windows-invalid characters).')
    if text.split('.')[0].upper() in {'CON','PRN','AUX','NUL',*(f'COM{i}' for i in range(1,10)),*(f'LPT{i}' for i in range(1,10))}:
        raise ValueError('That filename is reserved by Windows.')
    return text + '.mp4'


def rename_clip(path, name, base, source=None):
    path = Path(path)
    with lock(path.parent):
        path = validate(path, base, source)
        target = path.with_name(new_filename(name))
        if target.name == path.name: return path
        if target.name.casefold() == path.name.casefold():
            raise ValueError('For a capitalization-only change, rename to a different name first.')
        old_srt, new_srt = path.with_suffix('.srt'), target.with_suffix('.srt')
        if target.exists() or target.is_symlink() or new_srt.exists() or new_srt.is_symlink():
            raise FileExistsError('A video or subtitle with that name already exists.')
        # Record both names before moving; a restart can still discover either name.
        names = registered(path.parent) | {path.name, target.name}
        atomic_json(path.parent / MANIFEST, sorted(names))
        if old_srt.exists(): old_srt.rename(new_srt)
        try: path.rename(target)
        except OSError:
            if new_srt.exists(): new_srt.rename(old_srt)
            raise
        return target


def delete_clip(path, base, source=None):
    path = Path(path)
    with lock(path.parent):
        path = validate(path, base, source)
        # A recoverable local trash, not the Windows Recycle Bin.
        trash = path.parent / '.deleted-clips'
        if trash.is_symlink(): raise ValueError('Unsafe trash folder.')
        trash.mkdir(exist_ok=True)
        bucket = trash / uuid.uuid4().hex
        bucket.mkdir()
        atomic_json(path.parent / MANIFEST, sorted(registered(path.parent) | {path.name}))
        subtitle = path.with_suffix('.srt')
        moved_srt = bucket / subtitle.name
        if subtitle.exists(): subtitle.rename(moved_srt)
        try: path.rename(bucket / path.name)
        except OSError:
            if moved_srt.exists(): moved_srt.rename(subtitle)
            raise
        return bucket


def render_gallery(gallery, *, base, source, busy, refresh, open_path, panel, muted, accent):
    import customtkinter as ctk
    from tkinter import messagebox, simpledialog
    for widget in gallery.winfo_children(): widget.destroy()
    try: files = clips(base())
    except Exception as exc:
        ctk.CTkLabel(gallery,text=f'Could not read clips: {exc}',text_color=muted).pack(pady=10); return
    if not files:
        ctk.CTkLabel(gallery,text='No finished clips yet.',text_color=muted).pack(pady=10)
    def check(path):
        if busy(): raise RuntimeError('Pause or finish processing before managing clips.')
        validate(path,base(),source())
    def rename(path):
        try:
            check(path)
            name=simpledialog.askstring('Rename clip','New video name (.mp4 optional):',initialvalue=path.stem,parent=gallery.winfo_toplevel())
            if name is None: return
            check(path); rename_clip(path,name,base(),source()); refresh()
        except Exception as exc: messagebox.showerror('Cannot rename',str(exc),parent=gallery.winfo_toplevel())
    def delete(path):
        try:
            check(path)
            if not messagebox.askyesno('Delete clip',f'Move {path.name} and its matching SRT to local trash?\n\nYour original video and saved analysis will not be deleted.\nFiles can be restored manually from .deleted-clips.',parent=gallery.winfo_toplevel()): return
            check(path); delete_clip(path,base(),source()); refresh()
        except Exception as exc: messagebox.showerror('Cannot delete',str(exc),parent=gallery.winfo_toplevel())
    for path in files[:100]:
        f=panel(gallery)
        ctk.CTkLabel(f,text=f'{path.parent.name} / {path.name}',anchor='w',wraplength=500,justify='left').pack(fill='x',padx=10,pady=4)
        row=ctk.CTkFrame(f,fg_color='transparent');row.pack(fill='x',padx=10,pady=(0,8))
        options=[('Play video',lambda x=path:open_path(x),'#285887','#326c9f','normal','#ffffff'),('Open SRT',lambda x=path.with_suffix('.srt'):open_path(x),'#454545','#555555','normal' if path.with_suffix('.srt').exists() else 'disabled','#ffffff'),('Rename',lambda x=path:rename(x),'#454545','#555555','normal',accent),('Delete',lambda x=path:delete(x),'#582e30','#783c3e','normal','#ffb1b1')]
        for i,(text,action,color,hover,state,fg) in enumerate(options):
            ctk.CTkButton(row,text=text,width=85,command=action,fg_color=color,hover_color=hover,state=state,text_color=fg).grid(row=0,column=i,padx=(0,5),sticky='w')
