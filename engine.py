"""Local video clipping engine. No external video uploads."""
from pathlib import Path
import subprocess, shutil, math, re, json, tempfile, argparse, textwrap, os, wave
import numpy as np

ROOT = Path(__file__).resolve().parent
# NVIDIA GPU acceleration
CUDA_DIR = ROOT / "cuda"

if os.name == "nt" and CUDA_DIR.is_dir():
    os.environ["PATH"] = str(CUDA_DIR) + os.pathsep + os.environ.get("PATH", "")
    cuda_dll_handle = os.add_dll_directory(str(CUDA_DIR))

def ffmpeg():
    exe = shutil.which('ffmpeg')
    if exe: return exe
    import imageio_ffmpeg
    return imageio_ffmpeg.get_ffmpeg_exe()

def run(args, **kw):
    p = subprocess.run([ffmpeg(), '-hide_banner', '-loglevel', 'error', *map(str,args)], capture_output=True, **kw)
    if p.returncode: raise RuntimeError(p.stderr.decode('utf-8',errors='replace')[-4000:])
    return p.stdout

def audio_profile(video):
    p = subprocess.Popen([ffmpeg(),'-hide_banner','-loglevel','error','-i',str(video),'-map','0:a:0','-vn','-ac','1','-ar','8000','-f','s16le','-'],stdout=subprocess.PIPE,stderr=subprocess.DEVNULL)
    values=[]; n=0
    try:
        while True:
            b=p.stdout.read(16000)
            if not b: break
            a=np.frombuffer(b,dtype='<i2').astype(np.float32)/32768
            n+=len(a); values.append(float(np.sqrt(np.mean(a*a))))
    finally:
        p.stdout.close(); rc=p.wait()
    if rc or not n: raise RuntimeError('Could not read an audio track from the video.')
    return np.array(values), n/8000

def select_clips(segments, energy, duration, count=5, length=30):
    if duration <= 0: return []
    length=min(length,duration)
    # Seed candidates with dialogue starts and audio energy peaks; score heuristically.
    starts={0.,max(0.,duration-length)}
    for s in segments:
        starts.add(max(0.,min(duration-length,s['start']-2)))
    for t in range(0,max(1,math.ceil(duration)),5): starts.add(float(min(t,max(0,duration-length))))
    base=max(float(np.percentile(energy,85)),0.015)
    cues=re.compile(r'\b(?:laugh(?:s|ing)?|funny|hilarious|what\??|oh my god|no way|really|wait|haha|wow|seriously)\b|ㅋㅋ|ㅎㅎ|웃음|진짜|뭐야',re.I)
    candidates=[]
    for start in sorted(starts):
        end=min(duration,start+length)
        # Extend slightly to avoid cutting off speech at the end.
        for s in segments:
            if s['start'] < end < s['end'] <= min(duration,end+3): end=s['end']; break
        chunk=energy[int(start):max(int(start)+1,math.ceil(end))]
        if not len(chunk): continue
        dialog=[s for s in segments if s['end']>start and s['start']<end]
        text=' '.join(s['text'] for s in dialog)
        speech=sum(max(0,min(end,s['end'])-max(start,s['start'])) for s in dialog)/max(1,end-start)
        peak=min(2.,float(np.percentile(chunk,90))/base)
        dynamics=min(1.,float(np.std(chunk))/base)
        words=min(1.,len(cues.findall(text))/4)
        score=35*peak/2+25*dynamics+25*words+15*min(1,speech)
        candidates.append({'start':round(start,3),'end':round(end,3),'score':round(score,1),'preview':text[:300]})
    chosen=[]
    for c in sorted(candidates,key=lambda x:-x['score']):
        if all(min(c['end'],x['end'])<=max(c['start'],x['start']) for x in chosen):
            chosen.append(c)
            if len(chosen)>=count: break
    return chosen

def timestamp(s):
    ms=max(0,round(s*1000)); h,ms=divmod(ms,3600000); m,ms=divmod(ms,60000); sec,ms=divmod(ms,1000)
    return f'{h:02}:{m:02}:{sec:02},{ms:03}'


STYLES = {'Yellow':'&H0000FFFF','White':'&H00FFFFFF','Pink':'&H00D4A8F9','Green':'&H0054F585'}

def make_srt(segments,start,end,offset=0):
    rows=[]
    for s in sorted(segments,key=lambda x:x['start']):
        a=max(start,s['start']+offset); b=min(end,s['end']+offset)
        if b-a<.08 or not s['text'].strip(): continue
        text='\n'.join(textwrap.wrap(' '.join(s['text'].split()),width=32,break_long_words=False,break_on_hyphens=False))
        rows.append(f'{len(rows)+1}\n{timestamp(a-start)} --> {timestamp(b-start)}\n{text}\n')
    return '\n'.join(rows)

def output_size(long_edge, ratio):
    w,h=map(int,ratio.split(':'))
    if w>h: return long_edge,round(long_edge*h/w/2)*2
    return round(long_edge*w/h/2)*2,long_edge


