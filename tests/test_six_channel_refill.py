"""The 3 December six-channel refill stays distinct and visually legible."""
from collections import Counter

from pipeline import passage_supply as supply
from pipeline.evergreen_shorts import EVERGREEN
from pipeline.seasonal import PASSAGES
from pipeline.scripture_text import exists
from pipeline.thumbnail_ctr import MIN_HERO_PX, hero_fit
from scripts.continuous_research import ROADMAPS

NEW = {
    'secret-place': {'1173': '3 John 1:14', '1174': 'Isaiah 4:6',
                     '1175': '1 Thessalonians 5:23', '1176': 'Psalm 9:9',
                     '1177': 'Psalm 104:34', '1178': 'Psalm 73:28'},
    'prayer3': {'1179': 'Hebrews 12:3', '1180': 'Hebrews 6:10',
                '1181': 'Psalm 86:16', '1182': 'Psalm 68:9'},
    'prayer6': {'1183': 'Luke 4:40', '1184': 'Philippians 2:27',
                '1185': 'Psalm 69:3', '1186': 'Lamentations 2:13'},
    'prayer7': {'1187': 'Isaiah 58:7', '1188': 'John 6:33',
                '1189': 'Genesis 28:20', '1190': '1 Timothy 4:4',
                '1191': '2 Corinthians 9:12', '1192': 'Psalm 104:24'},
    'prayer8': {'0677': 'Isaiah 31:5', '0678': 'Psalm 7:1'},
    'prayer9': {'0765': '2 Chronicles 29:30', '0766': '1 Thessalonians 1:2',
                '0767': 'Psalm 67:4', '0768': 'Isaiah 63:7', '0769': 'Jonah 2:9'},
}


def test_rows_exist_once_and_hooks_fit():
    rows = [row for roadmap in ROADMAPS.values() for row in roadmap]
    counts = Counter(row['id'] for row in rows)
    for channel, entries in NEW.items():
        own = {row['id']: row for row in ROADMAPS[channel]}
        for ident, reference in entries.items():
            assert counts[ident] == 1
            assert own[ident]['scripture'] == reference
            assert exists(reference)
            px, dropped = hero_fit(own[ident]['hook'].upper())
            assert px >= MIN_HERO_PX and dropped == 0, (ident, own[ident]['hook'])


def test_no_new_verse_overlaps_another_reserved_passage():
    new_ids = {ident for rows in NEW.values() for ident in rows}
    references = [row['scripture'] for rows in ROADMAPS.values() for row in rows
                  if row['id'] not in new_ids]
    references += [ref for refs in supply.CORPUS.values() for ref in refs]
    references += [ref for refs in EVERGREEN.values() for ref in refs]
    references += [ref for table in PASSAGES.values() for refs in table.values() for ref in refs]
    taken = supply.index(part for ref in references for part in supply.expanded_reference(ref))
    seen = set()
    for entries in NEW.values():
        for reference in entries.values():
            for book, chapter, verse in supply.expanded_reference(reference):
                assert (book, chapter, verse) not in seen
                seen.add((book, chapter, verse))
                used = taken.get((book, chapter), set())
                assert None not in used and verse not in used, reference
