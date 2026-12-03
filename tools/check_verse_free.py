"""Is this verse free to use for a roadmap row?

"Free" means the verse is not already used by anything the repository holds:
no roadmap row, corpus or seasonal passage, evergreen list, or named queued or
published passage. The check is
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

from pipeline.passage_supply import expanded_reference, index, prayed_anywhere  # noqa: E402
from pipeline.scripture_text import exists  # noqa: E402


def free(target: str) -> bool:
    """True only for a valid passage not covered by the recorded sources."""
    parts = expanded_reference(target)
    if not parts or not exists(target):
        return False
    taken = index(prayed_anywhere())
    for book, chapter, verse in parts:
        used = taken.get((book, chapter), set())
        if (verse is None and used) or None in used or verse in used:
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
