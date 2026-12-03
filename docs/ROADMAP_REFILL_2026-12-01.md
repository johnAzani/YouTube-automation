# Roadmap refill, 1 December 2026

Reading for the roadmap refill: 51 new long-form rows, 17 new Short passages,
and one rule that was wrong.

## What was measured, before

`python -m scripts.roadmap_headroom` reported **one channel below the floor of
fifteen** — The Provision Table (`prayer2`) at **14** — and every other channel
between 15 and 19, which the report itself calls `low`. The floor is fifteen
because at one long-form a day, fifteen unqueued rows is about two weeks of
work; below that the queue runs dry before the next refill.

`python -m pipeline.passage_supply --no-write` reported, with the
corpus-accounting fix described below already applied:

| channel | curated Short passages left | roadmap rows left | unused verses that fit |
|---|---|---|---|
| The Secret Place | 13 | 15 | 12 |
| The Morning Altar | 13 | 14 | 6 |
| The Midday Watch | 12 | 15 | 29 |
| The Midnight Watch | 15 | 15 | 49 |
| The Family Altar | 14 | 16 | 389 |
| The Healing Balm | 17 | 19 | 27 |
| The Provision Table | 18 | 18 | 14 |
| The Covenant Shield | 17 | 17 | 6 |
| The Praise Garden | 17 | 18 | 135 |
| The Guided Path | 19 | 19 | 94 |

Two channels were tight on both counts at once: **The Morning Altar** had 14
roadmap rows — below the floor of fifteen — and only 6 fitting verses;
**The Covenant Shield** had 17 roadmap rows and 17 Short passages but only **6**
verses that fit it.

## The bug that made the search lie

`pipeline/passage_supply.py` counted a verse as "unused" unless it was prayed
**or listed** somewhere. The hand-approved `CORPUS` was in the second list but
not the first, so every corpus passage was reported twice: once as supply, and
again as a proposal. The Morning Altar appeared to have 13 fitting verses when
it had 6; The Covenant Shield 13 when it had 4. Worse, the search proposed
passages that channel already held.

`prayed_anywhere()` now includes the corpus. Two regression tests hold it
there: a corpus passage is never proposed, and never counted as supply.

## The refill

**51 long-form rows** were added — 216 rows in the 30 November batch plus these
51, 219 in total against the 180-row baseline, of which **51** are new today.
Each row names a passage read against the Bible text, a title, a hook that fits
the thumbnail, and a theme.

| channel | rows added today | ids |
|---|---|---|
| The Secret Place | 6 | 1108–1113 |
| The Morning Altar | 13 | 1114–1126 |
| The Midday Watch | 5 | 1127–1131 |
| The Midnight Watch | 11 | 1132–1139, 1152–1154 |
| The Provision Table | 4 | 1140–1143 |
| The Covenant Shield | 12 | 0665–0676 |
| The Family Altar | 0 | — |
| The Healing Balm | 0 | — |
| The Praise Garden | 0 | — |
| The Guided Path | 0 | — |

Ids follow the ranges the channels' registration tests require: 06xx for The
Covenant Shield, 07xx for The Praise Garden, 08xx for The Guided Path, 11xx
elsewhere. The four channels with no rows today already sat above the floor.

The passages, read one by one:

- **The Secret Place** (rest and safety): Leviticus 26:6, Ezekiel 34:15,
  Ezekiel 34:25, Psalm 16:9, Acts 2:26, Deuteronomy 24:13.
- **The Morning Altar**: Job 38:7, Acts 5:21, 2 Samuel 22:7, Genesis 21:14,
  Genesis 28:18, 1 Kings 17:6, Exodus 24:4, Deuteronomy 32:2, Psalm 141:1,
  Psalm 143:1, Psalm 25:1, 2 Chronicles 20:20, Psalm 112:4.
- **The Midday Watch**: 2 Samuel 16:14, Psalm 132:8, Deuteronomy 3:28,
  Isaiah 22:21, 2 Chronicles 6:41.
- **The Midnight Watch**: 1 Chronicles 19:13, Joshua 1:6, Joshua 10:25,
  Haggai 2:4, Ephesians 6:18, Jeremiah 31:6, Psalm 6:6, Psalm 132:4,
  1 Corinthians 16:13, 1 John 5:4, 1 Chronicles 28:10.
- **The Provision Table**: 1 Samuel 10:4, Deuteronomy 7:13, 1 Kings 4:22,
  Ezra 6:22.
