"""Validate researched briefs and keep them tied to the correct schedule."""
import json
import re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import urlsplit

ROOT = Path(__file__).resolve().parent
FIELDS = ("what", "how", "why", "example", "fact")
CATEGORIES = {"TECH EXPLAINED", "NEWS", "RESEARCH PREPRINT", "RESEARCH", "FACT", "DISCOVERY"}

def valid_brief(item, topic, day=None):
    if not isinstance(item, dict) or item.get("topic") != topic or item.get("category") not in CATEGORIES:
        return False
    if not isinstance(item.get("title"), str) or not 15 <= len(item["title"]) <= 112:
        return False
    if not isinstance(item.get("source"), str) or not 2 <= len(item["source"]) <= 55:
        return False
    try:
        link = urlsplit(item.get("link", ""))
        if link.scheme != "https" or not link.hostname or len(item["link"]) > 250 or link.username or link.password:
            return False
    except (ValueError, TypeError, AttributeError):
        return False
    if not all(isinstance(item.get(f), str) and 45 <= len(item[f]) <= 340 for f in FIELDS):
        return False
    body = " ".join(item[f] for f in FIELDS)
    if not 95 <= len(body.split()) <= 230 or len(body) > 1420:
        return False
    points = item.get("screen")
    if not isinstance(points, list) or len(points) != 4 or not all(isinstance(s, str) and 24 <= len(s) <= 100 for s in points):
        return False
    if item["category"] in {"NEWS", "RESEARCH PREPRINT", "DISCOVERY", "RESEARCH"} and not item.get("date"):
        return False
    if item.get("date"):
        try:
            issued = date.fromisoformat(item["date"])
            if day and not date.fromisoformat(day) - timedelta(days=21) <= issued <= date.fromisoformat(day):
                return False
        except (ValueError, TypeError):
            return False
    return True

def load_plan(day):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", day):
        return {}
    path = ROOT / "editorial" / (day + ".json")
    if not path.is_file():
        return {}
    try:
        result = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return result if isinstance(result, dict) else {}

def fallback_briefs():
    return json.loads((ROOT / "editorial/fallback.json").read_text(encoding="utf-8"))
