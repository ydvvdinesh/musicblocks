"""Standalone activity snapshot examples. Run python check.py. No GitHub access required."""
import json
from datetime import datetime, timedelta
from pathlib import Path

def display(s, ctx):
    def unknown(reason):
        return ["unknown",reason,None,"unconfirmed"]
    if s.get("schemaVersion") != 1:
        return unknown("UNSUPPORTED_VERSION")
    if s.get("repository","").lower()!=ctx["repository"].lower():
        return unknown("REPOSITORY_MISMATCH")
    if s.get("scanComplete") is not True:
        return unknown(s.get("scanReason") or "INCOMPLETE_SCAN")
    try:
        dt=lambda x: datetime.fromisoformat(x.replace("Z","+00:00"))
        age=dt(ctx["asOf"])-dt(s["generatedAt"])
        if age<timedelta() or age>timedelta(hours=ctx["maxAgeHours"]):
            return unknown("OUTDATED_SNAPSHOT")
    except (KeyError,TypeError,ValueError,AttributeError):
        return unknown("INVALID_TIMESTAMP")
    row=s["pullRequests"].get(ctx["prNumber"])
    if not row:
        return unknown("MISSING_PR")
    if row.get("headSha")!=ctx["headSha"]:
        return unknown("HEAD_MISMATCH")
    if row.get("confidence") not in ("verified","estimated"):
        return unknown(row.get("reason") or "ACTIVITY_UNKNOWN")
    if row["confidence"]=="estimated" and row.get("eligibleForClosure") is not False:
        return unknown("UNVERIFIED_ELIGIBILITY")
    action=row.get("action") or {}
    if action.get("outcome")=="failed":
        return unknown(action.get("reason") or "ACTION_FAILED")
    result="unconfirmed"
    if action.get("outcome")=="succeeded" and action.get("type")=="close":
        result="close_succeeded"
    return [row["status"],row["reason"],row["eligibleForClosure"],result]

data=json.loads(Path(__file__).with_name("fixtures.json").read_text())
for case in data["cases"]:
    actual=display(case["snapshot"],data["context"])
    if actual!=case["expected"]:
        raise AssertionError((case["name"],actual,case["expected"]))
    print("PASS",case["name"])
print(len(data["cases"]),"cases passed")
