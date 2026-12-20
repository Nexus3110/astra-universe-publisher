"""Regression checks for voice-only original animations."""
import unittest
from unittest.mock import patch
from PIL import ImageDraw, ImageChops
from editorial import load_plan, MOTION_ICONS
from process_animation import frame, actor_icon, W, H
from magazine import timing
from publisher import caption
from PIL import Image

class VoiceOnly(unittest.TestCase):
    def test_new_subjects_have_motion_without_explanatory_text(self):
        plan=load_plan("2026-12-21")
        # These fixtures may be removed once the daily plan retention changes.
        if not plan:self.skipTest("December 21 plan fixture no longer retained")
        original=ImageDraw.ImageDraw.text
        for slot in ("7","9","10","11"):
            item=plan[slot];written=[]
            def observe(draw,xy,text,*args,**kwargs):
                written.append(text)
                return original(draw,xy,text,*args,**kwargs)
            for n in range(7):
                with patch.object(ImageDraw.ImageDraw,"text",observe):
                    a=frame(item,n,.7,6,[])
                    b=frame(item,n,3.3,6,[])
                self.assertEqual(a.size,(W,H))
                self.assertIsNotNone(ImageChops.difference(a.crop((28,174,692,1107)),b.crop((28,174,692,1107))).getbbox(),(slot,n))
            self.assertTrue(set(written)<={"ASTRA UNIVERSE","@astraa.universe","Wikipedia","ILLUSTRATION","THOUGHT EXPERIMENT","SACRED NARRATIVE"})
            self.assertTrue(35<=sum(timing(item))<=60)
            self.assertNotIn(item["story"]["what"],caption(item))
            self.assertNotIn(item["narration_hi"]["what"],caption(item))
            self.assertIn("AI-generated Hindi voice",caption(item))
    def test_every_approved_icon_can_render(self):
        for icon in MOTION_ICONS:
            im=Image.new("RGB",(W,H),"white")
            actor_icon(ImageDraw.Draw(im),icon,360,640,95,(83,105,108),1.7)

if __name__=="__main__":unittest.main()
