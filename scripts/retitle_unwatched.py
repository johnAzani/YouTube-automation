#!/usr/bin/env python3
"""Give a channel's unwatched long-forms a need-first title. See pipeline/retitle.py.

Two steps, because the receipt must be edited on the tree it is committed on:

    python scripts/retitle_unwatched.py --channel prayer7 --ledger /tmp/retitles.json \
        --snapshot /tmp/retitle-snapshot.json
        reads the public snapshot this job just took,
        chooses at most two long-forms, asks the model for a title for each and
        writes the accepted ones to the ledger. Changes nothing else.

    python scripts/retitle_unwatched.py --apply-ledger /tmp/retitles.json
        stamps each ledger entry into its receipt and prints the paths changed.

The monitor's metadata sync then pushes each receipt's title to YouTube.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import lessons, retitle, title_variety  # noqa: E402
from pipeline.channels import get_channel, normalize_channel_id  # noqa: E402


def _model_asker(channel_id: str):
    """``ask(prompt) -> text`` on the channel's own free-tier text models, or ``None``."""
    from pipeline.gemini_brain import GeminiBrain, text_model_candidates

    brain = GeminiBrain(channel_id=channel_id)
    if not brain.is_api_available():
        return None

    def ask(prompt: str) -> str:
        for model in text_model_candidates(brain.model):
            answer = brain._call_model(model, prompt)
            if answer:
                return answer
        return ""

    return ask


