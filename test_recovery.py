import os, sys, tempfile, unittest, subprocess
from pathlib import Path
from unittest.mock import patch
import numpy as np
import checkpoint_jobs as c


def run_pipeline(root, calls, stop=None, **options):
    root=Path(root); video=root/'video.mp4'; out=root/'clips_test'
    def profile(v): calls.append('profile'); return np.ones(125),125.
    def extract(v,p,a,b): calls.append(('extract',a)); Path(p).write_text(str(a))
    def infer(audio,lang,dur,progress=False):
        a=float(Path(audio).read_text()); calls.append(('infer',a))
        if stop=='kill' and a==58: os._exit(23)
        if stop=='pause' and a==0: c.request_pause(os.environ['LAZY_PAUSE_FILE'])
        return [dict(start=3,end=4,text='Hi')], 'ko'
    def select(s,e,d,n,l): calls.append('select');return [dict(start=0,end=15,score=10),dict(start=65,end=80,score=10)]
    def render(v,p,clip,*args):
        calls.append(('render',clip['start']))
        if stop=='render' and clip['start']==65: raise RuntimeError('interrupted')
        p.write_bytes(b'mp4');p.with_suffix('.srt').write_text('caption')
    opts=dict(video=video,output=out,count=2,length=15,model='small',language='ko',translate=True,layout='fit',height=1280,ratio='9:16',style='Yellow',offset=0,precise=True,font_size=48,caption_x=.5,caption_y=.85,infer=infer,audio_profile=profile,extract_audio=extract,select_clips=select,make_srt=lambda *a:'caption',render=render,log=lambda s:None)
    opts.update(options); return c.pipeline(**opts)

class RecoveryTests(unittest.TestCase):
    def setUp(self):
        self.t=tempfile.TemporaryDirectory();self.root=Path(self.t.name);(self.root/'video.mp4').write_bytes(b'video');self.out=self.root/'clips_test'
    def tearDown(self):self.t.cleanup()
    def test_process_death(self):
        p=subprocess.run([sys.executable,__file__,'kill',str(self.root)])
        self.assertEqual(p.returncode,23); self.assertEqual(len(c.read_json(self.out/c.STATE)['chunks']),1)
        calls=[];run_pipeline(self.root,calls);self.assertNotIn('profile',calls);self.assertIn(('infer',58.),calls);self.assertTrue(c.read_json(self.out/c.STATE)['finished'])
    def test_pause(self):
        self.out.mkdir(); marker=c.pause_file(self.out)
        with patch.dict(os.environ,{'LAZY_PAUSE_FILE':str(marker)}):
            with self.assertRaises(SystemExit) as ex:run_pipeline(self.root,[],stop='pause')
            self.assertEqual(ex.exception.code,c.PAUSED)
        self.assertEqual(len(c.read_json(self.out/c.STATE)['chunks']),1);run_pipeline(self.root,[])
    def test_clip_resume(self):
        with self.assertRaises(RuntimeError):run_pipeline(self.root,[],stop='render')
        calls=[];run_pipeline(self.root,calls);self.assertNotIn(('render',0),calls);self.assertFalse(any(isinstance(x,tuple) and x[0]=='infer' for x in calls))
    def test_clone(self):
        c.record_job(self.out,[str(self.root/'video.mp4'),str(self.out),'--style','Yellow','--offset','0','--font-size','48','--caption-x','.5','--caption-y','.85'])
        run_pipeline(self.root,[]);new=self.root/'clips_new';c.clone_for_captions(self.out,new,{'--style':'Pink'})
        calls=[];run_pipeline(self.root,calls,output=new,style='Pink');self.assertFalse(any(isinstance(x,tuple) and x[0]=='infer' for x in calls));self.assertTrue((self.out/'clip_01.mp4').exists())
    def test_changed_video(self):
        run_pipeline(self.root,[]);(self.root/'video.mp4').write_bytes(b'changed')
        with self.assertRaises(ValueError):run_pipeline(self.root,[])
    def test_lock(self):
        with c.job_lock(self.out):
            with self.assertRaises(RuntimeError):
                with c.job_lock(self.out):pass

if __name__=='__main__':
    if len(sys.argv)>2 and sys.argv[1]=='kill':run_pipeline(sys.argv[2],[],stop='kill')
    else:unittest.main()
