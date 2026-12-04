"""Rebuild data/activity.json from GitHub's own contribution calendar, per day, last 12 months.

The numbers are the same ones GitHub shows on a profile ("N contributions in the last year"):
commits, pull requests, reviews, issues and new repos. Private contributions are included only
for accounts that have "Include private contributions on my profile" turned on.

Stdlib only. Any GitHub token works, because the calendar is public data:
    ACTIVITY_TOKEN=<token> python scripts/update_activity.py      (in Actions: the built-in GITHUB_TOKEN)
Locally:  ACTIVITY_TOKEN=$(gh auth token) python scripts/update_activity.py

Only dates and counts are written.
"""
import datetime as dt
import json
import os
import pathlib
import sys
import urllib.request

# The owner's own account only, so the card shows the same numbers as GitHub's own calendar.
LOGINS = os.environ.get("ACTIVITY_LOGINS", "jonathanahlbom").split(",")
ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "activity.json"

META = {
    "label": "Contributions",
    "unit": "contributions",
    "source": "My GitHub contributions, counted the same way as GitHub's own calendar.",
}

QUERY = """query($login: String!) {
  user(login: $login) { contributionsCollection { contributionCalendar {
    totalContributions weeks { contributionDays { date contributionCount } } } } } }"""


def calendar(token, login):
    body = json.dumps({"query": QUERY, "variables": {"login": login}}).encode()
    req = urllib.request.Request("https://api.github.com/graphql", data=body, headers={
        "Authorization": f"Bearer {token}", "Content-Type": "application/json",
        "User-Agent": "profile-activity"})
    with urllib.request.urlopen(req, timeout=60) as r:
        data = json.load(r)
    if data.get("errors"):
        sys.exit(f"GraphQL error for {login}: {data['errors']}")
    cal = data["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    days = {d["date"]: d["contributionCount"] for w in cal["weeks"] for d in w["contributionDays"]}
    return cal["totalContributions"], days


def main():
    token = os.environ.get("ACTIVITY_TOKEN")
    if not token:
        sys.exit("ACTIVITY_TOKEN is not set")
    total, merged, per_login = 0, {}, {}
    for login in (x.strip() for x in LOGINS):
        n, days = calendar(token, login)
        total += n
        per_login[login] = n
        for date, c in days.items():
            merged[date] = merged.get(date, 0) + c
    last = max(merged)
    out = dict(META, updated=last, total=total, accounts=per_login,
               days=[{"date": d, "count": merged[d]} for d in sorted(merged)])
    OUT.write_text(json.dumps(out, indent=1) + "\n", encoding="utf-8")
    print(f"{total} contributions {per_login}; {len(merged)} days up to {last}")


if __name__ == "__main__":
    main()
