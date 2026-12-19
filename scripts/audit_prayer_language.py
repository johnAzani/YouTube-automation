"""Read-only review of archaic wording in the unpublished prayer queue.

This is a triage aid, not a verdict on a script's accuracy or relatability.
It does not change queue status, narration, or published receipts.
"""
from __future__ import annotations

import argparse
import json
import re
from collections import Counter
from pathlib import Path

import yaml

from pipeline.channel_capabilities import known_channels
from pipeline.config import CONTENT_DIR

ARCHAIC = re.compile(
    r"\b(?:thou|thee|thy|thine|hast|hath|doth|shalt|wilt|art|didst|"
    r"canst|wouldst|sayeth|doeth|cometh|maketh|keepeth|giveth|loveth|"
    r"leadeth|walketh)\b", re.IGNORECASE,
)
# Read the registry, never a hand-written roster: a channel added tomorrow must
# not be audited as "not one of ours" and silently skipped.
CHANNELS = frozenset(known_channels())


def _known_channel(meta: dict) -> bool:
    channel = meta.get("channel")
    if not isinstance(channel, str) or not channel.strip():
        raise ValueError("missing or invalid channel")
    return channel in CHANNELS


def audit(content_dir: Path) -> dict:
    """Return counts and filenames, including unreadable items; never write files."""
    counts: Counter = Counter()
    flagged = []
    errors = []
    for name in ("queue", "shorts-queue", "shorts-scripts"):
        if not (content_dir / name).is_dir():
            errors.append({"file": str(content_dir / name), "reason": "directory missing"})
    for path in sorted((content_dir / "queue").glob("*.md")):
        try:
            parts = path.read_text(encoding="utf-8").split("---", 2)
            if len(parts) != 3 or parts[0].strip():
                raise ValueError("missing front matter")
            meta = yaml.safe_load(parts[1]) or {}
            if not isinstance(meta, dict):
                raise ValueError("front matter is not a mapping")
            # Pre-channel business documentaries are not prayer scripts.
            if ("channel" not in meta and meta.get("status") == "draft"
                    and meta.get("niche") == "finance and business"):
                continue
            if not _known_channel(meta):
                continue
            counts["longform"] += 1
            if ARCHAIC.search(parts[2]):
                counts["longform_flagged"] += 1
                flagged.append({"format": "longform", "file": path.name})
        except (OSError, UnicodeError, ValueError, yaml.YAMLError) as exc:
            errors.append({"file": str(path), "reason": str(exc)})
    for path in sorted((content_dir / "shorts-queue").glob("*.yml")):
        try:
            data = yaml.safe_load(path.read_text(encoding="utf-8")) or {}
            if not isinstance(data, dict):
                raise ValueError("manifest is not a mapping")
            if not _known_channel(data):
                continue
            counts["shorts"] += 1
            key = data.get("short")
            if not isinstance(key, str) or not re.fullmatch(r"[A-Za-z0-9_-]+", key):
                raise ValueError("invalid Short key")
            spec = json.loads((content_dir / "shorts-scripts" / f"{key}.json").read_text(encoding="utf-8"))
            captions = spec.get("captions")
            if not isinstance(captions, list) or not captions:
                raise ValueError("missing captions")
            if any(not isinstance(c, list) or len(c) != 3 or not isinstance(c[2], str) for c in captions):
                raise ValueError("invalid caption")
            if ARCHAIC.search(" ".join(c[2] for c in captions)):
                counts["shorts_flagged"] += 1
                flagged.append({"format": "short", "file": path.name})
        except (OSError, UnicodeError, ValueError, TypeError, AttributeError, yaml.YAMLError) as exc:
            errors.append({"file": str(path), "reason": str(exc)})
    return {"counts": {key: counts[key] for key in ("longform", "longform_flagged", "shorts", "shorts_flagged")},
            "flagged": flagged, "errors": errors,
            "limitation": "Markers are incomplete; absence does not establish modern language or accurate scripture."}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--content-dir", type=Path, default=CONTENT_DIR)
    args = parser.parse_args()
    result = audit(args.content_dir)
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return int(bool(result["errors"]))


if __name__ == "__main__":
    raise SystemExit(main())
