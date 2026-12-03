# Six-channel roadmap refill — 3 December 2026

The six remaining low roadmaps were refilled with 27 planned passages. With the
six earlier Guided Path rows, all ten channels now have 23–26 unused roadmap
entries in this checkout. These are topics, not produced or published videos.
The publishing rate and schedule were not changed.

| Channel | Before | Added | After | References |
|---|---:|---:|---:|---|
| The Secret Place | 17 | 6 | 23 | 3 John 1:14; Isaiah 4:6; 1 Thessalonians 5:23; Psalm 9:9; Psalm 104:34; Psalm 73:28 |
| The Midday Watch | 19 | 4 | 23 | Hebrews 12:3; Hebrews 6:10; Psalm 86:16; Psalm 68:9 |
| The Healing Balm | 19 | 4 | 23 | Luke 4:40; Philippians 2:27; Psalm 69:3; Lamentations 2:13 |
| The Provision Table | 17 | 6 | 23 | Isaiah 58:7; John 6:33; Genesis 28:20; 1 Timothy 4:4; 2 Corinthians 9:12; Psalm 104:24 |
| The Covenant Shield | 21 | 2 | 23 | Isaiah 31:5; Psalm 7:1 |
| The Praise Garden | 18 | 5 | 23 | 2 Chronicles 29:30; 1 Thessalonians 1:2; Psalm 67:4; Isaiah 63:7; Jonah 2:9 |

Each candidate and its neighbouring verses were read from the local KJV, not
accepted solely on a keyword score. A verse-level check was performed before
addition against the repository's roadmaps, seasonal and evergreen lists,
curated corpus and recorded scripts and receipts; the new verses were also
checked against one another. IDs were checked against roadmaps and recorded
long-form jobs. `tests/test_six_channel_refill.py` keeps the ID, verse and hook
checks in place. A proposed hook that did not fit was shortened before this
report. This is a recorded-inventory check, not proof that no unrecorded video
has ever covered the passage or that its theme is wholly new.

The Healing Balm rows include a historical Gospel account and a letter about
illness, as well as two laments. They do **not** promise recovery, recommend
stopping care or suggest treatment. Isaiah 31:5 is read as a passage about
Jerusalem, not a promise of immunity from harm. The provision rows are prayers
about bread, gratitude and sharing, not financial advice or a promise of
wealth. These distinctions must be maintained when scripts are written; a
roadmap intent by itself does not prove that a future script passes the guards.

The channel-protection report showed 24 warnings before this refill and 24
after. No existing warnings were resolved; title similarity and previously
shared passages still require attention. The 23-entry headroom is only eight
entries above the test floor of 15, so it will need replenishment again. No
claim is made about views or monetisation: measure the eventual videos in each
channel's long-form views and counted watch hours once analytics are available.

## Verification

Targeted refill, passage-supply, seasonal, headroom and channel checks passed.
A full-suite attempt passed 1,392 tests before stopping at a rehearsal whose
subprocess could not import PyYAML in the sandbox. After installing the project
requirements for subprocesses, that rehearsal passed; a continuation from its
module through the end of the suite passed 1,264 tests with 8 skipped. This is
not a single uninterrupted full-suite pass. Actual publishing and viewer
response were not exercised by these tests.
