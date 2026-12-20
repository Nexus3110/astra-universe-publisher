"""Validate original sourced curiosity briefs and visual rights before rendering."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date
ROOT=Path(__file__).resolve().parent
FIELDS=("what","how","why","example","fact")
TOPICS={"MYSTERIES & HISTORY","BUSINESS QUOTES","INTERESTING FACTS","EARTH & NATURE","WHAT IF SCENARIOS","PHILOSOPHY & MOTIVATION"}
CATEGORIES={"HISTORY","MYSTERY","FACT","NATURE","HYPOTHETICAL","PHILOSOPHY","ORIGINAL QUOTE","MYTHOLOGY"}
STORY_KEYS=("hook","what","where","when","how","why","takeaway")
REEL_TOPICS={"MYSTERIES & HISTORY","INTERESTING FACTS","EARTH & NATURE","WHAT IF SCENARIOS"}
MOTION_KINDS={"transfer","reaction","timeline","orbit","compare","reveal","sequence"}
MOTION_ICONS={"object","atom","eye","wave","star","clock","map","book","plant","animal","human","planet","mountain","light","lock","gear","stone","water","sun","spark","cell","document","magnifier","ship","boat","bird","ice","glacier","crate","barrel","feather","fish","cloud","tree","moon","building","fire","seed","insect","rain","shell","telescope","compass"}
LICENSES={"PD","CC0","CC BY 2.0","CC BY 3.0","CC BY 4.0"}
def valid_visual(v,video=False):
    return (isinstance(v,dict) and isinstance(v.get("file"),str) and 1<=len(v["file"])<=180
            and not any(x in v["file"] for x in ("/","\\","..","\n"))
            and v["file"].lower().endswith((".webm",".mp4") if video else (".jpg",".jpeg",".png"))
            and v.get("license") in LICENSES and isinstance(v.get("credit"),str)
            and 2<=len(v["credit"])<=100 and isinstance(v.get("description"),str)
            and 3<=len(v["description"])<=100)
def valid_hi_narration(script):
    return (isinstance(script,dict) and set(script)==set(STORY_KEYS)
            and all(isinstance(script[k],str) and 12<=len(script[k])<=200
                    and 4<=len(script[k].split())<=26
                    and re.search(r"[\u0904-\u0939]",script[k])
                    and not re.search(r"[A-Za-z0-9]",script[k]) for k in STORY_KEYS)
            and 45<=sum(len(script[k].split()) for k in STORY_KEYS)<=145)
def valid_brief(item,topic,day=None):
    if not isinstance(item,dict) or topic not in TOPICS or item.get("topic")!=topic or item.get("category") not in CATEGORIES: return False
    if not isinstance(item.get("title"),str) or not 15<=len(item["title"])<=95: return False
    if not isinstance(item.get("source"),str) or not 2<=len(item["source"])<=60: return False
    try:
        u=urlsplit(item.get("link",""))
        if u.scheme!="https" or u.netloc!="en.wikipedia.org" or u.username or u.password or len(item["link"])>250: return False
        if item["source"]!="Wikipedia" or not u.path.startswith("/wiki/") or len(u.path)<=6 or ":" in u.path or u.query: return False
    except (ValueError,TypeError,AttributeError): return False
    if not all(isinstance(item.get(f),str) and 38<=len(item[f])<=340 for f in FIELDS): return False
    body=" ".join(item[f] for f in FIELDS)
    if not 65<=len(body.split())<=190 or len(body)>1050: return False
    beats=item.get("beats")
    if not isinstance(beats,list) or len(beats)!=6 or not all(isinstance(s,str) and 12<=len(s)<=105 for s in beats): return False
    visuals=item.get("visuals")
    if not isinstance(visuals,list) or not 1<=len(visuals)<=3 or not all(valid_visual(v) for v in visuals): return False
    if topic in REEL_TOPICS:
        if len({v["file"] for v in visuals})<2: return False
        story=item.get("story")
        if not isinstance(story,dict) or set(story)!=set(STORY_KEYS) or not all(isinstance(story[k],str) and 12<=len(story[k])<=155 for k in STORY_KEYS): return False
        if not valid_hi_narration(item.get("narration_hi")): return False
        flow=item.get("flow")
        if not isinstance(flow,list) or len(flow)!=3 or not all(isinstance(t,str) and 3<=len(t)<=28 for t in flow): return False
        if "clip" in item and not valid_visual(item["clip"],video=True): return False
        if item.get("diagram","flow") not in {"flow","onion","light","moon","samudra"}: return False
        if "motion" in item:
            motion=item["motion"]
            if not isinstance(motion,list) or len(motion)!=7:return False
            for scene in motion:
                if not isinstance(scene,dict) or set(scene)!={"kind","actors"} or not isinstance(scene["kind"],str) or scene["kind"] not in MOTION_KINDS:return False
                actors=scene["actors"]
                if not isinstance(actors,list) or not 2<=len(actors)<=3:return False
                if any(not isinstance(a,dict) or set(a)!={"label","icon"} or not isinstance(a["label"],str) or not 3<=len(a["label"])<=30 or not isinstance(a["icon"],str) or a["icon"] not in MOTION_ICONS for a in actors):return False
    if item["category"]=="MYTHOLOGY" and topic not in {"MYSTERIES & HISTORY","INTERESTING FACTS"}: return False
    if item.get("diagram")=="samudra" and (item["category"]!="MYTHOLOGY" or u.path!="/wiki/Samudra_Manthana"): return False
    if topic=="WHAT IF SCENARIOS" and item["category"]!="HYPOTHETICAL": return False
    if topic=="BUSINESS QUOTES" and item["category"]!="ORIGINAL QUOTE": return False
    if item.get("date"):
        try:
            if day and date.fromisoformat(item["date"])>date.fromisoformat(day): return False
        except (ValueError,TypeError): return False
    return True
def load_plan(day):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}",day): return {}
    try:
        data=json.loads((ROOT/"editorial"/(day+".json")).read_text(encoding="utf-8"))
        return data if isinstance(data,dict) else {}
    except (OSError,ValueError): return {}
def fallback_briefs(): return json.loads((ROOT/"editorial/fallback.json").read_text(encoding="utf-8"))