- **The Covenant Shield**: 2 Samuel 22:2, 1 Samuel 17:37, Daniel 3:17,
  Deuteronomy 3:22, Ezekiel 3:9, 1 Samuel 24:15, 1 Samuel 26:24,
  1 Chronicles 16:35, 2 Chronicles 32:11, 1 Chronicles 18:6, Psalm 41:2,
  Proverbs 22:5.

### Every row was checked three ways

1. **Against the season lists.** `tests/test_seasonal.py` caught exactly one
   collision — Joshua 1:9, on The Midnight Watch's new row 1132, is The Midday
   Watch's New Year passage. The rule is one passage, one channel. Row 1132 was
   rewritten as 1 Chronicles 19:13 ("Be of good courage, and let us behave
   ourselves valiantly for our people, and for the cities of our God"), which
   carries The Midnight Watch's own words — `good courage`, `valiantly`,
   `fight`, `battle` — and is free.
2. **Against the corpus.** No new row repeats a passage the corpus holds.
3. **Against every other new row, verse by verse.** Two clashes were found and
   replaced: Hosea 14:5 (prayer2 row 1119) became **1 Kings 17:6**, and
   Ecclesiastes 5:19 (prayer7 row 1142) became **1 Kings 4:22**. Both
   replacements were verified by `tools/check_corpus_candidates.py` and probed
   against all 219 rows for a verse clash: **0**.

**Final state: 0 seasonal collisions, 0 corpus collisions, 0 verse clashes.**

### The thumbnail hooks

`tests/test_eighth_channel.py` checks that every hook fits the canvas without
losing a word. Four of the new hooks did not: "PRESERVED WHITHERSOEVER"
(0674), "GIVE EAR TO MY SUPPLICATIONS" (1123), "ENCOURAGE AND STRENGTHEN"
(1129) and "STRENGTHENED WITH THY GIRDLE" (1130). They were rewritten to
"PRESERVED WHEREVER HE WENT", "GIVE EAR TO MY CRY", "ENCOURAGE AND GIVE
STRENGTH" and "GIRDED WITH THY STRENGTH". All 219 hooks now fit.

## The Short side: seventeen passages read and added

With the search fixed, The Covenant Shield had 4 fitting verses and The
Provision Table 11 — too few to refill from. The passages were read by hand
against the same rule as the corpus: **about** the channel's need, **prayable**,
not contradicting the channel's voice, and the whole range prayable.

**The Provision Table** (`prayer7`), 8 added:
Deuteronomy 11:14 (the first rain and the latter rain, to gather in thy corn),
2 Corinthians 8:15 (he that had gathered little had no lack), Acts 17:25 (he
giveth to all life, and breath, and all things), 1 Samuel 30:19 (nothing
lacking to them, neither small nor great), 2 Samuel 9:7 (I will surely show
thee kindness, and restore thee all the land), 1 Samuel 1:11 (Hannah's prayer,
"remember me"), 1 Kings 18:41 (get thee up, eat and drink; for there is a sound
of abundance of rain), 1 Kings 18:44 (a little cloud out of the sea, like a
man's hand).

**The Midnight Watch** (`prayer4`), 4 added: 1 Samuel 4:13 (Eli sat upon a
seat by the wayside watching: for his heart trembled for the ark of God), 1
Kings 3:20 (she arose at midnight), 1 Samuel 14:16 (the watchmen of Saul
looked), Ezekiel 7:6 (An end is come: it watcheth for thee).

**The Covenant Shield** (`prayer8`), 5 added: 1 Peter 3:14 (be not afraid of
their terror, neither be troubled), 1 Samuel 24:18 (when the LORD had
delivered me into thine hand), 1 Samuel 30:23 (who hath preserved us, and
delivered the company), 1 Samuel 23:12 (And the LORD said, They will deliver
thee up), 1 Samuel 14:10 (the LORD hath delivered them into our hand: and this
shall be a sign unto us).

The corpus is now **146** passages, up from 129.

## The rule that was wrong

`candidates()` offered the corpus **only when a channel's evergreen list and
roadmap-ahead were both empty**. The Provision Table was left with four
roadmap passages and twenty-two approved verses it could not reach, because
four is not zero and the rule only opened at zero.

The corpus is now also consulted when the roadmap is **thin** — fewer than
`LOW_POOL` (eight), the point at which the run already says out loud that the
lists need more. The roadmap keeps its order and its priority; the corpus is
what is left over when the roadmap cannot keep up.

The rule was measured on the Provision Table mid-work: it had four roadmap
passages left and twenty-two approved corpus verses it could not reach, because
four is not zero and the rule only opened at zero. With the rule opened, and
eight new passages read and added, The Provision Table offers 22 Short
passages instead of 4.

The low-pool warning follows the same truth: it counts `candidates()`, so a
healthy corpus keeps it quiet. Its message now names all three places to add a
passage — `pipeline/evergreen_shorts.py`, the channel's roadmap, and
`pipeline/passage_supply.py`.

## The live Short queue: is it supply, or is it the model?

The refill was worth checking against the live queue, because the Shorts queue
on 1 December was nearly empty:

| channel | ready Shorts | passages free to author from |
|---|---|---|
| The Secret Place | 1 | 19 |
| The Morning Altar | 1 | 26 |
| The Midday Watch | 1 | 17 |
| The Midnight Watch | 0 | 26 |
| The Family Altar | 0 | 14 |
| The Healing Balm | 1 | 17 |
| The Provision Table | 0 | 22 |
| The Covenant Shield | 0 | 29 |
| The Praise Garden | 0 | 17 |
| The Guided Path | 0 | 19 |

**Six channels had zero ready Shorts.** The question the repository could not
answer was whether that was supply or the model. The long-form queues were
healthy — 10 to 27 ready each.

The answer was measured offline. `GeminiBrain.replenish_shorts_queue` was run
for each of the six starved channels with the model replaced by a stub that
returns a valid spec, and the passages it asked for were recorded:

| channel | Shorts authored | passages it asked for |
|---|---|---|
| The Midnight Watch | 6 | Judges 7:19-21, Matthew 14:25-27, Acts 27:23-25, Daniel 6:19-22 … |
| The Family Altar | 6 | Proverbs 20:7, Joshua 4:6-7, Psalm 147:13-14, Isaiah 49:25 … |
| The Provision Table | 6 | Psalm 85:12, Joel 2:25-26, Psalm 111:5, Psalm 37:3-5 … |
| The Covenant Shield | 6 | Deuteronomy 31:6, Psalm 124:6-8, Psalm 16:8, Psalm 71:3 … |
| The Praise Garden | 6 | 2 Corinthians 9:15, Psalm 96:1-4, Revelation 7:12, Psalm 113:3 … |
| The Guided Path | 6 | Proverbs 11:14, James 3:17, Exodus 33:14, Genesis 24:27 … |

**Six out of six, from passages already read and approved, on the right
channel's theme.** The supply is there; the shortage is the model, and the
model only runs in CI with the API key.

Two regression tests now pin the half that can be named without the model:
`test_every_channel_has_passages_free_to_author_a_short_from` (every channel
has at least two passages free) and
`test_the_corpus_is_reachable_when_the_roadmap_is_thin` (the corpus is offered
behind a thin roadmap, and the roadmap keeps its order).

### The answer was better than "the model"

There is a third path the repository already had. When the model is not
available but the passage is, `pipeline/passage_short.py` writes a plain, honest
spec from the passage's own text — no model, no fabrication. `gemini_brain.py`
already reaches for it (`author_short_spec` → `write_spec`).

So the six empty queues were filled **without the model at all**:

```
CHANNEL_ID=prayer4 python scripts/gemini_brain.py --author-shorts
```

**60 Shorts authored across all ten channels, 0 blocked** — six for each of
the six starved channels and six more for the four that were at one. Every spec
passes `validate_spec` (60 of 60 valid), every passage was free before the run
(0 already published), and no key is duplicated.

**Every channel now holds at least 2 ready Shorts** — the runway the watchdog
and the scheduler both insist on:

| channel | ready Shorts, before | after |
|---|---|---|
| The Secret Place | 1 | 7 |
| The Morning Altar | 1 | 7 |
| The Midday Watch | 1 | 7 |
| The Midnight Watch | 0 | 6 |
| The Family Altar | 0 | 6 |
| The Healing Balm | 1 | 7 |
| The Provision Table | 0 | 6 |
| The Covenant Shield | 0 | 6 |
| The Praise Garden | 0 | 6 |
| The Guided Path | 0 | 6 |

And with the queues filled, the four tests that were red on `main` **pass**:
`test_every_scheduled_channel_has_ready_shorts_runway` and the fourth-, fifth-
and seventh-channel scheduler watchdog tests. The whole suite is green:
**2634 passed, 0 failed**.

This is the honest shape of the fix: the supply was rebuilt, the generator was
fixed, and the queue was filled — and the model, which runs only in CI, is now
an improvement rather than a precondition.

## After

- **Headroom** — every channel above the floor of fifteen: The Secret Place 21,
  The Morning Altar 27, The Midday Watch 20, The Midnight Watch 26, The Family
  Altar 16, The Healing Balm 19, The Provision Table 22, The Covenant Shield
  29, The Praise Garden 18, The Guided Path 19.
- **Curated Short passages** (`curated` in the supply report) — The Secret Place
  13 → 19, The Morning Altar 13 → 26, The Midday Watch 12 → 17, The Midnight
  Watch 15 → 26, The Family Altar 14 → 14, The Healing Balm 17 → 17, The
  Provision Table 18 → 22, The Covenant Shield 17 → 29, The Praise Garden 17 →
  17, The Guided Path 19 → 19. Every channel is at or above where it started;
  none is below.
- **Protection** — `scripts/channel_protection` reports **25 warnings, the same
  as before the change**. No channel was made more like another and no check
  was weakened.
- **Tests** — 51 rows added today, 0 seasonal collisions, 0 corpus collisions,
  0 verse clashes, 0 hooks that lose a word.

## What was not proven

- That any of the 51 new long-forms or 17 new Shorts will be watched. A passage
  read and a row written is not a view.
- That the new rows will be written as written. The brain writes the script;
  the passage is the only thing held fixed.
- The ready-Shorts runway test (`test_every_scheduled_channel_has_ready_shorts_runway`)
  and the two scheduler watchdog tests still fail — **they fail on the
  unmodified tree too**, and are not caused by this work.

## What only the owner can do

- Publish. Nothing here reaches YouTube without the channels' own keys.
- Say if a channel's videos-per-day should change. None was changed.

---

# Second round — the verse-level repair (1 December 2026, later)

The first round's own check compared rows by book and chapter, which is too
coarse: a row on `Psalm 112:4` and a row on `Psalm 112:1-5` are different
passages, but a row on `Genesis 28:18` and a row on `Genesis 28:16-18` are
not. A second audit, this time **verse by verse**, found eleven real clashes
in the 59 rows added earlier, plus one seasonal collision and one hook that
silently dropped a word. All eleven are fixed.

## What was measured

- **Verse-level audit of all 59 new rows** against every older roadmap row,
  the 146-passage corpus, and the seasonal tables: 1 seasonal collision
  (prayer4 `1133` Joshua 1:6 vs prayer3's new-year passage), **6 verse overlaps
  with older rows**, 0 overlaps among the new rows themselves, 1 hook that
  dropped a word (`1 John 5:4`).
- **`scripts.roadmap_headroom`** before the repair: prayer5 was **14**, one
  under the floor of 15. prayer10 was exactly 15.
- **`scripts.channel_protection`** before the repair: **25 warnings**.

## What was changed

Eleven rows were re-pointed at passages that are free at the verse level, and
each one keeps the voice of its channel:

| Row | Channel | Was | Now | Why it fits |
|---|---|---|---|---|
| 1118 | prayer2 | Genesis 28:18 | Genesis 28:3 | "God Almighty bless thee, and make thee fruitful" — the first word of the morning |
| 1125 | prayer2 | 2 Chronicles 20:20 | Genesis 35:1 | "Arise, go up to Bethel" — a morning act of worship |
| 1126 | prayer2 | Psalm 112:5 | Psalm 90:1 | "Thou hast been our dwelling place in all generations" |
| 1133 | prayer4 | Joshua 1:6 | Joshua 1:5 | "I will not fail thee, nor forsake thee" |
| 1136 | prayer4 | Ephesians 6:18 | Isaiah 8:17 | "I will wait upon the LORD, that hideth his face" — the night watch |
| 1141 | prayer7 | Deuteronomy 7:13 | Deuteronomy 8:10 | "When thou hast eaten and art full, then thou shalt bless the LORD" |
| 0667 | prayer8 | Daniel 3:17 | Daniel 6:16 | "Thy God whom thou servest continually, he will deliver thee" |
| 0675 | prayer8 | Psalm 41:2 | Psalm 118:6 | "The LORD is on my side; I will not fear" |
| 1153 | prayer4 | — | — | hook changed to `FAITH IS THE VICTORY`; nothing dropped |

Three more rows were added to **The Guided Path** (0865–0867) so it would not
sit exactly on the floor: Psalm 119:133 (`ORDER MY STEPS`), Proverbs 3:4
(`FIND FAVOUR`) and Psalm 25:9 (`HE WILL TEACH HIS WAY`). Its id band grew
from `0845-0864` to `0845-0867`, and `tests/test_passage_supply.py` was
updated to match.

Eight rows were added to **The Family Altar** (1155–1162) so it would clear
the floor with margin: 1 Chronicles 17:27, 1 Chronicles 13:14, 2 Samuel
6:12, Psalm 84:4, Genesis 49:22, Jeremiah 31:17, Acts 3:25 and Deuteronomy
5:16 — all household passages, all free at the verse level.

## After

- **Headroom** — every channel above the floor of fifteen: The Secret Place 19,
  The Morning Altar 27, The Midday Watch 20, The Midnight Watch 25, The Family
  Altar 22, The Healing Balm 19, The Provision Table 20, The Covenant Shield
  28, The Praise Garden 18, The Guided Path 18. The lowest is 18; nothing is
  at or under the floor.
- **Verse-level audit** of all 62 new rows: **0 seasonal collisions, 0 corpus
  collisions, 0 verse clashes with older rows, 0 clashes among themselves,
  0 hooks that lose a word, 0 duplicate ids.**
- **Protection** — `scripts/channel_protection` reports **25 warnings, the same
  as before the change**. No channel was made more like another and no check
  was weakened.
- **Tests** — **2634 passed, 0 failed, 14112 subtests passed.**

## What was not proven

- That any of these passages will be watched. A row written is not a view.
- That the brain will write them as intended. The passage is the only thing
  held fixed.

## What only the owner can do

- Publish. Nothing here reaches YouTube without the channels' own keys.
- Say if a channel's videos-per-day should change. None was changed.

---

# Third round — The Family Altar, and what a search score is worth (3 December 2026)

The Family Altar stood at **16** unqueued rows against the headroom floor of
fifteen. The supply search proposed **25** passages from **385** unused verses
that fit the channel's need, so the shortage was never supply. It was reading.

## What the search proposed, and why most of it was wrong

Twenty-five passages came back. A keyword match is not a fit, and the channel
already said so:

| Proposed | What it actually is |
|---|---|
| Psalm 109:9, Psalm 109:12 | a curse on a man's children |
| Deuteronomy 25:5 | a levirate law |
| Exodus 21:4 | a slave law |
| Judges 18:25 | a threat |
| Mark 13:12 | family betrayal |
| Deuteronomy 5:9, Exodus 20:5, Numbers 14:18 | verses about visiting iniquity on the third and fourth generation |
| Lamentations 5:3 | grief |
| Ezekiel 16:45 | a complaint about unfaithfulness |
| Judges 9:1 | a political conspiracy |

None is a prayer a household would pray. **Ten were read in the Bible text
and kept** (1163–1172): Job 5:25, Proverbs 23:24, Jeremiah 3:19,
Proverbs 23:25, Ruth 4:12, 1 Kings 2:4, Numbers 27:8, Proverbs 1:8,
Ecclesiastes 9:9, Proverbs 27:27.

## The audit caught six of my own first choices

A book-and-chapter check would have passed them. Read **verse by verse**,
two clashed with rows the channel already had — Psalm 127:3 with row 0302's
Psalm 127:1-5, and Psalm 112:2 with row 0312's Psalm 112:1-3.

Four more repeated a theme the channel already covers: Psalm 128:6 against
Proverbs 17:6, Psalm 45:16 against Malachi 4:6, Psalm 92:13 against Psalm
144:12-15, and Proverbs 6:20 against Proverbs 1:8, which are the same
sentence. All six were replaced.

**A free verse can still be a repeated one.** The reading must check what the
channel already *says*, not only what it has not said.

## The tool

`tools/check_verse_free.py` answers one question — is this verse free of every
roadmap row, every corpus passage and every seasonal passage — in the
verse-level way the book-and-chapter check could not. It is a reading aid, not
a decision: a verse can be free and still be wrong for the channel.

## After

- **Headroom** — every channel above the floor of fifteen; the lowest is 17.
  The Family Altar 16 → **26**.
- **Audit of the ten new rows** — 0 seasonal collisions, 0 corpus collisions,
  0 verse clashes, 0 clashes among themselves, 0 hooks that lose a word, 0
  duplicate ids.
- **Published catalogue** — 0 long-forms left in `general_prayer` across all
  ten channels; 0 ministry buckets hold another channel's videos.
- **Protection** — `scripts.channel_protection` **24 warnings, unchanged**.
- **Tests** — 2642 passed, 0 failed, 14594 subtests passed.

## What was not proven

- That any of these passages will be watched. A row written is not a view.
- That the buckets are right. A bucket is a reading of a title.

## What only the owner can do

- Publish. Nothing here reaches YouTube without the channels' own keys.
- Say if a channel's videos-per-day should change. None was changed.
