"""One-time additive patch for the original v0.3 app.py. Run from its folder."""
from pathlib import Path
import ast
import shutil
from datetime import datetime

root = Path(__file__).resolve().parent
app = root / 'app.py'
source = app.read_text(encoding='utf-8')
if 'PerformanceMonitor(main' in source:
    print('Monitor already installed. No changes made.')
    raise SystemExit(0)
if not (root / 'performance_monitor.py').is_file():
    raise SystemExit('Put performance_monitor.py next to app.py first.')

changes = [
    ("progress=ctk.CTkProgressBar(p,progress_color=YELLOW);progress.pack(fill='x',pady=5);progress.set(0)",
     "from performance_monitor import PerformanceMonitor\nmonitor = PerformanceMonitor(main, accent=YELLOW)"),
    ("progress.configure(mode='indeterminate');progress.start()", "monitor.start(download)"),
    ("if kind=='log':log(msg);status.configure(text=msg[:120] or 'Working…')", "if kind=='log':log(msg);status.configure(text=msg[:120] or 'Working…');monitor.update(msg)"),
    ("progress.stop();progress.configure(mode='determinate');progress.set(1 if msg==0 and not cancelled else 0)", "monitor.finish(msg, cancelled)"),
]
for old, new in changes:
    if source.count(old) != 1:
        raise SystemExit('No changes made: your customized app.py differs from the original v0.3 near:\n' + old + '\nAsk for a manual patch for this section.')
    source = source.replace(old, new, 1)
ast.parse(source)
backup = root / ('app.py.monitor-backup-' + datetime.now().strftime('%Y%m%d-%H%M%S-%f'))
shutil.copy2(app, backup)
app.write_text(source, encoding='utf-8')
print('Monitor installed. Backup:', backup.name)
