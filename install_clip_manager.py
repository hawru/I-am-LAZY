"""Targeted I am LAZY clip-gallery update; backs up affected source files."""
from pathlib import Path
import ast, shutil, os
from datetime import datetime
ROOT=Path(__file__).resolve().parent
MARK='# LAZY_CLIP_MANAGER_V1'


def patch_app(s):
    if MARK in s:return s
    tree=ast.parse(s)
    matches=[n for n in tree.body if isinstance(n,ast.FunctionDef) and n.name=='refresh']
    if len(matches)!=1:raise ValueError('Could not uniquely find the My Clips refresh function.')
    n=matches[0]; old=ast.get_source_segment(s,n)
    if 'gallery.winfo_children()' not in old or 'clip_*.mp4' not in old or 'def show(' not in s:
        raise ValueError('Your My Clips function differs from the expected version.')
    replacement='''def refresh():
    # LAZY_CLIP_MANAGER_V1
    from clip_manager import render_gallery
    render_gallery(gallery, base=lambda:V['out'].get(), source=lambda:V['video'].get(),
        busy=lambda:proc is not None, refresh=refresh, open_path=open_path,
        panel=panel, muted=MUTED, accent=YELLOW)
'''
    lines=s.splitlines(keepends=True)
    return ''.join(lines[:n.lineno-1])+replacement+''.join(lines[n.end_lineno:])


def patch_recovery(s):
    if MARK in s:return s
    anchor="            log('Restoring saved checkpoints...')"
    if s.count(anchor)!=1:raise ValueError('Unrecognized recovery module. No changes made.')
    # A finished job that the user has edited must not regenerate removed or renamed files.
    # Re-export creates a fresh folder with finished=False and no manifest, so still works.
    return s.replace(anchor,'''            # LAZY_CLIP_MANAGER_V1
            if state.get('finished') is True and (output/'.clip-management.json').is_file():
                log('Finished: this completed job has managed clips. Nothing to resume; use Re-export captions for new files.')
                return state['clips'] or []
'''+anchor,1)


def main():
    if not (ROOT/'clip_manager.py').is_file():raise ValueError('Place clip_manager.py next to app.py first.')
    app=ROOT/'app.py'; recovery=ROOT/'checkpoint_jobs.py'
    old=app.read_text(encoding='utf-8-sig'); changes=[(app,old,patch_app(old))]
    if recovery.exists():
        text=recovery.read_text(encoding='utf-8-sig');changes.append((recovery,text,patch_recovery(text)))
    elif 'LAZY_RECOVERY_V1' in old:raise ValueError('Recovery module is missing. Restore it first.')
    changes=[(p,a,b) for p,a,b in changes if a!=b]
    for p,a,b in changes:compile(b,str(p),'exec')
    compile((ROOT/'clip_manager.py').read_text(encoding='utf-8'),str(ROOT/'clip_manager.py'),'exec')
    if not changes:print('Clip manager already installed.');return
    stamp=datetime.now().strftime('%Y%m%d-%H%M%S-%f'); backups=[]
    for p,a,b in changes:
        backup=p.with_name(p.name+'.before-clip-manager-'+stamp);shutil.copy2(p,backup);backups.append((p,backup))
    try:
        for p,a,b in changes:
            temp=p.with_name(p.name+'.clip-manager-tmp');temp.write_text(b,encoding='utf-8');os.replace(temp,p)
    except Exception:
        for p,b in backups:shutil.copy2(b,p)
        raise
    print('Clip manager installed. Backups:',*(b.name for p,b in backups))

if __name__=='__main__':
    try:main()
    except Exception as e:raise SystemExit('Update stopped: '+str(e))