def current_snapshot(path: Path, channel_id: str, *, now: datetime | None = None) -> list[dict]:
    """Read this run's channel-specific snapshot; never fall back to old CSV rows."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        stamp = datetime.fromisoformat(str(data["observed_at"]).replace("Z", "+00:00"))
        now = now or datetime.now(timezone.utc)
        if stamp.tzinfo is None or stamp > now or now - stamp > timedelta(hours=24):
            raise ValueError("snapshot time is invalid or older than 24 hours")
        if data["channel"] != normalize_channel_id(channel_id) or not isinstance(data["rows"], list):
            raise ValueError("snapshot channel or rows are invalid")
        if any(not isinstance(row, dict) or row.get("channel_key") != data["channel"]
               or row.get("observed_at") != data["observed_at"]
               or row.get("snapshot_date") != stamp.date().isoformat() for row in data["rows"]):
            raise ValueError("snapshot rows do not match their batch")
        return data["rows"]
    except (OSError, ValueError, TypeError, KeyError, AttributeError) as exc:
        print(f"::warning title=Retitle snapshot unavailable::{exc}; no titles will be chosen")
        return []


def choose(channel_id: str, ledger: Path, *, ask=None, snapshots=None, today=None,
           published_dir: Path | None = None, queue_dir: Path | None = None) -> list[dict]:
    channel_id = normalize_channel_id(channel_id)
    snapshots = [] if snapshots is None else snapshots
    ledger.write_text("[]", encoding="utf-8")
    if not snapshots:
        print("[retitle] no metrics snapshot in this run; nothing is changed without view counts")
        return []
    where = {} if published_dir is None else {"published_dir": published_dir}
    targets = retitle.find_targets(channel_id, snapshots, today=today, **where)
    if not targets:
        print(f"[retitle] {channel_id}: no long-form is {retitle.MIN_AGE_DAYS}+ days old with "
              f"{retitle.MAX_VIEWS} views or fewer and its first title")
        return []
    ask = ask or _model_asker(channel_id)
    if ask is None:
        print(f"::notice title=Retitle skipped ({channel_id})::{len(targets)} unwatched "
              "long-form(s) are waiting for a new title; no text model is available in this run")
        return []
    name = get_channel(channel_id).display_name
    stamp = (today or datetime.now(timezone.utc).date()).isoformat()
    # What the channel's titles already look like, so the new one is not the
    # eighth to open with the same word or the second to word a need one way.
    variety = title_variety.variety_for(channel_id, published_dir=published_dir,
                                        queue_dir=queue_dir)
    # Phrases this channel's own videos have proven (pipeline/lessons.py). A phrase
    # still under test is not offered here: a retitled video is not part of a test.
    words = lessons.block_for(channel_id, proven_only=True)
    entries: list[dict] = []
    for target in targets:
        title, why = retitle.propose_title(target, name, ask, variety=variety, words=words)
        if title is not None:
            variety = variety.with_title(title, name)
        if title is None:
            print(f"::warning title=No new title ({channel_id})::{target.path.name}: {why[:200]}")
            continue
        entries.append({"file": str(target.path.relative_to(ROOT)) if target.path.is_relative_to(ROOT)
                        else str(target.path),
                        "video_id": target.video_id, "channel": target.channel,
                        "old_title": target.title, "new_title": title, "date": stamp})
        print(f"::notice title=New title ({channel_id})::{target.video_id} "
              f"({target.views} views in {target.age_days} days): "
              f"'{target.title}' -> '{title}'")
    ledger.write_text(json.dumps(entries, indent=2), encoding="utf-8")
    return entries


def apply(ledger: Path, root: Path = ROOT, *, published_dir: Path | None = None,
          queue_dir: Path | None = None) -> list[str]:
    """Recheck identity and title rules against the tree being committed."""
    from pipeline.gemini_brain import extract_scripture_reference
    from pipeline.queue_titles import variety_without
    from pipeline.script_doc import parse_script
    from pipeline.scripture_text import exists as scripture_exists

    try:
        entries = json.loads(ledger.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return []
    changed: list[str] = []
    for entry in entries:
        path = Path(entry["file"])
        path = path if path.is_absolute() else root / path
        try:
            doc = parse_script(path)
        except Exception as exc:  # noqa: BLE001
            print(f"[retitle] {path.name}: unreadable receipt ({exc})", file=sys.stderr)
            continue
        channel = normalize_channel_id(doc.channel)
        if (not entry.get("video_id") or not entry.get("channel")
                or str(doc.meta.get("youtube_video_id") or "").strip() != str(entry["video_id"])
                or channel != entry["channel"]):
            print(f"[retitle] {path.name}: video or channel changed since selection", file=sys.stderr)
            continue
        if (str(doc.status).lower() != "published" or doc.format == "short"
                or "faith" not in str(doc.meta.get("niche") or "").lower()
                or doc.meta.get("receipt_recovered_from_youtube")
                or str(doc.meta.get("youtube_status") or "") == "deleted_or_missing"
                or str(doc.id) in retitle._pinned_title_ids()):
            print(f"[retitle] {path.name}: receipt is no longer eligible", file=sys.stderr)
            continue
        reference = extract_scripture_reference(doc)
        if (not reference or not scripture_exists(reference)
                or reference.lower() not in str(doc.title).lower().replace("–", "-")):
            print(f"[retitle] {path.name}: no verifiable reference in the current title", file=sys.stderr)
            continue
        name = get_channel(channel).display_name
        variety = variety_without(doc.title, channel, published_dir=published_dir,
                                  queue_dir=queue_dir)
        problems = retitle.title_problems(entry["new_title"], reference, name,
                                          doc.title, variety)
        if problems:
            print(f"[retitle] {path.name}: refused on re-check: {'; '.join(problems[:3])}",
                  file=sys.stderr)
            continue
        outcome = retitle.apply_ledger_entry(path, entry)
        print(f"[retitle] {path.name}: {outcome}", file=sys.stderr)
        if outcome == "stamped":
            changed.append(entry["file"])
    return changed


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--channel")
    parser.add_argument("--ledger", type=Path)
    parser.add_argument("--apply-ledger", type=Path)
    parser.add_argument("--snapshot", type=Path, help="this run's channel-specific public metrics")
    args = parser.parse_args(argv)
    if args.apply_ledger:
        for path in apply(args.apply_ledger):
            print(path)
        return 0
    if not (args.channel and args.ledger):
        parser.error("--channel and --ledger, or --apply-ledger")
    snapshots = current_snapshot(args.snapshot, args.channel) if args.snapshot else []
    choose(args.channel, args.ledger, snapshots=snapshots)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
