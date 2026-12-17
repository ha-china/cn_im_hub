"""Auto-close issues whose reporter has gone silent.

Runs daily from .github/workflows/issue-autoclose.yml. An open issue is
closed (state_reason "not_planned") when one of these holds:

- Someone other than the reporter left the last comment and the reporter
  has not replied for --days days (default 60, about two months): the
  "asked and ghosted" case.
- The issue has no comments at all and was created more than --days days
  ago: nobody ever engaged with it.

Exempt from closing:
- issues labelled "pinned" or "keep-open"
- issues opened by bots (e.g. the requirements-check report issue)

The reporter's own comment being the last one is NOT closed: that means
the ball is in the maintainer's court, not theirs.

Every close leaves a comment mentioning the reporter so they get a
notification; they can reopen or file a fresh issue at any time.

Dry-run mode (--dry-run or DRY_RUN=1) only prints what would happen.
"""

from __future__ import annotations

import argparse
import json
import os
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone

API = "https://api.github.com"
EXEMPT_LABELS = {"pinned", "keep-open"}
PER_PAGE = 100


def _request(method: str, path: str, token: str, payload: dict | None = None):
    req = urllib.request.Request(
        f"{API}{path}",
        data=json.dumps(payload).encode("utf-8") if payload is not None else None,
        method=method,
        headers={
            "Accept": "application/vnd.github+json",
            "Authorization": f"Bearer {token}",
            "Content-Type": "application/json",
            "User-Agent": "cn_im_hub-issue-autoclose",
            "X-GitHub-Api-Version": "2022-11-28",
        },
    )
    with urllib.request.urlopen(req, timeout=30) as resp:
        body = resp.read().decode("utf-8")
    return json.loads(body) if body else None


def _get_paginated(path: str, token: str) -> list[dict]:
    items: list[dict] = []
    page = 1
    while True:
        batch = _request(
            "GET",
            f"{path}{'&' if '?' in path else '?'}per_page={PER_PAGE}&page={page}",
            token,
        )
        items.extend(batch)
        if len(batch) < PER_PAGE:
            return items
        page += 1


def _ts(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)


def _login(user: dict | None) -> str:
    return str((user or {}).get("login") or "").casefold()


def _is_bot(user: dict | None) -> bool:
    return str((user or {}).get("type") or "") == "Bot"


def collect(repo: str, token: str, days: int) -> list[tuple[dict, str]]:
    """Yield (issue, reason) pairs for every issue that should be closed."""
    now = datetime.now(timezone.utc)
    deadline = now - timedelta(days=days)
    stale: list[tuple[dict, str]] = []
    for issue in _get_paginated(f"/repos/{repo}/issues?state=open", token):
        if "pull_request" in issue:
            continue  # the issues endpoint also returns PRs
        if _is_bot(issue.get("user")):
            continue
        if {label["name"] for label in issue.get("labels", [])} & EXEMPT_LABELS:
            continue
        author = _login(issue.get("user"))
        if not author:
            continue  # deleted account, cannot be mentioned
        comments = _get_paginated(
            f"/repos/{repo}/issues/{issue['number']}/comments", token
        )
        human = [c for c in comments if not _is_bot(c.get("user"))]
        last_other = max(
            (_ts(c["created_at"]) for c in human if _login(c.get("user")) != author),
            default=None,
        )
        last_author = max(
            [_ts(issue["created_at"])]
            + [
                _ts(c["created_at"])
                for c in human
                if _login(c.get("user")) == author
            ]
        )
        if last_other and last_other > last_author and last_other < deadline:
            reason = f"最后一条等待你回复的评论停留在 {last_other:%Y-%m-%d}"
        elif not comments and _ts(issue["created_at"]) < deadline:
            reason = "创建至今没有任何评论互动"
        else:
            continue
        stale.append((issue, reason))
    return stale


def close(repo: str, issue: dict, reason: str, token: str, days: int) -> None:
    number = issue["number"]
    author = issue["user"]["login"]
    body = (
        f"@{author} 你好，这个 issue 已经超过 {days} 天没有你的后续回复（{reason}），"
        "已自动关闭以保持 issue 列表整洁。\n\n"
        "如果问题仍然存在，欢迎评论补充最新信息后重新打开（或新建 issue 并附上本链接），我们会继续跟进。"
    )
    _request("POST", f"/repos/{repo}/issues/{number}/comments", token, {"body": body})
    _request(
        "PATCH",
        f"/repos/{repo}/issues/{number}",
        token,
        {"state": "closed", "state_reason": "not_planned"},
    )


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument(
        "--repo",
        default=os.environ.get("GITHUB_REPOSITORY", ""),
        help="owner/name, defaults to $GITHUB_REPOSITORY",
    )
    parser.add_argument("--days", type=int, default=60, help="silence threshold in days")
    parser.add_argument(
        "--dry-run",
        action="store_true",
        default=os.environ.get("DRY_RUN", "").strip().lower() in ("1", "true", "yes"),
        help="only print what would be closed",
    )
    args = parser.parse_args()
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN") or ""
    if not args.repo or not token:
        print("error: --repo and GH_TOKEN are required", file=sys.stderr)
        return 2

    stale = collect(args.repo, token, args.days)
    if not stale:
        print("No issues matched the auto-close rules")
        return 0
    for issue, reason in stale:
        number = issue["number"]
        title = issue["title"]
        if args.dry_run:
            print(f"[dry-run] would close #{number} {title!r}: {reason}")
            continue
        close(args.repo, issue, reason, token, args.days)
        print(f"closed #{number} {title!r}: {reason}")
        time.sleep(0.5)
    return 0


if __name__ == "__main__":
    import sys

    sys.exit(main())
