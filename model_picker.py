"""Friendly, token-free model picker for I am LAZY v0.3.

Status checks are local-only. 'Cached' means the required files are present,
not that model inference or GPU compatibility has been verified.
"""
from pathlib import Path

MODELS = {
    'tiny': ('Tiny', 'Fastest'),
    'base': ('Base', 'Lightweight'),
    'small': ('Small', 'Balanced'),
    'medium': ('Medium', 'High accuracy'),
    'large-v3': ('Large-v3', 'Best quality'),
}
REQUIRED = ('model.bin', 'config.json', 'tokenizer.json')
PATTERNS = ['config.json', 'preprocessor_config.json', 'model.bin',
            'tokenizer.json', 'vocabulary.*']


def files_present(folder):
    try:
        return all((Path(folder) / name).is_file() and
                   (Path(folder) / name).stat().st_size > 0 for name in REQUIRED)
    except OSError:
        return False


def cache_status(model, cache):
    """Use the same public repo and local cache layout as engine.py."""
    from huggingface_hub import snapshot_download
    from huggingface_hub.errors import LocalEntryNotFoundError
    if not cache.strip():
        return 'Not cached'
    try:
        folder = snapshot_download(
            f'Systran/faster-whisper-{model}',
            cache_dir=str(Path(cache).resolve()),
            local_files_only=True, token=False, allow_patterns=PATTERNS,
        )
    except LocalEntryNotFoundError:
        return 'Not cached'
    except Exception:
        return 'Check failed'
    return 'Cached' if files_present(folder) else 'Incomplete'


def model_picker(parent, row, col, V, save):
    """Drop-in replacement for the original model select(...) call."""
    import tkinter as tk
    import customtkinter as ctk

    frame = ctk.CTkFrame(parent, fg_color='transparent')
    frame.grid(row=row, column=col, padx=10, pady=9, sticky='ew')
    parent.grid_columnconfigure(col, weight=1)
    ctk.CTkLabel(frame, text='AI model • FREE / LOCAL',
                 text_color='#a3a3a3', anchor='w').pack(fill='x')
    display = tk.StringVar(master=frame)
    menu = ctk.CTkOptionMenu(
        frame, variable=display, values=list(MODELS), dynamic_resizing=False,
        fg_color='#353535', button_color='#454545', button_hover_color='#555555',
    )
    menu.pack(fill='x')
    note = ctk.CTkLabel(frame, text='', anchor='w', justify='left',
                        wraplength=260, font=ctk.CTkFont(size=11))
    note.pack(fill='x', pady=(2, 0))
    labels = {}
    last_note = None
    timer = None

    def refresh():
        nonlocal last_note
        if not frame.winfo_exists():
            return
        selected = V['model'].get()
        cache = V['cache'].get()
        statuses = {key: cache_status(key, cache) for key in MODELS}
        new_labels = {key: f'{title} · {quality} · {statuses[key]}'
                      for key, (title, quality) in MODELS.items()}
        if new_labels != labels:
            labels.clear()
            labels.update(new_labels)
            menu.configure(values=list(labels.values()))
        if selected in labels and display.get() != labels[selected]:
            display.set(labels[selected])
        override = V['local_model'].get().strip()
        if override:
            text = ('Custom model folder overrides selection.' if files_present(override)
                    else 'Custom model folder is incomplete or missing.')
            color = '#81C995' if files_present(override) else '#FACC15'
        elif statuses.get(selected) == 'Cached':
            text, color = 'Cached • no download needed.', '#81C995'
        elif V['offline'].get():
            text, color = 'Not ready offline. Download in Settings first.', '#FACC15'
        else:
            text, color = 'Free model • download or verify in Settings.', '#a3a3a3'
        if (text, color) != last_note:
            note.configure(text=text, text_color=color)
            last_note = (text, color)

    def choose(label):
        for key, value in labels.items():
            if label == value:
                V['model'].set(key)  # Keep the original engine model ID.
                save()
                break
        refresh()

    def tick():
        nonlocal timer
        refresh()
        timer = frame.after(4000, tick)

    def cleanup(event):
        if event.widget == frame and timer is not None:
            try:
                frame.after_cancel(timer)
            except tk.TclError:
                pass

    menu.configure(command=choose)
    frame.bind('<Destroy>', cleanup, add='+')
    tick()
    return frame
