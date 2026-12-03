import unittest, sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from engine import select_clips, make_srt, timestamp
import numpy as np
class Tests(unittest.TestCase):
    def test_time(self): self.assertEqual(timestamp(3661.123),'01:01:01,123')
    def test_subtitle(self): self.assertIn('00:00:00,000 --> 00:00:01,000',make_srt([{'start':1,'end':3,'text':'Hello'}],2,4))
    def test_clips(self):
        e=np.ones(100)*.05;e[40:50]=.6
        clips=select_clips([{'start':40,'end':44,'text':'No way! Haha!'}],e,100,3,20)
        self.assertEqual(len(clips),3)
        self.assertTrue(clips[0]['start']<=40<clips[0]['end'])
        for i,a in enumerate(clips):
            for b in clips[i+1:]: self.assertLessEqual(min(a['end'],b['end']),max(a['start'],b['start']))
if __name__=='__main__': unittest.main()

class V02Tests(unittest.TestCase):
    def test_caption_earlier(self):
        s=[{'start':10.5,'end':12,'text':'Hello'}]
        self.assertIn('00:00:00,200 --> 00:00:01,700',make_srt(s,10,15,offset=-0.3))
    def test_caption_clamp(self):
        s=[{'start':10.1,'end':12,'text':'Hello'}]
        self.assertIn('00:00:00,000 --> 00:00:01,500',make_srt(s,10,15,offset=-0.5))
    def test_caption_outside(self):
        self.assertEqual(make_srt([{'start':1,'end':2,'text':'Hi'}],5,8), '')

class V03Tests(unittest.TestCase):
    def test_position_and_scale(self):
        from engine import caption_geometry, output_size
        self.assertEqual(output_size(1280,'16:9'),(1280,720))
        self.assertEqual(caption_geometry(720,1280,48,.25,.4),(48,180,512))
        self.assertEqual(caption_geometry(1080,1920,48,.25,.4),(72,270,768))
    def test_ass(self):
        from engine import make_ass
        s=[{'start':10.5,'end':12,'text':'Hello {test}'}]
        a=make_ass(s,10,15,720,1280,offset=-.3,font_size=50,caption_x=.25,caption_y=.4)
        self.assertIn('0:00:00.20,0:00:01.70',a)
        self.assertIn(r'{\an5\pos(180,512)}',a)
        self.assertIn('Arial,50,',a)
        self.assertIn('｛test｝',a)
    def test_position_validation(self):
        from engine import caption_geometry
        with self.assertRaises(ValueError): caption_geometry(720,1280,300,.5,.5)
        with self.assertRaises(ValueError): caption_geometry(720,1280,50,1.1,.5)
