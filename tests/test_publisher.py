import sys
import tempfile
import unittest
from datetime import datetime, timezone
from pathlib import Path
from unittest.mock import patch
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import publisher as p

class Tests(unittest.TestCase):
    def test_rss(self):
        xml = b'<rss><channel><item><title>Recent discovery</title><link>https://example.org/a</link><pubDate>Thu, 17 Dec 2026 10:00:00 GMT</pubDate></item><item><title>Old discovery</title><link>https://example.org/b</link><pubDate>Mon, 01 Jan 2024 00:00:00 GMT</pubDate></item></channel></rss>'
        items = p.parse_feed(xml,{"name":"Source","category":"AI"},datetime(2026,12,19,tzinfo=timezone.utc),21)
        self.assertEqual([x["title"] for x in items],["Recent discovery"])

    def test_no_repeat(self):
        items=p.evergreen()
        past={"2026-12-19:1":{"item":items[0]}}
        self.assertNotEqual(p.choose(items,past,"2026-12-19","2")["id"],items[0]["id"])

    def test_render(self):
        with tempfile.TemporaryDirectory() as temp:
            image = p.render(p.evergreen()[0],Path(temp)/"card.jpg")
            with Image.open(image) as im:
                self.assertEqual(im.size,(1080,1350))
                self.assertEqual(im.format,"JPEG")

    def test_login_hosts_and_identity(self):
        g=p.Graph("test-token","v27.0","unified")
        self.assertEqual(g.host,"https://graph.facebook.com")
        self.assertEqual(p.Graph("test-token","v27.0","instagram").host,"https://graph.instagram.com")
        with self.assertRaises(p.GraphError):
            p.Graph("test-token","v27.0","https://evil.example")
        with patch.object(g,"call",return_value={"id":"123","username":"astraa.universe"}):
            self.assertEqual(p.verify_account(g,"123","@Astraa.universe"),"astraa.universe")
            with self.assertRaises(p.GraphError):
                p.verify_account(g,"123","wrong.account")

    def test_graph_two_step(self):
        g=p.Graph("test-token","v27.0")
        events=[]
        with patch.object(g,"call",side_effect=[{"id":"123"},{"status_code":"FINISHED"},{"id":"456"}]) as call:
            media=g.publish("999","https://example.org/a.jpg","caption","alt",lambda s,c:events.append((s,c)))
        self.assertEqual(media,"456")
        self.assertEqual(events,[("container_created","123"),("publishing","123")])
        self.assertEqual([x.args[0:2] for x in call.call_args_list],[("POST","999/media"),("GET","123"),("POST","999/media_publish")])

    def test_reel_graph_two_step(self):
        g=p.Graph("test-token","v27.0")
        with patch.object(g,"call",side_effect=[{"id":"123"},{"status_code":"FINISHED"},{"id":"456"}]) as call:
            media=g.publish("999","https://example.org/a.mp4","caption","alt",lambda s,c:None,media_type="REELS")
        self.assertEqual(media,"456")
        self.assertEqual(call.call_args_list[0].args[2],{"video_url":"https://example.org/a.mp4","caption":"caption","media_type":"REELS","share_to_feed":"true"})

    @patch("topic_reel.make_reel")
    def test_reservation_same_slot_and_cap(self, mocked_reel):
        with tempfile.TemporaryDirectory() as temp:
            hist=Path(temp)/"history.json"; p.write_json(hist,{})
            with patch.object(p,"HISTORY",hist),patch.object(p,"PUBLIC",Path(temp)/"public"),patch.object(p,"local_day",return_value="2026-12-19"),patch.object(p,"fetch_items",return_value=[]):
                cfg=p.read_json(p.CONFIG)
                for slot in map(str,range(1,13)):
                    self.assertEqual(p.prepare(cfg,slot),f"2026-12-19:{slot}")
                self.assertEqual(mocked_reel.call_count,5)
                self.assertIsNone(p.prepare(cfg,"1"))
                self.assertIsNone(p.prepare(cfg,"13"))
                self.assertEqual(len(p.read_json(hist)),12)
                self.assertEqual(len({r["item"]["id"] for r in p.read_json(hist).values()}),12)

    def test_editorial_mix(self):
        from collections import Counter
        hist={}
        for i in range(1,13):
            slot=str(i)
            item=p.choose([],hist,"today",slot)
            self.assertIn(item["explanation"],p.caption(item))
            self.assertIn(item["link"],p.caption(item))
            hist["today:"+slot]={"item":item}
        counts=Counter((x["item"]["topic"],x["item"]["media_type"]) for x in hist.values())
        for topic,n in [("AI & ROBOTICS",3),("SPACE & ASTRONOMY",3),("FUTURE TECH",1)]:
            self.assertEqual(counts[topic,"IMAGE"],n)
            self.assertEqual(counts[topic,"REELS"],min(2,n))

    def test_reject_headline_only_and_unrelated_facts(self):
        example={"topic":"AI & ROBOTICS","title":"Unexplained headline","category":"NEWS","source":"Example","link":"https://example.org/a","date":"2026-12-20"}
        with patch.object(p,"load_plan",return_value={"1":example}):
            item=p.choose([example],{},"2026-12-20","1")
            self.assertNotEqual(item["title"],example["title"])
            self.assertIn("How it works",p.caption(item))
            self.assertIn("Key fact",p.caption(item))
        hist={str(i):{"item":v} for i,v in enumerate(p.evergreen())}
        with patch.object(p,"load_plan",return_value={}):
            self.assertIsNone(p.choose([example],hist,"2026-12-20","1"))

    def test_verified_daily_brief_and_formats(self):
        from editorial import valid_brief, load_plan
        from topic_reel import chapter
        plan=load_plan("2026-12-20")
        config=p.read_json(p.CONFIG)
        hist={}
        with tempfile.TemporaryDirectory() as temp:
            for i in range(1,13):
                slot=str(i)
                item=p.choose([],hist,"2026-12-20",slot)
                self.assertEqual(item["title"],plan[slot]["title"])
                self.assertTrue(valid_brief(item,config["slots"][i-1]["topic"],"2026-12-20"))
                self.assertLessEqual(len(p.caption(item)),2100)
                self.assertIn("Example",p.caption(item))
                hist["2026-12-20:"+slot]={"item":item}
                if item["media_type"]=="IMAGE":
                    p.render(item,Path(temp)/f"{i}.jpg")
                else:
                    for scene in range(6):
                        self.assertEqual(chapter(item,scene).size,(720,1280))
        self.assertFalse(valid_brief(dict(plan["2"],date="2025-12-01"),plan["2"]["topic"],"2026-12-20"))

    def test_schedule_matches_config(self):
        from scheduler import SLOTS, due_slot
        cfg = p.read_json(p.CONFIG)
        self.assertEqual(len(SLOTS), 12)
        self.assertEqual(cfg["max_posts_per_day"], 12)
        workflow = (p.ROOT / ".github/workflows/publish.yml").read_text()
        self.assertIn("- cron: '15,35,55 * * * *'", workflow)
        self.assertIn("python3 scheduler.py --github-output", workflow)
        from zoneinfo import ZoneInfo
        ist = ZoneInfo("Asia/Kolkata")
        for i, time in enumerate(SLOTS, 1):
            h, m = map(int, time.split(":"))
            now = datetime(2026,12,19,h,m,tzinfo=ist)
            key = f"2026-12-19:{i}"
            self.assertEqual(due_slot(cfg, {}, now), ("2026-12-19", str(i)))
            for status in ("reserved", "publishing", "published", "needs_review", "container_created"):
                self.assertIsNone(due_slot(cfg, {key: {"status": status}}, now))
        # First missed trigger is recoverable at every subsequent wake-up.
        for hour, minute in [(20,45),(21,5),(21,25),(21,45),(22,5),(22,25)]:
            self.assertEqual(due_slot(cfg, {}, datetime(2026,12,19,hour,minute,tzinfo=ist)), ("2026-12-19","11"))
        # A previous day's missing slot cannot consume today's quota.
        self.assertIsNone(due_slot(cfg, {}, datetime(2026,12,20,0,44,tzinfo=ist)))
        self.assertEqual(due_slot(cfg, {}, datetime(2026,12,20,0,45,tzinfo=ist)), ("2026-12-20","1"))
        # Do not catch up older slots after their successor becomes due.
        self.assertEqual(due_slot(cfg, {}, datetime(2026,12,19,22,45,tzinfo=ist)), ("2026-12-19","12"))

    def test_stale_scheduled_prepare_skips_before_fetching_or_rendering(self):
        with tempfile.TemporaryDirectory() as temp:
            hist = Path(temp)/"history.json"; p.write_json(hist,{})
            with patch.object(p,"HISTORY",hist), patch.object(p,"local_day",return_value="2026-12-19"), patch.object(p,"fetch_items") as fetch, patch.object(p,"due_slot",return_value=("2026-12-19","12")):
                self.assertIsNone(p.prepare(p.read_json(p.CONFIG),"11",scheduled_day="2026-12-19"))
                fetch.assert_not_called()
                self.assertEqual(p.read_json(hist),{})

    def test_fail_on_container_error(self):
        g=p.Graph("test-token","v27.0")
        with patch.object(g,"call",side_effect=[{"id":"123"},{"status_code":"ERROR"}]) as call:
            with self.assertRaises(p.GraphError):
                g.publish("999","https://example.org/a.jpg","caption","alt",lambda s,c:None)
        self.assertEqual(call.call_count,2)

if __name__=="__main__": unittest.main()
