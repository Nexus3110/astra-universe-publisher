"""Select the currently due IST slot without contacting Meta or rendering media."""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parent
SLOTS = tuple(f"{hour:02}:45" for hour in range(0, 24, 2))
RECOVERY_MINUTES = 120

def due_slot(config, history, now):
    """One current-day slot only; never replay a reserved or uncertain upload."""
    local = now.astimezone(ZoneInfo(config["timezone"]))
    minute = local.hour * 60 + local.minute
    day = local.date().isoformat()
    if minute < 45:
        return None
    index = (minute - 45) // RECOVERY_MINUTES
    if index >= len(SLOTS):
        return None
    key = f"{day}:{index + 1}"
    if key in history or sum(k.startswith(day + ":") for k in history) >= min(len(SLOTS), int(config["max_posts_per_day"])):
        return None
    return day, str(index + 1)

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--request", type=Path)
    parser.add_argument("--github-output", action="store_true")
    args = parser.parse_args()
    config = json.loads((ROOT / "config.json").read_text())
    history = json.loads((ROOT / "state/history.json").read_text())
    selection = due_slot(config, history, datetime.now(ZoneInfo(config["timezone"])))
    if args.request:
        request = json.loads(args.request.read_text())
        if request.get("mode") != "scheduled_recovery" or selection != (request.get("date"), str(request.get("slot"))):
            selection = None
    day, slot = selection or ("", "")
    print(f"Due slot: {day}:{slot}" if slot else "No eligible due slot; no publication.")
    if args.github_output:
        with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as out:
            out.write(f"day={day}\nslot={slot}\n")

if __name__ == "__main__":
    main()
