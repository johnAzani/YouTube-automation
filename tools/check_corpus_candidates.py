"""Check candidate corpus additions against the rules the corpus test holds.

Uses the same helpers as tests/test_passage_supply.py, so what it reports is
what the test would say.

Usage: python tools/check_corpus_candidates.py prayer2 "Isaiah 26:19,Hosea 6:4"
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from pipeline import passage_supply as ps
from pipeline.channels import scheduled_channels
from pipeline.evergreen_shorts import reference_parts, same_passage
from pipeline.scripture_text import parse_reference, passage
from scripts.continuous_research import ROADMAPS


def _verses(reference):
    """Every ``(book, chapter, verse)`` a reference covers.

    ``parse_reference`` takes a string; the repository's own lists hold
    ``(book, chapter, first)`` tuples as well, so both are accepted.
    """
    if isinstance(reference, tuple):
        book, chapter, first = reference
        return {(book, chapter, first)}
    book, chapter, verses = parse_reference(reference)
    assert verses, f"{reference} names no verse"
    return {(book, chapter, number) for number in verses}


def _every_row():
    return [(channel, row) for channel, rows in ROADMAPS.items() for row in rows]


def taken_elsewhere():
    """Every verse any channel has prayed or listed."""
    from pipeline.evergreen_shorts import EVERGREEN
    from pipeline.passage_supply import used_references

    taken = set()
    for channel in scheduled_channels():
        for ref in used_references(channel):
            taken |= _verses(ref)
        for ref in EVERGREEN.get(channel, ()):
            taken |= _verses(ref)
    return taken


def main():
    channel = sys.argv[1]
    candidates = [r.strip() for r in sys.argv[2].split(",") if r.strip()]

    taken = taken_elsewhere()
    corpus_seen = {}
    for cid in scheduled_channels():
        for ref in ps.corpus(cid):
            for verse in _verses(ref):
                corpus_seen[verse] = cid

    print(f"channel: {channel}  (corpus holds {len(ps.corpus(channel))} for it)")
    print(f"verses prayed or listed anywhere: {len(taken)}\n")

    for ref in candidates:
        problems = []
        try:
            verses = _verses(ref)
        except Exception as exc:                       # noqa: BLE001
            problems.append(f"the Bible does not hold it ({exc})")
            verses = set()
        if verses and not passage(ref):
            problems.append("passage() returns nothing")
        clash = verses & taken
        if clash:
            problems.append(f"prayed or listed elsewhere: {sorted(clash)}")
        dup = sorted({corpus_seen[v] for v in verses if v in corpus_seen})
        if dup:
            problems.append(f"already in the corpus of {dup}")
        parts = reference_parts(ref)
        for owner, row in _every_row():
            if same_passage(parts, reference_parts(row["scripture"])):
                problems.append(f"on a roadmap row ({owner} {row['id']}: {row['scripture']})")
                break
        print(f"{'OK  ' if not problems else 'BAD '} {ref}")
        for p in problems:
            print(f"       - {p}")


if __name__ == "__main__":
    main()
