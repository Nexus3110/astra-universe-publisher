"""Validate original sourced curiosity briefs and visual rights before rendering."""
import json,re
from pathlib import Path
from urllib.parse import urlsplit
from datetime import date
ROOT=Path(__file__).resolve().parent
FIELDS=("what","how","why","example","fact")
TOPICS={"MYSTERIES & HISTORY","BUSINESS QUOTES","INTERESTING FACTS","EARTH & NATURE","WHAT IF SCENARIOS","PHILOSOPHY & MOTIVATION"}
CATEGORIES={"HISTORY","MYSTERY","FACT","NATURE","HYPOTHETICAL","PHILOSOPHY","ORIGINAL QUOTE"}
LICENSES={"PD","CC0","CC BY 2.0","CC BY 3.0","CC BY 4.0"}
def valid_visual(v):
    return (isinstance(v,dict) and isinstance(v.get("file"),str) and 1<=len(v["file"])<=180
            and not any(x in v["file"] for x in ("/","\\","..","\n"))
            and v["file"].lower().endswith((".jpg",".jpeg",".png"))
            and v.get("license") in LICENSES and isinstance(v.get("credit"),str)
            and 2<=len(v["credit"])<=100 and isinstance(v.get("description"),str)
            and 3<=len(v["description"])<=100)
def valid_brief(item,topic,day=None):
    if not isinstance(item,dict) or topic not in TOPICS or item.get("topic")!=topic or item.get("category") not in CATEGORIES: return False
    if not isinstance(item.get("title"),str) or not 15<=len(item["title"])<=95: return False
    if not isinstance(item.get("source"),str) or not 2<=len(item["source"])<=60: return False
    try:
        u=urlsplit(item.get("link",""))
        if u.scheme!="https" or not u.hostname or u.username or u.password or len(item["link"])>250: return False
    except (ValueError,TypeError,AttributeError): return False
    if not all(isinstance(item.get(f),str) and 38<=len(item[f])<=340 for f in FIELDS): return False
    body=" ".join(item[f] for f in FIELDS)
    if not 65<=len(body.split())<=190 or len(body)>1050: return False
    beats=item.get("beats")
    if not isinstance(beats,list) or len(beats)!=6 or not all(isinstance(s,str) and 12<=len(s)<=105 for s in beats): return False
    visuals=item.get("visuals")
    if not isinstance(visuals,list) or not 1<=len(visuals)<=3 or not all(valid_visual(v) for v in visuals): return False
    if topic in {"MYSTERIES & HISTORY","INTERESTING FACTS","EARTH & NATURE","WHAT IF SCENARIOS"} and len({v["file"] for v in visuals})<2: return False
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
