"""ASTRA UNIVERSE: news cards, safety ledger, official Instagram publisher."""
from __future__ import annotations

import argparse
import hashlib
import html
import json
import os
import re
import sys
import subprocess
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path
from zoneinfo import ZoneInfo
from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent
CONFIG = ROOT / "config.json"
HISTORY = ROOT / "state/history.json"
PUBLIC = ROOT / "public"
PREVIEW = ROOT / "preview"
GRAPH_HOSTS = {"unified": "https://graph.facebook.com", "facebook": "https://graph.facebook.com", "instagram": "https://graph.instagram.com"}
from scheduler import SLOTS, due_slot
from editorial import valid_brief, load_plan, fallback_briefs

def read_json(path: Path):
    return json.loads(path.read_text(encoding="utf-8"))

def write_json(path: Path, payload):
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    tmp.replace(path)

def clean(s):
    return re.sub(r"\s+", " ", html.unescape(s or "")).strip()

def key_for(title):
    normalized = re.sub(r"[^\w]+", " ", title.casefold()).strip()
    return hashlib.sha256(normalized.encode()).hexdigest()[:24]

def parse_date(value):
    if not value:
        return None
    try:
        result = parsedate_to_datetime(value)
    except (ValueError, TypeError, OverflowError):
        try:
            result = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    return result.replace(tzinfo=timezone.utc) if result.tzinfo is None else result.astimezone(timezone.utc)

def kid(element, *names):
    for child in element:
        if child.tag.rsplit("}", 1)[-1] in names:
            return child
    return None

def node_text(node, *names):
    match = kid(node, *names)
    return clean("".join(match.itertext())) if match is not None else ""

def parse_feed(xml, source, now, freshness):
    root = ET.fromstring(xml)
    found = []
    channel = kid(root, "channel")
    issued = parse_date(node_text(channel, "lastBuildDate","pubDate")) if channel is not None else None
    for entry in root.iter():
        if entry.tag.rsplit("}", 1)[-1] not in ("item", "entry"):
            continue
        title = node_text(entry, "title")
        link_elem = kid(entry, "link")
        link = clean(link_elem.attrib.get("href") or link_elem.text) if link_elem is not None else ""
        date = parse_date(node_text(entry, "pubDate", "published", "updated", "date")) or issued
        if not date or date < now - timedelta(days=freshness) or date > now + timedelta(days=1):
            continue
        if not title or len(title) > 240 or urllib.parse.urlsplit(link).scheme != "https":
            continue
        found.append({"topic":source.get("topic",source["category"]), "id": key_for(title), "title": title, "source": source["name"], "category": source["category"], "link": link, "date": date.date().isoformat()})
    return found

def fetch_items(config):
    items = []
    now = datetime.now(timezone.utc)
    for src in config["feeds"]:
        try:
            if urllib.parse.urlsplit(src["url"]).scheme != "https":
                continue
            req = urllib.request.Request(src["url"], headers={"User-Agent":"AstraUniversePublisher/1.0 (public RSS reader)"})
            with urllib.request.urlopen(req, timeout=18) as response:
                data = response.read(4_000_001)
                if len(data) > 4_000_000:
                    raise ValueError("Feed too large")
            items.extend(parse_feed(data, src, now, config["freshness_days"]))
        except (OSError, ValueError, ET.ParseError):
            print(f"Feed unavailable: {src['name']}", file=sys.stderr)
    return sorted(items, key=lambda x:x["date"], reverse=True)

def evergreen():
    return [dict(item, id=key_for(item["title"]), explanation=item["what"]) for item in fallback_briefs()]

def choose(items, history, day, slot):
    plan = read_json(CONFIG)["slots"][int(slot)-1]
    topic = plan["topic"]
    seen = {r["item"]["id"] for r in history.values() if "item" in r}
    seen |= {key_for(r["item"]["title"]) for r in history.values() if "item" in r and r["item"].get("title")}
    brief = load_plan(day).get(slot)
    if valid_brief(brief, topic, day) and key_for(brief["title"]) not in seen:
        return dict(brief, **plan, id=key_for(brief["title"]), explanation=brief["what"])
    for item in evergreen():
        if valid_brief(item, topic, day) and item["id"] not in seen:
            return dict(item, **plan)
    # Headline-only RSS items cannot meet the editorial standard.
    return None

