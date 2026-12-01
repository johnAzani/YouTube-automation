# The supply cliff, and what now keeps it from coming back quietly — 30 November 2026

**Measured 30 November 2026 (Monday), Nigeria time.** Every figure below was read
from the repository that morning, before anything was changed, and again after.

## What was measured

`python -m scripts.roadmap_headroom` reported **0 unqueued rows on all ten
channels**. `python -m pipeline.shorts_supply --no-write` reported every channel
**dry** — no evergreen passage left, no roadmap passage left, `content/shorts-queue/`
absent. The production monitor (`monitor.yml`, `automation-health.yml`) had failed
on every run since **Sunday 29 November, 7:44pm**, each time with "Planned passages
running low: 0 left (floor 15)" on ten channels. `tests-on-main` was red.
Issue #473 had opened on 19 November and named the date each channel would run
dry; every date came true.

The full unit suite on `main` (`04c5b2f`): **13 failed, 2,579 passed** (651 s).
Seven failures were the exhausted roadmaps (the brain raises "roadmap is
exhausted" on every channel, so no long-form could be written), three were the dry
Shorts pools, three were independent (below).

Long-form publishing had **not** stopped: the approved queue held 13 to 30
scripts per channel (13 on The Midnight Watch, 29–30 on The Morning Altar). Shorts
had stopped network-wide.

**Why it ran dry.** A roadmap row and an evergreen passage were both
hand-researched: a session of reading the Bible with a concordance, done twice in
the week before (21 and 25 November, six and eight rows), and drained in days at
one long-form and five Shorts per channel per day. The system had warned in good
time; what was missing was the supply, and the search that supply cost.

## What was changed

**180 roadmap rows, ids 0988–1107 on channels one to seven and 0645–0664,
0745–0764, 0845–0864 on the Shield, the Garden and the Path** (their registration
tests require each channel's own hundreds). Sixteen per thin channel, twenty per
deep one. Every row was read against its verse before it was written. Every verse
of every range — not only the first verse — was checked against every list the
repository holds: Short specs, Shorts queues, published Shorts, long-form front
matter, every roadmap row, the seasonal lists and the evergreen lists.
`tests/test_passage_supply.py` keeps that check on the live repository, so a later
row that takes one of these verses is caught.

The well-known bedtime, morning, provision, protection and praise verses were
**all already taken** — Psalm 4:8, Psalm 121, Psalm 91, Psalm 127, Philippians
4:19, Psalm 103, Isaiah 53, Jeremiah 30:17, Psalm 143:8, Mark 1:35, Proverbs
18:10, Proverbs 3:6, Jeremiah 33:3, Habakkuk 3:17-19, John 16:13 and the rest.
The rows come from the long tail and say so in their intent. The first draft
contained 23 rows that the repository's own first-verse rule would have let
through and that were, on reading, a verse another channel already prayed; all 23
were replaced. Four more were seasonal Shorts of other channels — the Easter
`John 20:19`, the New Year `Isaiah 42:9`, `Joshua 1:9` and `Psalm 31:13-15` —
which `prayed_anywhere()` does not see; the seasonal suite caught the first, an
all-lists check caught the rest, and the permanent test now reads every list.

**New `pipeline/passage_supply.py`.** For each channel, reads the 31,102 verses
the repository ships (`assets/scripture/kjv.json.gz`) and lists the verses that
carry that channel's need words, speak to or of God, are 8 to 60 words, and that
no channel has prayed anywhere — with their own words, so a person reads before
planning. It proposes; it does not plan. `content/research/passage_supply.json`
is the reading (25 proposals per channel, the counts behind them, and what is not
claimed). Standard library only.

**A hand-approved corpus for Shorts, as the last resort.** Sixteen to twenty
roadmap passages are four to five days of standalone Shorts at four a day; after
that the Shorts pool runs dry again. `pipeline.passage_supply.CORPUS` holds **94
passages a person read and approved** (7 to 13 per channel), each verified the
same way as the rows. `pipeline/evergreen_shorts.candidates` offers them **only
when a channel's evergreen list and its roadmap-ahead are both empty**, labelled
`corpus` on every manifest, and `replenish_shorts_queue` runs them as a third,
last pass. Nothing the keyword search finds is offered on its own.

**Three test fixtures that had gone stale**, none of them about supply:
`test_shorts_first_mix` and `test_scripture_text` had a fake author without the
`occasion` keyword the seasonal Short path passes (so the seasonal pass was
failing silently into the evergreen pass from late November onward); the
`shorts_first_mix` brain fixture read the real date and so would have authored an
Advent Short before evergreen in any December run — it now runs on an ordinary
mid-July day; `test_quota_handler` pointed only `QUEUE_DIR` at a temp folder, so
its hard-coded id `0098` collided with the real long-form published under that id
on 30 November — the duplicate-receipt refusal working as designed — and now
isolates `PUBLISHED_DIR` too.

## What was measured after

| Channel | Roadmap rows left | Short passages to author from | Corpus behind them |
|---|---|---|---|
| The Secret Place | 0 → 16 | 0 → 16 | 7 |
| The Morning Altar | 0 → 16 | 0 → 16 | 8 |
| The Midday Watch | 0 → 16 | 0 → 16 | 7 |
| The Midnight Watch | 0 → 16 | 0 → 16 | 8 |
| The Family Altar | 0 → 16 | 0 → 16 | 6 |
| The Healing Balm | 0 → 20 | 0 → 20 | 9 |
| The Provision Table | 0 → 20 | 0 → 20 | 11 |
| The Covenant Shield | 0 → 20 | 0 → 20 | 12 |
| The Praise Garden | 0 → 20 | 0 → 20 | 13 |
| The Guided Path | 0 → 20 | 0 → 20 | 13 |

`python -m scripts.channel_protection` before and after: **no change** — 0 titles
used twice, 0 sentences shared with another channel, the same 3 Short-title
openings it already reports. Rows add passages, not titles, descriptions or
schedules; no channel's videos-per-day moved.

Full suite after: see the changelog entry. The roadmap-exhaustion failures are
green (`deep_roadmap_headroom`, `picks_valid_candidate`, `selects_from_morning_roadmap`,
`valid_schema`, `test_the_repository_itself_holds_the_invariant`), the Shorts
fixture failures are green, and what remains red needs either **live Shorts** or
a **classifier fix** — nothing in code can supply the first before the next
production pass.

## What this does not claim

* **That any of these passages will be watched.** They are unused and on the
  channel's subject; that is all the reading says. A corpus Short is labelled
  `corpus`, so its views can be compared with evergreen and roadmap Shorts once
  there are enough of each — not before.
* **That the cliff is gone.** Sixteen rows are sixteen days of long-form at one a
  day on top of 13 to 30 approved scripts; the headroom test's floor of 15 is
  crossed again around **Wednesday 2 December** on the five thin channels and
  **Sunday 6 December** on the deep ones. That is the designed warning, fifteen
  rows before exhaustion, not exhaustion. The difference is that the next refill
  starts from a search instead of a concordance.

## Found on the way, not changed (owner's call)

* Four pairs of older rows pray the same verse on one channel: The Morning Altar
  `0038`/`0981` (Lamentations 3:23), `0909`/`0980` (Psalm 130:6); The Healing Balm
  `0410`/`0446` (Isaiah 53:5), `0414`/`0445` (Psalm 34:18). Which row of each pair
  to keep is a content decision.
* `test_performance_feedback_classifies_sunrise_and_midday_catalog_cleanly`: the
  published long-form *"Faithful Work Today: Ecclesiastes 11:6 | The Morning
  Altar"* classifies as `general_prayer` — Ecclesiastes is not in the theme
  classifier. The video is fine; the classifier has a gap.
* Thirty-six of the new hooks were first written too long for the thumbnail hero
  (one word wider than the box at 96 px — "STRENGTHENED", "REMEMBRANCE",
  "THANKSGIVING" — or needing a fifth line). All were rewritten to fit before
  merging; the hero-fit check only had tests on three channels, so the other
  seven would have learned it in production.

## The one next step

Merge, let the **7:14am (Nigeria) production pass** on Tuesday 1 December author
Shorts from the new rows, then read `python -m scripts.automation_health --json`:
every `shorts:<channel>` should show **ready ≥ 2**, which is what turns the six
remaining Shorts tests green. The figure this change expects to move is that one,
and it is read there.
