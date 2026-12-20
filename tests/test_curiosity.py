import sys, unittest, tempfile
from collections import Counter
from datetime import datetime
from pathlib import Path
from unittest.mock import patch
from zoneinfo import ZoneInfo
from PIL import Image
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import publisher as p
from scheduler import SLOTS,SLOT_IDS,due_slot
from editorial import valid_brief,load_plan
from magazine import chapter,timing,music_selection,music_credit
class Curiosity(unittest.TestCase):
    def setUp(self): self.config=p.read_json(p.CONFIG); self.ist=ZoneInfo("Asia/Kolkata")
    def now(self,h,m=0,day=20): return datetime(2026,12,day,h,m,tzinfo=self.ist)
    def test_schedule(self):
        c=self.config
        self.assertEqual(len(SLOTS),6)
        self.assertEqual(c["max_posts_per_day"],6)
        self.assertIsNone(due_slot(c,{},self.now(10,59)))
        for slot,time in zip(SLOT_IDS,SLOTS):
            h,m=map(int,time.split(":"))
            self.assertEqual(due_slot(c,{},self.now(h,m)),("2026-12-20",slot))
            for status in ("reserved","container_created","publishing","published","needs_review"):
                self.assertIsNone(due_slot(c,{"2026-12-20:"+slot:{"status":status}},self.now(h,m)))
        self.assertIsNone(due_slot(c,{},self.now(22,0,19)))
        self.assertIsNone(due_slot(c,{f"2026-12-20:{i}":{} for i in range(1,7)},self.now(22)))
        self.assertEqual(due_slot(c,{},self.now(12,59)),("2026-12-20","7"))
        self.assertEqual(due_slot(c,{},self.now(13)),("2026-12-20","8"))
        self.assertIn("10,30,50 * * * *",(p.ROOT/".github/workflows/publish.yml").read_text())
    def test_editorial_and_rendering(self):
        plan=load_plan("2026-12-20"); counts=Counter(); past={}
        with tempfile.TemporaryDirectory() as td:
            for slot,cfg in zip(SLOT_IDS,self.config["slots"]):
                item=p.choose([],past,"2026-12-20",slot)
                self.assertEqual(item["title"],plan[slot]["title"])
                self.assertTrue(valid_brief(item,cfg["topic"],"2026-12-20"))
                self.assertLessEqual(len(p.caption(item)),2100)
                self.assertIn(item["link"],p.caption(item))
                counts[item["media_type"]]+=1
                past["2026-12-20:"+slot]={"item":item}
                self.assertIsNone(p.choose([],past,"2026-12-20",slot))
                if item["media_type"]=="IMAGE":
                    with Image.open(p.render(item,Path(td)/(slot+".jpg"))) as im: self.assertEqual(im.size,(1080,1350))
                else:
                    self.assertEqual(len(timing(item)),7)
                    self.assertTrue(35<=sum(timing(item))<=60)
                    self.assertIn("CC0",music_credit(item))
                    self.assertTrue((p.ROOT/"assets"/"music"/(music_selection(item)+".m4a")).exists())
                    for n in range(7): self.assertEqual(chapter(item,n).size,(1080,1920))
        self.assertEqual(counts,{"IMAGE":2,"REELS":4})
    def test_bad_brief(self):
        item=load_plan("2026-12-20")["7"]
        self.assertFalse(valid_brief(dict(item,visuals=[]),item["topic"]))
        self.assertFalse(valid_brief(dict(item,beats=["bad"]),item["topic"]))
        self.assertFalse(valid_brief({"title":"headline"},item["topic"]))
    def test_voice_timing_and_text(self):
        from narration import scene_timing, speech_text
        preferred=[5,5,6,6,7,6,5]
        lengths=[4.0,5.2,5.8,6.1,8.3,5.5,4.0]
        times,tempo=scene_timing(lengths,preferred)
        self.assertTrue(35<=sum(times)<=60)
        self.assertTrue(all(t>=n/tempo+.75 for t,n in zip(times,lengths)))
        times,tempo=scene_timing([9.0]*7,[8]*7)
        self.assertLessEqual(sum(times),60)
        self.assertTrue(all(t>=9/tempo+.75 for t in times))
        self.assertGreater(tempo,1)
        with self.assertRaises(ValueError): scene_timing([60]*7,[9]*7)
        from narration import VOICE, LANGUAGE
        item=load_plan("2026-12-20")["9"]
        self.assertEqual((VOICE, LANGUAGE), ("hf_alpha","hi"))
        self.assertEqual(speech_text(item,"how"),item["narration_hi"]["how"])
        self.assertIn("वासुकि",speech_text(item,"how"))
        self.assertIn("AI-generated Hindi voice",p.caption(item))
        for malformed in ({},item["story"],dict(item["narration_hi"],how="English fallback is not allowed")):
            self.assertFalse(valid_brief(dict(item,narration_hi=malformed),item["topic"]))
            with self.assertRaises(ValueError):
                speech_text(dict(item,narration_hi=malformed),"how")
    def test_full_animation_and_script_schema(self):
        from process_animation import frame
        from PIL import ImageChops
        item=load_plan("2026-12-20")["9"]
        self.assertIsNotNone(ImageChops.difference(frame(item,3,0,6,[]),frame(item,3,3,6,[])).getbbox())
        history=load_plan("2026-12-20")["7"]
        motion=[{"kind":"reveal","actors":[{"label":"Stone inscription","icon":"stone"},{"label":"Compare scripts","icon":"book"}]} for _ in range(7)]
        self.assertTrue(valid_brief(dict(history,motion=motion),history["topic"]))
        self.assertEqual(frame(dict(history,motion=motion),3,1,6,[]).size,(720,1280))
        self.assertFalse(valid_brief(dict(history,motion=[{"kind":"unknown","actors":[]}]*7),history["topic"]))
    def test_light_reel_palette(self):
        from process_animation import frame, PAPER, TEAL, BG, INK, GOLD, MUTED
        plan=load_plan("2026-12-20")
        for slot in ("9","10","11"):
            for n in range(7):
                im=frame(plan[slot],n,2,6,[])
                self.assertTrue(min(im.getpixel((10,200)))>=220)
        def lum(c):
            v=[x/255 for x in c]
            return sum(a*(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for a,x in zip((.2126,.7152,.0722),v))
        for color in (PAPER,TEAL,GOLD,MUTED):
            for backdrop in (BG,INK,(241,239,233)):
                self.assertGreater((lum(backdrop)+.05)/(lum(color)+.05),4.5)
    def test_wikipedia_source_and_mythology(self):
        plan=load_plan("2026-12-20")
        for item in plan.values():
            self.assertTrue(valid_brief(item,item["topic"]))
            self.assertFalse(valid_brief(dict(item,source="Unknown"),item["topic"]))
            self.assertFalse(valid_brief(dict(item,link="https://example.org/wiki/Test"),item["topic"]))
        item=plan["9"]
        self.assertEqual(item["category"],"MYTHOLOGY")
        self.assertIn("traditional sacred narrative",p.caption(item))
        self.assertIn("#SamudraManthan",p.caption(item))
    def test_old_or_future_slot_rejected(self):
        with tempfile.TemporaryDirectory() as td:
            hist=Path(td)/"history.json";p.write_json(hist,{})
            with patch.object(p,"HISTORY",hist),patch.object(p,"choose") as choose,patch.object(p,"due_slot",return_value=("2026-12-20","7")):
                self.assertIsNone(p.prepare(self.config,"1"))
                self.assertIsNone(p.prepare(self.config,"8",scheduled_day="2026-12-20"))
                choose.assert_not_called()
