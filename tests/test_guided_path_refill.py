"""The 3 December Guided Path refill is distinct and uses recorded free verses."""
from collections import Counter

from pipeline import passage_supply as supply
from pipeline.scripture_text import exists
from scripts import continuous_research as research

NEW = {
    '0868': 'Exodus 35:31', '0869': 'James 3:13',
    '0870': 'Proverbs 11:12', '0871': 'Job 38:36',
    '0872': 'Proverbs 15:32', '0873': 'Isaiah 2:3',
}


def test_rows_are_real_and_unique():
    all_rows = [row for roadmap in research.ROADMAPS.values() for row in roadmap]
    counts = Counter(row['id'] for row in all_rows)
    guided = {row['id']: row for row in research.ROADMAPS['prayer10']}
    for ident, reference in NEW.items():
        assert counts[ident] == 1
        assert guided[ident]['scripture'] == reference
        assert exists(reference)


def test_new_verses_do_not_overlap_other_reserved_lists():
    from pipeline.evergreen_shorts import EVERGREEN
    from pipeline.seasonal import PASSAGES

    references = [row['scripture'] for roadmap in research.ROADMAPS.values()
                  for row in roadmap if row['id'] not in NEW]
    references += [ref for refs in supply.CORPUS.values() for ref in refs]
    references += [ref for refs in EVERGREEN.values() for ref in refs]
    references += [ref for table in PASSAGES.values() for refs in table.values() for ref in refs]
    taken = supply.index(part for ref in references for part in supply.expanded_reference(ref))
    seen = set()
    for reference in NEW.values():
        for book, chapter, verse in supply.expanded_reference(reference):
            assert (book, chapter, verse) not in seen
            seen.add((book, chapter, verse))
            used = taken.get((book, chapter), set())
            assert None not in used and verse not in used, reference
