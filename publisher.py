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
    return read_json(ROOT / "evergreen.json")

def choose(items, history, day, slot):
    plan = read_json(CONFIG)["slots"][int(slot)-1]
    topic = plan["topic"]
    seen = {r["item"]["id"] for r in history.values() if "item" in r}
    today = [r["item"] for k,r in history.items() if k.startswith(day+":") and "item" in r]
    facts = [x for x in evergreen() if x["topic"] == topic]
    used = {x.get("fact_id", x["id"]) for x in today}
    fresh = [x for x in facts if x["id"] not in seen and x["id"] not in used]
    news = [x for x in items if x.get("topic")==topic and x["id"] not in seen and x.get("date")]
    def rank(x):
        return (x["source"] not in {y["source"] for y in today}, x["date"])
    # Select background by subject and shared keywords. Keep its source separate.
    if news and not (slot in ("3","5","7") and fresh):
        item = max(news, key=rank)
        def terms(title):
            return {w.rstrip("s") for w in re.findall(r"[a-z]{4,}", title.lower())} - {"with","from","that","this","what","using","into","their","through"}
        def score(x):
            return (len(terms(item["title"]) & terms(x["title"]+" "+x["explanation"])),
                    x["id"] not in used, key_for(x["id"]+item["id"]))
        fact = max(facts,key=score)
        return dict(item, **plan, explanation=fact["explanation"], fact_id=fact["id"],
                    fact_source=fact["source"],fact_link=fact["link"])
    if fresh:
        return dict(fresh[0], **plan)
    return None

def label(item):
    return "PREPRINT" if item["category"]=="RESEARCH PREPRINT" else ("NEWS" if item.get("date") else "EXPLAINER")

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

def render(item, path, brand="ASTRA UNIVERSE"):
    if item.get("category") == "AUTOMATION" and item.get("custom_caption"):
        return render_announcement(item,path,brand)
    path.parent.mkdir(parents=True, exist_ok=True)
    img = Image.new("RGB", (1080, 1350), "#0B0D12")
    d = ImageDraw.Draw(img)
    accent = {"AI":"#88ABFF","SPACE":"#B7E2F6","RESEARCH PREPRINT":"#A9B6FF","TECH EXPLAINED":"#C7C6DF"}.get(item["category"], "#A7B5D6")
    d.text((76, 68), brand, font=font(30, True), fill="#FFFFFF")
    # Minimal orbit motif inspired by the Astra brand.
    d.ellipse((864, 66, 1000, 124), outline=accent, width=3)
    d.polygon([(922,48),(906,101),(937,101)], fill="#FFFFFF")
    d.line((76, 153, 1004, 153), fill="#303640", width=2)
    d.text((76, 225), item.get("topic",item["category"])+"  /  "+label(item), font=font(30, True), fill=accent)
    selected = None
    for size in range(94, 29, -2):
        f = font(size, True)
        lines = wrap_text(d, item["title"], f, 928)
        spacing = int(size*1.30)
        if len(lines)*spacing <= 390:
            selected = (f, lines, spacing)
            break
    if selected is None:
        raise ValueError("Headline does not fit")
    f, lines, spacing = selected
    y = 300 + max(0, (390-len(lines)*spacing)//2)
    for line in lines:
        d.text((76, y), line, font=f, fill="#F7F8FA")
        y += spacing
    d.text((76,720),"BACKGROUND FACT  /  "+item.get("fact_source",item["source"]),font=font(26,True),fill=accent)
    for i,line in enumerate(wrap_text(d,item["explanation"],font(35),928)):
        d.text((76,772+44*i),line,font=font(35),fill="#E1E6EF")
    d.line((76, 1062, 1004, 1062), fill="#303640", width=2)
    source = "SOURCE  /  " + item["source"]
    d.text((76, 1100), source, font=font(30, True), fill=accent)
    subtitle = item.get("date") or "EVERGREEN EXPLAINER"
    d.text((76, 1153), subtitle, font=font(28), fill="#B6BAC5")
    d.text((76, 1257), "THE FUTURE, DECODED.", font=font(24), fill="#F7F8FA")
    img.save(path, "JPEG", quality=89, optimize=True)
    return path

def caption(item):
    if item.get('custom_caption'):
        return item['custom_caption'][:2100]
    tags = {"AI & ROBOTICS":"#AI #Robotics #MachineLearning",
            "SPACE & ASTRONOMY":"#Space #Astronomy #SpaceScience",
            "FUTURE TECH":"#FutureTech #Engineering #Innovation"}
    topic = item.get("topic",item["category"])
    parts = [item["title"]]
    if label(item)=="PREPRINT":
        parts.append("Research preprint. Findings may still be awaiting peer review.")
    parts.append("Background fact: "+item["explanation"])
    parts.append("Source: "+item["source"]+" "+item.get("date","")+" "+item["link"])
    if item.get("fact_link"):
        parts.append("Fact source: "+item["fact_source"]+" "+item["fact_link"])
    parts.append("Follow @astraa.universe for more.\n#AstraUniverse "+tags.get(topic,"#Technology"))
    return "\n\n".join(parts)[:2100]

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
        topic = config["slots"][int(slot)-1]["topic"]
        feeds = [x for x in config["feeds"] if x["topic"]==topic]
        item = choose(fetch_items(dict(config,feeds=feeds)), history, day, slot)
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
