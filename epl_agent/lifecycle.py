"""Project the same fixture revisions, audited scores and receipts onto every surface."""
from collections import defaultdict
from datetime import timedelta

from .market import instant


def attach(games, fixtures, versions, ledger, report, deployments, now):
    current = {m["id"]:m for m in fixtures}
    history, receipts = defaultdict(list), defaultdict(list)
    for row in versions:
        history[row["id"]].append(row)
    for row in ledger["records"]:
        receipts[row["id"]].append(row)
    posted = {(r["id"],r["kickoff"],r["revision"],r["hash"],r.get("result_observed_at")):r for r in deployments}
    scores = {r["id"]:r for cohort in (report,report.get("pilot",{}))
              for r in cohort.get("independent",{}).get("rows",[])}
    for game in games:
        fid = game["id"]
        m = current[fid]
        kickoff,revision = m.get("kickoff_utc"),m.get("schedule_revision",0)
        cutoff = instant(kickoff)-timedelta(days=1) if kickoff else None
        record = next((r for r in receipts[fid] if r["kickoff"]==kickoff and r["revision"]==revision),{})
        payload = record.get("payload") or {}
        witness = record.get("witnessed")
        scored = scores.get(fid,{})
        prior = {}
        for version in history[fid]:
            number = version.get("schedule_revision",0)
            prior.setdefault(number,{"revision":number,"kickoff":version.get("kickoff_utc"),
                                     "observed":version.get("schedule_observed_at"),"withdrawn":False})
            if version.get("withdrawn"):
                prior[number]["withdrawn"] = True
        for old in receipts[fid]:
            item = prior.setdefault(old["revision"],{"revision":old["revision"],"kickoff":old["kickoff"]})
            item.update(hash=old.get("hash"),evidence=old.get("evidence"))
        published = posted.get((fid,kickoff,revision,record.get("hash"),m.get("result_observed_at")))
        trace = {"id":fid,"revision":revision,"schedule_at":m.get("schedule_observed_at"),"kickoff":kickoff,
                 "cutoff":cutoff.isoformat() if cutoff else None,"frozen":payload.get("frozen"),
                 "hash":record.get("hash"),"witnessed":witness,"evidence":record.get("evidence"),
                 "witness_status":"late" if cutoff and witness and instant(witness)>cutoff else
                                  "verified" if (ledger.get("public_audit") or {}).get("forecasts",{}).get(record.get("hash"))
                                  else "recorded" if witness else "pending" if payload else None,
                 "freeze_reason":game["freeze_reason"],"market_reason":game["market_reason"],
                 "result_at":m.get("result_observed_at"),"result_source":m.get("result_source"),
                 "settlement":scored.get("reason"),"score":None,"deployed":published,
                 "schedule_history":list(prior.values())}
        if scored.get("status")=="scored":
            trace["score"] = {k:scored.get(k) for k in ("log_loss","brier","correct","actual")}
            trace["score_as_of"] = now.isoformat()
        if trace["result_at"]:
            # Use the first committed version of this settlement. Later schedule edits
            # and later confirmations from another provider must not move its clock.
            stored = next((v["observed_at"] for v in sorted(history[fid],key=lambda v:v["observed_at"])
                           if v.get("result_observed_at")==trace["result_at"]
                           and (v.get("hg"),v.get("ag"))==(m.get("hg"),m.get("ag"))), None)
            if stored and instant(stored)>=instant(trace["result_at"]):
                trace["score_committed_at"] = stored
                trace["score_processing_seconds"] = (instant(stored)-instant(trace["result_at"])).total_seconds()
        game["trace"] = trace
        # The compact receipt survives kickoff, unlike a live preview.
        def receipt(row, current=False):
            body = row.get("payload") or {}
            if not body.get("a"):
                return None
            status = trace["witness_status"] if current else "superseded"
            return dict(id=fid, revision=row["revision"], kickoff=row["kickoff"],
                        cutoff=body["cutoff"], frozen=body["frozen"], model_version=body["model_version"],
                        a=body["a"], hash=row["hash"], evidence=row.get("evidence"),
                        witnessed=row.get("witnessed"), witness_status=status,
                        settlement=trace["settlement"] if current else "schedule_changed",
                        score=trace["score"] if current and status=="verified" and not m.get("source_conflict") else None)
        if payload:
            game["frozen_record"] = receipt(record, True)
        previous = [receipt(r) for r in receipts[fid] if r is not record and r.get("payload")]
        if previous:
            game["superseded"] = [r for r in previous if r]
        results = {}
        for v in sorted(history[fid], key=lambda x:x.get("observed_at","")):
            if v.get("result_observed_at") and v.get("hg") is not None:
                results[v["result_observed_at"]] = [v["hg"],v["ag"]]
        if len(results)>1 and not m.get("source_conflict"):
            game["result_history"] = list(results.items())
        if trace["score"]:
            score = trace["score"]
            message = f"模型 A 本场对数损失 {score['log_loss']:.4f}，Brier 分数 {score['brier']:.4f}。"
        elif m.get("source_conflict"):
            message = "两源比分冲突，暂停结算。"
        elif payload and not witness:
            message = "模型 A 已冻结，缺少公开见证。"
        elif trace["witness_status"]=="late":
            message = "公开见证晚于截止时间，本场不计入前瞻成绩。"
        elif payload and m.get("hg") is None:
            message = "模型 A 已冻结，等待确认赛果后评分。"
        elif payload:
            message = "模型 A 已冻结，等待独立核验或结算。"
        else:
            message = "本场没有可评分的前瞻冻结记录。"
            if game.get("freeze_note"):
                message += " " + game["freeze_note"] + "。"
        if game.get("market_note") and game["market_note"] != game.get("freeze_note"):
            message += " " + game["market_note"] + "。"
        game["trace_answer"] = message