def label(item):
    return {"RESEARCH PREPRINT":"PREPRINT","RESEARCH":"RESEARCH","DISCOVERY":"DISCOVERY","FACT":"FACT","NEWS":"NEWS"}.get(item["category"],"EXPLAINER")

def font(size, bold=False):
    candidates = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf" if bold else "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
        "DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf",
    ]
    for candidate in candidates:
        try: return ImageFont.truetype(candidate, size)
        except OSError: pass
    return ImageFont.load_default(size=size)

def wrap_text(draw, title, f, width):
    words, lines, current = title.split(), [], ""
    for word in words:
        test = (current + " " + word).strip()
        if draw.textlength(test, font=f) <= width:
            current = test
            continue
        if current:
            lines.append(current)
        current = ""
        for ch in word:
            if current and draw.textlength(current + ch, font=f) > width:
                lines.append(current)
                current = ""
            current += ch
    if current: lines.append(current)
    return lines

def render_announcement(item, path, brand):
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1080, 1350), "#090E18")
    d = ImageDraw.Draw(img, "RGBA")
    accent = "#82CFFF"
    # Original constellation/orbit graphic, rendered from code.
    for r in range(300, 40, -16):
        opacity = max(15, 70 - r//6)
        d.ellipse((540-r, 390-r, 540+r, 390+r), outline=(96,181,255,opacity), width=2)
    d.ellipse((255, 311, 825, 469), outline=(130,207,255,140), width=3)
    d.polygon([(540,220),(450,476),(540,421),(630,476)],fill=(242,247,255,255))
    d.ellipse((728, 347, 742, 361),fill=(146,218,255,255))
    d.text((74,63),brand,font=font(30,True),fill="#FFFFFF")
    d.text((1006,74),"AUTOMATION",font=font(24,True),fill=accent,anchor="ra")
    d.line((74,135,1006,135),fill="#283953",width=2)
    for size in range(74,39,-2):
        f = font(size,True)
        lines = wrap_text(d,item["title"],f,930)
        leading=int(size*1.24)
        if len(lines)*leading < 455: break
    y=660
    for line in lines:
        d.text((74,y),line,font=f,fill="#F7F8FE");y+=leading
    d.line((74,1180,1006,1180),fill="#283953",width=2)
    d.text((74,1201),"Created with GPT Astra",font=font(31,True),fill=accent)
    d.text((74,1250),"Published by AutoAstraa",font=font(26),fill="#B6C4D9")
    d.text((1006,1280),"@astraa.universe",font=font(23,True),fill=accent,anchor="ra")
    img.save(path,"JPEG",quality=91,optimize=True)
    return path

def fit_text(draw, text, bounds, start, floor, fill, bold=False):
    x, y, width, height = bounds
    for size in range(start, floor-1, -1):
        f = font(size, bold)
        lines = wrap_text(draw, text, f, width)
        leading = int(size*1.24)
        if len(lines)*leading <= height:
            for i,line in enumerate(lines):
                draw.text((x,y+i*leading),line,font=f,fill=fill)
            return
    raise ValueError("Editorial text exceeds the designed layout")

def render(item, path, brand="ASTRA UNIVERSE"):
    if item.get("category") == "AUTOMATION" and item.get("custom_caption"):
        return render_announcement(item,path,brand)
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1080, 1350), "#0B1020")
    d = ImageDraw.Draw(img)
    accent = {"AI & ROBOTICS":"#81B9FF","SPACE & ASTRONOMY":"#B4D9FF","FUTURE TECH":"#73E4CC"}.get(item["topic"], "#A7B5D6")
    d.text((64,58),brand,font=font(29,True),fill="#F5F8FF")
    d.text((1016,62),label(item),font=font(24,True),fill=accent,anchor="ra")
    d.line((64,111,1016,111),fill="#344158",width=2)
    d.text((64,139),item["topic"],font=font(27,True),fill=accent)
    fit_text(d,item["title"],(64,193,952,228),72,38,"#F5F8FF",True)
    labels = ("WHAT IT IS", "HOW IT WORKS", "WHY IT MATTERS", "KEY FACT")
    for i,(heading,point) in enumerate(zip(labels,item["screen"])):
        y=443+i*181
        d.rounded_rectangle((64,y,1016,y+162),radius=17,fill="#172237",outline="#304259",width=2)
        d.text((87,y+18),heading,font=font(24,True),fill=accent)
        fit_text(d,point,(87,y+57,901,95),37,25,"#F1F5FA")
    d.line((64,1188,1016,1188),fill="#344158",width=2)
    source = item["source"] + (" / " + item["date"] if item.get("date") else "")
    fit_text(d,source,(64,1210,952,40),27,20,accent,True)
    d.text((64,1270),"Full explanation and source in caption.",font=font(25),fill="#A7B5D6")
    d.text((1016,1314),"@astraa.universe",font=font(22,True),fill="#F5F8FF",anchor="ra")
    img.save(path,"JPEG",quality=92,optimize=True)
    return path

