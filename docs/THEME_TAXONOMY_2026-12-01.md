# The theme taxonomy learned four ministries it did not have — 1 December 2026

**Measured 1 December 2026 (Tuesday), Nigeria time.** Every figure below was
read from the repository, before anything was changed and again after.

## What was measured

`pipeline.performance_feedback.classify_theme` put **242 of the 1,027 published
videos** into `general_prayer`. That is the bucket the system uses when it
cannot tell what a video is about. **80 of the 346 published long-forms** were
in it:

| Channel | Long-forms | In `general_prayer` |
|---|---|---|
| The Secret Place | 39 | 0 |
| The Morning Altar | 45 | 0 |
| The Midday Watch | 41 | 0 |
| The Midnight Watch | 38 | **20** |
| The Family Altar | 34 | **20** |
| The Healing Balm | 33 | **6** |
| The Provision Table | 34 | **20** |
| The Covenant Shield | 30 | 0 |
| The Praise Garden | 26 | **14** |
| The Guided Path | 26 | 0 |

A video in `general_prayer` is not counted. `short_passage_ratio` skips it
(`pipeline/performance_feedback.py`), so a Short of that passage is ranked by
book and book alone; `rank_candidates` skips it, so the brain never steers
toward a theme that won on it; and `aggregate_themes` puts it in a bucket that
no theme's score can move. **A fifth of the published catalogue was outside the
loop that learns from what the channels published.**

The first three channels were clean because their buckets existed. The other
four did not.

## Why it happened

**The taxonomy had no bucket for four of the ten ministries.** It could name
night, sunrise, noonday, protection, healing and guidance. It could not name
the midnight watch, the family, the open door or the praise. Every video of
The Midnight Watch says "Midnight Prayer" or "The Midnight Watch"; every video
of The Praise Garden says "Prayer of Thanksgiving". Those words were in the
titles all along and no bucket was reading them.

**A theme could not be tied to one verse.** `classify_theme` matched a
scripture reference of the form *book chapter* ("psalm 86") but not *book
chapter verse* ("psalm 86:11"). A theme is a statement about what a passage is
for, and the most precise statement is about a verse. Without it, five
published long-forms on The Morning Altar could not be named at all:

| Title | Passage | Before | After |
|---|---|---|---|
| Faithful Work Today: Ecclesiastes 11:6 | Ecclesiastes 11:6 | `general_prayer` | `morning_mercy_renewal` |
| Focus When Your Mind Is Scattered: Psalm 86:11 | Psalm 86:11 | `general_prayer` | `daily_guidance_wisdom` |
| Order for Your Day Before it Begins: Job 38:12 | Job 38:12 | `general_prayer` | `morning_mercy_renewal` |
| The Presence of God in Your Morning: Genesis 28:16-18 | Genesis 28:16 | `general_prayer` | `morning_mercy_renewal` |

Each verse was read in the King James text before it was named:

- **Ecclesiastes 11:6** — "In the morning sow thy seed, and in the evening
  withhold not thine hand: for thou knowest not whether shall prosper."
- **Job 38:12** — "Hast thou commanded the morning since thy days; and caused
  the dayspring to know his place."
- **Genesis 28:16-18** — "And Jacob awaked out of his sleep, and he said,
  Surely the LORD is in this place... And Jacob rose up early in the morning."
- **Psalm 86:11** — "Teach me thy way, O LORD; I will walk in thy truth: unite
  my heart to fear thy name."

## What was changed

### A verse can now be named

`classify_theme` matches a reference that names a verse, and matches the
precise form **before** the chapter form. This matters because a chapter holds
verses that are not the same prayer:

- **Psalm 86:11** — "Teach me thy way" — `daily_guidance_wisdom`.
- **Psalm 86:12** — "With the upright shall I dwell" — a verse of praise. It
  was swept into the guidance theme by a chapter-wide match, and it is now
  left alone.
- **Psalm 86:3** — "Preserve my soul in thy lovingkindness" — also swept in,
  and now left alone.

### Five ministries were added, and they are matched first