def caption_geometry(width,height,font_size=48,caption_x=0.5,caption_y=0.85):
    """Normalized caption anchor and size in pixels at a 1280px long edge."""
    font_size=float(font_size); caption_x=float(caption_x); caption_y=float(caption_y)
    if not 16<=font_size<=120 or not 0<=caption_x<=1 or not 0<=caption_y<=1:
        raise ValueError('Caption size must be 16–120; position must be between 0 and 1.')
    return round(font_size*max(width,height)/1280),round(caption_x*width),round(caption_y*height)


def ass_time(seconds):
    cs=max(0,round(seconds*100)); h,cs=divmod(cs,360000); m,cs=divmod(cs,6000); sec,cs=divmod(cs,100)
    return f'{h}:{m:02}:{sec:02}.{cs:02}'


def make_ass(segments,start,end,width,height,style='Yellow',offset=0,font_size=48,caption_x=.5,caption_y=.85):
    size,x,y=caption_geometry(width,height,font_size,caption_x,caption_y)
    outline=max(2,round(size*.055)); shadow=max(1,round(size*.025))
    header=f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,Arial,{size},{STYLES[style]},&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,0,0,1,{outline},{shadow},5,18,18,18,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    rows=[]
    for segment in sorted(segments,key=lambda s:s['start']):
        a=max(start,segment['start']+offset); b=min(end,segment['end']+offset)
        if b-a<.08 or not segment['text'].strip(): continue
        # Prevent transcript text from being interpreted as ASS override commands.
        text=' '.join(segment['text'].split()).replace('\\','＼').replace('{','｛').replace('}','｝')
        # Keep the block within the available horizontal space around its center, when possible.
        available=max(size*2,2*min(x,width-x)-36)
        chars=max(5,min(42,int(available/(size*.56))))
        text=r'\N'.join(textwrap.wrap(text,width=chars,break_long_words=True,break_on_hyphens=False))
        rows.append(f'Dialogue: 0,{ass_time(a-start)},{ass_time(b-start)},Default,,0,0,0,,'+r'{\an5\pos('+f'{x},{y}'+r')}'+text)
    return header+'\n'.join(rows)+'\n' if rows else ''


def render(video, output, clip, segments, layout='fit', height=1280, ratio='9:16', style='Yellow', offset=0, font_size=48, caption_x=.5, caption_y=.85):
    output=Path(output).resolve(); output.parent.mkdir(parents=True,exist_ok=True)
    start,end=clip['start'],clip['end']; width,height=output_size(height,ratio)
    srt=make_srt(segments,start,end,offset)
    if layout=='crop': vf=f'scale={width}:{height}:force_original_aspect_ratio=increase,crop={width}:{height},setsar=1'
    else: vf=f'scale={width}:{height}:force_original_aspect_ratio=decrease:force_divisible_by=2,pad={width}:{height}:(ow-iw)/2:(oh-ih)/2:black,setsar=1'
    with tempfile.TemporaryDirectory() as tmp:
        ass=make_ass(segments,start,end,width,height,style,offset,font_size,caption_x,caption_y)
        if ass:
            (Path(tmp)/'captions.ass').write_text(ass,encoding='utf-8')
            vf+=",ass=captions.ass"
        run(['-y','-ss',start,'-i',Path(video).resolve(),'-t',end-start,'-vf',vf,'-map','0:v:0','-map','0:a:0','-c:v','libx264','-preset','veryfast','-crf','22','-pix_fmt','yuv420p','-c:a','aac','-b:a','128k','-movflags','+faststart',output],cwd=tmp)
    output.with_suffix('.srt').write_text(srt,encoding='utf-8')

def extract_audio(video, dest, start=None, duration=None):
    args=['-y']
    if start is not None: args+=['-ss',start]
    args+=['-i',Path(video).resolve()]
    if duration is not None: args+=['-t',duration]
    run(args+['-map','0:a:0','-vn','-ac','1','-ar','16000','-c:a','pcm_s16le',dest])

def resolve_model(model, cache, offline, log):
    from huggingface_hub import snapshot_download
    def download_model(name,cache_dir,local_files_only=False,token=False):
        repo=f"Systran/faster-whisper-{name}"
        folder=snapshot_download(repo,cache_dir=cache_dir,local_files_only=local_files_only,token=token,allow_patterns=["config.json","preprocessor_config.json","model.bin","tokenizer.json","vocabulary.*"])
        if not all((Path(folder)/x).is_file() for x in ("model.bin","config.json","tokenizer.json")):
            raise RuntimeError("Model cache incomplete.")
        return folder
    if Path(model).is_dir():
        folder=Path(model).resolve()
        if not all((folder/x).is_file() for x in ('model.bin','config.json','tokenizer.json')):
            raise RuntimeError('Local model folder must contain model.bin, config.json and tokenizer.json.')
        log('Using local model folder (no network request).')
        return str(folder)
    cache=Path(cache).resolve(); cache.mkdir(parents=True,exist_ok=True)
    try:
        path=download_model(model,cache_dir=str(cache),local_files_only=True,token=False)
        log('Using cached model (no network request).'); return path
    except Exception as exc:
        if offline: raise RuntimeError('Model not cached. Turn off Offline mode once to download it, or select a local model folder.') from exc
    log(f'Downloading public {model} model. No account or API token required. Anonymous downloads can be rate limited.')
    return download_model(model,cache_dir=str(cache),token=False)