def caption(item):
    if item.get("custom_caption"):
        return item["custom_caption"][:2100]
    tags = {"AI & ROBOTICS":"#AI #Robotics #MachineLearning",
            "SPACE & ASTRONOMY":"#Space #Astronomy #SpaceScience",
            "FUTURE TECH":"#FutureTech #Engineering #Innovation"}
    topic = item["topic"]
    parts = [item["title"]]
    if label(item)=="PREPRINT":
        parts.append("Research preprint. Findings may still be awaiting peer review.")
    if item.get("date"):
        parts.append("Source publication date: "+item["date"])
    for key,heading in (("what","What it is"),("how","How it works"),("why","Why it matters"),("example","Example"),("fact","Key fact")):
        parts.append(heading+" — "+item[key])
    parts.append("Source: "+item["source"]+"\n"+item["link"])
    parts.append("Follow @astraa.universe for science and engineering, explained.\n#AstraUniverse "+tags[topic])
    result = "\n\n".join(parts)
    if len(result) > 2100:
        raise ValueError("Editorial caption exceeds limit")
    return result

def make_preview(config):
    out = PREVIEW
    out.mkdir(exist_ok=True)
    posts = evergreen()[:5]
    for i, item in enumerate(posts,1):
        render(item, out / f"post-{i}.jpg",config["brand"])
        (out / f"post-{i}.txt").write_text(caption(item),encoding="utf-8")
    cards = "".join(f'<article><img src="post-{i}.jpg" alt="{html.escape(p["title"])}"><h3>{html.escape(p["title"])}</h3><p>{html.escape(caption(p)).replace(chr(10),"<br>")}</p></article>' for i,p in enumerate(posts,1))
    (out/"index.html").write_text('<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Astra Universe · Preview</title><style>body{background:#0e1015;color:#f4f5f8;font:16px system-ui;margin:0}main{max-width:1200px;margin:auto;padding:32px}h1{letter-spacing:.04em}small{color:#92b0ff}section{display:grid;grid-template-columns:repeat(auto-fit,minmax(260px,1fr));gap:16px}article{border:1px solid #353943;background:#161923;border-radius:14px;overflow:hidden}img{width:100%;display:block}p,h3{margin:16px}p{font-size:14px;line-height:1.5;overflow-wrap:anywhere}</style><main><small>DRY RUN · NO INSTAGRAM POSTING</small><h1>ASTRA UNIVERSE</h1><p>Five example posts. These are evergreen educational previews, not live news.</p><section>'+cards+'</section></main></html>',encoding="utf-8")
    print(f"Created 5 preview posts in {out}")

def local_day(config):
    return datetime.now(ZoneInfo(config["timezone"])).date().isoformat()

def prepare(config, slot, manual=False, scheduled_day=None):
    if slot not in {str(i) for i in range(1, len(SLOTS)+1)}:
        print("Invalid daily slot; skipping.")
        return None
    history = read_json(HISTORY)
    day = local_day(config)
    if scheduled_day is not None:
        if due_slot(config, history, datetime.now(ZoneInfo(config["timezone"]))) != (scheduled_day, slot) or day != scheduled_day:
            print("Scheduled slot is no longer eligible; skipping.")
            return None
    run_key = f"{day}:{slot}"
    if run_key in history:
        print("Slot already reserved or published; skipping to prevent duplicates.")
        return None
    max_per_day = min(len(SLOTS),int(config["max_posts_per_day"]))
    if sum(k.startswith(day+":") for k in history) >= max_per_day:
        print("Daily cap reached; skipping.")
        return None
    if manual:
        request = read_json(ROOT / ".github/manual-post.json")
        if request.get("date") != day or str(request.get("slot")) != slot:
            print("Manual request not scheduled for this date/slot; skipping.")
            return None
        item = request["item"]
        if item["id"] in {r["item"]["id"] for r in history.values() if "item" in r}:
            print("Manual announcement already processed; skipping.")
            return None
    else:
        item = choose([], history, day, slot)
    if not item:
        print("No unique suitable content; skipping rather than fabricate or repeat.")
        return None
    if item.get("media_type") == "REELS":
        from project_reel import render_reel
        filename = f"{day}-{slot}-{item['id']}.mp4"
        if manual:
            render_reel(PUBLIC/filename)
        else:
            from topic_reel import make_reel
            make_reel(item, PUBLIC/filename)
    else:
        filename = f"{day}-{slot}-{item['id']}.jpg"
        render(item, PUBLIC/filename, config["brand"])
    history[run_key] = {"status":"reserved","item":item,"file":f"public/{filename}","caption":caption(item)}
    write_json(HISTORY,history)
    print(run_key)
    return run_key

