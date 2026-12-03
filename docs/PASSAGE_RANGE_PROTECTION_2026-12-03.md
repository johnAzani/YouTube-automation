# Passage range protection — 3 December 2026

## What was found

The refill check said `Psalm 9:2` and `Psalm 127:3` were free, although the
roadmaps already hold `Psalm 9:1-2` (The Praise Garden, 0715) and
`Psalm 127:1-5` (The Family Altar, 0302). The search had the same defect: it
represented a range by its first verse. A search result was therefore not
proof that an individual verse was unassigned.

## What changed

The search now expands ranges from the roadmap, corpus, long-form metadata
and Short records, and reserves evergreen and seasonal lists too. A whole
chapter still reserves the whole chapter. The command
`python tools/check_verse_free.py` uses that same recorded inventory, checks
both sides of a range, and refuses an invalid Bible reference. The existing
Short selector retains its original comparison behavior; the expanded reading
is requested explicitly by the search. No publishing setting was changed.

In this checkout, the reported number of *keyword matches* changed as follows:

| Channel | Before | After |
|---|---:|---:|
| The Secret Place | 12 | 12 |
| The Morning Altar | 6 | 6 |
| The Midday Watch | 23 | 22 |
| The Midnight Watch | 43 | 39 |
| The Family Altar | 381 | 355 |
| The Healing Balm | 27 | 24 |
| The Provision Table | 12 | 11 |
| The Covenant Shield | 5 | 3 |
| The Praise Garden | 134 | 106 |
| The Guided Path | 93 | 84 |

These are not counts of approved passages. The search still proposes, for
example, a narrative about armed goods for The Secret Place, not necessarily
a suitable prayer. A person must read a proposal and its context, check the
recorded inventory, and judge its fit before adding it. No new roadmap row was
added in this change.

## Limits

The inventory can only reserve references recorded in the repository's named
metadata and lists; it cannot prove that an unrecorded passage has never been
used. It also does not check whether a new prayer repeats another prayer's
meaning, or predict whether it will be watched. Existing channels have already
published overlapping passages; this change does not rewrite their history.