def cuda_available():
    import ctranslate2
    try: return ctranslate2.get_cuda_device_count()>0
    except Exception: return False

def speech(model_path, device, log):
    from faster_whisper import WhisperModel
    log(f'Loading model on {device.upper()}...')
    return WhisperModel(model_path,device=device,compute_type='float16' if device=='cuda' else 'int8',local_files_only=True)

def recognize(wm, audio, language, translate, duration, log, progress=False):
    raw, info=wm.transcribe(str(audio),language=language,task='translate' if translate else 'transcribe',beam_size=5,vad_filter=True,condition_on_previous_text=False,word_timestamps=False)
    segments=[]; last=-10
    for s in raw:
        if s.text.strip(): segments.append({'start':float(s.start),'end':float(s.end),'text':s.text.strip()})
        pct=int(s.end/max(duration,1)*100)
        if progress and pct>=last+10: log(f'Speech processing: {min(100,pct)}%'); last=pct
    return segments,info.language

def process(video, output, count=5, length=30, model='small', language=None, translate=True, layout='fit', height=1280, log=print, device='auto', offline=False, cache=None, ratio='9:16', style='Yellow', offset=0, precise=True, fallback=True, font_size=48, caption_x=.5, caption_y=.85):
    os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'
    os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    if offline: os.environ['HF_HUB_OFFLINE']='1'
    video=Path(video).resolve(); output=Path(output).resolve()
    if not video.is_file(): raise ValueError('Select a local video file first.')
    output.mkdir(parents=True,exist_ok=True)
    model_path=None
    def prepare_path():
        return resolve_model(model,cache or ROOT/'models',offline,log)
    chosen='cuda' if device=='cuda' or (device=='auto' and cuda_available()) else 'cpu'
    wm=None
    def infer(audio,lang,dur,progress=False):
        nonlocal wm,chosen,model_path
        if model_path is None: model_path=prepare_path()
        try:
            if wm is None: wm=speech(model_path,chosen,log)
            return recognize(wm,audio,lang,translate,dur,log,progress)
        except Exception as exc:
            if chosen!='cuda' or not fallback: raise
            log(f'GPU failed: {exc}. Retrying on CPU.')
            wm=None; chosen='cpu'
            import gc; gc.collect()
            wm=speech(model_path,chosen,log)
            return recognize(wm,audio,lang,translate,dur,log,progress)
    # LAZY_RECOVERY_V1
    from checkpoint_jobs import pipeline
    return pipeline(video=video,output=output,count=count,length=length,model=model,
        language=language,translate=translate,layout=layout,height=height,ratio=ratio,
        style=style,offset=offset,precise=precise,font_size=font_size,caption_x=caption_x,
        caption_y=caption_y,infer=infer,audio_profile=audio_profile,extract_audio=extract_audio,
        select_clips=select_clips,make_srt=make_srt,render=render,log=log)

if __name__=='__main__':
    p=argparse.ArgumentParser(description='I am LAZY local video editor')
    p.add_argument('video'); p.add_argument('output'); p.add_argument('--count',type=int,default=5); p.add_argument('--length',type=int,default=30); p.add_argument('--model',default='small'); p.add_argument('--language'); p.add_argument('--original',action='store_true'); p.add_argument('--layout',choices=['fit','crop'],default='fit'); p.add_argument('--height',type=int,choices=[1280,1920],default=1280); p.add_argument('--device',choices=['auto','cpu','cuda'],default='auto'); p.add_argument('--offline',action='store_true'); p.add_argument('--cache'); p.add_argument('--ratio',choices=['9:16','1:1','16:9'],default='9:16'); p.add_argument('--style',choices=list(STYLES),default='Yellow'); p.add_argument('--offset',type=float,default=0); p.add_argument('--fast-captions',action='store_true'); p.add_argument('--no-fallback',action='store_true'); p.add_argument('--download-only',action='store_true')
    p.add_argument('--font-size',type=float,default=48); p.add_argument('--caption-x',type=float,default=.5); p.add_argument('--caption-y',type=float,default=.85)
    a=p.parse_args(); os.environ['HF_HUB_DISABLE_IMPLICIT_TOKEN']='1'; os.environ['HF_HUB_DISABLE_TELEMETRY']='1'
    if a.offline: os.environ['HF_HUB_OFFLINE']='1'
    if a.download_only:
        resolve_model(a.model,a.cache or ROOT/'models',a.offline,print); print('Model ready.')
    else:
        process(a.video,a.output,max(1,a.count),max(5,a.length),a.model,a.language,not a.original,a.layout,a.height,device=a.device,offline=a.offline,cache=a.cache,ratio=a.ratio,style=a.style,offset=a.offset,precise=not a.fast_captions,fallback=not a.no_fallback,font_size=a.font_size,caption_x=a.caption_x,caption_y=a.caption_y)
