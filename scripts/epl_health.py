"""Read-only monitoring for the pinned Premier League Pages deployment."""
import json
from datetime import datetime, timezone
from urllib.request import Request, urlopen

REPO = "LAnthonyJ/soccer-match-forecasting"
SITE = "https://lanthonyj.github.io/soccer-match-forecasting/"


def get(url):
    with urlopen(Request(url, headers={"User-Agent":"EPL-health", "Cache-Control":"no-cache"}),timeout=25) as r:
        return r.read(2_000_000).decode().strip()


def check(now, board, pin, head, deployed, code, deployed_code):
    problems = []
    def age(key):
        raw = board.get(key)
        if not raw:
            return float("inf")
        return (now-datetime.fromisoformat(raw.replace("Z","+00:00"))).total_seconds()/3600
    if not (head==deployed==pin):
        problems.append("Data head, pin and deployed version differ")
    if code!=deployed_code:
        problems.append("Dashboard code is behind the publishing branch")
    for key in ("updated_at","heartbeat_at"):
        hours = age(key)
        if hours<-.1 or hours>6:
            problems.append(f"{key} outside freshness window ({hours:.1f}h)")
    if age("updated_at")>24:
        problems.append("Historical mode")
    if min(age("openfootball_last_success"),age("openligadb_last_success"))>6:
        problems.append("No successful source in six hours")
    if board.get('sync_status')=='partial':
        print("::warning::One source is unavailable")
    if board.get('source_conflicts'):
        problems.append("Conflicting results require reconciliation")
    # A break between matchdays is normal. Only flag overdue verified fixtures.
    if any(k and age_from(now,k)>48 and hg is None for _,_,_,k,_,hg,_ in board.get("schedule",[])):
        problems.append("Unconfirmed result more than 48 hours after scheduled kickoff")
    return problems


def age_from(now,stamp):
    return (now-datetime.fromisoformat(stamp.replace('Z','+00:00'))).total_seconds()/3600


def main():
    def head(branch):
        return json.loads(get(f"https://api.github.com/repos/{REPO}/git/ref/heads/{branch}"))["object"]["sha"]
    code = head("epl-v1")
    pin = get(f"https://raw.githubusercontent.com/{REPO}/{code}/.github/epl-public-data-sha")
    board = json.loads(get(SITE+"board.json"))
    print("Snapshot",board.get('updated_at'),"latest score",board.get('latest_confirmed_score_date'),
          "heartbeat",board.get('heartbeat_at'),"sources",board.get('openfootball_last_success'),board.get('openligadb_last_success'))
    if json.loads(get(SITE+"batch.json"))["batch_id"]!=board["batch_id"]:
        raise SystemExit("Page batch mismatch")
    issues = check(datetime.now(timezone.utc),board,pin,head("public-data"),get(SITE+"public-data-commit.txt"),
                   code,get(SITE+"code-commit.txt"))
    for item in issues:
        print("::error::"+item)
    if issues:
        raise SystemExit(1)


if __name__=="__main__":
    main()
