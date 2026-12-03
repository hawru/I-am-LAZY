"""Local crash-recovery helpers for I am LAZY. No network or new dependencies."""
from pathlib import Path
from contextlib import contextmanager
import json, os, tempfile, time, math, shutil, uuid

CHUNK_SECONDS = 60
OVERLAP_SECONDS = 2
PAUSED = 75
STATE = 'checkpoint.json'
JOB = 'resume-job.json'


def atomic_json(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp = tempfile.mkstemp(prefix='.checkpoint-', suffix='.tmp', dir=path.parent)
    try:
        with os.fdopen(fd, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, allow_nan=False)
            f.flush(); os.fsync(f.fileno())
        os.replace(tmp, path)
        # Persist the directory entry where the OS permits it.
        if os.name != 'nt':
            d = os.open(path.parent, os.O_RDONLY)
            try: os.fsync(d)
            finally: os.close(d)
    finally:
        if os.path.exists(tmp): os.unlink(tmp)


def read_json(path):
    with Path(path).open(encoding='utf-8') as f: return json.load(f)


@contextmanager
def job_lock(output):
    output = Path(output); output.mkdir(parents=True, exist_ok=True)
    with (output / '.job.lock').open('a+b') as f:
        if f.seek(0, 2) == 0: f.write(b'0'); f.flush()
        f.seek(0)
        try:
            if os.name == 'nt':
                import msvcrt
                msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
            else:
                import fcntl
                fcntl.flock(f, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except OSError as exc: raise RuntimeError('This saved job is already in use.') from exc
        try: yield
        finally:
            if os.name == 'nt':
                f.seek(0); msvcrt.locking(f.fileno(), msvcrt.LK_UNLCK, 1)
            else: fcntl.flock(f, fcntl.LOCK_UN)


def fingerprint(video):
    p = Path(video).resolve(); s = p.stat()
    return dict(path=str(p), bytes=s.st_size, mtime_ns=s.st_mtime_ns)


def record_job(output, args):
    output = Path(output).resolve()
    # args contain video, output and engine switches, NOT an executable.
    args = list(map(str, args)); args[0] = str(Path(args[0]).resolve()); args[1] = str(output)
    atomic_json(output / JOB, dict(version=1, args=args, source=fingerprint(args[0])))
    return args


def load_job(output):
    output = Path(output).resolve(); j = read_json(output / JOB)
    args = j['args']
    if j.get('version') != 1 or not isinstance(args,list) or len(args)<2 or not all(isinstance(x,str) for x in args) or Path(args[1]).resolve()!=output or '--download-only' in args:
        raise ValueError('Invalid saved job. Select its original clips folder.')
    if fingerprint(args[0]) != j['source']:
        raise ValueError('The original video has changed. Start a new job.')
    return args


def latest_job(base):
    base=Path(base)
    candidates=[]
    for p in base.glob('clips_*'):
        try:
            if (p/JOB).is_file() and not ((p/STATE).is_file() and read_json(p/STATE).get('finished')):
                candidates.append(( (p/JOB).stat().st_mtime, p))
        except (OSError,ValueError,TypeError): pass
    return max(candidates, default=(0,None))[1]


def pause_file(output):
    return Path(output).resolve()/('.pause-'+uuid.uuid4().hex)


def request_pause(path):
    Path(path).touch()


def pause_if_requested(output, log):
    name=os.environ.get('LAZY_PAUSE_FILE','')
    if name and Path(name).parent.resolve()==Path(output).resolve() and Path(name).is_file():
        log('Paused at a saved checkpoint. Resume from the same job folder.')
        raise SystemExit(PAUSED)


def _replace_option(args, flag, value):
    i=args.index(flag); args[i+1]=str(value)


def clone_for_captions(source, output, overrides):
    source=Path(source).resolve(); output=Path(output).resolve()
    with job_lock(source):
        args=load_job(source); state=read_json(source/STATE)
        if not state.get('clips'): raise ValueError('Highlight analysis has not finished yet. Resume that job first.')
        for flag,value in overrides.items():
            if flag not in ('--style','--offset','--font-size','--caption-x','--caption-y'):
                raise ValueError('Unsupported caption setting')
            _replace_option(args,flag,value)
        if output.exists(): raise ValueError('New output folder already exists.')
        state['completed']={}; state['finished']=False; state['render_options']=None
        args=record_job(output,args)
        atomic_json(output/STATE,state)
        return args


def pipeline(*, video, output, count, length, model, language, translate, layout, height, ratio, style, offset, precise, font_size, caption_x, caption_y, infer, audio_profile, extract_audio, select_clips, make_srt, render, log):
    """Save analysis in bounded audio chunks and each rendered clip independently."""
    video=Path(video).resolve(); output=Path(output).resolve(); state_path=output/STATE
    model_id=str(model)
    if Path(model_id).is_dir(): model_id=str(Path(model_id).resolve())
    analysis_options=dict(source=fingerprint(video),count=count,length=length,model=model_id,language=language,translate=translate,precise=precise,chunk=CHUNK_SECONDS,overlap=OVERLAP_SECONDS)
    render_options=dict(layout=layout,height=height,ratio=ratio,style=style,offset=offset,font_size=font_size,caption_x=caption_x,caption_y=caption_y)
    with job_lock(output):
        if state_path.exists():
            state=read_json(state_path)
            if state.get('version')!=1 or state.get('analysis_options')!=analysis_options or state.get('render_options') not in (None,render_options):
                raise ValueError('Saved job input/settings do not match. Start a new job or use Re-export captions.')
            # LAZY_CLIP_MANAGER_V1
            if state.get('finished') is True and (output/'.clip-management.json').is_file():
                log('Finished: this completed job has managed clips. Nothing to resume; use Re-export captions for new files.')
                return state['clips'] or []
            log('Restoring saved checkpoints...')
        else:
            state=dict(version=1,analysis_options=analysis_options,render_options=render_options,energy=None,duration=None,chunks=[],clips=None,clip_captions={},completed={},finished=False)
        state['render_options']=render_options
        def save(): atomic_json(state_path,state)
        def checkpoint():
            save(); pause_if_requested(output,log)
        checkpoint()
        # Clean only this add-on's own abandoned temporary directories under the lock.
        for old in output.glob('checkpoint-work-*'):
            if old.is_dir(): shutil.rmtree(old,ignore_errors=True)
        if state['energy'] is None:
            log('Analyzing audio energy and reaction cues...')
            energy,duration=audio_profile(video)
            state['energy']=energy.tolist(); state['duration']=float(duration); checkpoint()
        import numpy as np
        energy=np.asarray(state['energy']); duration=state['duration']
        n=max(1,math.ceil(duration/CHUNK_SECONDS))
        if len(state['chunks'])>n: raise ValueError('Invalid saved chunk count.')
        log('Analyzing speech locally...')
        log(f'Speech processing: {int(100*len(state["chunks"])/n)}%')
        with tempfile.TemporaryDirectory(prefix='checkpoint-work-',dir=output) as td:
            tmp=Path(td)
            for i in range(len(state['chunks']),n):
                pause_if_requested(output,log)
                start=i*CHUNK_SECONDS; end=min(duration,start+CHUNK_SECONDS)
                a=max(0,start-OVERLAP_SECONDS); b=min(duration,end+OVERLAP_SECONDS)
                audio=tmp/'chunk.wav'; extract_audio(video,audio,a,b-a)
                rows,detected=infer(audio,language,b-a,False)
                owned=[]
                for row in rows:
                    s=max(0,float(row['start'])+a); e=min(duration,float(row['end'])+a)
                    mid=(s+e)/2
                    if e>s and (start<=mid<end or (i==n-1 and mid==end)):
                        owned.append(dict(start=s,end=e,text=row['text']))
                state['chunks'].append(dict(segments=owned,detected=detected))
                save(); log(f'Speech processing: {int(100*(i+1)/n)}%'); pause_if_requested(output,log)
            segments=sorted((s for c in state['chunks'] for s in c['segments']),key=lambda s:s['start'])
            # Adjacent chunks overlap for context. Remove matching overlapping lines.
            dedup=[]
            for s in segments:
                if dedup and s['text'].strip().casefold()==dedup[-1]['text'].strip().casefold() and s['start']<dedup[-1]['end']:
                    dedup[-1]['end']=max(dedup[-1]['end'],s['end'])
                else: dedup.append(dict(s))
            segments=dedup
            detected=language or next((c['detected'] for c in state['chunks'] if c['segments'] and c['detected']),None)
            log(f'Detected language: {detected}. Selecting highlights...')
            if state['clips'] is None:
                state['clips']=select_clips(segments,energy,duration,count,length); checkpoint()
            clips=state['clips']
            (output/'transcript.srt').write_text(make_srt(segments,0,duration),encoding='utf-8')
            atomic_json(output/'highlights.json',clips)
            for i,c in enumerate(clips,1):
                pause_if_requested(output,log)
                key=str(i); name=f'clip_{i:02}'; final=output/(name+'.mp4'); srt=final.with_suffix('.srt')
                mark=state['completed'].get(key)
                if mark and final.is_file() and srt.is_file() and final.stat().st_size==mark['mp4'] and srt.stat().st_size==mark['srt']:
                    log(f'EXPORTED {i}/{len(clips)}: {name}.mp4 (saved; skipping)'); continue
                log(f'Clip {i}/{len(clips)}: preparing captions (score {c["score"]})...')
                if precise:
                    if key not in state['clip_captions']:
                        clip_audio=tmp/'clip.wav'; dur=c['end']-c['start']
                        extract_audio(video,clip_audio,c['start'],dur)
                        local,_=infer(clip_audio,language or detected,dur)
                        state['clip_captions'][key]=[dict(s,start=s['start']+c['start'],end=s['end']+c['start']) for s in local]
                        checkpoint()
                    absolute=state['clip_captions'][key]
                else: absolute=segments
                pause_if_requested(output,log)
                stage=tmp/(name+'.mp4'); log(f'Rendering clip {i}/{len(clips)}...')
                render(video,stage,c,absolute,layout,height,ratio,style,offset,font_size,caption_x,caption_y)
                # Flush completed media before publishing it and recording completion.
                for f in (stage,stage.with_suffix('.srt')):
                    with f.open('r+b') as handle: os.fsync(handle.fileno())
                stage.with_suffix('.srt').replace(srt); stage.replace(final)
                state['completed'][key]=dict(mp4=final.stat().st_size,srt=srt.stat().st_size)
                save(); log(f'EXPORTED {i}/{len(clips)}: {name}.mp4'); pause_if_requested(output,log)
        state['finished']=True; save()
        log(f'Finished: {len(clips)} clips in {output}'); return clips
