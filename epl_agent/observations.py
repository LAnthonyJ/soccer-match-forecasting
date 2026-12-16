"""Optional display observations. Never write a forecast into the scored ledger."""
from datetime import datetime, timezone, timedelta
from pathlib import Path
import json
import math
import sqlite3

from .market import database, instant, root_dir

KEY = "fan_observations_v1"


def read(root=None):
    path = Path(root or root_dir())/"market.sqlite3"
    if not path.exists():
        return []
    db = sqlite3.connect(path.resolve().as_uri()+"?mode=ro",uri=True)
    try:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='state'").fetchone():
            return []
        row = db.execute("SELECT value FROM state WHERE key=?", (KEY,)).fetchone()
        return json.loads(row[0]) if row else []
    finally:
        db.close()


def window(kickoff, at):
    delta = instant(kickoff)-instant(at)
    return next((h for h in (1,72) if timedelta(hours=h)<=delta<timedelta(hours=h,minutes=5)),None)


def validate(rows, as_of, matches, model):
    if not isinstance(rows,list):
        raise ValueError("Invalid observation list")
    known = {(m["id"],m.get("kickoff_utc"),m.get("schedule_revision",0)) for m in matches}
    seen = set()
    for row in rows:
        if set(row)!=set("id kickoff revision hours observed model_version a".split()):
            raise ValueError("Invalid observation fields")
        key = (row["id"],row["kickoff"],row["revision"])
        p = row["a"]
        if (key not in known or key+(row["hours"],) in seen or not model or row["model_version"]!=model
                or row["hours"] not in (1,72) or window(row["kickoff"],row["observed"])!=row["hours"]
                or instant(row["observed"])>as_of or not isinstance(p,list) or len(p)!=3
                or not all(type(v) in (int,float) and 0<=v<=1 for v in p) or not math.isclose(sum(p),1)):
            raise ValueError("Invalid observation")
        seen.add(key+(row["hours"],))


def collect():
    from . import freezing, models, data
    from .market import read_value, write_value
    root = root_dir()
    now = datetime.now(timezone.utc)
    seen = {(r["id"],r["kickoff"],r["revision"],r["hours"]) for r in read(root)}
    wanted = {}
    for m in data.load_matches(root/"fixtures.sqlite3"):
        if not m.get("kickoff_utc") or m.get("schedule_status")!="verified" or m.get("hg") is not None:
            continue
        h = window(m["kickoff_utc"],now)
        if h and (m["id"],m["kickoff_utc"],m.get("schedule_revision",0),h) not in seen:
            wanted[m["id"]]=h
    if not wanted:
        return
    with database(root) as db:
        version = (read_value(db,"registration") or {}).get("model")
    if not version:
        return
    matches,ctx = freezing.prepare(version)
    targets = [m for m in matches if m["id"] in wanted and m.get("kickoff_utc")
               and window(m["kickoff_utc"],now)==wanted[m["id"]]]
    # Separate call path so the hard T-24h constraint on forecast_many remains intact.
    features = ctx.source.features([(now,m) for m in targets])
    for m in targets:
        if m["id"] not in features:
            continue
        pred = models._predict(m,features[m["id"]],ctx.artifacts[version],now,historical=False)
        with freezing.current_schedule(m) as ok:
            if not ok or window(m["kickoff_utc"],datetime.now(timezone.utc))!=wanted[m["id"]]:
                continue
            entry = dict(id=m["id"],kickoff=m["kickoff_utc"],revision=m.get("schedule_revision",0),
                         hours=wanted[m["id"]],observed=now.isoformat(),model_version=version,a=pred["probs"])
            with database(root) as db:
                db.execute("BEGIN IMMEDIATE")
                rows = read_value(db,KEY) or []
                if not any(all(r[k]==entry[k] for k in ("id","revision","hours","kickoff")) for r in rows):
                    write_value(db,KEY,rows+[entry])
