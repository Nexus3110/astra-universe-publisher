"""Select one due current-day slot in local time without contacting Instagram."""
import argparse
import json
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT=Path(__file__).resolve().parent
SLOTS=("11:00","13:00","16:00","18:00","20:00","22:00")
SLOT_IDS=("7","8","9","10","11","12")
def plan_for(config, slot):
    return next((s for s in config["slots"] if s["id"]==str(slot)),None)

def due_slot(config,history,now):
    local=now.astimezone(ZoneInfo(config["timezone"]))
    if local < datetime.fromisoformat(config["launch_at"]):
        return None
    day=local.date().isoformat()
    if config.get("edition")!="curiosity-v1" or tuple(x["time"] for x in config["slots"])!=SLOTS or tuple(x["id"] for x in config["slots"])!=SLOT_IDS:
        return None
    eligible=[s for s in config["slots"] if s["time"]<=local.strftime("%H:%M")]
    if not eligible:
        return None
    slot=eligible[-1]["id"]
    if f"{day}:{slot}" in history or sum(k.startswith(day+":") for k in history)>=min(len(SLOTS),int(config["max_posts_per_day"])):
        return None
    return day,slot

def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--request",type=Path)
    parser.add_argument("--github-output",action="store_true")
    args=parser.parse_args()
    config=json.loads((ROOT/"config.json").read_text())
    history=json.loads((ROOT/"state/history.json").read_text())
    selection=due_slot(config,history,datetime.now(ZoneInfo(config["timezone"])))
    if args.request:
        request=json.loads(args.request.read_text())
        if request.get("mode")!="scheduled_recovery" or selection!=(request.get("date"),str(request.get("slot"))):
            selection=None
    day,slot=selection or ("","")
    print(f"Due slot: {day}:{slot}" if slot else "No eligible due slot; no publication.")
    if args.github_output:
        with open(os.environ["GITHUB_OUTPUT"],"a",encoding="utf-8") as out:
            out.write(f"day={day}\nslot={slot}\n")
if __name__=="__main__": main()
