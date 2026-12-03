"""Is this verse free to use for a roadmap row?

"Free" means the verse is not already used by anything the repository holds:
no roadmap row, no Short corpus passage, and no seasonal passage. The check is
**verse by verse**, because a reference that names a range covers every verse
in it — "Psalm 112:1-5" already holds "Psalm 112:4".

Run it from the repository root:

    python tools/check_verse_free.py Psalm 127:3 "Psalm 112:4"

It is a reading aid, not a decision. A verse can be free and still be wrong
for the channel; that is what a person is for.
"""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import seasonal as se  # noqa: E402
from pipeline.channels import scheduled_channels  # noqa: E402
from pipeline.evergreen_shorts import reference_parts, same_passage  # noqa: E402
from pipeline.passage_supply import corpus  # noqa: E402
from scripts.continuous_research import ROADMAPS  # noqa: E402


def _groups() -> tuple[list[tuple[str, str, str]], ...]:
    """Every reference the repository already holds, in three groups."""
    rows = [
        (channel, row["id"], row["scripture"])
        for channel, rows_ in ROADMAPS.items()
        for row in rows_
    ]
    curated = [
        (channel, "corpus", reference)
        for channel in scheduled_channels()
        for reference in corpus(channel)
    ]
    seasonal = []
    for season, table in se.PASSAGES.items():
        for channel, references in table.items():
            for reference in references:
                seasonal.append((season, channel, reference))
    return rows, curated, seasonal


def free(target: str) -> bool:
    """True when nothing the repository holds already covers this verse."""
    parts = reference_parts(target)
    if parts is None:
        return False
    for group in _groups():
        for _owner, _identifier, reference in group:
            other = reference_parts(reference)
            if other is not None and same_passage(parts, other):
                return False
    return True


def main(argv: list[str] | None = None) -> int:
    args = list(argv if argv is not None else sys.argv[1:])
    if not args:
        print(__doc__)
        return 0
    for target in args:
        print(f"{'FREE ' if free(target) else 'TAKEN'}  {target}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
