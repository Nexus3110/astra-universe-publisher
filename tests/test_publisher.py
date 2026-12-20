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
