"""Say so before a channel runs short of planned passages.

Each channel has a roadmap in `scripts/continuous_research.py`: the Bible
passages planned for its future long-form prayers. A passage is used up when
its job id appears in `content/queue/` or `content/published/`, which happens
about once a day per channel (one long-form a day since 14 November 2026).

`tests/test_multi_channel_resilience.py` fails when any channel has fewer than
`FLOOR` passages left. That is a cliff with no warning: on 15 November 2026 The
Provision Table was at 14 and `main` had been failing its own tests unseen
(PR #444). The daily test run (`tests-on-main.yml`) now reports that the day it
happens. This reports it `WARN_DAYS` earlier, in one issue of its own.

Why an issue of its own, and not a finding in the stall issue: a warning there
makes the watchdog unhealthy, which turns the monitor's runs red and holds the
stall issue open for as long as the warning lasts. A week of that for a list
that is merely getting short would bury a real stall.

    python -m scripts.roadmap_headroom               # print the table
    python -m scripts.roadmap_headroom --queue-target 6 --sync-issue  # include batch demand

A wrong count is a bug and exits non-zero. An issue that cannot be delivered is
said in a warning and exits zero: the table above it is still the report.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import shutil
import subprocess
import sys
from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

#: Fewer passages left than this fails the unit tests (the test imports it).
FLOOR = 15
#: Start saying so this many days before the floor is crossed.
WARN_DAYS = 7
#: Design rate: one long-form per channel per day.
USED_PER_DAY = 1
NIGERIA_TIME = timezone(timedelta(hours=1))

ISSUE_TITLE = "📖 Planned passages are running low"
#: The counts the open issue was last written with, so an unchanged table is not
#: written again and a channel newly on the list gets a comment (an email).
_MARKER = re.compile(r"<!-- roadmap-headroom: (.*?) -->")


@dataclass(frozen=True)
class Row:
    channel: str
    name: str
    planned: int
    left: int
    queue_gap: int = 0

    @property
    def projected(self) -> int:
        """Reserve if every missing script needs a new passage, not a repair."""
        return max(0, self.left - self.queue_gap)

    @property
    def refill_needed(self) -> int:
        return max(0, FLOOR + WARN_DAYS * USED_PER_DAY + 1 + self.queue_gap - self.left)

    @property
    def low(self) -> bool:
        return self.projected <= FLOOR + WARN_DAYS * USED_PER_DAY

    @property
    def below_floor(self) -> bool:
        return self.left < FLOOR

    @property
    def days_until_tests_fail(self) -> int:
        """Days of use until fewer than `FLOOR` are left; 0 when already there."""
        return max(0, -(-(self.left - FLOOR + 1) // USED_PER_DAY))


def used_ids(queue_dir: Path | None = None, published_dir: Path | None = None) -> set[str]:
    """Job ids already written or published: the same rule as the unit test."""
    queue = Path(queue_dir or ROOT / "content" / "queue")
    published = Path(published_dir or ROOT / "content" / "published")
    return ({p.name[:4] for p in queue.glob("[0-9]*.md")}
            | {p.name[:4] for p in published.glob("[0-9]*.md")})


def headroom(queue_dir: Path | None = None, published_dir: Path | None = None,
             channels: tuple[str, ...] | None = None, roadmap_for=None,
             queue_target: int = 0) -> list[Row]:
    from pipeline.channel_capabilities import brand_for
    from pipeline.channels import scheduled_channels
    from scripts.continuous_research import roadmap_for_channel

    roadmap_for = roadmap_for or roadmap_for_channel
    used = used_ids(queue_dir, published_dir)
    rows = []
    for cid in (channels if channels is not None else scheduled_channels()):
        roadmap = roadmap_for(cid)
        left = sum(1 for entry in roadmap if entry["id"] not in used)
        gap = 0
        if queue_target:
            # Match the brain's count, not the number of Markdown files. Drafts,
            # undersized scripts and malformed visual plans cannot fill a slot.
            from pipeline.supply import publishable_longform
            ready = publishable_longform(queue_dir=queue_dir, channel_id=cid)
            gap = max(0, queue_target - len(ready))
        rows.append(Row(cid, brand_for(cid).display_name, len(roadmap), left, gap))
    return rows


def _when(now: datetime, days: int) -> str:
    return (now.astimezone(NIGERIA_TIME) + timedelta(days=days)).strftime("%-d %B")


def describe(row: Row, now: datetime) -> str:
    if row.queue_gap:
        actual = f", below the unit-test floor of {FLOOR}" if row.below_floor else ""
        noun = "passage" if row.refill_needed == 1 else "passages"
        return (f"{row.name} ({row.channel}): {row.left} left{actual}. "
                f"If the next top-up uses {row.queue_gap} from the roadmap, "
                f"{row.projected} would remain. Add {row.refill_needed} reviewed {noun} "
                "to stay above the warning threshold.")
    if row.below_floor:
        return (f"{row.name} ({row.channel}): {row.left} left, under the floor of {FLOOR}. "
                f"The roadmap count is below the unit-test floor in this checkout.")
    days = row.days_until_tests_fail
    return (f"{row.name} ({row.channel}): {row.left} left. At one a day the unit tests "
            f"start failing in about {days} day{'s' if days != 1 else ''} "
            f"(around {_when(now, days)}).")


def marker(rows: list[Row]) -> str:
    return ",".join(f"{r.channel}={r.left}" for r in rows if r.low)


def _gap_marker(rows: list[Row]) -> str:
    gaps = ",".join(f"{r.channel}={r.queue_gap}" for r in rows if r.queue_gap)
    return f"<!-- queue-gaps: {gaps} -->" if gaps else ""


def issue_body(rows: list[Row], now: datetime) -> str:
    low = sorted((r for r in rows if r.low), key=lambda r: (r.projected, r.left))
    lines = [
        f"Checked at {now.strftime('%Y-%m-%d %H:%M')} UTC "
        f"({(now + timedelta(hours=1)).strftime('%A %-d %B, %-I:%M%p')} Nigeria time).",
        "",
        "Each channel has a list of Bible passages planned for its future long-form "
        "prayers. A channel uses about one a day. This report does not check "
        "whether videos are being written or published.",
        "",
        f"### Running low ({FLOOR + WARN_DAYS * USED_PER_DAY} or fewer left now or after a queue top-up)",
    ]
    lines += [f"- {describe(r, now)}" for r in low]
    lines += [
        "",
        "The projection assumes each missing script uses a new passage. Repairing drafts "
        "may use fewer. Only actual counts determine whether tests fail.",
        "",
        "### What happens if nothing is done",
        f"- Under {FLOOR} left, the unit tests fail on `main`. Every pull request then "
        "shows a failed check for this reason, whatever it changes.",
        "- At none left, that channel has no passage to write its next long-form from.",
        "",
        "### What to do",
        "Ask for more passages to be added to the roadmap of each channel above "
        "(`scripts/continuous_research.py`). Fifteen more is about two weeks.",
        "",
        "### Every channel",
        "| Channel | Planned | Left | After top-up | Minimum additions |",
        "|---|---:|---:|---:|---:|",
    ]
    lines += [f"| {r.name} ({r.channel}) | {r.planned} | {r.left} | {r.projected} | {r.refill_needed} |" for r in rows]
    lines += [
        "",
        "---",
        "This issue is maintained automatically (`scripts/roadmap_headroom.py`). It "
        f"closes itself when every channel has more than {FLOOR + WARN_DAYS * USED_PER_DAY} "
        "left after the projected top-up. Nothing here needs a reply.",
        "",
        f"<!-- roadmap-headroom: {marker(rows)} -->",
        _gap_marker(rows),
    ]
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# GitHub issue
# --------------------------------------------------------------------------- #
def _gh(args: list[str]) -> subprocess.CompletedProcess:
    return subprocess.run(["gh", *args], capture_output=True, text=True, cwd=ROOT, timeout=60)


def gh_available() -> bool:
    return bool(shutil.which("gh")
                and (os.environ.get("GITHUB_TOKEN") or os.environ.get("GH_TOKEN")))


def open_issue() -> dict | None:
    """The open issue with exactly this title.

    Found by title, because labels are not applied reliably on this repository
    (see `pipeline_watchdog.open_issue_number`). Read from the plain list of open
    issues and not from a search: the search index lags a new issue by a minute
    or more, and two runs close together would each open one.
    """
    proc = _gh(["issue", "list", "--state", "open", "--json", "number,title,body",
                "--limit", "200"])
    if proc.returncode != 0:
        raise RuntimeError(f"gh issue list failed: {(proc.stderr or '').strip()[:200]}")
    for item in json.loads(proc.stdout or "[]"):
        if str(item.get("title") or "").strip() == ISSUE_TITLE:
            return item
    return None


def _low_channels(text: str) -> dict[str, int]:
    match = _MARKER.search(text or "")
    out: dict[str, int] = {}
    if not match:
        return out
    for part in match.group(1).split(","):
        name, _, count = part.partition("=")
        if name and count.strip().lstrip("-").isdigit():
            out[name.strip()] = int(count)
    return out


def sync_issue(rows: list[Row], now: datetime | None = None, dry_run: bool = False) -> str:
    """Open, update or close the one issue. Returns what was done."""
    now = now or datetime.now(timezone.utc)
    low = [r for r in rows if r.low]
    if dry_run or not gh_available():
        return "skipped"

    current = open_issue()
    if not low:
        if current is None:
            return "nothing to report"
        proc = _gh(["issue", "close", str(current["number"]), "--comment",
                    f"Every channel has more than {FLOOR + WARN_DAYS * USED_PER_DAY} planned "
                    "passages left after the projected top-up. Closing automatically."])
        if proc.returncode != 0:
            raise RuntimeError(f"gh issue close failed: {(proc.stderr or '').strip()[:200]}")
        return "closed"

    body = issue_body(rows, now)
    if current is None:
        proc = _gh(["issue", "create", "--title", ISSUE_TITLE, "--body", body])
        if proc.returncode != 0:
            raise RuntimeError(f"gh issue create failed: {(proc.stderr or '').strip()[:200]}")
        return "opened"

    before = _low_channels(current.get("body") or "")
    after = {r.channel: r.left for r in low}
    old_gap = re.search(r"<!-- queue-gaps: .*? -->", current.get("body") or "")
    if before == after and (old_gap.group() if old_gap else "") == _gap_marker(rows):
        return "unchanged"
    # Send the notification before advancing the marker. If it fails, the old
    # marker remains and the next run can retry instead of losing the alert.
    news = [r for r in low
            if r.channel not in before or (r.below_floor and before[r.channel] >= FLOOR)]
    if news:
        proc = _gh(["issue", "comment", str(current["number"]), "--body",
                    "\n".join(f"- {describe(r, now)}" for r in news)])
        if proc.returncode != 0:
            raise RuntimeError(f"gh issue comment failed: {(proc.stderr or '').strip()[:200]}")
    proc = _gh(["issue", "edit", str(current["number"]), "--body", body])
    if proc.returncode != 0:
        raise RuntimeError(f"gh issue edit failed: {(proc.stderr or '').strip()[:200]}")
    return "updated and commented" if news else "updated"



def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--sync-issue", action="store_true",
                        help="open, update or close the tracking issue")
    parser.add_argument("--queue-target", type=int, default=0,
                        help="forecast the reserve after filling each long-form queue to this size")
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)

    now = datetime.now(timezone.utc)
    if args.queue_target < 0:
        parser.error("--queue-target must be nonnegative")
    rows = headroom(queue_target=args.queue_target) if args.queue_target else headroom()
    report_stream = sys.stderr if args.json else sys.stdout
    if not rows:
        print("::error title=Planned passages could not be counted::no scheduled channel found",
              file=report_stream)
        return 1
    if args.json:
        print(json.dumps([{"channel": r.channel, "name": r.name, "planned": r.planned,
                           "left": r.left, "low": r.low, "queue_gap": r.queue_gap,
                           "projected": r.projected, "refill_needed": r.refill_needed} for r in rows], indent=2))
    else:
        for r in rows:
            flag = "UNDER THE FLOOR" if r.below_floor else ("low" if r.low else "ok")
            forecast = f"  after top-up {r.projected:3d}" if args.queue_target else ""
            print(f"[headroom] {r.channel:13s} planned {r.planned:3d}  left {r.left:3d}{forecast}  {flag}")
    for r in rows:
        if r.low:
            level = "error" if r.below_floor else "warning"
            print(f"::{level} title=Planned passages running low ({r.channel})::{describe(r, now)}",
                  file=report_stream)

    if args.sync_issue:
        try:
            action = sync_issue(rows, now)
        except Exception as exc:  # noqa: BLE001 - the table above is still the report
            print(f"::warning title=The planned-passages issue could not be written::"
                  f"{type(exc).__name__}: {str(exc)[:300]}", file=report_stream)
            action = "could not deliver"
        print(f"[headroom] issue: {action}", file=report_stream)
    return 0


if __name__ == "__main__":  # pragma: no cover
    sys.exit(main())