class GraphError(Exception):
    pass

class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

class Graph:
    def __init__(self, token, version, login_mode=None):
        if not token:
            raise GraphError("Instagram token missing")
        if not re.fullmatch(r"v\d+\.\d+", version):
            raise GraphError("Invalid API version")
        mode = (login_mode or os.environ.get("META_LOGIN_MODE") or "unified").strip().lower()
        if mode not in GRAPH_HOSTS:
            raise GraphError("Invalid Meta login mode")
        self.host = GRAPH_HOSTS[mode]
        self.token = token
        self.version = version
        self.opener = urllib.request.build_opener(NoRedirect())
    def call(self, method, path, params=None):
        if not re.fullmatch(r"[A-Za-z0-9_/]+",path):
            raise GraphError("Invalid endpoint")
        url = f"{self.host}/{self.version}/{path}"
        payload = urllib.parse.urlencode(params or {}).encode()
        data = None
        if method == "GET":
            if payload: url += "?" + payload.decode()
        else:
            data = payload
        request = urllib.request.Request(url, data=data, method=method, headers={"Authorization":"Bearer "+self.token,"Content-Type":"application/x-www-form-urlencoded"})
        try:
            with self.opener.open(request, timeout=30) as response:
                return json.load(response)
        except urllib.error.HTTPError as e:
            # Never log the full request, credentials, or an external response body.
            try:
                err = json.load(e).get("error",{})
                code, subcode = int(err.get("code",0)), int(err.get("error_subcode",0))
            except (ValueError, TypeError, AttributeError):
                code, subcode = 0,0
            raise GraphError(f"Meta HTTP {e.code}; error code {code}, subcode {subcode}.") from None
        except (OSError, ValueError):
            raise GraphError("Meta request failed or returned an invalid response.") from None

    def publish(self, user_id, image_url, text, alt, ledger_callback, media_type="IMAGE"):
        if media_type == "REELS":
            params = {"video_url":image_url,"caption":text,"media_type":"REELS","share_to_feed":"true"}
        elif media_type == "IMAGE":
            params = {"image_url":image_url,"caption":text,"alt_text":alt}
        else:
            raise GraphError("Unsupported media type")
        result = self.call("POST",f"{user_id}/media",params)
        container = str(result.get("id",""))
        if not container.isdigit():
            raise GraphError("Meta did not return a valid container ID")
        ledger_callback("container_created", container)
        for attempt in range(5):
            status = self.call("GET",container,{"fields":"status_code"}).get("status_code")
            if status == "FINISHED": break
            if status in ("ERROR","EXPIRED","PUBLISHED"):
                raise GraphError(f"Unexpected container state: {status}")
            if attempt < 4: time.sleep(60)
        else:
            raise GraphError("Container did not become ready in time")
        ledger_callback("publishing",container)
        result = self.call("POST",f"{user_id}/media_publish",{"creation_id":container})
        media_id = str(result.get("id",""))
        if not media_id.isdigit():
            raise GraphError("Meta did not return a valid published media ID")
        return media_id

def verify_account(graph, user_id, expected):
    expected = expected.strip().lstrip("@").casefold()
    if not user_id.isdigit() or not expected:
        raise GraphError("Set account ID and expected Instagram username")
    account = graph.call("GET", user_id, {"fields": "id,username"})
    if str(account.get("id")) != user_id or str(account.get("username", "")).casefold() != expected:
        raise GraphError("Account identity mismatch; no post sent")
    return expected