`midnight_vigil`, `family_household`, `provision_work`, `thanksgiving_praise`
and `healing_recovery`. They are matched **by the channel's own words in the
title, before any scripture is read.**

That order is the point. A passage cannot say whose video this is: **Nahum 1:7
is prayed by The Secret Place, The Healing Balm and The Covenant Shield** — by
design, because a passage that only one channel prays is a passage another
channel must not take. The same is true of Psalm 107, Jeremiah 33, Isaiah 53
and the rest. A theme built on a passage would therefore put another channel's
videos into a bucket that is not theirs, which is exactly what AGENTS.md
forbids: *"Never make the channels more alike."*

The tags are not read for the ministry either. Tags are the shared SEO
vocabulary — "midnight prayer" is a tag on The Secret Place's own bedside
videos as well as on The Midnight Watch's — so a tag cannot say whose video
this is either. The title carries the ministry; the tags carry the search.

### Every extra word was checked against the whole catalogue

Each word added to a ministry bucket beyond the channel's own name was
counted across all 1,027 published titles and kept only if it appears in
**no other channel's titles**:

| Bucket | Words | Appears in this channel | In any other |
|---|---|---|---|
| `midnight_vigil` | `vigil`, `zerubbabel`, `brass`, `wrestle`, `struggle`, `flood`, `whispers` | 15 | **0** |
| `family_household` | `generation`, `generations`, `legacy`, `covenant blessing`, `blessing for every`, `words we leave`, `leave our children` | 22 | **0** |
| `provision_work` | `affairs`, `open hand`, `generous`, `wages`, `money`, `finances`, `bread`, `bills`, `discretion`, `blessings chase`, `chase you down` | 22 | **0** |
| `thanksgiving_praise` | `worship`, `sacrifice of praise` | 8 | **0** |
| `healing_recovery` | `healing prayer`, `the healing balm`, `healing balm`, `prayer of faith for healing`, `for healing`, `healing when` | 93 | **0** |

Words that were **rejected** because they are not exclusive: "midnight" (also
on The Secret Place's titles), "at midnight" (also on The Secret Place's), "your
home" (also on The Secret Place's), "illness", "ache", "grief", "sorrow", "tear"
(all also on other channels'), and every scripture reference (shared on
purpose).

## What was measured after

| | Before | After |
|---|---|---|
| Published videos in `general_prayer` | **242 of 1,027** | **1 of 1,027** |
| Published long-forms in `general_prayer` | **80 of 346** | **0 of 346** |
| Ministry buckets holding another channel's videos | — | **0** |
| `channel_protection` warnings | **25** | **25** |

The one video still unranked is a stale short, "How Enron Faked $70 Billion in
Plain Sight" — left over from the channel's first niche. It is not a prayer,
and leaving it unranked is correct.

The channels are further apart than before, not closer. Each ministry bucket
now holds exactly one channel's videos:

| Bucket | Channel | Videos |
|---|---|---|
| `midnight_vigil` | The Midnight Watch | 106 |
| `family_household` | The Family Altar | 94 |
| `provision_work` | The Provision Table | 93 |
| `thanksgiving_praise` | The Praise Garden | 86 |
| `healing_recovery` | The Healing Balm | 93 |

## Tests

`tests/test_performance_feedback.py` gains 13:

- the four passages named to the verse;
- the three verses of Psalm 86 that must not be swept together;
- every published long-form in the live repository checked for a bucket that is
  not `general_prayer`, and for a scripture that is not blank;
- four that hold each ministry bucket to its own channel against the live
  repository, including that a ministry word in a **tag** does not claim the
  video, and that two channels praying the same verse do not land in the same
  bucket.

## Not claimed

That any video will be watched.

That the ranking is right. The buckets are now populated, and what they
contain is a reading of the titles — a reading a person can disagree with, and
one that says only what a video is *about*, never whether it was good.

That the loop will learn more tomorrow. It now can read these videos, which it
could not before. Whether the themes it finds are worth following is a
question the next growth report answers with views.

## One next step

The brain's daily pass at **4:14am Nigeria time** reads the roadmaps that the
30 November supply work refilled. The theme buckets it now steers by are
populated from today's catalogue; the next `growth-score` run will read them.
