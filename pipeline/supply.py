"""Keep the long-form queue publishable, without a person in the loop.

The brain could already *author* a script, and `tools/expand_scripts.py` could
already lengthen one, but they were separate crons in separate workflows with an
ordering dependency nobody enforced:

* 02:14 UTC expansion, 03:14 UTC brain, 06:14 UTC production. If the expansion
  run was delayed or skipped, production had nothing runnable — and it printed a
  cheerful notice and exited 0, so nothing looked broken.
* The brain counted runway as "approved scripts", including the 100–350 word ones
  it could not publish. So it kept *adding* more of them: twenty-one approved
  scripts in `content/queue/` and not one over the word floor.
* Every new script was authored short, and nothing ever lengthened it.

This module is the missing loop, in one place and in the right order:

    1. lengthen approved scripts that are under the floor,
    2. if the queue still has nothing publishable, author a new one,
    3. verify the result is actually publishable,
    4. say plainly what happened.

The word floor is never lowered — see `MIN_LONGFORM_WORDS`. Every write goes
through `tools.expand_scripts.validate`, which refuses to rewrite, reorder or
drop a single reviewed line, refuses padding, refuses creator names, and refuses
to expand a script whose body quotes the wrong psalm.

Callers: the brain cron (`scripts/gemini_brain.py --ensure-supply`) and the
production workflow, so a missed brain run is repaired by the next release slot
instead of becoming an empty evening.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

ROOT = Path(__file__).resolve().parent.parent

# How many model calls one run may spend lengthening the backlog. The free tier
# is shared with authoring, and a run that spends its whole budget on old scripts
# cannot author the new one the queue actually needs.
MAX_EXPANSIONS_PER_RUN = 3
# When nothing is publishable there is no reason to be frugal: every release slot
# that runs against an empty queue is a wasted slot, and each job converges over
# up to `MAX_ATTEMPTS` model calls, so an empty queue spends more calls per job.
MAX_EXPANSIONS_WHEN_EMPTY = 5
MAX_MODEL_CALLS_PER_RUN = 10
MAX_AUTHORS_PER_RUN = 2
MAX_AUTHORS_WHEN_EMPTY = 4
#: A refused passage costs a whole script's worth of free-tier calls, so a run moves
#: past one of them and no more.
MAX_PASSAGES_SKIPPED_PER_RUN = 1
EXPANSION_TARGET_WORDS = 900

# How many long-forms a day the supply is sized for. Since 14 November 2026 a
# channel publishes one long-form a day (scripts/produce_plan.py); the figure
# stays at three on purpose, so the long-form queue holds three days of runway
# instead of one and a bad authoring day does not empty it.
SLOTS_PER_DAY = 3
# Shorts go out at five slots a day. The daily brain run tops each channel up to
# two days' worth, so a missed or failed brain run costs nothing the next day.
SHORTS_PER_DAY = 5
SHORTS_READY_TARGET = 2 * SHORTS_PER_DAY


@dataclass
class SupplyReport:
    channel: str = ""
    publishable_before: int = 0
    expanded: list[dict[str, Any]] = field(default_factory=list)
    authored: Any = None
    authored_all: list[dict[str, Any]] = field(default_factory=list)
    publishable_after: int = 0
    wanted: int = 1
    blocked: list[str] = field(default_factory=list)

    @property
    def ok(self) -> bool:
        """True when the queue can publish without anyone touching it."""
        return self.publishable_after > 0

    def as_dict(self) -> dict[str, Any]:
        return {
            "channel": self.channel,
            "publishable_before": self.publishable_before,
            "wanted": self.wanted,
            "publishable_after": self.publishable_after,
            "expanded": self.expanded,
            "authored": self.authored,
            "blocked": self.blocked,
            "ok": self.ok,
        }

    def summary(self) -> str:
        bits = [f"{self.publishable_before} publishable before"]
        if self.expanded:
            wrote = [e for e in self.expanded if e.get("written")]
            bits.append(f"{len(wrote)}/{len(self.expanded)} script(s) lengthened")
        authored_rows = (
            [self.authored] if isinstance(self.authored, dict)
            else list(self.authored) if isinstance(self.authored, list)
            else []
        )
        authored_ids = [
            str(r.get("job_id"))
            for r in authored_rows
            if isinstance(r, dict) and r.get("job_id")
        ]
        if authored_ids:
            bits.append(f"authored {', '.join(authored_ids)}")
        bits.append(f"{self.publishable_after} publishable after")
        return "; ".join(bits)


def _wanted_channel(channel_id: str | None, brain=None) -> str | None:
    if channel_id:
        from .channels import normalize_channel_id
        return normalize_channel_id(channel_id)
    brain_channel = getattr(brain, "channel_id", None) if brain is not None else None
    if brain_channel:
        from .channels import normalize_channel_id
        return normalize_channel_id(brain_channel)
    return None


# Unreadable queue files met by the last `publishable_longform()` scan. They are
# not counted as supply, but they are not nothing either: a file that cannot be
# parsed looks exactly like a file that does not exist, so a queue could read as
# dry while a ready script sits there unreadable.
UNREADABLE_QUEUE_FILES: list[str] = []


def publishable_longform(queue_dir: Path | None = None,
                         channel_id: str | None = None) -> list[Path]:
    """Approved scripts that are actually over the word floor.

    Uses the production selector, so this can never disagree with what the
    publisher will pick up. When `channel_id` is given the count is strictly
    that channel's: a healthy Secret Place queue must never make a starving
    Morning Altar queue look supplied (and vice versa).
    """
    from .originality import scene_problem
    from .channels import normalize_channel_id
    from .script_doc import MIN_LONGFORM_WORDS, parse_script

    wanted = normalize_channel_id(channel_id) if channel_id else None
    UNREADABLE_QUEUE_FILES.clear()

    if queue_dir is not None:  # tests: a scratch queue
        out: list[Path] = []
        for path in sorted(Path(queue_dir).glob("*.md")):
            try:
                doc = parse_script(path)
            except Exception:  # noqa: BLE001 - one bad file must not hide the rest
                UNREADABLE_QUEUE_FILES.append(path.name)
                continue
            if wanted and doc.channel != wanted:
                continue
            if str(doc.status).strip().lower() == "approved" and doc.word_count >= MIN_LONGFORM_WORDS and not scene_problem(doc):
                out.append(path)
        return out

    if wanted is None:
        from .run import select_jobs
        return select_jobs(all_flag=False, job_path=None, next_flag=False) or []

    # Explicit channel against the real queue: scan with the same rules the
    # production selector applies (approved, over floor, own channel only).
    from .config import QUEUE_DIR
    out = []
    for path in sorted(Path(QUEUE_DIR).glob("*.md")):
        try:
            doc = parse_script(path)
        except Exception:  # noqa: BLE001 - one bad file must not hide the rest
            UNREADABLE_QUEUE_FILES.append(path.name)
            continue
        if doc.channel != wanted:
            continue
        if str(doc.status).strip().lower() == "approved" and doc.word_count >= MIN_LONGFORM_WORDS and not scene_problem(doc):
            out.append(path)
    return out


def under_gate_jobs(queue_dir: Path | None = None, channel_id: str | None = None):
    from tools.expand_scripts import under_gate

    if queue_dir is None:
        return under_gate(channel_id=channel_id)
    return under_gate(sorted(Path(queue_dir).glob("*.md")), channel_id=channel_id)


def expand_backlog(limit: int = MAX_EXPANSIONS_PER_RUN, target: int = EXPANSION_TARGET_WORDS,
                   queue_dir: Path | None = None, write: bool = True,
                   channel_id: str | None = None) -> list[dict[str, Any]]:
    """Lengthen up to `limit` approved-but-short scripts. Returns one row each.

    A provider that cannot write (no key, quota, model refusal) is reported per
    script and writes nothing; it never falls back to padding.
    """
    from tools.expand_scripts import expand_job

    rows: list[dict[str, Any]] = []
    calls = 0
    for job in under_gate_jobs(queue_dir, channel_id=channel_id)[:limit]:
        if calls >= MAX_MODEL_CALLS_PER_RUN:
            break
        result = expand_job(job, provider="gemini", target=target, write=write)
        calls += getattr(result, "attempts", 1)
        row = result.as_dict()
        row["file"] = Path(row.get("file", job.path.name)).name
        rows.append(row)
    return rows


def set_status(path: Path, status: str, approved_by: str = "") -> None:
    """Rewrite only the frontmatter `status:` line, leaving every word intact.

    This is the single choke point for approval in the whole codebase, so the rule
    that approval means publishable lives here: a long-form script under the word
    floor cannot be marked approved by any caller, brain or human or test. The 21
    short scripts that sat approved for weeks are why this guard exists.
    """
    import re

    from .script_doc import MIN_LONGFORM_WORDS, parse_script

    if status == "approved":
        doc = parse_script(Path(path))
        if doc.format == "longform" and doc.word_count < MIN_LONGFORM_WORDS:
            raise ValueError(
                f"{Path(path).name}: {doc.word_count} words cannot be approved — the "
                f"long-form floor is {MIN_LONGFORM_WORDS}. Approved must mean publishable."
            )

    text = Path(path).read_text(encoding="utf-8")
    match = re.match(r"^---\n(.*?)\n---\n", text, re.S)
    if not match:
        raise ValueError(f"{path}: no frontmatter to edit")
    head, rest = match.group(1), text[match.end():]

    lines = head.splitlines()
    replaced = False
    for i, line in enumerate(lines):
        if re.match(r"^status\s*:", line):
            comment = f"  #{line.split('#', 1)[1]}" if "#" in line else ""
            lines[i] = f"status: {status}{comment}"
            replaced = True
    if not replaced:
        lines.append(f"status: {status}")
    if approved_by:
        lines = [ln for ln in lines if not ln.startswith("approved_by:")]
        lines.append(f"approved_by: {approved_by}")
    Path(path).write_text("---\n" + "\n".join(lines) + "\n---\n" + rest, encoding="utf-8")


def author_new(brain, expand_target: int = EXPANSION_TARGET_WORDS) -> dict[str, Any]:
    """Author, lengthen if needed, verify, and stage one new long-form job."""
    from .gemini_brain import BrainAuthoringError

    try:
        result = brain.replenish_pipeline(min_runway_days=999.0)  # force one authoring pass
    except BrainAuthoringError as exc:
        return {"ok": False, "reason": str(exc)}
    except Exception as exc:  # noqa: BLE001
        return {"ok": False, "reason": f"{type(exc).__name__}: {exc}"}
    if result is None:
        return {"ok": False, "reason": "brain returned no script"}

    row: dict[str, Any] = {
        "ok": True,
        "job_id": result.job_id,
        "longform_path": str(result.longform_path),
        "words": result.word_count,
        "short_manifest": str(result.short_manifest_path) if result.short_manifest_path else None,
    }

    # A freshly authored script that lands under the floor is not publishable;
    # lengthen it in the same run rather than leaving it for tomorrow's cron.
    from .script_doc import MIN_LONGFORM_WORDS, parse_script
    from tools.expand_scripts import expand_job, load_job

    doc = parse_script(result.longform_path)
    if doc.word_count < MIN_LONGFORM_WORDS:
        job = load_job(result.longform_path)
        res = expand_job(job, provider="gemini", target=expand_target, write=True)
        row["expansion"] = res.as_dict()
        if res.written:
            row["words"] = res.after
        doc = parse_script(result.longform_path)

    row["words"] = doc.word_count
    # Channel is a hard gate, not metadata decoration: a brain scoped to one
    # channel must never approve a script that declares (or defaults to)
    # another. Undeclared defaults to secret-place, so a Morning Altar brain
    # whose model omitted `channel: prayer2` fails here instead of feeding
    # the wrong channel.
    brain_channel = _wanted_channel(None, brain)
    if brain_channel and doc.channel != brain_channel:
        row["ok"] = False
        row["reason"] = (f"authored script declares channel {doc.channel!r}, "
                         f"expected {brain_channel!r}; refused")
        return row
    if doc.word_count < MIN_LONGFORM_WORDS:
        row["ok"] = False
        row["reason"] = (f"authored {doc.word_count} words; still under the "
                         f"{MIN_LONGFORM_WORDS}-word floor and expansion could not fix it")
        return row

    # Scripture label is checked by machine before anything is approved: a Psalm 27
    # job carrying Psalm 121 text is the defect that shipped once already.
    from tools.expand_scripts import load_job, scripture_mismatch

    leaked = scripture_mismatch(load_job(result.longform_path))
    if leaked:
        # Refused means it cannot publish. The model writes `status: approved` itself,
        # so without this a refused script stayed approved in the queue and the
        # count the run reported disagreed with what production would pick up.
        if str(doc.status).strip().lower() == "approved":
            set_status(result.longform_path, "draft")
        row["ok"] = False
        names = ", ".join(f"Psalm {n}" for n in leaked)
        row["reason"] = (f"body quotes {names} under a "
                         f"{doc.title.split(':')[0]} title; refused")
        return row

    live_queue = (ROOT / "content" / "queue").resolve()
    if result.longform_path.parent.resolve() == live_queue:
        from . import originality
        orig_problems = originality.check(doc)
        if orig_problems:
            if str(doc.status).strip().lower() == "approved":
                set_status(result.longform_path, "draft")
            row["ok"] = False
            row["reason"] = f"originality check failed: {'; '.join(orig_problems)}"
            return row

    # The editorial gate is real, it is just no longer a human queue: the brain
    # approves only a script that cleared the floor, the scripture check, and the
    # factcheck worksheet `verify_and_stage` wrote. A human can still downgrade it.
    if str(doc.status).strip().lower() != "approved":
        set_status(result.longform_path, "approved", approved_by="brain")
        doc = parse_script(result.longform_path)
        row["approved_by_brain"] = True
        if result.longform_path.parent.resolve() == live_queue:
            from scripts.factcheck import main as factcheck_main

            factcheck_main([str(result.longform_path), "--force"])

    row["publishable"] = doc.word_count >= MIN_LONGFORM_WORDS
    row["words"] = doc.word_count
    row["status"] = doc.status
    return row


def ensure_supply(brain, limit: int = MAX_EXPANSIONS_PER_RUN,
                  target: int = EXPANSION_TARGET_WORDS,
                  queue_dir: Path | None = None, write: bool = True,
                  min_publishable: int = 1,
                  max_authors: int | None = None,
                  channel_id: str | None = None) -> SupplyReport:
    """The whole loop: lengthen the backlog, author what is still missing, verify.

    `min_publishable` is how much runway to leave behind: 1 means "tomorrow can
    publish", 2 means "tomorrow and the day after". Authoring stops at that count
    so a healthy queue spends nothing.
    """
    channel = _wanted_channel(channel_id, brain)
    report = SupplyReport()
    report.channel = channel or ""
    report.wanted = min_publishable
    report.publishable_before = len(publishable_longform(queue_dir, channel_id=channel))

    # Lengthening is the only way the under-floor backlog ever becomes publishable,
    # and it was capped at three per run no matter how far behind the queue was:
    # the backlog could not close while production was spending three schedules a
    # day. Spend enough model calls to close the gap, still within one run's budget.
    shortfall = max(0, min_publishable - report.publishable_before)
    limit = max(limit, min(shortfall, MAX_EXPANSIONS_WHEN_EMPTY))
    if report.publishable_before == 0:
        limit = max(limit, MAX_EXPANSIONS_WHEN_EMPTY)
    report.expanded = expand_backlog(limit=limit, target=target, queue_dir=queue_dir, write=write, channel_id=channel)
    for row in report.expanded:
        if row.get("problems"):
            report.blocked.append(f"{row['job_id']}: {row['problems'][0]}")

    report.publishable_after = len(publishable_longform(queue_dir, channel_id=channel))

    author_budget = (
        (MAX_AUTHORS_WHEN_EMPTY if report.publishable_after == 0 else MAX_AUTHORS_PER_RUN)
        if max_authors is None
        else max_authors
    )
    authored: list[dict[str, Any]] = []
    moved_on = 0
    for _ in range(max(0, author_budget)):
        if report.publishable_after >= min_publishable or brain is None:
            break
        row = author_new(brain, expand_target=target)
        authored.append(row)
        if not row.get("ok"):
            report.blocked.append(f"authoring: {row.get('reason')}")
            # One passage the gates will not take must not starve the channel. The
            # Covenant Shield's brain tried Psalm 91:1-2 every day, was refused every
            # day, and never reached the 22 passages behind it. When the models
            # answered and the answer was refused, try the next passage, once.
            refused = getattr(brain, "passage_was_refused", None)
            if moved_on < MAX_PASSAGES_SKIPPED_PER_RUN and callable(refused) and refused() is True:
                moved_on += 1
                continue
            break
        report.publishable_after = len(publishable_longform(queue_dir, channel_id=channel))

    report.authored = authored[0] if len(authored) == 1 else (authored or None)
    report.authored_all = authored

    # Companion Shorts parity: when running against the live repo with a real
    # Brain (`replenish_shorts_queue`), also ensure at least 2 renderable Shorts
    # are armed so consuming 1 Short in `produce.yml` never leaves `shorts:<ch>`
    # at 0 for the post-publish `automation-health.yml` gate.
    if queue_dir is None and write and brain is not None and hasattr(brain, "replenish_shorts_queue"):
        from .short_release import count_ready_shorts

        min_shorts = max(2, min(min_publishable, 3))
        if count_ready_shorts(channel_id=channel) < min_shorts:
            try:
                brain.replenish_shorts_queue(min_ready=min_shorts)
            except Exception as exc:  # noqa: BLE001
                report.blocked.append(f"shorts-replenish: {exc}")
        while (
            count_ready_shorts(channel_id=channel) < min_shorts
            and len(authored) < max(2, author_budget)
        ):
            row = author_new(brain, expand_target=target)
            authored.append(row)
            if not row.get("ok"):
                report.blocked.append(f"shorts-authoring: {row.get('reason')}")
                break
            report.publishable_after = len(publishable_longform(queue_dir, channel_id=channel))
        report.authored = authored[0] if len(authored) == 1 else (authored or None)
        report.authored_all = authored

    if report.publishable_after == 0 and not report.blocked:
        report.blocked.append(
            "no approved script is over the word floor and nothing could be authored"
        )
    return report