def publish_reserved(run_key, repo, sha):
    history = read_json(HISTORY)
    record = history.get(run_key)
    if not record or record["status"] != "reserved":
        raise GraphError("No fresh reservation to publish")
    if os.environ.get("PUBLISH_ENABLED","").lower() != "true":
        raise GraphError("Publishing is disabled")
    token = os.environ.get("IG_ACCESS_TOKEN","")
    user_id = os.environ.get("IG_USER_ID","")
    expected = os.environ.get("IG_EXPECTED_USERNAME","").strip().lstrip("@").casefold()
    if not user_id.isdigit() or not expected:
        raise GraphError("Set account ID and expected Instagram username")
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo) or not re.fullmatch(r"[0-9a-f]{40}",sha):
        raise GraphError("Invalid repository or revision")
    graph = Graph(token,os.environ.get("META_API_VERSION") or "v27.0")
    verify_account(graph, user_id, expected)
    url = f"https://raw.githubusercontent.com/{repo}/{sha}/{record['file']}"
    # Verify public media format before passing the URL to Meta. No token is sent to GitHub.
    media_type = record["item"].get("media_type","IMAGE")
    with urllib.request.urlopen(url, timeout=25) as response:
        prefix = response.read(12)
        if media_type == "REELS":
            if prefix[4:8] != b"ftyp":
                raise GraphError("Public media URL does not return MP4")
        elif prefix[:2] != b"\xff\xd8":
            raise GraphError("Public media URL does not return JPEG")
    def event(status,container):
        record.update(status=status,container_id=container)
        write_json(HISTORY,history)
        # Recheck the remote emergency interlock again after media processing,
        # especially for reels, whose container can take minutes to finish.
        if status == "publishing" and os.environ.get("GITHUB_ACTIONS") == "true":
            subprocess.run(["git","fetch","--no-tags","--depth=1","origin","refs/heads/main"],cwd=ROOT,check=True,timeout=25,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
            gate = subprocess.check_output(["git","show","FETCH_HEAD:.github/emergency-stop"],cwd=ROOT,timeout=10,text=True).strip()
            if gate != "false":
                raise GraphError("Emergency stop active; no media published")
    try:
        media_id = graph.publish(user_id,url,record["caption"],record["item"]["title"],event,media_type=media_type)
        record.update(status="published",media_id=media_id)
        print("Published Instagram media ID:",media_id)
    except Exception:
        record["status"] = "needs_review"
        print("Publish not confirmed; do not blindly retry the slot.",file=sys.stderr)
        raise
    finally:
        write_json(HISTORY,history)

def main():
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command",required=True)
    sub.add_parser("preview")
    prep = sub.add_parser("prepare")
    prep.add_argument("--slot",choices=[str(i) for i in range(1, len(SLOTS)+1)],required=True)
    prep.add_argument("--github-output",action="store_true")
    prep.add_argument("--manual",action="store_true")
    prep.add_argument("--scheduled-day")
    pub = sub.add_parser("publish")
    pub.add_argument("--key",required=True)
    pub.add_argument("--repo",required=True)
    pub.add_argument("--sha",required=True)
    check = sub.add_parser("check")
    check.add_argument("--version",default=os.environ.get("META_API_VERSION") or "v27.0")
    args = p.parse_args()
    config = read_json(CONFIG)
    if args.command == "preview":
        make_preview(config)
    elif args.command == "prepare":
        key = prepare(config,args.slot,args.manual,args.scheduled_day)
        if args.github_output:
            with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as out: out.write(f"key={key or ''}\n")
    elif args.command == "publish":
        publish_reserved(args.key,args.repo,args.sha)
    else:
        graph = Graph(os.environ.get("IG_ACCESS_TOKEN",""),args.version)
        uid = os.environ.get("IG_USER_ID","")
        verified = verify_account(graph, uid, os.environ.get("IG_EXPECTED_USERNAME", ""))
        print("Verified account:", verified, "using", graph.host)
        limit = graph.call("GET", f"{uid}/content_publishing_limit", {"fields": "quota_usage"})
        if not isinstance(limit.get("data"), list):
            raise GraphError("Publishing quota check did not return expected data")
        print("Read-only publishing quota check succeeded. No post was sent.")
    return 0

if __name__ == "__main__":
    try:
        sys.exit(main())
    except (GraphError,OSError,ValueError) as e:
        print(f"Stopped: {e if isinstance(e,GraphError) else type(e).__name__}",file=sys.stderr)
        sys.exit(1)
