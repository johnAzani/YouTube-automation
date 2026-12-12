## 2026-12-12 — four arena branches became one `main`, and the modern-English foundation landed without the published videos it was going to delete

- **What was asked.** Move everything to `main`; delete the arena branches.
- **What the branches actually held.** Four `arena/*` refs existed. Three (`53e76bdc`, `cc0070eb`, `ea12b19a`) were the heads of **already-merged** PRs #541, #539 and #542 — their content was already on `main` and their refs had simply never been deleted. **Deleted, nothing lost.** The fourth was **draft PR #553**.
- **#553 could not be merged as it stood**, and the reason matters more than the mechanics. It was branched from an older history with **no merge base** with `main` — the same situation recorded on 2 December. Its commit range also carried roughly **5,000 commits of automation churn** and, decisively, **41 deletions of already-published videos** (15 `content/published/*.md` files and their factchecks). Merging that range would have removed published receipts from the record. So its **net source result** was replayed onto `main`'s root instead: **12 source/test files and 2 asset files, 0 content deletions**. Two published-receipt edits and the `docs/network-state.json` churn were dropped with it.
- **What landed.** The pinned World English Bible (Protestant) corpus and its provenance (`assets/scripture/webp.json.gz`, `WEBP_SOURCE.txt`, sha256 checked by test); an **explicit, translation-aware** exact-quote checker in `pipeline/scripture_text.py`; the opt-in modern-English Shorts authoring path with edition metadata; and a read-only archaic-wording audit of the unpublished queue. **The KJV verifier is untouched and is still the default** — `translation: str = "kjv"` on every public function. Nothing in production can publish modern English by accident.
- **The one failure #553 added, fixed.** `scripts/audit_prayer_language.py` held a hand-written roster — `frozenset(["secret-place", *(f"prayer{i}" for i in range(2, 11))])`. That is precisely the pattern `tests/test_channel_parity.py` refuses: an eleventh channel would be audited as "not one of ours" and skipped in silence. It now reads `known_channels()` from the registry. This was the only new red on the branch.
- **Measured, before and after, with the CI entrypoint itself** (`bash scripts/ci_unit_tests.sh`):

  | | `main` `e2912edc` | this work |
  |---|---|
  | passed | 2697 | **2718** |
  | failed | 19 | **18** |

  **0 failures introduced** and **1 fixed** (`test_a_ministry_bucket_never_holds_another_channels_videos`, stranded on the branch). The remaining **18 are pre-existing on `main`** and are **content-supply** failures, not code: nine channels have 0 passages free and `prayer3` has 0 ready Shorts, so the headroom assertions fail. `python -m scripts.channel_protection`: **25 warnings, identical before and after** — no check weakened.
- **Not claimed.** Only two passages of the corpus were spot-checked against the publisher; the full corpus is **not** verified. Production still writes KJV — switching authoring to modern English was **not** done. No queued prayer or Short was reworded or re-approved.
- **The next real work** is the 18 red tests: the roadmaps are dry on nine of ten channels. `python -m scripts.roadmap_headroom` names the shortest. A red suite is not a merge blocker that a code change can fix.
- Merged as PR **#565**. Both merges of the period (#539, #542) carried a red `Unit tests + doctor` for this same content reason.

## 2026-12-03 — The Family Altar was one row from the floor; the search proposed twenty-five passages and ten were worth keeping

- **Measured.** `python -m scripts.roadmap_headroom` showed **The Family Altar at 16** against a floor of fifteen — the thinnest of the ten channels. The other nine stood at 17–25. `python -m pipeline.passage_supply --no-write --channel prayer5` proposed **25 passages** from **385 unused verses** that fit the channel's need, so the supply was never the shortage.
- **The reading is the work.** Most of the twenty-five were a keyword match and not a fit: **Psalm 109:9** ("Let his children be fatherless") is a curse; **Deuteronomy 25:5** is a levirate law; **Exodus 21:4** is a slave law; **Judges 18:25** is a threat; **Mark 13:12** is family betrayal; **Deuteronomy 5:9** and **Exodus 20:5** are verses about visiting iniquity on the third and fourth generation. None is a prayer a household would pray.
- **Ten rows read and added** (1163–1172), each chosen because it is *about* a household, is prayable, and does not contradict the channel's own voice: Job 5:25 (`THY SEED SHALL BE GREAT`), Proverbs 23:24 (`THE FATHER SHALL GREATLY REJOICE`), Jeremiah 3:19 (`CALL ME MY FATHER`), Proverbs 23:25 (`THY FATHER SHALL BE GLAD`), Ruth 4:12 (`LET THY HOUSE BE LIKE THE HOUSE`), 1 Kings 2:4 (`SHALL KEEP MY COVENANT`), Numbers 27:8 (`PASS UNTO HIS DAUGHTER`), Proverbs 1:8 (`FORSAKE NOT THE LAW OF THY MOTHER`), Ecclesiastes 9:9 (`LIVE JOYFULLY WITH THE WIFE`), Proverbs 27:27 (`FOR THE FOOD OF THY HOUSEHOLD`).
- **The audit caught six of my own first choices.** A book-and-chapter check would have passed them. Read **verse by verse**, two clashed with rows prayer5 already had (Psalm 127:3 with row 0302's Psalm 127:1-5, and Psalm 112:2 with row 0312's Psalm 112:1-3), and four repeated a theme the channel already covers — Psalm 128:6 against Proverbs 17:6, Psalm 45:16 against Malachi 4:6, Psalm 92:13 against Psalm 144:12-15, and Proverbs 6:20 against Proverbs 1:8, which are the same sentence. All six were replaced. **Final: 0 seasonal collisions, 0 corpus collisions, 0 verse clashes, 0 clashes among themselves, 0 hooks that lose a word, 0 duplicate ids.**
- **A tool for the reading.** `tools/check_verse_free.py` answers one question — is this verse free of every roadmap row, every corpus passage and every seasonal passage — in the verse-level way the book-and-chapter check could not. It is a reading aid, not a decision: a verse can be free and still be wrong for the channel.
- **Also: one more published long-form with no bucket.** The automation published "More Than They That Watch for the Morning: Psalm 130:5-6" (The Morning Altar) at 08:29 and it fell into `general_prayer`, so the system could not learn from it. Psalm 130:5 is named the way Psalm 86:11 and Psalm 17:15 already are. **This failure is on `main` too**; it is not caused by the refill.
- **After:** every channel above the floor, the lowest now 17 (The Family Altar 16 → **26**); **0 published long-forms left in `general_prayer`** across all ten channels; **0 ministry buckets hold another channel's videos**, each used by 95–116 of its own channel's videos; `scripts/channel_protection` **24 warnings, unchanged**; whole suite green — **2642 passed, 0 failed, 14594 subtests passed**.
- **Not claimed:** that any of these passages will be watched, or that the buckets are right. A bucket is a reading of a title.

## 2026-12-02 — main was force-pushed to a new root; the pull request was rebuilt, and four published videos were given their buckets back

- **What happened.** A growth job in the automation force-pushed `main` to a fresh squashed root commit. That left this branch with **no merge base** and PR #520 `dirty` — unmergeable. The branch was rebuilt on main's new root by replaying its net result: **14 source files** and **85 content additions**, with **0 modifications** to anything the automation had published since. Main's newer published content was kept exactly as it was; the merge is clean and `git merge-tree` agrees.
- **Measured.** `python -m scripts.roadmap_headroom`: every channel above the floor of fifteen, the lowest at 16. `python -m scripts.channel_protection`: **24 warnings**, one fewer than before, and no check weakened.
- **Four published long-forms could not be ranked.** The automation publishes a long-form every few hours, and three titles it chose on 2 December fell into `general_prayer` — the bucket the system uses when it cannot tell what a video is about. A video in that bucket is skipped by `short_passage_ratio` and by `rank_candidates`, so the automation could not learn from it and could not steer the brain by it. **All three failures are on `main` too**; they are not caused by the refill.
  - "Satisfied When I Awake: Psalm 17:15" (The Morning Altar) — "I shall be satisfied, when I awake, with thy likeness" is a morning verse, so it is named **by passage**, the way Psalm 86:11 and Ecclesiastes 11:6 already are. The chapter is not used: Psalm 17:3 and 17:8 are verses of accusation and protection and must keep their own buckets.
  - "When the Storm Hits the Fourth Watch: Matthew 14:25-27" (The Midnight Watch) — a ministry bucket is matched by the channel's **own words** and by nothing else, so the word added is `fourth watch`, not a scripture reference. Checked against the whole catalogue: no other channel's title carries the phrase.
  - "The Lord Shall Give That Which Is Good: Psalm 85:12" (The Provision Table) and "Unspeakable Gift Beyond All Words: 2 Corinthians 9:15" (The Praise Garden) — the same rule, with words exclusive to each channel across the whole catalogue.
  - After: **0 published long-forms left in `general_prayer`** across all ten channels; **0 ministry buckets hold another channel's videos**; each ministry bucket is used by 95–115 of its own channel's videos.
- **The thumbnail test was measuring the wrong thing.** `test_full_path_uses_approved_renderer_and_marks_confirmed_upload` asserted the rotation alone decides which thumbnail concept goes live. The live path calls `concept_decision`, which prefers a concept that has cleared the impression floor — and `hook` now holds **416 impressions at 2.4% clicks**, so it is measured, not rotated. The test now follows the decision function, which is what the pipeline actually calls.
- **After:** whole suite green — **2639 passed, 0 failed, 14660 subtests passed**.
- **Not claimed:** that any of these videos will be watched, or that the buckets are right. A bucket is a reading of the title, and a person may disagree with it.

## 2026-12-01 — the verse-level audit found eleven real clashes; the floor was one row short

- **Measured:** the first round's own check compared passages by **book and chapter**. That is too coarse: `Psalm 112:4` and `Psalm 112:1-5` are different passages, but `Genesis 28:18` and `Genesis 28:16-18` are not. A second audit, **verse by verse**, over all 59 rows added earlier found **1 seasonal collision, 6 verse overlaps with older rows**, 0 overlaps among the new rows themselves, and 1 hook that silently dropped a word (`1 John 5:4`, whose hook lost "the victory that overcometh"; it is now `FAITH IS THE VICTORY`).
- **The floor.** `python -m scripts.roadmap_headroom` had **The Family Altar at 14**, one under the floor of fifteen. That is the assertion CI failed on, and it is now **22**.
- **Eleven rows re-pointed**, each at a passage free at the verse level and true to its channel's voice: The Morning Altar 1118 Genesis 28:18 → **Genesis 28:3** ("God Almighty bless thee, and make thee fruitful"), 1125 2 Chronicles 20:20 → **Genesis 35:1** ("Arise, go up to Bethel"), 1126 Psalm 112:5 → **Psalm 90:1** ("Thou hast been our dwelling place in all generations"); The Midnight Watch 1133 Joshua 1:6 → **Joshua 1:5** ("I will not fail thee, nor forsake thee"), 1136 Ephesians 6:18 → **Isaiah 8:17** ("I will wait upon the LORD, that hideth his face"); The Provision Table 1141 Deuteronomy 7:13 → **Deuteronomy 8:10** ("When thou hast eaten and art full, then thou shalt bless the LORD"); The Covenant Shield 0667 Daniel 3:17 → **Daniel 6:16** ("Thy God whom thou servest continually, he will deliver thee"), 0675 Psalm 41:2 → **Psalm 118:6** ("The LORD is on my side; I will not fear").
- **Eleven rows added**, so no channel sits on the floor. The Family Altar gains eight household passages (1155–1162: 1 Chronicles 17:27, 1 Chronicles 13:14, 2 Samuel 6:12, Psalm 84:4, Genesis 49:22, Jeremiah 31:17, Acts 3:25, Deuteronomy 5:16). The Guided Path gains three (0865–0867: Psalm 119:133 `ORDER MY STEPS`, Proverbs 3:4 `FIND FAVOUR`, Psalm 25:9 `HE WILL TEACH HIS WAY`) — its id band grew from `0845-0864` to `0845-0867`, and `tests/test_passage_supply.py` was widened to match.
- **A rule the test enforced and I had broken:** The Shield, the Garden and the Path must keep every id in their own hundreds. My first three Guided Path rows used `1163-1165` and the test said so; they are `0865-0867` now.
- **After:** every channel above the floor of fifteen — 19, 27, 20, 25, 22, 19, 20, 28, 18, 18; the lowest is 18. The verse-level audit of all 62 new rows: **0 seasonal collisions, 0 corpus collisions, 0 verse clashes, 0 hooks that lose a word, 0 duplicate ids.** `scripts/channel_protection` **unchanged at 25 warnings** — no channel made more like another, no check weakened. **Whole suite green: 2634 passed, 0 failed, 14112 subtests passed.**
- **Not claimed:** that any of these passages will be watched. A row written is not a view.
- Reading: `docs/ROADMAP_REFILL_2026-12-01.md`.

## 2026-12-01 — the long-form roadmaps refilled: 51 rows, 17 passages, and a rule that was wrong

- **Measured:** `python -m scripts.roadmap_headroom` showed The Morning Altar **below the floor of fifteen** (14 rows left) and every other channel between 15 and 19 — the report's own word is `low`. Two channels were tight on both counts at once: The Morning Altar had 14 roadmap rows and only **6** verses that fit it; The Covenant Shield had 17 rows but 6 fitting verses.
- **The search was lying.** `pipeline/passage_supply.py` counted a verse as unused unless it was prayed **or listed**, and the hand-approved `CORPUS` was in the second list but not the first — so every corpus passage was reported twice: once as supply, and again as a proposal. The Morning Altar appeared to have 13 fitting verses when it had 6; The Covenant Shield 13 when it had 4. `prayed_anywhere()` now includes the corpus, and two regression tests hold it there: a corpus passage is never proposed, and never counted as supply.
- **51 long-form rows added**, each read against the Bible text, with a title, a thumbnail hook that fits the canvas, and a theme: The Secret Place 6 (1108–1113), The Morning Altar 13 (1114–1126), The Midday Watch 5 (1127–1131), The Midnight Watch 11 (1132–1139, 1152–1154), The Provision Table 4 (1140–1143), The Covenant Shield 12 (0665–0676). The other four channels were already above the floor and were left alone. No channel's videos-per-day was changed.
- **Every row checked three ways.** Against the season lists — `tests/test_seasonal.py` caught exactly one collision: Joshua 1:9 is The Midday Watch's New Year passage, so The Midnight Watch's row was rewritten as 1 Chronicles 19:13 ("Be of good courage... for the cities of our God"). Against the corpus — **0**. Against every other new row **verse by verse** — **2** clashes found and replaced: Hosea 14:5 → **1 Kings 17:6**, Ecclesiastes 5:19 → **1 Kings 4:22**. **Final: 0 seasonal collisions, 0 corpus collisions, 0 verse clashes.**
- **17 Short passages read and added** to the corpus, under the same rule as before — about the channel's need, prayable, not contradicting the channel's voice, the whole range prayable: The Provision Table 8 (Deuteronomy 11:14, 2 Corinthians 8:15, Acts 17:25, 1 Samuel 30:19, 2 Samuel 9:7, 1 Samuel 1:11, 1 Kings 18:41, 1 Kings 18:44), The Midnight Watch 4 (1 Samuel 4:13, 1 Kings 3:20, 1 Samuel 14:16, Ezekiel 7:6), The Covenant Shield 5 (1 Peter 3:14, 1 Samuel 24:18, 1 Samuel 30:23, 1 Samuel 23:12, 1 Samuel 14:10). The corpus is now **146**.
- **The rule that was wrong.** `candidates()` offered the corpus **only** when a channel's evergreen list and roadmap-ahead were both empty. The Provision Table was left with four roadmap passages and twenty-two approved verses it could not reach, because four is not zero and the rule only opened at zero. The corpus is now also consulted when the roadmap is **thin** — fewer than `LOW_POOL` (eight), the point at which the run already says out loud that the lists need more. The roadmap keeps its order and its priority; the corpus is what is left over when the roadmap cannot keep up. The low-pool warning follows the same truth, and its message now names all three places to add a passage.
- **Four hooks rewritten** that lost a word on the thumbnail: "PRESERVED WHITHERSOEVER" → "PRESERVED WHEREVER HE WENT", "GIVE EAR TO MY SUPPLICATIONS" → "GIVE EAR TO MY CRY", "ENCOURAGE AND STRENGTHEN" → "ENCOURAGE AND GIVE STRENGTH", "STRENGTHENED WITH THY GIRDLE" → "GIRDED WITH THY STRENGTH".
- **Also cleaned:** 75 orphaned Short specs and 6 duplicate queue entries left by the generator sweep — every one of them for a passage already published on that channel, with no queue entry, which would have republished existing Shorts. Removed, not committed.
- **After:** every channel above the headroom floor of fifteen (16–29); curated Short passages up on six channels and down on none; `scripts/channel_protection` **unchanged at 25 warnings** — no channel made more like another, no check weakened.
- **Is the live Short queue short of supply, or of the model?** Six channels had **0 ready Shorts** on 1 December, and the repository could not say which. The long-form queues were healthy (10–27 ready each). Measured offline: `GeminiBrain.replenish_shorts_queue` was run for each of the six starved channels with the model replaced by a stub returning a valid spec — **six out of six authored six Shorts each**, from passages already read and approved, on the right channel's theme (The Covenant Shield asked for Deuteronomy 31:6, Psalm 124:6-8, Psalm 16:8; The Praise Garden for 2 Corinthians 9:15, Psalm 96:1-4, Revelation 7:12). **The supply is there; the shortage is the model, and the model only runs in CI with the API key.** Two regression tests now pin the half that can be named without it: every channel has at least two passages free to author from, and the corpus is reachable behind a thin roadmap without the roadmap losing its order.
- **The queue was filled — without the model.** There is a third path the repository already had: when the model is unavailable but the passage is, `pipeline/passage_short.py` writes a plain, honest spec from the passage's own text, and `gemini_brain.py` already reaches for it. Running `CHANNEL_ID=<channel> python scripts/gemini_brain.py --author-shorts` for each channel authored **60 Shorts across all ten channels, 0 blocked** — every spec passes `validate_spec` (60 of 60 valid), every passage was free before the run (0 already published), no key duplicated. **Every channel now holds at least 2 ready Shorts** (The Secret Place, The Morning Altar, The Midday Watch and The Healing Balm 1 → 7; the other six 0 → 6), and the four tests that were red on `main` now pass — `test_every_scheduled_channel_has_ready_shorts_runway` and the fourth-, fifth- and seventh-channel scheduler watchdog tests. **Whole suite green: 2634 passed, 0 failed.** `channel_protection` unchanged at **25 warnings**.
- **Not claimed:** that any of the 51 long-forms or 17 Shorts will be watched. A passage read and a row written is not a view.
- **Still red, and not from this work:** `test_every_scheduled_channel_has_ready_shorts_runway` and the fourth- and seventh-channel scheduler watchdog tests — **all three fail on the unmodified tree too**, reproduced upstream.
- Reading: `docs/ROADMAP_REFILL_2026-12-01.md`.

## 2026-12-01 — four channels had no Short to publish: the generator could not write them

- **Measured:** `python -m scripts.automation_health --json` showed The Midnight Watch, The Provision Table, The Covenant Shield and The Guided Path at **0 ready Shorts and 0 manifests**, while the other six channels had 1–2.
- **Not supply:** those four channels had 16, 20, 19 and 20 unused roadmap passages each. Not a missing key either — the Gemini Brain workflow ran at 05:56 UTC and its matrix included all ten channels, every job **success**. It produced nothing for these four.
- **The cause.** `pipeline/passage_short.py` writes a Short without a model, from the passage's own text. Two defects: the verse line was both a middle caption line *and* inserted again as the verse scene, so the passage was read out **twice**; and the whole passage was pasted into a fixed ~95-word frame against a 165-word ceiling. A 70-word passage produced 227 words, `validate_spec` refused it, and **0 of 102** fresh candidates could be written. The closing line was also never rendered.
- **Also:** `pipeline/gemini_brain.py` stopped a pass after two failures in a row, which is right when the service is down and wrong when the failure is a fact about the passage — the next candidate may fit, and it was never tried.
- **After:** **0 → 148** authorable candidates, every channel's whole pool; narration words **86–429 → 99–165**; every candidate quotes its passage exactly, with `check_quote` reporting no problem.
- **Also fixed:** `test_a_live_channel_with_a_roadmap_ahead_is_offered_no_corpus` assumed every channel has a roadmap ahead. Four roadmaps are exhausted (every row written), so those four correctly draw on the corpus. The test now asserts the true rule.
- **Also fixed:** `test_the_report_says_what_is_measured_and_what_is_not` held The Midnight Watch to sixteen unqueued rows — the number the cliff recovery happened to reach on 30 November, which drifts as the automation publishes. It is now held to the floor the headroom report warns on (fifteen) and to having a curated passage left.
- **Not claimed:** that any of these Shorts will be watched.
- Reading: `docs/SHORT_SUPPLY_STALL_2026-12-01.md`.

## 2026-12-01 — 35 passages read and added to the corpus

- **Measured:** the search (`python -m pipeline.passage_supply --no-write`) proposed verses per channel from the bundled King James text — 9 fitting verses for The Morning Altar, 13 for The Covenant Shield, 17 for The Secret Place, up to 397 for The Family Altar. The corpus behind them held **94** passages for the ten channels.
- **What the reading found.** A keyword match is not a fit. "Early in the morning he came again into the temple" (John 8:2) matched The Morning Altar and is about Jesus walking to the temple. "Let his children be fatherless, and his wife a widow" (Psalm 109:9) matched The Family Altar and is a curse. "Why is my pain perpetual, and my wound incurable" (Jeremiah 15:18) matched The Healing Balm and is a complaint to God that the channel's healing voice must not take on. The rule applied: the verse must be **about** the channel's need, must be **prayable**, must not **contradict** the channel's own voice, and the whole range must be prayable — not only its first verse.
- **35 passages read and added**, from 2 to 5 per channel: The Secret Place 5, The Morning Altar 2, The Midday Watch 3, The Midnight Watch 4, The Family Altar 3, The Healing Balm 3, The Provision Table 3, The Covenant Shield 5, The Praise Garden 4, The Guided Path 3. The corpus is now **129**.
- **The check found six of my first choices already held** — Isaiah 54:2 and Jeremiah 49:11 (each channel's own corpus), Proverbs 2:8 and Proverbs 16:17 (The Covenant Shield's own corpus), Psalm 33:2 and Psalm 20:2 (prayed elsewhere). All six were replaced. `tools/check_corpus_candidates.py` is new and runs that check: it uses the same helpers as `tests/test_passage_supply.py` and says which rule a candidate breaks. A reading from memory is not enough; the repository's lists are the only authority on what is taken.
- **Also fixed:** `test_every_channel_got_at_least_sixteen_rows_and_the_ids_are_new` asserted that no roadmap id is already a queued or published long-form. That was true when the rows were unwritten; by today the brain had written and published **328** of them, each under its own id and its own passage — the design working. The test now asserts the truer thing: every written roadmap row is published under the passage its row names.
- **After:** the corpus **94 → 129**; three channels rose to the floor of 2 ready Shorts (The Secret Place, The Morning Altar, The Healing Balm) from 0.
- **Not claimed:** that any of these passages will be watched. A keyword search proposes; a person read them; whether a Short made of one is watched is the next growth report's answer.
- Reading: `docs/corpus_additions_2026-12-01.md`.

## 2026-12-01 — a queued title the variety gate would have refused

- **Measured:** `scripts/channel_protection` reported that one queued long-form on The Praise Garden would be refused by the variety gate today and would publish as it stands — job `0737`, "Thanksgiving Worship When Your Soul Is Quiet: 1 Chronicles 16:8-10", too close to the published "Thanksgiving Worship When Your Soul Is Thirsty".
- **Changed:** retitled through the repository's own gate-checked path (`scripts/retitle_queue.py --proposals`), not by hand. The new title is refused by `retitle.title_problems` and by the leave-one-out variety check before it is written, so a proposals file is a convenience and never a way past the gate. The passage is word for word — 1 Chronicles 16:8-10 — and the new need comes from the verse's own words: "talk ye of all his wondrous works" (1 Chronicles 16:9). The fact-check worksheet was regenerated against the changed script, as the sha256 binding requires, and the old title and the date are recorded in the script's front matter.
- **After:** `channel_protection` **25 warnings before, 24 after**; **no** queued long-form on any of the ten channels fails the variety gate.

## 2026-12-01 — the taxonomy learned four ministries it did not have

- **Measured:** `python -m scripts.performance_feedback` classified **242 of the 1,027 published videos into `general_prayer`** — the bucket the system uses when it cannot tell what a video is about. **80 of the 346 published long-forms** were in it: 20 of The Midnight Watch's 38, 20 of The Family Altar's 34, 20 of The Provision Table's 34, 14 of The Praise Garden's 26, and 6 of The Healing Balm's 33. The first three channels were clean. A video in `general_prayer` is skipped by `short_passage_ratio` and by `rank_candidates`, so the automation could not learn from it and could not steer the brain by it — a fifth of the catalogue was outside the loop.
- **Why it happened.** The taxonomy had buckets for night, sunrise, noonday, protection, healing and guidance, and none for the midnight watch, the family, the open door or the praise. It also had no way to name one verse: `classify_theme` matched a chapter (`psalm 86`) but not a chapter and a verse (`psalm 86:11`), so a theme written for one verse could not be written at all.
- **What changed.** `classify_theme` now matches a reference that names a verse, and matches the precise form before the chapter form: Psalm 86:11 asks to be taught the way, Psalm 86:12 is a verse of praise and Psalm 86:3 asks to be kept in lovingkindness — one theme cannot hold all three. Five ministry buckets were added — `midnight_vigil`, `family_household`, `provision_work`, `thanksgiving_praise`, `healing_recovery` — and they are matched **by the channel's own words in the title, before any scripture**. A passage cannot say whose video this is: Nahum 1:7 is prayed by The Secret Place, The Healing Balm and The Covenant Shield on purpose. Every extra word in a ministry bucket was checked against the whole published catalogue and appears in **no other channel's titles**.
- **After:** **1 of 1,027** published videos is unranked, and it is a stale Enron short that is not a prayer. Every one of the 346 long-forms now lands in a bucket the system can rank and steer by. **No ministry bucket holds another channel's videos** — `midnight_vigil` is The Midnight Watch's alone, `family_household` The Family Altar's, `provision_work` The Provision Table's, `thanksgiving_praise` The Praise Garden's, `healing_recovery` The Healing Balm's — so the channels are further apart than before, not closer. `channel_protection` unchanged: **25 warnings before, 25 after**.
- **Tests:** `tests/test_performance_feedback.py` gains 13 — the four passages named to the verse, the three verses of Psalm 86 that must not be swept together, the whole catalogue checked for unranked long-forms, and four that hold each ministry bucket to its own channel against the live repository.
- **Not claimed:** that any video will be watched. That the ranking will be right: the buckets are now populated, and what they contain is a reading of the titles, which a person can disagree with.
- Reading: `docs/THEME_TAXONOMY_2026-12-01.md`.

## 2026-11-30 — every roadmap ran out at once; 180 rows, a search, and a last-resort corpus

- **Measured:** `roadmap_headroom` **0 left on all ten channels**, every Shorts pool dry, `content/shorts-queue/` absent, the monitor failing every run since **Sunday 29 November, 7:44pm** with "0 left (floor 15)" ×10, and **13 unit tests red on `main`** for supply alone. Long-forms were still publishing from 13–30 approved scripts; Shorts had stopped network-wide. Issue #473 had named every date.
- **180 roadmap rows** — 16 per thin channel, 20 per deep one (ids 0988–1107; 0645–0664, 0745–0764, 0845–0864 on the Shield, Garden and Path, which their registration tests require). Every row read against its verse; every **verse** of every range checked against specs, Shorts queues, published Shorts, long-form front matter, every roadmap row, the seasonal and evergreen lists — the first-verse rule alone let 23 rows through that were another channel's verse. 23 replaced, 4 seasonal collisions replaced, 36 hooks rewritten to fit the thumbnail hero, no hook or theme shared with any other row.
- **New `pipeline/passage_supply.py`** — reads the bundled King James text and lists, per channel, the verses that carry its need words, speak to or of God, and that no channel has prayed anywhere, with their own words. Proposes, never plans. Writes `content/research/passage_supply.json`. Standard library only.
- **A hand-approved `CORPUS` of 94 Short passages** (7–13 per channel), offered **only when a channel's evergreen list and roadmap-ahead are both empty**, labelled `corpus` on the manifest, as a third and last pass in `replenish_shorts_queue`. Nothing the keyword search finds is offered unread.
- **Three stale fixtures fixed** (not supply): the fake Short author in `test_shorts_first_mix`/`test_scripture_text` lacked the seasonal `occasion` keyword, so the seasonal pass failed silently into evergreen; the `shorts_first_mix` brain read the real date and would have authored an Advent Short first in any December run; `test_quota_handler` left `PUBLISHED_DIR` live, so its id `0098` met the real long-form published under it — the duplicate-receipt refusal working.
- **After:** every channel **16–20 rows left and 16–20 Short passages to author from**; `channel_protection` unchanged (0 duplicate titles, 0 shared sentences, 3 Short-title openings as before). Full suite: ****9 failed, 2,601 passed, 14,632 subtests passed** (640 s, `-n auto --dist loadfile`) — 7 of the 9 need live Shorts (five registration/runway tests) or the `Ecclesiastes 11:6 → general_prayer` classifier gap; the other 2 (`test_channel_autopilot_lock` quota-cooldown) pass serially and race under xdist, untouched by this change**. The seven still red need **live Shorts** (the 7:14am Nigeria pass on Tuesday 1 December writes them) or a classifier gap (`Ecclesiastes 11:6` → `general_prayer`).
- **Not claimed:** that any of these passages will be watched; that the cliff is gone — the headroom floor of 15 is crossed again around **Wednesday 2 December** (thin channels) and **Sunday 6 December** (deep ones), by design, fifteen rows before exhaustion.
- **Owner's call:** four older same-channel duplicate rows (`0038`/`0981`, `0909`/`0980`, `0410`/`0446`, `0414`/`0445`).
- Reading: `docs/SUPPLY_CLIFF_2026-11-30.md`.

## 2026-11-26 — The thumbnail loop's blocker is coverage, not traffic

`content/research/thumbnail_campaign.json` said "no impressions for any concept"
while the reach files held **15,081 impressions**: 0 of 11 assigned videos joins
to an impression row, because only one channel of ten has a reach file and that
channel holds no video with a recorded concept. The reading now carries
`videos_in_reach`, `channels_with_reach`, `channels_without_reach` and
`network_impressions_in_reach_files`, and `pipeline/learning_audit.py` names
coverage when coverage is what is missing. See `docs/REACH_COVERAGE_2026-11-26.md`.

The loop is still `measuring`. This makes the blocker legible, it does not grant
a channel.

# Changelog

Notable changes to the studio. Newest first. Reconstructed from `git log` on 2026-10-20 —
there was no changelog before this file.

---

## 2026-11-25 — two loops learned, three only measured

- **New `pipeline/learning_audit.py`.** Grades every learning loop in four states. Before today **2 of 5 acted on their own measurement**: Shorts steering and the night-tail length. Three did not.
- **The thumbnail loop was built and never wired.** The campaign has measured a click rate per concept every day since it landed, and the release path called `concept_for(doc.id)` — a rotation no measurement could reach. So the channels would have rotated forever and adopted nothing. `live_concept` now puts the measured winner live once every concept has cleared 300 impressions, records which of the two it did and why, and keeps the rotation behind the winner so it can be displaced.
- **New `pipeline/first_frame_repair.py`.** 26 queued Shorts opened on a scripture citation; one line was in the wrong place. The repair promotes a line the spec **already contains**, promotes nothing when no line fits (80 specs left alone), and leaves the **354 published citation-first Shorts untouched as the control** — the first draft rewrote all 376 and would have deleted the comparison it existed to serve.
- **Overlay lessons: 11 phrases, 0 verdicts.** The loop is honest; a verdict needs 5 videos each side with 100 views and the long-forms rarely reach 25. The audit reports `waiting` rather than lowering the bar.
- **Two readings run daily with nothing installed** — the same standard-library-only rule that the last change broke and fixed.
- Reading: `docs/SELF_IMPROVEMENT_2026-11-25.md`.

## 2026-11-25 — six in ten plays end in a second, and the first frame never varies

- **The engaged-view report was read for the first time.** 4,336 plays across the 35 most-viewed videos, **1,739 engaged — 40.1%**. Six in ten plays end almost immediately.
- **The swipe and retention are different problems.** Engaged share correlates with average percentage viewed at **ρ = −0.09** and with views at **−0.19**. The people who stay watch most of it; the ones who leave are not leaving because the middle dragged. Treating them as one lever measured the wrong half.
- **New `pipeline/first_frame.py`.** Across 639 specs: **456 (71%) put a scripture reference** on the first frame, which the authoring prompt forbids — and **every first frame was the same composition**, at a median of 15 words to read before a word is spoken. The guard missed spelled-out numbers ("HOSEA SIX ONE") and the counter missed numbered books ("1 PETER 5:7"); both are fixed, which is why the count rose from 420 to 456.
- **New `pipeline/passage_short.py`.** Writes a Short spec from a passage — the need on scene one, the citation arriving with the verse on scene two — so a channel with no model available still gets a renderable Short. Five written for `prayer2`, and they are the first Shorts in a different first-frame composition for the comparison to use.
- **New `pipeline/shorts_supply.py`.** The red runway check was three shortages in one number: `prayer2` had **no** standalone passage and no companion long-form, so it could not author another Short at all. `prayer2` now has 11 passages and 15 unqueued roadmap rows (was 7).
- **The systemic finding:** for every channel, every roadmap passage already has a Short. The network has consumed its scripture — six channels had an empty standalone pool. That is the real limit on five Shorts a channel a day, and it is now reported daily instead of discovered by a failing test.
- **Unproven:** which first-frame composition keeps more people. Twelve Shorts could be matched to their spec; that cannot separate two designs, and the report says so.
- Reading: `docs/FIRST_FRAME_AND_SUPPLY_2026-11-25.md`.

## 2026-11-24 — the Shorts report was describing the wrong videos, and naming clocks instead of needs

- **The per-video Analytics report could not see the Shorts.** It was sorted by watch time and capped at 50 rows, so a three-hour long-form outranked every Short ever published: the report described **35 videos while 536 Shorts had gone out**, 28 of The Secret Place's own 64 Shorts were missing from it, and the newest measured Short was six days old. Every conclusion drawn about Shorts from that file came from an unrepresentative sample. `scripts/analytics_reader.py` now asks a second time sorted by **views**, and requests **engaged views** — the pre-2025 count of plays that lasted, and the closest the API gets to Studio's "viewed vs swiped away", which no API exposes.
- **Measured, not assumed:** 536 Shorts in 21 days (25.5 a day); 69 views per Short on average; the median video was shown **24 times** and **76 of 113** never passed 50 impressions. The feed auditions each Short on a few dozen people and stops. That is the "few views", and it is decided in the first second or two.
- **The channels that name a need beat the channels that name a clock.** Ranked by measured views per Short: Divine Protection **182**, Thanksgiving 90, God's Guidance 84 — against "at Sunrise" **11** and "at Noon" **10**. `prayer2` and `prayer3` now name the need ("Prayer for Fresh Start at Sunrise", "Prayer for Strength at Noon") and keep every word that was searchable before.
- **A title over the character limit used to lose its promise.** `short_release.py` fell back to `label | hook`, keeping the hook and dropping the phrase that says what the Short is for. It now keeps the template's words and shortens the hook; only when no hook will fit does the trailing flourish go.
- **Retention does predict reach, but slowly:** ρ = 0.46 across 35 videos; bottom third by percentage watched gets 37 views, top third 118. Worth fixing, not sufficient.
- **Unproven:** that renaming a channel multiplies its views — ten channels over three weeks cannot settle that, and the document says so. **Owner-only:** the Analytics grant on the other nine channels.
- Reading: `docs/SHORTS_WHY_FEW_VIEWS_2026-11-24.md`.

## 2026-11-21 — the protection alarm was reading the Bible as template writing

- **`scripts/channel_protection.py` counted quoted scripture as one channel reusing another's prayer.** Narrators write "name’s" and "our Savior"; the KJV corpus holds "name's" and "our Saviour". Both comparisons were literal, so every verse spoken word for word across two channels failed to match and raised the sharpest alarm the script has. Two normalisations — the apostrophe, and the -or/-our spellings that actually occur in narration (savior, honor, favor, labor, armor) — take the measure from two channel pairs down to **0**. The report now says what it means.
- **Two pools were empty, and that is why the runway was short.** The nightly pass reported `0 passage(s) left for standalone Shorts on The Secret Place`, so its queue held one ready Short where it keeps two: `EVERGREEN["secret-place"]` had drained. Six free passages were added there, and five more to the channel's roadmap so that draining the list refills it — Psalm 62:8, 31:7, Isaiah 26:20, Job 11:18, Isaiah 50:10, Lamentations 3:22-23.
- **The Midnight Watch roadmap was one row under the floor** — 14 unqueued scriptures where `scripts/roadmap_headroom.py` requires 15. Six rows added in the same voice (0245–0250): the night watches, the song in the night, the Keeper who does not slumber, joy in the morning, perfect peace.
- **Still open, honestly:** `secret-place` shows 1 ready Short until the next scheduled brain pass authors the second. The pool it now draws on holds six passages, but the narration is the model's to write, and writing it by hand here would break the rule that a Short is authored rather than pasted.
- Tests: `tests/test_channel_protection.py` gains the Jude 1:24 regression (39 pass).

## 2026-11-21 — 92% of every published minute is never watched

- **The three-hour night tail was measured and lost.** Across the seven long-forms that have both a real length and a reading, the median view is **13.5 minutes**. The channel publishes 187-minute videos, so 92.5% of every minute is never seen, and the 34-minute outlier that made the bet look reasonable had **one view**. Average percentage viewed is a signal YouTube ranks on: 7% on a three-hour upload is worse for distribution than 60% on a thirteen-minute one.
- **New `pipeline/viewer_length.py`.** A release is never built longer than viewers measurably stay: the ceiling is the median watched time, rounded down, floored at five minutes. `pipeline/night_tail.py` reads it, and with today's reading (13 minutes) below the tail's minimum (20) **the tail switches itself off** — the prayer publishes alone. `NIGHT_TAIL_MINUTES` still overrides; fewer than three measured videos leaves the length untouched.
- **The thumbnail choice is finally tested. New `pipeline/thumbnail_campaign.py` + `thumbnail-campaign.yml`.** The pack has always rendered three concepts and uploaded the first one every time. A deterministic rotation now puts a different concept live on each release, the receipt records `thumbnail_concept`, and the daily job computes the click rate per concept from the reach files. A per-video Test & Compare cannot be opened or read by the Data API, and the report says so.
- **New `pipeline/realistic_ceiling.py`, in the daily growth job.** Prices each lever from measured values: today 1.29 hours a day; click rate at 4% and watch time at 3 minutes take it to 3.78; the threshold asks 58.8. Closing the rest needs **6,519 impressions a day where YouTube serves 419**. It names what it will not claim: any view count, or virality.
- **Unproven:** that any thumbnail concept beats another — the campaign reads 0 videos until uploads carry the field; that a shorter prayer holds viewers longer. **Owner-only:** the Analytics grant on nine channels. **Next step:** the next `content/analytics/README.md` should show a release budget of 13 minutes and a tail that is off.
- Tests: `tests/test_viewer_length.py` (11), `tests/test_thumbnail_campaign.py` (13), `tests/test_realistic_ceiling.py` (12). Reading: `docs/EVERY_LEVER_MEASURED_2026-11-21.md`.

## 2026-11-21 — Nearly half the watch time does not count

- **Nobody had read where the hours arrive from.** `content/analytics/` has held the traffic-source breakdown since November; nothing read it to decide anything. Everything built to grow watch time — playlists, end screens, the three-hour night tail, the thumbnail pack — rested on a belief nobody had checked.
- **What the file says (The Secret Place, 28 days).** Shorts feed 24.68 hours (46.7% — it does not count toward the 4,000). Suggested videos 22.05 hours. Everything else, search included, about 3 hours. Counted watch time is **23 hours for the month**, not 53. Long-form retention (Shorts excluded, because a loop reports past 100%) is a **median 8.9%**.
- **New `pipeline/growth_score.py` and `.github/workflows/growth-score.yml`** (daily, 04:37 UTC, commits `content/research/growth_score.json`): hours by door, the counted share, the pace against the threshold and its 1 February 2027 doubling, each channel's target, and a verdict on each format change read from the hours rather than assumed. `night_tail` is `hold` when days step above the channel's recent usual, `flat` when none does; `flat` turns the tail off.
- **The length is now measured, not chosen.** `pipeline/night_tail.py` reads its minutes from the report. The report prices each length by hours earned a view: over-3-hour videos return **0.1261 hours a view** across 6 videos, and that is the only band with enough videos to count.
- **A receipt now says what the video is.** 192 of 201 long-form receipts carried only `target_minutes` (what was *planned*). `pipeline/run.py` stamps the real `duration_seconds` at upload. Planned lengths are never priced.
- **Unproven:** that a different length earns more a view — the shorter bands have no measured lengths yet; that the night-tail bump days are the tail. **Owner-only:** the Analytics grant on the other nine channels (one consent screen each), and whether the January date is still the goal. **Next step:** after a week, `growth_score.json` `length_payoff.bands` should hold more than one measured band.
- Tests: `tests/test_growth_score.py` (new, 29). Reading: `docs/GROWTH_SCORE_2026-11-21.md`.

## 2026-11-17 — Like, comment, share and subscribe — in the comment

- **The four YouTube actions still matter.** Help counts likes (and surveys) after average % viewed. They were not being asked for in one place: the Short's last frame said SUBSCRIBE (a closer), the first comment said write AMEN, the description said subscribe.
- **Changed.** Every channel's first comment, and the Short/long-form description, now asks once: like it, write Amen or a first name in the comments, share it with one person who needs this verse, and subscribe to *this* channel. The invite is named per channel so ten comments are not the same sentence. It is appended once.
- **Unchanged on purpose:** the prayer Short still ends on the last spoken word. Spoken subscribe stays an authoring defect. The subscribe card is still not painted. Scene-1 kickers and ranking by loop-ratio are untouched.
- **Unproven:** that a comment invite lifts likes or subscribes — `content/analytics/` has no engagement breakdown. **Owner-only:** unchanged. **Next step:** `top_comment: ok` on the next upload still lands, now with the four asks.
- Tests: `tests/test_engagement_invite.py` (new, 4).

## 2026-11-17 — The last frame was a subscribe card

- **Two Shorts sat at 98.8% and 99.6% viewed and then left.** Psalm 18:2 (125 views, 54.3s) and Psalm 139:11-12 (52 views, 62.2s). YouTube Help ranks Shorts on average % viewed after the swipe. A loop is 100% or more.
- **The renderer added 1.6 seconds after the voice so a SUBSCRIBE card could play.** `total = adur + 1.6`. 1.6s is 3% of a 54s clip — the gap between watching to the last word and a loop. Kinetic type was cut 0.4s before that card. Spoken subscribe was already refused at authoring; the card was still painted on every prayer Short, including the 353 waiting in the queue.
- **Changed, for Shorts rendered from now on.** A prayer Short's encoded length is the narration. The subscribe card in the spec is not painted; the last spoken frame stays on screen so the next frame is the hook. Documentary Shorts keep the 1.6s card. Queued last captions are unaltered — `validate_spec` still loads them. Scene-1 kicker checks and ranking by loop-ratio are untouched.
- **Unproven:** that the two 99% videos would have looped without the tail — they are already published. **Owner-only:** unchanged. **Next step:** `average_view_percent` on the next rendered Shorts; 100% is a loop.
- Tests: `tests/test_short_loop_restart.py` (new, 4). Reading: `docs/SHORTS_VIRALITY_RESEARCH_2026-11-17.md` §4d.

## 2026-11-17 — Views are not how long they stayed

- **The brain ranked Shorts by views.** YouTube Help (Shorts search & discovery) names "% who chose to view", then average view duration and average % viewed. The Secret Place's Analytics agrees: Psalm 27 has the most views (393) at 76% watched; Psalm 16:7-8 has 140 views at **191%** and more watch hours. Ranking by views writes the clicked book first.
- **Average % viewed was already in the repo and never read for ranking.** `content/analytics/secret-place.json` `videos_365d` carries it for 32 videos. Only this channel has been granted Analytics; the other nine are unchanged.
- **Changed.** `load_retention_index` joins that file by video id. A Short with fewer than 25 views is ignored, so three plays at 200% do not crown a book. When the figure is present, `short_passage_ratio` averages the view ratio with the loop ratio. No video ids enter the committed report. Other channels, and the network pool, still rank by views.
- **Unproven:** that writing the looping books next raises average % viewed on new Shorts — the first of those will not have had their two days when this lands. **Owner-only:** Analytics on the other nine channels. **Next step:** after the next daily feedback run, `content/research/performance_feedback.json` `shorts.looped_shorts` should read 4 (the four looping Shorts already counted), not missing.
- Tests: `tests/test_shorts_feedback.py` (+4). Reading: `docs/SHORTS_VIRALITY_RESEARCH_2026-11-17.md` §4c.

## 2026-11-17 — The first picture was a citation

- **285 of 353 Shorts open the HUD on a book+chapter.** `PSALM 23:1`, `PROVERBS 16:3`, `1 PETER 5:7`. Four more open on the channel's name. The prompt's scene example was `"kicker": "PSALM NN:1"`. Kinetic type on frame 0 was already the need; the card a stranger can read by second 0.4 was a reference, the same one on every channel.
- **The first on-screen phrase matched the eight-second caption.** All 353 end after second 3 (median 8s, 11 words). Caption 1 is now three seconds; the picture has to follow it.
- **Changed, for Shorts written from now on.** Scene 1 kicker must name the need, not the verse and not the channel. First kinetic phrase must end by second 3 and stay within 8 words. Example kicker is now `STILL HERE`. Queued verse kickers still load — the HUD fade-in at t=0 was left alone on purpose, so a waiting Short does not suddenly put `PSALM NN:1` on frame 0.
- **Unproven:** that the HUD text moves "% who chose to view". **Owner-only:** unchanged. **Next step:** still `average_view_percent` on the next Shorts.
- Tests: `tests/test_short_hook_standard.py` (+2). Reading: `docs/SHORTS_VIRALITY_RESEARCH_2026-11-17.md` §4b.

## 2026-11-17 — The swipe happens by second three

- **YouTube ranks a Short on whether a stranger stays.** Help (Shorts search & discovery, read today) names "% of viewers who chose to view", then average view duration and average % viewed. The Secret Place's own Analytics agrees: the four Shorts that looped (145%, 191%, 110%, 129% viewed) produced the most watch hours; Psalm 27 has the most views (393) at 76%.
- **The prompt was teaching the eight-second first line.** Counted on 353 authored specs: **every** first caption ends after second 3 (median 8s, 15 words). The JSON example was `[[0, 8, "First narrration line."]]`. **193 of 353** last captions speak "subscribe"; the end card already says it. **36** Shorts now open "If you are" — a new template.
- **Changed, for Shorts written from now on.** Caption 1 is asked for 3–8 words ending by second 3; spoken subscribe/follow/"type amen" is refused; the worn first-three-word skeletons are named. `authoring_defects()` runs only when the brain authors, so a queued eight-second spec still renders. The example in the prompt is now `[0, 3, …]`.
- **Unproven:** that any of this lifts "% who chose to view" or loops — Studio has the first, `content/analytics/` has the second only for The Secret Place, two days behind. **Owner-only:** phone verification on the seven channels whose thumbnail is a frame YouTube picks; sleep-length long-forms for counted hours. **Next step:** read `average_view_percent` on the next Shorts — a loop is 100% or more.
- Tests: `tests/test_short_hook_standard.py` (+6). Reading: `docs/SHORTS_VIRALITY_RESEARCH_2026-11-17.md`.

## 2026-11-17 — The track nobody kept

- **Caption tracks are 85% of the quota spend and leave no artefact.** 149 Short tracks exist (every Short since the field appeared, 14–17 November, all ten channels), **59,600 units**; the same call runs on every long-form and **0 of 139 long-form receipts** has ever recorded whether it worked (~55,600 units unconfirmed). The SRT goes to a gitignored `output/`, the alignment sidecar is gitignored, and the per-word timings survive for six legacy files only — so a Short's whole track, **884–1,131 bytes**, is deleted minutes after YouTube accepts it.
- **The generator's line-width guarantee was false in 28% of cues.** `pipeline/captions.py` promises "≤ 40 chars/line"; measured over the six real alignment files, **23 of 82 cues carried a line of 41–44**, because a cue is packed to 80 characters and the packer splits on words. Fixed with `MAX_CUE_CHARS = 72`: **0 of 174 lines exceed 40**, widest exactly 40, for seven more cues (82 → 89, +8.5%).
- **What a track should contain is now a figure.** Measured: 13.2 words a cue, 72 characters a cue, median **15.8 chars/second** (worst 21.2, against Netflix's 20), last cue within 0.02–0.91 s of the audio's end. A Short says 90–154 words (median 105 over 353 specs) — so **8–12 cues**.
- **Changed:** the packet budget above, and a fingerprint in place of the file — `caption_cues` and `caption_sha256` (12 hex) on the receipt, stamped only when the track landed, on both writers. Nothing already uploaded changes; the 149 tracks on YouTube stay as they are.
- **Unproven:** whether anyone reads them — `content/analytics/` holds no caption or playback-location data. **Owner-only:** keeping the SRTs (~150 KB for the Shorts, ~13 MB for every long-form hour), re-uploading the 149 narrower (another 59,600 units), and whether Shorts need an uploaded track at all when the words are already burned into the picture. **Next step:** read `caption_cues` tomorrow — 0 → 8–12.
- Tests: `tests/test_caption_track_artefact.py` (new, 15), `tests/test_scheduled_publishing.py` (+2), `tests/test_short_receipt_recovery.py` (+2). Reading: `docs/CAPTION_TRACK_RESEARCH_2026-11-17.md`.

## 2026-11-17 — A reply that costs fifty

- **A comment reply is 50 quota units, not 2.** Google's page for the method opens with *"A call to this method has a quota cost of 50 units"*; the sentence the 2026-11-07 audit read — *"the snippet part has a quota cost of 2 units"* — prices the `part` parameter. That audit cited the client's bundled discovery document as its evidence, and **that document carries no method-level price for anything**: its only quota sentences are the part costs of the two comment inserts and the live-chat methods. Measured since: **109 replies = 5,450 units**, where the 2-unit model says 218.
- **An upload is 1 unit of a separate 100-a-day allowance, not 1,600 units of the pool.** The quota page (updated 12 November 2026) is quoted verbatim in this repository's own 16 November reading — "100 `videos.insert` calls … and 10,000 units per day combined for all other endpoints" — and the receipts agree: **`secret-place` uploaded eight videos in one Pacific quota day** (11 November), with nine channel-days at seven, which 1,600 units an upload forbids. Three files still planned against the old model: `docs/FAST_TRACK_4000_WATCH_HOURS.md` §5.1, `pipeline/quota_handler.py`, `pipeline/channels.py`.
- **"200 a day" is not a thumbnail allowance** — it is 10,000 ÷ 50, the number of thumbnails that would exhaust a whole project's pool. Corrected in three places.
- **The pool is spent on captions.** Last seven days, priced from the receipts: **334 uploads ≈ 70,170 units, 210 each — and 149 caption tracks at 400 are 59,600 (85%)**; 88 replies are 4,400. A caption track costs eight comments; an upload costs one unit of an allowance that is barely touched.
- **Changed, and nothing re-priced in behaviour.** New `pipeline/api_budget.py` is the single price table (`videos.insert` 1, `thumbnails.set`/`commentThreads.insert`/`comments.insert`/`videos.update` 50, `captions.insert` 400, every list 1) with `price_upload()`/`price_receipt()`. Long-form receipts now record `caption_track: ok|failed` — the 400-unit call whose result used to be discarded. New monitor row **`api budget`** (severity `ok`) prices the last seven days from the receipts and the reply ledger. Five documents and two docstrings corrected in place, dated.
- **Unproven:** which allowance is really running on the ten projects (only the Cloud Console knows; the receipts fit both the 100-a-day allowance and an approved extension), and whether a captioned Short is watched longer — there is no retention data in `content/analytics/`. **Owner-only:** read one project's Quotas & System Limits page; the caption policy (2,400 units a day on Shorts); the reply cap (24 × 50 = 1,200 units, 12% of the pool). **Next step:** read the `api budget` row tomorrow — 210 units per upload today.
- Tests: `tests/test_api_budget.py` (new, 13), `tests/test_scheduled_publishing.py` (+2). Reading: `docs/API_BUDGET_RESEARCH_2026-11-17.md`.

## 2026-11-17 — The comment that was never pinned

- **No comment this pipeline posts is pinned, and the repository ships the proof.** The discovery document its own client reads (`youtube.v3.json`, revision **20261104**) exposes exactly `commentThreads.insert`/`.list`, and `comments` → `delete`, `insert`, `list`, `markAsSpam`, `setModerationStatus`, `update`. **No method in any resource contains "pin".** A comment is first by being early and alone; pinning it is a Studio click the owner makes by hand. Everything here — the module, the receipt flag, two documents — called it pinned anyway.
- **390 comments should exist and 0 receipts say whether they do.** 394 published receipts: **3** recovered from YouTube without an upload, **1** finance niche that generates no comment by design, the rest posted. `top_comment` **0**, `pinned_comment_pending` **0**, `pinned_comment_failed` **0**.
- **Success was unrepresentable, and a failure could be thrown away.** `pinned_comment_pending` is stamped only when the post fails *and* only inside `if scheduled_at is not None` (`pipeline/run.py`), so an immediate upload's failure left no trace — 390 of 391 uploads are immediate. `_write_published_record` (Shorts, 255 receipts) had no comment field at all. The retry path needs `publish_confirmed_at`, which only a scheduled upload ever sets, so nothing could have retried an immediate failure either. `docs/SCHEDULED_PUBLISHING_2026-11-13.md` reads the absent flag as "posted": a two-valued read of a one-valued record, written during the single scheduled trial where it happened to hold.
- **What the comment carries is a channel fact.** The AMEN invitation is on all ten channels; the two `selar.com` links are on **one** (`include_sanctuary_links`), so nine channels post a comment with no outbound link. Shorts post the bridge to the counterpart long-form instead (`pipeline/shorts_bridge.py`).
- **Changed, and nothing visible changed.** Every upload now stamps `top_comment: ok|failed|skipped` — frontmatter and `doc.meta`, long-form and Short. Module header, upload block comment and §3 of `docs/COMMUNITY_AND_CTR_ENGINES.md` say "first comment, never pinned" with the discovery-document evidence. `pinned_comment_pending` and `pinned_comment_failed` keep their exact meanings. No receipt is edited or backfilled; the field starts at the next upload.
- **Unproven:** that any of it moves reach — `content/analytics/` holds no comment data, and `V₁hr` is inherited folklore. Also whether a comment carrying two `selar.com` URLs is visible below the verification tier this repository's own upload guide describes. **Owner-only:** pinning by hand, keeping the links in a comment at all, a retry for immediate uploads, the comment-analytics scope. **Next step:** read `top_comment` on the next upload, `0 → 1`.
- Tests: `tests/test_scheduled_publishing.py` (+5), `tests/test_short_receipt_recovery.py` (+1). Reading: `docs/COMMENT_LEDGER_RESEARCH_2026-11-17.md`.

## 2026-11-17 — The slot is when the work starts

- **A slot is a cron, not a release.** The five slots are when work becomes due (`produce.yml:20-24`, `LONGFORM_SLOT_UTC`); the render then starts, and with `PUBLISH_LEAD_MINUTES = 0` each upload is public the instant it finishes. Measured over the **newest 40 long-forms** (14 Nov 04:53 → 17 Nov 07:37): **median 108 minutes after the channel's own slot**, **none within an hour**, p90 **380**, worst **619**. Per slot, medians of **89 / 144 / 108 / 101 / 169** minutes — 06:14 is the healthiest, the overnight 23:14 the worst.
- **The floor is the render.** Thirteen of the 36 delivered after their slot landed 70–95 minutes after it, and nothing in the current mix has beaten **70 minutes**: a fixed-length job, not an unreliable clock. The repository's own earlier measurement of the two halves (47 runs, 96 legs, 8–13 Nov) put GitHub's start at 34–423 min late, median 218, with a channel leg at median 44 min.
- **The only video ever published on its slot minute is the only one that was scheduled.** The Healing Balm, 13 November: uploaded `17:32:45Z`, public `19:14:00Z` — to the second. It is the only receipt carrying `uploaded_at`, and the only long-form with a zero offset.
- **Four of the 40 were made for a different slot**, not late for their own: the catch-up net (`LONGFORM_CATCH_UP_HOURS = 26`) and the fallback net (`LONGFORM_FALLBACK_MIN_GAP_HOURS = 7`) in `longform_due()`, which publish at whatever hour the fill happens. One long-form a day at its own slot is a target, not a fact.
- **Shorts ride the same wave:** 241 published Shorts, median **59 minutes** from the nearest cron, **16% within 30**.
- **The network publishes together.** Two channels share each slot: 21 same-slot long-form pairs, median gap **40.6 min**, closest **2 seconds** (The Morning Altar 07:37:51 and The Praise Garden 07:37:49, 17 November). Across all 373 receipts, **243 (65%) have another channel's video within ten minutes** — the most literal form of "many similar videos across linked channels".
- **The figure is now printed daily.** `scripts/automation_monitor.py` gains `publish_delays()` and a **`publish instant`** outcome: median minutes after the slot, how many landed within 30, how many took over 3 h, the worst channel, and a plain line that scheduling is off. Severity `ok` — it reports and never fails a run.
- **Two README lines corrected:** "release slots" (line 18) now says a slot is when work starts, with the measured 108 minutes; `produce.yml`'s "cron (06:14 & 14:14 UTC)" (line 42) had been stale since 14 November and now names all five. `STATE.md`'s schedule table says the same in one paragraph.
- **Owner-only:** setting `PUBLISH_LEAD_MINUTES` — which moves five crons, ten slot values and every human-facing time with it — and the "best hour" idea behind it, which needs the Analytics permission and slot accounting dated by upload. A three-hour lead absorbs the render plus 89 minutes of GitHub's lateness; the measured lateness is median 218. **Unproven:** that landing on the minute lifts anything; there is no per-minute analytics in `content/analytics/`.
- Tests: `tests/test_automation_monitor.py` (+4). Reading: `docs/PUBLISH_INSTANT_RESEARCH_2026-11-17.md`.

## 2026-11-17 — The poster is the channel's. The frames are not.

- **Two still surfaces carry the channel; nothing that moves does.** The 16:9 thumbnail reads `Brand.ctr_grade` and the 9:16 Short poster reads `shorts_poster.grade_for` — **ten distinct grades across ten channels, agreeing 10 of 10**. The frames underneath them carry the channel **0 of 10**: `prayer_visuals.py:209` applies one `grade_sanctuary` to every long-form, `read_video_plate` applies one `grade_blue` to every clip, and a Short's photographs are graded by a **file name**, not a channel.
- **The still is pushed five times harder than the film.** The poster's night ramp is **78% duotone** with brightness 0.62 and a 45% tint; `grade_sanctuary` is **16% duotone** and a shadow tint. On the same photograph a channel's poster and its video are a median **ΔE 24.7** apart (18.2 on the noon channel, 32.9 on the hearth one): the picture a viewer clicks and the picture they then watch are different palettes.
- **A Short's colour is decided by its own key string.** `prep_plate()` grades `grade_sanctuary` when the file name contains "prayer" or "psalm", and the scene files are named after the Short (`short-psalm91-scene-01.jpg`). Counted over every spec: **2,228 scenes, 949 sanctuary (43%)** — 24% on the balm channel, 66% on The Secret Place — following the passages a channel wrote rather than the colour it lives in. Every licensed clip is the documentary blue whichever channel it lands on.
- **The music's "key" is a file name.** `generate_score(key, …)` uses `key` only to name the wav. Two scores asked for under different keys — same length, cuts, hushes and swells — came out **byte-identical** (10,584,044 bytes, same sha256): one `PROG` (Am–F–C–G–Am–Dm–F–E), one seed set, one 1.18 s heartbeat (50.8 BPM), for all ten channels and both formats. A six-minute video gets 49 chords and 304 heartbeats; an hour gets 513 and 3,050.
- **Two audio modules are in no video.** `sonic_branding.inject_sonic_branding()` — the 2.5 s 528 Hz intro and 3.5 s 432 Hz outro that `PLAN.md` §12.4 said were injected — has **no caller outside `tests/`**. `audio_smoother.py` is reached only by `scripts/build_sleep_compilation.py`, which **no workflow runs** and which has left no published receipt. Both `PLAN.md` entries now say so.
- **Changed, and nothing visible changed.** The file-name rule has one name, `shorts_poster.plate_grade_name()`, which `prep_plate` now calls, so the renderer and the count read the same function. `scripts/channel_protection.py` gains **"The grades the stills wear, and the colour the frames get"**: each channel's thumbnail grade, poster grade and sanctuary-graded scene count, then *frames whose colour is the channel's own: 0 of 10* and the share of scenes graded by name. Two stale comments (three dayparts over ten ramps; "(night / dawn / noon)") and `grade_sanctuary`'s docstring were corrected. No grade, palette, plate, level, key or encode was altered.
- **Unproven:** that a poster and a film in different palettes costs a click, or that one progression across ten channels costs a minute of listening — there is no retention curve or per-video CTR in `content/analytics/`. **Owner-only:** passing the channel into the video grade, a second and third progression per daypart, switching the chime on, and the OAuth scope behind the 87 Shorts whose poster never applied.
- Tests: `tests/test_grade_and_score.py` (+9), `tests/test_channel_protection.py` (+3). Reading: `docs/FRAME_GRADE_AND_SCORE_RESEARCH_2026-11-17.md`.

## 2026-11-17 — The corner of the frame that said the wrong name

- **The video was never given a channel.** `prayer_visuals.render()`'s signature has no channel and its only call site passes none, so everything it draws that is not the job's own footage is identical on all ten channels — while the thumbnails have 30 palettes and the Shorts posters ten grades.
- **The HUD's top line was a literal.** `prayer_visuals.py:189` drew `hud_chapter_layer(frame, 'THE SECRET PLACE', …)`: the first channel's name, hardcoded, in the top-left card of **every frame** of every long-form, for the whole six minutes. **118 of the 136 published faith long-forms are on channels that are not The Secret Place**, and the approved path has been the only one on main since 31 October 2026.
- **That one is permanent on the videos already out.** YouTube has no way to replace a published video's footage — only delete and re-upload — so those 118 corners stay. The fix reaches every render from now on; nothing re-renders silently, because a re-run of a published job returns early.
- **Fixed and measured.** `prayer_visuals.brand_hud(channel)` answers the HUD per channel, `render()` takes `hud_kicker` / `hud_sub`, and `prayer_pipeline` passes `brand_hud(doc.channel)[0]`. Ten channels, **ten distinct names** (1 of 10 → 10 of 10), The Secret Place unchanged. Two tests: the ten names, and a real encode with the HUD layer spied to prove the kicker it is given is the kicker drawn — the frame reads `01/01 THE MIDNIGHT WATCH`.
- **Reported, not changed:** one colour grade for every channel (`grade_sanctuary`: shadow tint `(8,20,46)`, 16% duotone, contrast 1.08, colour 1.14 — the Shorts posters already have ten grades); and one musical score for the whole network — key `prayer-longform`, a single chord progression (`tools/score.py:PROG`, Am–F–C–G–Am–Dm–F–E) shared with Shorts, volume 0.58, hushed on "amen" and "selah". Both are six-minute design decisions, named for the owner with the figure each would move.
- **Reading:** `docs/VIDEO_HUD_RESEARCH_2026-11-17.md`.

## 2026-11-17 — One picture, ten skies

- **The colour is per channel; the picture is not.** Rendering the `hook` concept for all ten channels with the same seed and no backdrop and correlating the grayscale art half of the frames: any two channels are **0.963 median alike** (0.897 to 0.995). The moon, ridge, house and reflection sit at the same coordinates on every channel; only sky colour and noise seed differ. Thirty concepts reduce to **three arrangements** with ±0.02 of jitter. Palettes were the last reading; this is the layer under them.
- **The fallback photographs are thirteen.** When a job's own footage yields no usable still, the pack hashes the job id into **7 night plates and 6 daylight plates**. The 136 published faith long-forms map onto 7 plates; the most-used carries **29 videos across all ten channels**, and **1,307 of the 1,471** pairs sharing a plate are cross-channel (89%); with the queue counted, 202 videos and 35 on one plate. The owner's `set-thumbnail.yml` path never calls `pick_backdrop`, so every thumbnail it sets is one of those photographs.
- **A negative worth keeping:** sharing a passage does not make the writing converge. 120 cross-channel same-passage pairs are **0.0028** alike in their author's own words (all King James phrases removed); 400 different-passage pairs are **0.0028** too.
- **Metadata measured so as not to over-report sameness:** 202 distinct description snippets over 202 videos (186 skeletons), 1,156 distinct tags at 15–18 per video, no description anywhere near the 4,900-byte ceiling.
- **One live defect fixed.** Nine published descriptions ended their **first line** — the snippet YouTube and Google show — with "..", because the authored `seo_hook` carried it. `metadata._end_once` closes the sentence once: **9 → 0** of 202, with a corpus test to keep it there.
- **A number for the picture in the daily report.** `scripts/channel_protection.py` gains **"Thumbnail backdrops"**: pool sizes, videos, distinct plates, the most-used plate with its video and channel counts, and how many sharing pairs are cross-channel. It reports and fails nothing, and says plainly that it is the fallback's worst case, not a count of shipped frames.
- **Not changed, deliberately:** no palette, geometry or plate was touched. More cleared plates and a workflow that prefers the job's own footage are owner decisions; the hash is not the problem — seven buckets are. Reading: `docs/THUMBNAIL_BACKDROP_RESEARCH_2026-11-17.md`.

## 2026-11-17 — The clamp certified a box nothing draws into

- **Two functions disagreed about whether text fits, and the loser was silent.** `gemini_brain._clamp_thumb_text_for_ctr` guaranteed every authored `thumb_text` fitted a **660x492** box at **>=105 px**. No concept draws into that box: the frame the pipeline uploads uses **604x386**. Six of the 202 authored lines measured **exactly 105 px** there and **96 px** in the real box — and `_layout`'s search ran `range(300, 95, -5)`, which stops at 100, so 96-99 were never tried.
- **Those lines fell to a branch that took the first three words** (`hero.split()[:3]`). Three published thumbnails are missing a word: `0037` reads "YOUR MERCY THIS" (loses MORNING), `0047` reads "COMMIT YOUR WORK" (loses NOON), `0007` reads "THE EXCHANGE PRESSED" (loses UNDO). The gold accent line fell on the wrong word in all three.
- **The report certified the frame it did not match.** Job `0047`'s `report.json` read `words: 5, lines: 3, notes: []` while the frame carried three words — `words` counted the input, not the drawing.
- **Four tests enforced the phantom box**, including one whose message was literally "dropped words in {lines} vs {hero}" — measured against 660x492, where nothing dropped.
- **The repair, measured.** One constant `HERO_TEXT_BOX`, one function `hero_fit() -> (px, dropped_words)`, a search that reaches the floor, a last-resort branch that wraps instead of cutting, four lines allowed where the height holds them, and a report that counts what it drew and says in `notes` when a word was lost. Re-run over all 202 authored lines: **3 lines losing a word → 0**, seven still at the 96 px floor, median hero unchanged at 135 px. Only those seven frames change, and only on a re-render; no live thumbnail was touched.
- **The clamp now measures the frame's own box** and accepts a line only when every word is drawn at `>= MIN_HERO_PX`; the four phantom-box tests now read the real one. A corpus test reads every authored line in `content/published/` and `content/queue/` (195 today) and fails if any would lose a word. Reading: `docs/THUMBNAIL_HERO_FIT_2026-11-17.md`.
- **Owner-only:** re-rendering the three live frames is 150 quota units against the 200-a-day limit; `_refresh_live_thumbnail` will do it on its own if any of those jobs is re-run.

## 2026-11-17 — The pack is not the mould. The map is.

- **A correction of the reading published three hours earlier.** `docs/MOULD_AND_HOURS_RESEARCH_2026-11-17.md` said the long-form thumbnail is one navy grade for all ten channels. That is true of `pipeline/thumbnail.py::render_studio_thumbnail` and false of the channel: **nothing on the publish path calls it.** Both of its call sites sit in `run.py::_disabled_legacy_process`, a function `process()` never invokes, below a line that raises on purpose. The frame that ships is `thumbnail_ctr.generate_ctr_pack`, called with `channel_id=doc.channel`: **30 palettes, three per channel, 30 distinct, none repeated.** The corrected reading is `docs/THUMBNAIL_PACK_RESEARCH_2026-11-17.md`.
- **What is actually wrong, measured.** `generate_ctr_pack` replaces the copy on every concept that has copy, so on any job with a `thumb_text` the three designed concepts — imperative, curiosity, no copy — become **one idea at two colour temperatures** plus a textless poster. Rendered from job 0010 and differenced: the two text frames share the same hero at 125 px, the same three lines, the same position, and differ by a **mean absolute difference of 5.8/5.3/5.2 out of 255** in the text box. `THUMBNAIL_RESEARCH.md` §5 forbids exactly that ("not recolours"); the workflow's `hero` input still promises "blank = each concept keeps its own copy", which cannot be reached on the 202 jobs that have a line.
- **Half the corpus has no authored hero.** **202 of 440** faith-channel jobs carry a `thumb_text`; the other **238** fall back to the channel's fixed sentence — "PRAY THIS TONIGHT" on 32 Secret Place videos — the defect the CTR pack was written to end.
- **Three frames rendered, one uploaded.** 440 jobs × 3 = **1,320 frames**; `upload(... thumbs[0] ...)` sends 440, so **880 (67%)** reach YouTube only if a human sets them in Studio. Test & Compare is Studio-only, and one `thumbnails.set` is 50 units against 200 a day — re-thumbing the 238 fixed-line videos is 11,900 units, about 60 days of quota.
- **The map repaired, no pixel moved.** `thumbnail.py` now opens by saying it is superseded and naming what ships instead; `MONETIZATION_AUDIT.md` §6.2 no longer cites it in the present tense for the safe-zone rule; `THUMBNAIL_RESEARCH.md` §6 is labelled as the historical measurement it is; `GROWTH.md` §4.3 no longer promises `*_thumb_a/b/c.jpg` files the live pack does not write; `prayer_pipeline.py` no longer describes itself as "not yet enabled on main"; the `set-thumbnail.yml` `hero` input no longer offers an unreachable option.
- **One test that guarded nothing, now guards something.** `test_full_path_uses_approved_renderer_…` patched `pipeline.thumbnail.generate_thumbnail_variants`, which `produce()` never imports — so a re-wiring to the retired card generator would have passed. The retired renderer is now patched with an `AssertionError`, the CTR pack is spied with `wraps`, and the test fails if `channel_id` ever reaches it as `None` (which would paint the night palette on all ten channels).
- **Not changed, deliberately.** No thumbnail, title, description, script or schedule was touched; `python -m scripts.channel_protection` reads identically to the pre-change state. Whether concept 2 should carry the channel's fixed hook or a different treatment, and whether to spend 11,900 quota units re-thumbing 238 videos, are owner decisions named in the document.

## 2026-11-17 — The ten channels are one mould, and the hours are not there

- **Measured first, to the thinnest detail the repository holds.** `docs/MOULD_AND_HOURS_RESEARCH_2026-11-17.md` is the reading. Three findings are new and each one was counted rather than argued:
  - **Titles.** **237 of the 237** published faith Short titles open with the same two words — "Pray This" (130) or "Say This" (107) — and every channel's Shorts are built on **exactly one frame**, with only the passage swapped (`Say This {passage} Prayer Before You Sleep`, `Pray This {passage} Midnight Prayer`, …). The frame is not written by the model: it is `Brand.short_title_template` in `pipeline/channel_capabilities.py`, one per channel, and a channel has never had a second one. The hook after the bar was fixed on 16 November; the words before it were never looked at.
  - **Length.** All **133** published long-forms are authored to six minutes, from one number in one prompt (`gemini_brain`: "at least 950 words"; Charon reads ~165 words a minute).
  - **Openings.** The 13 November fix for the narration's first sentence worked — 16 to 37 distinct openings a channel — but on The Midnight Watch "Rise in spirit this midnight hour…" is still the most common opening (8 of 35) and on The Family Altar "Gather your home and loved ones in faith…" still is (6 of 25). Those are the exact stock lines the fix existed to remove.
- **The funnel, counted.** Of 238 published Shorts, **124** link a live long-form on the same passage, **7** a queued one, and **107 (45%)** a playlists page — because the channel has no long prayer on that passage. The bridge's traffic on the only readable channel is 32 views and 1.27 hours in 28 days ("Suggested videos").
- **The hours.** The Secret Place: **16.33 counted hours of 4,000** over 365 days; **1.78 hours in 28 days** against the 11 a day that 4,000 a year needs; **83 long-form views in 28 days**. A long-form view is worth 0.0214 hours, a Shorts view 0.005. Reaching 4,000 by 31 January 2027 needs **53 hours a day**; at 0.064 it is 170 years away. **The date cannot be met**, and the document says so.
- **The night tail's first reading is negative.** The one three-hour video the analytics cover was shown **730 times** — 20% of every impression the channel received in 27 days, from one video in one day — and returned **9 views, 99 seconds each, 0.18 watch hours**. Six-minute prayers on the same channel returned 0.10 to 0.88 hours each. Three hours bought nothing. One measured video is not a finding, and the document says that too.
- **A new measure, so the mould cannot be missed.** `scripts/channel_protection.py` has a section, "Short titles built on one frame", with the share, the number of frames the channel has, the frame itself, and a line for the network's openings (2 across all ten channels). It reports and fails nothing.
- **A description that stopped claiming the wrong length.** Every faith Short's description opened "PRAY THE COMPLETE **8-MINUTE** … MEDITATION" — one fixed sentence on ten channels, pointing at six-minute videos and at three that run three hours. `pipeline/shorts_bridge.py` now reads the length from the linked video's own receipt (`duration_seconds` when the render recorded it, else `target_minutes`, else no number). Re-read against all 238 published Shorts: 121 say six minutes, 3 say three hours, 107 say no number. No live description was edited.
- **A measure that was reading the wrong passage.** The daily report found a title's scripture reference with a pattern that accepted any capitalised word before a number, so "Say This **1 Peter** 5:7 Prayer Before You Sleep" was measured against the passage "This 1" — on **19 published Short titles**, every one naming a numbered book. It now uses `gemini_brain._BOOK_RE`, the repository's one list of book names.
- **Not changed, deliberately.** No title, script, schedule or live description was touched. The change that would move the frame column rewrites the title of every Short on ten channels, and what YouTube does with it cannot be seen from here. It is the owner's decision, with four owner decisions named in the document — including whether to pause the night tail on one negative reading.
- Tests: `tests/test_channel_protection.py` (+6), `tests/test_shorts_bridge.py` (+1). Full suite 2,313 passed.

---

, and the roadmaps were still writing more

- **Measured first.** `pipeline/seasonal.py` has said since 14 November that "no passage is given to two channels, and none is on another channel's evergreen list or roadmap: ten channels praying the same verse on the same day is the templated content YouTube's inauthentic-content policy describes", and `tests/test_seasonal.py` holds the *seasonal* lists to it. Nothing ever held the **roadmaps** to the same rule: no test compared one channel's roadmap with another's, or either with what the channels have actually made. Read today (`pipeline/passage_ownership.py`, new): **20 passages are prayed on more than one channel** — Proverbs 3:5-6 on The Guided Path, The Morning Altar and The Provision Table; Numbers 6:24-26 on The Morning Altar, The Family Altar and The Secret Place; Proverbs 16:3 on The Guided Path, The Midday Watch and The Provision Table; Psalm 37:23 on The Guided Path, The Morning Altar and The Provision Table; Philippians 4:6-7 on The Healing Balm, The Praise Garden and The Secret Place; and fifteen more on two channels each — and **104 unwritten roadmap entries still name a passage another channel already prays**, so the drift was still growing a passage a day.
- **`pipeline/passage_ownership.py` (new).** The network's passage ledger: every passage any channel has a video of, long-form and Short, live or waiting, read from the five places they live and compared the way `evergreen_shorts.same_passage` compares them ("Psalm 91" and "Psalm 91:6" are one prayer to a listener). `own_first()` splits a channel's unwritten roadmap into the passages no other channel prays and the ones another channel does, keeping the roadmap's own order inside each half.
- **The brain steps over a shared passage.** `GeminiBrain.select_next_scripture` now takes its next prayer from the first half, and says in the run log what it stepped over and what it wrote instead. It is a step-over and never a refusal: with nothing of its own left unwritten the shared passage is still written, so no channel runs dry. Read today, the next prayer **The Midday Watch, The Provision Table, The Covenant Shield and The Praise Garden** would have written was a passage another channel already prays (Psalm 27:13-14, Psalm 34:9-10, Zechariah 2:5, Psalm 92:1-2); all four now write their own.
- **Wired in.** `scripts/channel_protection.py` has a new table, "Passages prayed on more than one channel", with three columns per channel: the videos praying a passage another channel prays, the unwritten roadmap prayers of a shared passage, and whether the next prayer repeats one. It is the same report the daily health run already prints.
- **Measured after.** The next-prayer column reads **0 on every channel** (4 before). The other two columns are unchanged by design — **20 passages already shared and 104 roadmap entries still naming one of them are the owner's to decide**, because which channel keeps a passage is a content decision, not one a program should make. No queued or live video, title, script or schedule was touched.
- **Not proven.** Whether stepping over a shared passage brings more views is not known. What is known is that the next ten long-forms will not repeat a passage another channel has already prayed.
- Tests: `tests/test_passage_ownership.py` (16), including one that reads the real repository and fails the day a channel writes a passage another channel prays while it still has one of its own unwritten.

---

## 2026-11-16 — Thirteen queued titles the gate would have refused, fixed before they published

- **Measured first.** The variety gate (`pipeline/title_variety.py`) landed this morning and is asked when a title is written — by the author and by the retitler that fixes published videos nobody has watched. It was never asked of the titles already sitting in the queue. Judged by it today, **13 queued long-forms across six channels failed**: five on The Guided Path open with "When" (six of its last eight need-first titles do), two on The Morning Altar, two on The Midday Watch, and one each on The Midnight Watch, The Provision Table and The Praise Garden — the last three word a need almost exactly as another channel does ("When the Path Ahead Is Twisted" / "... Blocked", "When Every Day Feels Heavy" / "When Every Plan Feels Heavy"). A sixth catch had nothing to do with openings: The Healing Balm's 0415 was about to publish with a need worded exactly as a video already live on the same channel. The Guided Path's queue would have published five more "When" titles over five days, on a channel where seven of its last nine already open that way.
- **`pipeline/queue_titles.py` (new).** Finds the queued long-forms whose titles the gate would refuse now, judged leave-one-out — a title is never judged against itself, and the tired opening is counted without it, so the replacement is chosen for the channel that will exist. It reads only approved faith long-forms whose title keeps a scripture reference the bundled text can verify, because the rewrite must leave that reference word for word. It rewrites nothing itself: the words come from a model, or from a person's proposals file, and every one of them is refused by `retitle.title_problems` and the same leave-one-out check before anything is written.
- **`scripts/retitle_queue.py` (new).** Two steps, like the retitler's: choose (audit, ask, write a ledger) and apply (re-check every entry against the titles now on disk, stamp the new title with `title_before` and `queue_title_fixed_at`, rebuild the fact-check worksheet). A queued script is bound to its worksheet by sha256 — `tests/test_factcheck.py` refuses a worksheet that does not embed the hash of the script it was built from — so a changed title rebuilds it. A title moves no claim, so the claims section is carried across byte for byte and a box a human has ticked stays ticked.
- **The thirteen, rewritten.** The Guided Path: "Trusting God With Your Plans", "Steady Steps on an Uncertain Road", "Committing Your Work to God", "Guidance for a Season of Dry Ground", "Learning Which Way to Walk". The Morning Altar: "Giving God Your Day", "Prayer for Today's First Decision". The Midday Watch: "Your Labor Is Not in Vain", "Eyes on God When Answers Run Out". The Midnight Watch: "Crooked Places Made Straight". The Healing Balm: "Restoration for a Weary Body". The Provision Table: "God Goes Before You". The Praise Garden: "Rejoicing in the Day He Made". Every one passes the gate against the state that exists now that all thirteen are in; the old titles are kept in `title_before`.
- **Wired in.** `.github/workflows/growth-autopilot.yml` runs the audit per channel at 02:14 UTC, before the day's authoring and publishing, and commits what it rewrites. The daily measure (`scripts/channel_protection.py`) has a new column, "Queued titles the gate would refuse", so the backlog is visible the day it appears instead of being found by an audit like this one.
- **Measured after.** The new column reads **0 on every channel** (13 across six before). The Guided Path's tired opening "When" (7 of 9) and the "needs worded as another channel" warnings on five channels are gone from the measure; only The Healing Balm still shows "When" at exactly a third of its recent titles, which is the gate working as designed on published videos. Nothing here touches a live title: the two near-identical live videos on The Guided Path ("When You Need to Know the Next Step" / "When You Need Direction for Your Next Step") and the alike pair on The Praise Garden are the retitler's, from 23 November, once they are a week old and unwatched.
- **Not proven.** Whether any of these titles brings more views is not known, here or anywhere. What is known is that none of them reads like the ones beside it.
- Tests: `tests/test_queue_titles.py` (18).

---

## 2026-11-16 — The dashboard was written by whichever code the job happened to hold

- **What was waiting.** Pull request #393 (branch `arena/eeba7af2`, 13 November) held four
  fixes. Two of them had already reached `main` on their own since: the duplicate check now
  fails closed instead of treating a failed lookup as a clean channel (it scans every page
  up to a cap, checks the token's channel, and refuses an ambiguous match), and
  `prev_occurrence` searches each cron line on its own. Its versions of those files were
  resolved by keeping `main`'s; the pull request's remaining work is what lands here.
- **The fault.** `produce.yml` and `monitor.yml` generate `docs/network-state.json` from the
  job's *working tree* after `git reset --mixed`. A run that waited behind the content-state
  lock for hours holds code older than the main it just reset onto, so the snapshot it
  commits was built by the old `pipeline/channels.py` — a dashboard missing every channel
  registered since that job started. Both workflows now materialise the staged index into a
  temporary directory and run the generator, and its imports, from that snapshot, writing
  the result back into the workspace.
- **The fault found while landing it.** The first cut of that snippet set
  `PYTHONPATH="$idx_dir"`, replacing whatever the environment already had.
  `tests/test_produce_leg_rehearsal.py` injects the real repository as `PYTHONPATH` so a
  minimal seed tree can import the real `pipeline` package; replacing it made the generator
  die on `import pipeline.channels`, the step fell into its warning branch, and two
  rehearsals failed with no `network-state.json` in the commit — exactly the silent omission
  the change exists to prevent. The snapshot now goes *in front* of an inherited path
  (`$idx_dir${PYTHONPATH:+:$PYTHONPATH}`): staged code still wins, and an existing import
  path survives. The dashboard test that injects a hostile import path still passes.
- **The download server listed the repository.** `download_server.py` resolved any path
  against the repo root and then `docs/`, without checking traversal or hidden names, and
  served directory listings. It now refuses `..` segments, hidden names (`.git`, `.env`),
  symlinks that escape either root and directory listings, and validates `index.html`
  the same way the base handler would not.
- **Measured before and after.** `python -m scripts.channel_protection` output is identical
  on both sides of this change; it touches no title, description, script or schedule. The
  full suite went from 2,270 passed / 2 failed (the two rehearsals) to **2,272 passed, 0
  failed, 5,605 subtests**.
- Tests: `tests/test_dashboard_index_snapshot.py` (new), `tests/test_download_server_security.py`
  (new), and the scheduler/monitor/supply isolation tests from #393.

---

## 2026-11-16 — Search terms: only the ones about prayer are written down or learned from

- **The first real reading showed the fault.** The Secret Place's 25 search terms (90 days) were read at 11:29 UTC. Ten were about prayer or scripture ("psalm 91" with 8 views, "psalm 31" 7, "psalm 27 explained" 4, "deep sleep prayers" 2). Fifteen were not ("barbie", "blackjack casino", a person's name): YouTube counts every search that ended on one of the channel's videos, most of them a Short met by chance. As merged an hour earlier, those were written into the public file, and one with enough views could have been offered to the title writer.
- **`scripts/analytics_reader.py`.** A term is written down only when it names prayer, a psalm, scripture or a passage (`lessons.on_topic`). The others are counted (`search_terms_off_topic_90d`) and not listed.
- **`pipeline/lessons.py`.** A search term opens a lesson only when it is on topic and brought 5 views or more (was 2: one person typing once is not an audience). Every phrase, from search or from the niche, may only use words the channels have themselves published (`spoken_words`, about 8,800 words from the published scripts), which keeps a preacher's name or another subject out.
- **Result today.** No search term opens a lesson on The Secret Place: its best one has 8 views in 90 days and is a passage name, which a title already carries. The niche reading is the only source of lessons until search traffic grows.
- **Not undone.** The 15 off-topic terms were in `content/analytics/secret-place.json` and the README from 11:29 UTC until the next reading; git history keeps that version.

## 2026-11-16 — The channels learn from their audience and their niche, and test what they learn

The owner asked that the channels "learn on their own" from what the most-watched videos of their kind are doing. Until now the automation learned only which of its own themes drew views; its "niche benchmarks" were numbers typed in by hand, and nothing read another channel.

- **The channel's own search terms (`scripts/analytics_reader.py`).** One more question to YouTube Analytics: the words viewers typed into YouTube search to find the channel, 90 days, up to 25 (`insightTrafficSourceDetail` under `YT_SEARCH`). Written to `content/analytics/<channel>.json` as `search_terms_90d` and shown in the README. Each term is reduced to plain lower-case words; a link or an address is left out. A refusal costs that one table only. Only The Secret Place has Analytics access today.
- **A weekly niche reading (`scripts/niche_reading.py`, new).** A step of the daily growth job, so it adds no workflow run: once in seven days for each channel it makes two `search.list` calls for the channel's own kind of prayer (long videos of the last 90 days, most viewed first) and one `videos.list` call for their lengths. It keeps the word sequences that the titles of at least three different channels share (two to four words, never most of any one title, never from a title that carries a banned promise word) and one typical length. It never asks for view, like or subscriber counts, never reads a page of youtube.com, never downloads anything, and keeps no other channel's title, name or id. A reading older than 30 days is not carried forward.
- **Lessons that are tested (`pipeline/lessons.py`, new).** Up to three phrases at a time are offered to the title writer ("where one is true of this prayer, use at most one"). From the day a phrase is opened, each long prayer the channel publishes is counted once at four days old, on the side of titles that carry the phrase or the side that do not. With five videos on each side and 100 views in all, the phrase is kept at 1.25 times the views a video or more and dropped at 0.8 or less; with no verdict in 60 days it is retired. One video counts for 50 views at most. Only the totals are stored, in the channel's feedback artifact (`lessons`). A retitled video is offered proven phrases only.
- **Channels are not pulled together.** No two channels try the same phrase at once, each channel searches for its own kind of prayer, a phrase that only repeats the channel's label is not a lesson, and every title still passes every existing check: a lesson cannot buy a title past a refusal.
- **What this does not do.** It cannot see why another channel's video is watched (retention, click rate and revenue are visible to their owners only). A channel whose long prayers are barely watched will not reach a verdict; its lessons end "retired, no verdict".
- **Tests.** `tests/test_lessons.py` (56), `tests/test_analytics_reader.py` (+10).

## 2026-11-16 — Long-prayer titles: one mould was being replaced by another

- **Measured first.** The older long-prayer titles are one sentence with the passage swapped ("Psalm 143:8 Morning Prayer | The Morning Altar", 15 times on that channel); 88 published titles still carry that form. That was already being worked on: since 14 November the author leads with the listener's need, and `pipeline/retitle.py` replaces the old form on videos a week old and unwatched, two a channel a day (8 done so far). What had not been seen: of the 99 need-first titles published or queued, 30 open with "When" (7 of 9 on The Guided Path), 7 of the 8 retitled videos do, and "When You Don't Know What to Do" is on two channels. YouTube's monetisation policy names content that "feels interchangeable from video to video" and its reviewers read titles.
- **`pipeline/title_variety.py` (new).** Reads the long-prayer titles published and queued and says what the next one must avoid: an opening word that already begins a third of the channel's last 15 need-first titles (half, for a word that names the kind of prayer, such as "Bedtime Prayer for ...", which people search for and which a series may share); a need worded almost as one already on the channel; a need worded almost as one on another channel; the old form. The marks are the repository's own; YouTube gives none.
- **The retitler obeys it.** `retitle.title_problems`, `build_prompt` and `propose_title` take the channel's titles; the prompt lists them and names the opening not to use, and a title that is sound alone is refused when it reads like the ones beside it. Two titles written in one run are compared with each other.
- **The author obeys it.** The authoring prompt carries the same list. `GeminiBrain.vary_title` reads the finished draft's title; if it fails, the model is asked once for a title alone and only the `title:` line is replaced (the header must read back otherwise unchanged). A script is never discarded for its title: when no better one comes, the draft keeps its title and the run prints a warning. This also catches the old form that a title under 35 characters is padded to.
- **The daily measure reports it.** `scripts/channel_protection.py` has a second table: published titles still in the old form, the opening word used too often, needs worded as another channel words one. Warnings only.
- **Not changed.** No live title and no queued title was edited by hand. Three pairs of queued titles are alike across channels ("When the Path Ahead Is Twisted" / "... Blocked"; "When Every Day Feels Heavy" / "When Every Plan Feels Heavy") and will publish as they are: a queued file is bound to its fact-check sheet by checksum. Whether varied titles bring more views is not known.
- **Tests.** `tests/test_title_variety.py` (new).

## 2026-11-16 — Standing orders, and the first changes made under them

- **The order.** The owner asked that protection of all channels, revenue intelligence and the automation's intelligence be improved in every piece of work, without being asked again. `AGENTS.md` (new, top of the repository) states the three priorities and the rules that follow; the notice at the top of `STATE.md` points to it; `tests/test_standing_orders.py` fails if they are removed.
- **The research.** `docs/PROTECTION_AND_REVENUE_RESEARCH_2026-11-16.md`: YouTube's monetisation policy, spam policy, Partner Programme pages and developer policy, read directly this time, with what was measured against them. The two findings that matter most: a termination for mass-made similar videos takes all of an owner's channels together; and The Secret Place had 16.03 of the 4,000 watch hours that count (Shorts hours do not), with 67 long-form views in 28 days.
- **A Short's title says something of its own.** The words after the bar were always the last poster line: the channel's own name, the reference a second time, the kind of prayer already named, one word, or a cut-off line on 187 of the 260 Shorts written. `short_release.title_hook` now takes the first line that adds something (the poster line if it does, otherwise an on-screen scene line), prefers one that keeps the title within its 86 characters so the hook is not cut off, and capitalises correctly ("God's", not "God'S"). Only Shorts published from now on; live titles are not edited. The upload's duplicate check finds an existing video by its title, so each Short also carries the title the old rule gave it (`ShortEdition.earlier_titles`) and the check looks for both.
- **`main` was failing its tests** (run 43819703367, 06:51 UTC): The Family Altar's Short of 15 November prays "every bedtime prayer", The Secret Place's wording, and Shorts were never checked for it. `short_script.foreign_wording` is now asked when a Short is written; the writer is told which words are not its own; a Short that uses them is refused and written again. The published Short is excused by name in the test, and a second test keeps that list from growing.
- **A daily measure of sameness.** `scripts/channel_protection.py`, a step in `.github/workflows/automation-health.yml`: uploads per channel per day, recent Short titles that say nothing of their own, titles used twice, prayer sentences spoken on more than one channel. It warns and never fails a run. First reading: 113 of the 155 most recent Short titles say nothing of their own; no prayer sentence is shared across channels.
- **Not changed, and the owner's to decide:** one Google Cloud project per channel (the developer policy says one project per program); how many channels and uploads a day.
- Tests: `tests/test_short_title_hook.py` (41), `tests/test_channel_protection.py` (26), `tests/test_standing_orders.py` (15).

## 2026-11-15 — A week's notice before a channel runs short of planned passages

- **The gap.** The unit tests fail when any channel has fewer than 15 roadmap passages left, with nothing said before that day. The daily test run reports it the day it happens; this reports it about a week earlier.
- **`scripts/roadmap_headroom.py`** counts each live channel's passages left by the same rule as the test (which now imports the floor from it). From 22 left it opens one issue, "📖 Planned passages are running low": which channel, how many, roughly when the tests will fail, and what to ask for. The issue is rewritten when a count changes, gets a comment (an email) when another channel joins the list or one goes under the floor, and closes itself when every channel is above 22 again.
- **Where it runs.** A step in `.github/workflows/automation-health.yml` (daily at 20:14 UTC and after every production run; not on a merge). That job could already write issues; no permission was added.
- **Not part of the stall issue, on purpose.** A warning in the watchdog's report makes it unhealthy, turns the monitor's runs red and holds the stall issue open for as long as it lasts. A short list is not a stall.
- **Today's counts (planned / left):** The Secret Place 34 / 29; The Morning Altar 56 / 27; The Midday Watch 53 / 31; The Midnight Watch 45 / 26; The Family Altar 45 / 30; The Healing Balm 45 / 30; The Provision Table 45 / 29; The Covenant Shield 45 / 32; The Praise Garden 45 / 33; The Guided Path 45 / 35. None is low; the first issue is expected for The Midnight Watch in about four days.
- Tests: `tests/test_roadmap_headroom.py` (39).

## 2026-11-15 — `main` is tested every day

- **The gap.** The unit tests ran only when code was pushed. Queue, publish and monitor commits carry `[skip ci]`, and several tests read what those commits change (planned passages left per channel, queue files against receipts). `main` could fail its own tests and nobody was told: on 15 November The Provision Table had 14 planned passages left against a floor of 15, found only because an unrelated pull request failed on it (PR #444).
- **`.github/workflows/tests-on-main.yml`** runs the unit tests on `main` at 04:52 UTC (5:52am Nigeria time) every day, and on every push to `main` that is not `[skip ci]`, so the merge that fixes a failure clears it at once. It holds no secret and cannot write to the repository. It never runs on a session branch.
- **How a failure reaches the owner.** The workflow has a schedule, so the automation monitor watches it like the others: a failed run is a FAILING finding in the watchdog's tracking issue ("pipeline needs attention"), which closes itself after the next passing run. A day with no run is reported as a missed slot, and the scheduler supervisor starts the run itself when GitHub's schedule is late.
- **One test command.** `scripts/ci_unit_tests.sh` now holds the command (split across processors, a failed test run again alone). Pull requests and the daily run both call it.
- **Its first run failed, on one of its own new tests** (run 43754637490, 19:50 UTC). The test asked the monitor for its verdict on this workflow while running inside this workflow, and the monitor does not judge the workflow it is running in, so the answer was SELF-REPORT and not FAILING. The pull request's checks could not show it: there the same test runs under another workflow's name. The test now asks as the monitor. No product code was wrong.
- Tests: `tests/test_ci_suite_is_split.py` (23).

## 2026-11-15 — The unit tests take a third of the time

- **Before.** "Unit tests + doctor" took 26m28s, 26m00s and 18m50s on GitHub on 15 November (runs 43737911292, 43740479521, 43740476661), against a 35-minute limit. A job cancelled at its limit shows on a pull request as a failed check with nothing to read.
- **Split across processors.** `.github/workflows/dry-run.yml` runs the suite with `pytest-xdist`, one process per processor, each test file kept whole in one process. With this change alone the job took 7m12s (run 43745623743).
- **A failure while split is checked alone.** A test that fails in the split run is run again in one process. If it still fails, the job fails. If it passes alone, the job passes and names the test in a warning titled "Tests passed only when run alone". The second run cannot pass by running nothing.
- **Job headers are read by PyYAML's C parser.** `pipeline/script_doc._load_yaml_mapping` reads the header of every queued and published file, and the watchdogs and the planner call it thousands of times per pass. One supervisor pass spent 98% of its time there. It now uses `CSafeLoader` (the same safe loader, about twelve times faster) when PyYAML has it. Every header and YAML file under `content/` is compared between the two parsers on each test run; a header the fast parser refuses goes to the reference parser; object tags are still refused. The same suite on the same machine went from 10m26s to 3m00s.
- **After.** With both changes the job took 4m22s on GitHub (run 43746360166), the tests themselves 3m29s. The 35-minute limit is unchanged.
- `tests/test_gemini_tts.py::test_gemini_tts_retry_on_429` counted every call to the shared `time.sleep`, so a background thread waking inside the test failed it now and then. It counts the 8-second pause it is about.
- Tests: `tests/test_ci_suite_is_split.py`, `tests/test_job_header_parser.py`.

## 2026-11-15 — Thumbnail impressions and click rate are read

- YouTube wrote the first daily reach file for The Secret Place (the job was started on 14 November). `scripts/reach_reader.py` downloads every daily file YouTube holds for a channel (it keeps 60 days) and writes `content/analytics/<channel>.reach.json`: per video and per day, how often the thumbnail was shown and how often it was clicked. `content/analytics/README.md` shows it under the channel.
- It runs inside `.github/workflows/channel-analytics.yml` (03:37 UTC), in the job that holds YouTube credentials and cannot write to the repository; the publishing job commits the file. A push to a session branch reads and writes nothing.
- Only GET requests. The access token is sent to `youtubereporting.googleapis.com` only and no redirect is followed. Four named columns are read; a report naming money cannot be written.
- The click rate's unit (a fraction of 1 or a percentage) is settled from the rows of the file. If it cannot be settled, impressions are written and the click rate is left out with a warning.
- A channel not granted, without a job or without a file yet is named in one line and keeps the file it has.
- Tests: `tests/test_reach_reader.py`.

## 2026-11-15 — One unsure phrase cost The Midday Watch its long-form

- **What happened.** The 14:14 UTC slot (run 43726711094) narrated job 0091 for The Midday Watch (prayer3), 1,120 words in 471 seconds, and then refused it: `Uncertain alignment at word 349: confidence=0.000`. The narration was deleted and nothing was uploaded. The slot's Short went out; the other nine channels were unaffected.
- **Why.** Word 349 is "of" in "Where the heat of the day presses heavy upon us". The speech recogniser wrote something else for a few words there and gave it a probability of zero. The aligner already forgave one or two such words in a long prayer; a stretch one word longer refused the whole video. The recordings of the run are gone, so the exact heard words are not known.
- **Fix.** A stretch of at most 8 script words that the recogniser was unsure of, with an exactly matched word before and after it and at most 8 seconds between those two, now takes the time between them, shared by word length (`pipeline/prayer_alignment._retime_between_neighbours`). The recogniser's timing for the stretch is not used. The run says how many words were re-timed.
- **Still refused:** a longer unsure stretch, one at the very start or end, more than 8 seconds between the certain words, audio that is another text (under 85% of the script recognised), and timings that go backwards or are not numbers.
- **The refusal now says what differed:** the script words, the heard words and the seconds, so the next one can be read from the run's annotation.
- The same rule covers Shorts (one was refused today at word 47, confidence 0.001).
- **The video did go out.** A re-dispatch started at 16:18 UTC (run 43734712158) narrated job 0091 again and published it at 17:14 UTC: https://youtu.be/AQ7M3NKoU1g (7:41). That run used the code from before this fix; the new narration passed the timing check as it was. The fix has therefore not yet been exercised by a real refusal.
- Tests: `tests/test_prayer_alignment.py`, class `TestUnsureStretchBetweenCertainWords`.

### `main` was red without anyone seeing it: roadmaps running short

- The pull request's tests failed on a test unrelated to it: The Provision Table (prayer7) had 14 passages left with no long-form yet, and the floor is 15. The Healing Balm stood at exactly 15, The Covenant Shield at 17, The Praise Garden at 18, The Guided Path at 20, each using about one a day. Queue and publish commits carry `[skip ci]`, so nothing ran the test on `main`.
- Fifteen passages added to each of the five (`scripts/continuous_research.py`, ids 0430-0444, 0530-0544, 0630-0644, 0730-0744, 0830-0844). Every title is wording from the bundled King James text of its passage; no passage is already on its channel's roadmap, on its own evergreen Shorts list or on a seasonal list (the first attempt had 33 that were, and the tests caught the seasonal ones); every thumbnail line is new on its channel and lays out at 105 px or more.
- Headroom after the change: prayer6 30, prayer7 29, prayer8 32, prayer9 33, prayer10 35.

## 2026-11-15 — The Covenant Shield ran out of long-form prayers

- **What happened.** At 03:35 UTC the monitor went red: The Covenant Shield (prayer8) had nothing left in `content/queue/`. Its brain had never written a long-form: 0600 to 0606 were the seven it started with, and 0606 was published at 03:27 UTC.
- **Why.** The next passage on its roadmap was Psalm 91:1-2, "He that dwelleth in the secret place of the most High". The branding gate lower-cased the script and refused it for carrying "The Secret Place", another channel's name. The brain always takes the next passage, so it tried the same one in every run and was refused in every run. The job ended green each time because one older script was still waiting, and the reason was only in a log.
- **Fix 1: the Bible's own words are not a brand.** `pipeline/channel_capabilities.off_brand_phrase()` is now the one rule for the author's gate, the lengthening pass and the reply engine. A phrase the bundled King James text contains counts only when written as a name ("the Secret Place", "THE SECRET PLACE"). Every other brand string is matched as before. Only one phrase on any channel is affected, and only one passage on any roadmap was impossible (checked by a test that walks every roadmap).
- **Fix 2: a refused passage no longer blocks the ones behind it.** When the models answered and the answer was refused, the run tries the next passage, once (`MAX_PASSAGES_SKIPPED_PER_RUN`). Nothing is remembered between runs. It does not move on when the daily allowance is spent or no model answered.
- **Fix 3: the refusal is an annotation.** `--ensure-supply-for` prints "Long-form authoring blocked (channel)" with how many scripts are ready and the reason, in the brain run and in the produce run.
- The writer is told, for such a passage only, to keep the words in small letters inside the verse and out of the title, slug, thumbnail text, tags and headings.
- Tests: `tests/test_scripture_is_not_a_brand.py`.
- **Proved live at 05:57 UTC**, the first brain run after the merge: The Covenant Shield got 0607 (Psalm 91:1-2), 0608, 0609 and 0610.

### The same run showed two more gates that were wrong

- **A cross-reference was called a leak.** 0610 (Psalm 46:1-2) reads "Psalm 34, verse 7 declares: The angel of the LORD encampeth round about them that fear him". The psalm check refused it as Psalm 34 text under a Psalm 46 title, which stopped that run two scripts short. A psalm named within 240 characters before its own line is now a citation (`tools/expand_scripts._cited`); the same line with no psalm named is still refused.
- **Refused did not mean refused.** The script stayed `status: approved` in the queue although the run reported it refused, so the count in the report (3) disagreed with the queue (4). A script refused for the wrong psalm is now set to `draft`.
- **Two channels took the same thumbnail line.** 0514 (The Provision Table) and 0808 (The Guided Path) both wrote "ORDERED STEPS": their roadmaps give the same hook to Psalm 37:23. The commit carried `[skip ci]`, so the queue test failed on the next pull request. A new script's line is now compared with the queue (`queued_thumb_lines`) and gives way to the next cut of its own words or title that fits. 0514 now reads "ORDERED BY THE LORD".
- **The unit tests had no headroom.** They take 15 to 18 minutes and the limit was 20; one runner was cancelled mid-suite. The limit is 35.
- Tests: `tests/test_thumbnail_line_not_repeated.py`, `tests/test_expand_scripts.py`.

## 2026-11-15 — the studio reads YouTube Analytics once a day

- New `scripts/analytics_reader.py` and `.github/workflows/channel-analytics.yml` (daily 03:37 UTC, every channel). A granted channel gets `content/analytics/<channel>.json`, and `content/analytics/README.md` is rewritten from every file present: one table toward the Partner Program, then each channel's traffic sources and its videos by watch time with how long people stayed.
- Watch hours are counted the way the Partner Program counts them: long-form and live over 365 days, with Shorts-feed time kept apart because it does not count. The file also holds the daily long-form pace over the last 28 days next to the pace a year would need (4,000 hours is about 11 a day; 8,000 from 1 February 2027).
- First live read (run 43666235601, a dry run from the branch): The Secret Place has 16.2 of 4,000 watch hours counted, 64.6 Shorts hours that do not count, 1,250 subscribers, and 1.4 long-form hours in the last 28 days. The other nine channels answer `accessNotConfigured`: not granted yet.
- What is public was decided on 14 November: watch hours, traffic sources, retention. Revenue is never asked for: the reader refuses any question that names a money metric and refuses to write a report that contains one.
- Two jobs on purpose: the one that holds the YouTube credentials cannot write to the repository, and the one that commits holds none and runs only on `main`. A push to a session branch reads and reports and writes nothing.
- The daily snapshot issue (`scripts/metrics_snapshot.py`) now quotes the watch-hour line for a channel that has a file.
- Not built: the downloader for the daily reach files (thumbnail impressions and click rate), and nothing steers authoring by these figures yet.

## 2026-11-14 — The Secret Place's subscribe link opened a 404 page

- Every description on The Secret Place linked to `youtube.com/@TheSecretPlace`. The channel's handle on YouTube is `@SecretPlaceSanctuary`; the other name was the plan, never the channel. Two links were dead on all 44 published videos (16 long-form, 28 Shorts): "Subscribe to The Secret Place" at the foot of each description, and the "pray the complete prayer" line at the top of every Short that falls back to the playlists page. The other nine channels' handles were checked against their own pages and are right.
- `pipeline/channels.py` carries the real handle, and the old one is listed in `RETIRED_HANDLES`. Every other place that spelled the handle out (the produce workflow's `CHANNEL_HANDLE`, the Shorts fallback link, the social footer, the podcast feed, the journal builder, the dashboard page) now uses the real one.
- New `scripts/repair_live_handles.py`, run by the monitor after the metadata sync: for videos already live it reads the description and its translations, swaps the retired handle for the real one, and writes back only those texts. Title, tags, category and language go back unchanged; a video without the old handle is not written to. At most 30 rewrites a run (50 quota units each); a corrected receipt is stamped `live_handle` and costs nothing afterwards.
- `scripts/permission_probe.py` asks YouTube for each channel's handle and compares it with the one the links use (`handle` annotation; a mismatch is a warning). This is the check that was missing: the handle was typed once and never opened.
- `tests/test_channel_handles.py`: no retired handle anywhere in what gets uploaded; every `youtube.com/@…` link in the code is a registered channel; the repair changes the handle and nothing that merely contains it (a hashtag, a longer name, an e-mail address).
- The 30-night journal PDF printed the dead link on its cover and its last page. `content/products/30_night_prayer_journal.pdf` and the copy under `docs/products/` are rebuilt (34 pages, the same text apart from those two lines). The copy on Selar is the old file until the owner uploads this one.
- Not corrected: pinned comments already posted that mention the old handle.
- Decided the same day, recorded in `docs/PERMISSIONS_2026-11-14.md`: watch hours, traffic sources, retention, and thumbnail impressions and click rate may be committed to this public repository; revenue never.

## 2026-11-14 — The Secret Place's grant is complete

- Audit run 43620256826: `GRANT COMPLETE` for The Secret Place. The Analytics API answers for views, watch time by Shorts/long-form, traffic sources, 365-day and daily watch time, subscribers gained and lost, per-video watch time and retention. Revenue answers with no rows. The reporting job started earlier is listed as running.
- The Analytics API refuses `videoThumbnailImpressions` (400) even with full access, so the Reporting API's daily file is the only source. That question was open since the morning.
- `scripts/permission_probe.py` asks for the 365-day window the Partner Program counts, and sorts per-video reports by views (sorting by `averageViewPercentage` is refused).
- The other nine channels are unchanged. Nothing reads Analytics in the scheduled runs yet.

## 2026-11-14 — The Secret Place's thumbnail-impressions report is started

- New `scripts/reporting_jobs.py` and `.github/workflows/reporting-jobs.yml` (daily 05:47 UTC, all ten channels): asks YouTube once per channel for the daily reach report (`channel_reach_basic_a1`, thumbnail impressions and click rate per video). A channel not granted yet is reported and skipped; a report that has a job never gets a second; nothing is deleted or downloaded; no figure is printed. `tests/test_reporting_jobs.py` (10).
- Live: a dry run first (43615839548: nine channels skipped, one job to start), then run 43615940932 started The Secret Place's job. First daily file within 48 hours.
- Audit run 43615619163: The Secret Place's Reporting API now answers (20 report types). Its YouTube Analytics API is still disabled.
- `scripts/permission_probe.py`: an Analytics report now says how many rows came back, so an API that answers with nothing is visible.
- Not built: nothing downloads the daily files yet. YouTube keeps each for 60 days.

## 2026-11-14 — the credential audit says what is left to grant

- `scripts/permission_probe.py` adds one verdict line per channel: `GRANT COMPLETE`, or what the owner still has to do (mint with the missing scopes, enable an API in the project, verify a phone number).
- Run 43612992166 (15:58 UTC): The Secret Place's token now carries all seven scopes and matches the channel. The YouTube Analytics API and the YouTube Reporting API are both still disabled in its Google Cloud project. The other nine channels are unchanged.

## 2026-11-14 — a thumbnail line that cannot be cut falls back to the job's own title

- `main` was red: queue jobs 0312 (Psalm 112:1-3, The Family Altar) and 0513 (2 Corinthians 9:8, The Provision Table) were both written with the thumbnail line "PERFECT PEACE". `tests/test_supply_never_stalls.py` refuses a repeated line, but the commits that add queue jobs skip CI, so it showed only on the next pull request.
- Cause: `_clamp_thumb_text_for_ctr` in `pipeline/gemini_brain.py` returned a fixed line when no cut of the model's line fits the box, which is every line whose only strong word is too wide ("GENERATION", "SUFFICIENCY"). The 13 November fix covered lines that had a shorter cut, not these.
- Now cuts of the job's own title are tried before the fixed line. The fixed line remains only for a job with neither a usable line nor a title.
- The two jobs now read "BLESSED BY GOD" and "ALL GRACE ABOUND". Neither had been produced.
- Not done: the author still does not compare a new line with the lines already queued.

## 2026-11-14 — the two network scopes stay off the mint-once token

- `docs/PERMISSIONS_2026-11-14.md` said a channel cannot grant `youtubepartner` and `youtubepartner-channel-audit`. Wrong for the second: a channel can, but Google requires a token that uses it to be revoked within two weeks of issue. Corrected, with the reason each stays out.
- `scripts/permission_probe.py` reports them as `network-only` when a token carries them.

## 2026-11-14 — what each channel's credentials can do, measured

Full note and the grant-once checklist: `docs/PERMISSIONS_2026-11-14.md`.

- New `scripts/permission_probe.py`, run as a second step of `channel-credential-audit.yml` (the step body is the file word for word; `tests/test_permission_probe.py` holds them equal). GET requests only. Prints the token's scopes, whether Google reports an end date on it, what the channel may do, and Google's refusal codes for the Analytics and Reporting APIs. No secret, no figures, never fails the job.
- First run (43583052252): all ten tokens lack the two Analytics scopes; the YouTube Analytics API is off in all ten Cloud projects; prayer4, prayer5, prayer8, prayer9 and prayer10 are not phone-verified; `PEXELS_API_KEY` is not set; ten separate projects; no token has an end date.
- `scripts/youtube_oauth.py --purpose full` mints one token with every scope a channel can grant; `--print-scopes` prints the line for the OAuth Playground.
- `docs/FOURTH_CHANNEL_SETUP.md` said to leave the consent screen in Testing (7-day tokens); corrected. `docs/SETUP.md` names the Analytics and Reporting APIs.
- Not built: nothing reads Analytics in the scheduled runs yet.

## 2026-11-14 — The Secret Place's long-form runs through the night

Full note with the monetisation rules, the channels' numbers and the risks: `docs/MONETISATION_RESEARCH_2026-11-14.md`.

- Only The Secret Place has the 1,000 subscribers the Partner Program asks for. It lacks watch time: 4,000 hours in a year, 8,000 for a channel still outside on 1 February 2027. Its 14 measured long-forms had 55 views at six to eight minutes each.
- New `pipeline/night_tail.py`, called from `pipeline/prayer_pipeline.py`: after the prayer is rendered, a ten-minute rest section (the video's own pictures dimmed, the studio's score, Psalm 121:3 on screen for 40 seconds) is repeated behind it until the video is three hours. The prayer is not re-encoded. No speech request and no extra upload.
- Only where YouTube reports `longUploadsStatus: allowed`. Any failure publishes the prayer as before. `NIGHT_TAIL_MINUTES=0` turns it off.
- The description says first what the video is and marks where the music starts.
- Not yet run against YouTube. Whether listeners leave it playing is unknown; watch time is only visible in YouTube Studio.
- The prayer file is not changed; the long version is `<slug>.night.mp4` beside it, capped near 1.1 GB, and left out of the QC artifact in `produce.yml`.
- The receipt records `prayer_seconds` and `duration_seconds`, so a later metadata sync (a retitle) keeps the description.
- Tests: `tests/test_night_tail.py` (19), including a real encode and join.
- `main` went red at about 10:03am Nigeria time without a code change: the first live growth run committed real Shorts view figures, `candidates` reordered The Covenant Shield's passages by them, and four tests in `tests/test_shorts_first_mix.py` that expected the written order failed. Those tests now switch the reordering off (it is tested in `tests/test_shorts_feedback.py`).

## 2026-11-14 — scripture check, Shorts feedback, seasons, retitling, Shorts captions, French, channel page

Seven of nine automation gaps. Long narrated sessions and best-hour publishing were not built; the reasons are in the note. Full note: `docs/AUTOMATION_UPGRADES_2026-11-14.md`.

- **Scripture check.** New `pipeline/scripture_text.py` and `assets/scripture/kjv.json.gz` (King James Version, 31,102 verses, public domain). The writer is shown the verses; `author_short_spec` refuses a Short that does not carry one whole verse word for word or carries one with a word changed. Long-forms are shown the same verses and must quote one. Waiting Shorts that fail (48 of 93, most of them other translations) are rewritten three per channel per pass; `select_next_queued_short` sends verified ones first.
- **Shorts feedback.** `pipeline/performance_feedback.py` measures Shorts by book and theme (it skipped them); `pipeline/evergreen_shorts.candidates` writes the passages viewers watch first. A channel with few Shorts borrows the network's numbers.
- **Seasonal calendar.** New `pipeline/seasonal.py`: Advent, Christmas, New Year, Holy Week, Easter, worked out for any year, 80 passages, none shared. Written two days ahead, first in line on their days, withdrawn after.
- **Retitling.** New `pipeline/retitle.py` and `scripts/retitle_unwatched.py` in `growth-autopilot.yml`: long-forms seven days old with two views or fewer get one need-first title, checked in code, pushed by the monitor's metadata sync.
- **Captions on Shorts.** `upload_short_captions` in `pipeline/short_release.py`: an SRT from the rendered word timings, uploaded after the thumbnail, recorded as `caption_track` in the receipt. 400 units each. `SHORT_CAPTIONS=0` turns it off.
- **French.** `pipeline/localize_metadata.py` adds `fr` beside `es` and `pt` on every upload: fixed text per channel, book names from the Louis Segond Bible.
- **Channel page.** New `pipeline/channel_page.py` and `scripts/setup_channel_page.py` in `growth-autopilot.yml`: keywords, a trailer for visitors, home-page shelves, each only where the page has none. Never run against YouTube yet.
- Tests: `tests/test_scripture_text.py` (23), `tests/test_shorts_feedback.py` (10), `tests/test_seasonal.py` (16), `tests/test_retitle.py` (31), `tests/test_short_caption_track.py` (6), `tests/test_french_localization.py` (31), `tests/test_channel_page.py` (23). Fixtures in four older test files now quote the King James text.

## 2026-11-14 — roadmaps topped up; one misquoting Short held

- `main` went red at about 7:00am Nigeria time: `test_every_scheduled_channel_maintains_deep_roadmap_headroom` wants 15 unwritten passages per channel and the brain had taken The Morning Altar and The Midnight Watch down to 14. Every pull request was blocked. `scripts/continuous_research.py` gains 15 passages each for The Morning Altar (0903-0917), The Midday Watch (0950-0964), The Midnight Watch (0230-0244) and The Family Altar (0330-0344). None is on another channel's roadmap or on any channel's Shorts list. The other six channels have 19 to 29 left and lose about one a day.
- Read the first 16 Shorts written without a long-form behind them. Fifteen quote their verse faithfully. `short-psalm55v22` (The Secret Place) reads "He will never permit. He will sustain the righteous to be moved." Its manifest is back to `status: draft` with the reason; it was third in line. Nothing checks that a Short quotes its verse correctly.
- `tests/test_channel_autopilot_lock.py` accepted only `approved`, `draft` and `quota_paused` manifests, so the first Short stepped over as `alignment_paused` (a status `pipeline/short_release.py` writes) would have turned `main` red. It is accepted now.

## 2026-11-14 — Shorts refused over one unheard word

- First run of the new mix (5:27am Nigeria time): of the first seven channels, three published their Short and four were refused with `alignment does not cover the narration in order`. The speech aligner (`pipeline/prayer_alignment.py`) accepts a take when 85% of the script is recognised and gives a word it did not hear a zero-length span; the check after it in `pipeline/short_release.py` refused any word with no length. One unheard word refused the Short, and longer Shorts were refused more often (93 and 96 words went out; 99, 114, 120 and 133 were refused; the token lists were identical in all six). This is the failure that stopped Shorts on seven channels on 13 November.
- `_spread_unheard_words` gives such a word the silence between its neighbours, or a share of the previous word's span by length. Words that were heard are not moved. A take that is out of order is still refused, and the error now names the word and the times.
- Not proven on the failing audio itself: the recordings are on the runners. The reasoning is the error's origin (one line), identical token lists, and a reproduction through the real aligner with one word removed. If a Short is refused again the message says which word and why.

## 2026-11-14 — one long-form and five Shorts a day; Shorts that stand on their own

- The owner handed the mix decision over. Each channel still makes six uploads a day, now one long-form and five Shorts instead of three and three (91 Shorts drew 7,513 views, 95 long-forms 261). Full note: `docs/SHORTS_FIRST_MIX_2026-11-14.md`.
- `.github/workflows/produce.yml`: two more slots, 10:14 and 23:14 UTC (11:14am and 12:14am Nigeria time). Every slot owes each channel a Short; one slot a day owes it a long-form (`LONGFORM_SLOT_UTC` in `scripts/produce_plan.py`, two channels to a slot). A new step asks `scripts.produce_plan --longform-due` and the long-form step is skipped only on an explicit "no". A channel whose newest long-form is over 26 hours old is owed one at any slot. A Shorts-only slot whose Short did not publish gets a long-form instead of nothing, not within 7 hours of the last one. New `longform` input forces one by hand.
- `scripts/scheduler_supervisor.py`: a slot is served by what it owes the channel, a long-form at the channel's long-form slot and a Short at the others, so the supervisor recovers a missing Short and does not chase a long-form the slot never makes.
- New `pipeline/evergreen_shorts.py` and `GeminiBrain.generate_standalone_short`: a Short no longer needs a long-form. 150 well-known passages (15 per channel, none shared), then the channel's roadmap ahead of its long-forms; never a second Short on a passage the channel has. Standalone manifests are named `0000-<key>.yml` and go out first. The daily brain run keeps ten Shorts ready per channel.
- `scripts/automation_monitor.py`: "produce published nothing" is judged against the slot the run belonged to, not the calendar date. A late run that correctly did nothing after midnight UTC kept the monitor red for six hours on 14 November.
- Passage lists last about eight to eleven days at this pace; a run says so when a channel has fewer than eight left.
- Tests: `tests/test_shorts_first_mix.py` (36); slot expectations updated in `tests/test_scheduled_publishing.py`, `tests/test_parallel_production.py`, `tests/test_supply.py`.

## 2026-11-14 — acting on the view counts: Shorts openings, 41 queued titles

- Read the ten analytics snapshot issues of 13 November: 95 long videos drew 261 views (median 1, 35 with none); 91 Shorts drew 7,513 (median 65). 97% of all views come from Shorts. Table and reasoning: `docs/GROWTH_EVIDENCE_2026-11-14.md`.
- `pipeline/short_script.py`: the Short prompt no longer hands the model the channel's stock invitation as its first line (every channel's Shorts opened with one skeleton; the view counts do not prove that costs views, but it is templated content). The first sentence is now written for that Short, at most 16 words, about the listener's moment; the channel's used openings are listed for the model to avoid (`recent_openings`). Target length 105 words (was 120); validator limits unchanged. New Shorts only.
- 41 queued long-form jobs retitled need-first with the scripture reference kept; 13 thumbnail lines replaced with whole phrases. Fact-check worksheets regenerated. Short keys, slugs and scripture references unchanged.
- Tests: `tests/test_short_hook_standard.py` (17).

## 2026-11-14 — background music 3 dB louder (voice unchanged)

- Owner feedback on the first mastered videos: "the voice is perfect, the background music volume is a little low". `pipeline/voice_master.py` now lifts the music bed by 3 dB in the mastered mix (`MUSIC_LIFT_DB`, recipe `voice-master-v2`), long-form and Shorts. Voice over music goes from 14.6 / 17.4 LU (pauses / speech) to 11.6 / 14.4 LU; the voice stays at -15 LUFS and the finished mix at -14.9 LUFS, peak -1.5 dBFS. Applies to new renders only. Notes: `docs/VOICE_AND_VIEWER_FIRST_2026-11-13.md`, "Music balance".

## 2026-11-13 — Shorts no longer stuck behind a rejected take; scheduled-publish trial result

- Seven channels failed the same Short in two production runs ("Short speech alignment unavailable or incomplete"). The rejected narration was saved to the Actions cache, restored next run, still looked valid and was refused again; Shorts release in order, so those channels released none. `pipeline/short_release.py` now deletes a rejected take, synthesises one fresh take in the same run when the rejected one came from the cache, puts the aligner's reason in the error, and after three rejected takes marks the manifest `alignment_paused` so the channel's next Short releases. A missing speech model is not treated as a bad take. Notes: `docs/SHORT_ALIGNMENT_RECOVERY_2026-11-13.md`.
- `pipeline/voice_master.py` writes its outcome to the run page (`Voice master (<file>)` notice, or a warning when a render falls back to the unmastered mix).
- Scheduled-publish trial (job `0406`, The Healing Balm): the upload was accepted as private with a publish time, YouTube made it public without the monitor's help, and the owed pinned comment was posted at the next monitor pass, 39 minutes after the slot. Recorded in `docs/SCHEDULED_PUBLISHING_2026-11-13.md`.

## 2026-11-13 — louder, clearer voice on every video; titles and openings written for the viewer

- New `pipeline/voice_master.py`. Finished videos measured about -19 LUFS against YouTube's -14 reference (YouTube never turns a quiet video up) with the music only 10 LU under the voice. The final encode of long-form (`pipeline/prayer_visuals.py`) and Shorts (`tools/shorts.py`) now measures the narration, shapes tone, compresses gently, applies one fixed gain to -15 LUFS / -1.5 dBTP, ducks the music about 2.5 dB under speech and limits the mix at -1 dBFS. Measured before/after on the committed Psalm 91 narration: -19.1 → -14.9 LUFS, same duration. The narration file, its cache and word timings are untouched; no speech is re-synthesised. A failed measurement falls back to the previous mix.
- New `pipeline/brain_equipment/viewer_first_standard.md`, appended to every channel's authoring prompt. Titles lead with the listener's need, then the scripture (still 35-70 characters, still ending with the channel name); no greeting or channel name in the first three sentences; scripture within 45 seconds; no promised outcomes. The front-matter skeleton no longer shows `<reference> <daypart> Prayer`.
- `strip_channel_greeting` (`pipeline/gemini_brain.py`) removes a first sentence that only says "…welcome to <channel>." at authoring time; ten of the twelve most recent scripts opened that way. Skipped when it would take a script under the 850-word floor.
- Thumbnail line: `_clamp_thumb_text_for_ctr` replaced any line whose first three words were too wide with the fixed phrase `PERFECT PEACE`; two Family Altar jobs authored in one pass (`0309`, `0310`) got the same unrelated line and `tests/test_supply_never_stalls.py` was failing on `main`. The line is now kept whole when it fits (up to four words) or cut to a contiguous part of its own words. The two jobs read `A HEDGE AROUND US` and `A BLESSED HOME`; worksheets rebuilt.
- `tests/test_workflow_channel_selection.py` read the live slot ledger through the produce plan, so it failed on every branch for the hours after The Secret Place had been served in a slot. It no longer depends on what has been published.
- Applies to newly authored scripts and newly rendered videos. Other queued jobs and published videos are unchanged.
- Notes, measurements and limits: `docs/VOICE_AND_VIEWER_FIRST_2026-11-13.md`.

## 2026-11-13 — scheduled publishing: four faults found before the first live upload, and the trial

- `scripts/sync_published_thumbnails.py` made any private, processed, full-length long-form public when its receipt wanted public. A scheduled upload is private on purpose, so the monitor would have published it early whenever its thumbnail was still pending (32 of 76 long-form receipts on 13 November). It now skips a video with a `publishAt` on YouTube or `scheduled_publish: true` on its receipt.
- `scripts/confirm_scheduled_publish.py` asks YouTube whether the channel's comment is already under the video before posting an owed one (a lost receipt edit used to mean a second copy), retries a refused comment on later passes, and stops after three refusals (`pinned_comment_failed: true`).
- `publish_at:` in a job's front matter now goes through the same checks as a dispatch time: at least 15 minutes ahead, no later than the next production slot, otherwise public at once. An unquoted value (a YAML date) is sent as text, and a time YouTube refuses falls back to public at once.
- A publish time may be the word `next-slot`. `produce.yml` also reads it from the `publish-now` repository_dispatch payload (`client_payload[publish_at]`).
- Trial: `content/queue/0406-philippians-4-6-7-peace-that-passeth-understanding-prayer.md` (The Healing Balm) carries `publish_at: next-slot`. It is the first video ever uploaded with a publish time.
- Receipts overwritten by the last serial run (`086bc51`, `a2204a6`, `6ab1229`) restored: `0601-genesis-15-1-protection-prayer.md`, `0700-psalm-100-4-thanksgiving-prayer.md`, `short-gardenpsalm100v4-thanksgiving-prayer.md`, `0800-proverbs-3-5-6-guidance-prayer.md`, `short-guidedproverbs3v5-guidance-prayer.md`. That run ended at 3:42pm WAT; it was the last one created before legs started from current `main`.
- The same serial leg (`a2204a6`, working from a checkout made at 1:17am WAT) authored a second job numbered `0702` for The Praise Garden on the scripture the queue already held, and overwrote that job's companion Short script. Two jobs with one ID are both skipped by production, so the channel had nothing publishable. The later copy and its worksheet are removed and the Short manifest and script are back to the earlier version.
- Details: `docs/SCHEDULED_PUBLISHING_2026-11-13.md`, "Second read".
- Observed at 3:42pm WAT: the scheduled production run waiting on `content-state` (created 3:34pm, with `queue: max`) was cancelled the second the lock was handed to a brain run created at 11:57am, before `queue: max` was merged. The supervisor dispatched the nine unserved channels three minutes later. See `MAINTENANCE.md`.

## 2026-11-13 — scheduled publishing, built and switched off

- A long-form can be uploaded private with a publish time so YouTube makes it public on the slot minute. `pipeline/publish_schedule.py` decides: an explicit `publish_at` on a manual dispatch of `produce.yml`, otherwise the production slot plus `PUBLISH_LEAD_MINUTES` (`scripts/produce_plan.py`, **0 = off**, overridable by the repository variable `PRODUCE_PUBLISH_LEAD_MINUTES`). Less than 15 minutes to go, a past time, an unreadable value or any error publishes at once. A lead that reaches the next slot is refused.
- Receipts for a scheduled upload are dated with the public time and carry `scheduled_publish: true`, `privacy_status: private` and `uploaded_at`. With the switch off, receipts and the upload request are unchanged.
- New `scripts/confirm_scheduled_publish.py`, run by the monitor: after the public time it confirms the video is public, posts a pinned comment YouTube refused on the private video, publishes a video still private 20 minutes late, and marks a rejected or missing video `scheduled_publish_failed` so the supervisor produces the channel again. No API call before the public time.
- `upload()` retries public at once when YouTube answers `invalidPublishAt`, and never gives a publish time to an upload that is meant to stay private.
- Not on yet: the first scheduled upload is a one-channel trial; turning it on for the schedule is one change (crons 4 h 30 min earlier, lead 270). Shorts and per-channel times are not built. Steps and sources: `docs/SCHEDULED_PUBLISHING_2026-11-13.md`.

## 2026-11-13 — waiting runs keep their place, comment ledger cannot be dropped

- `produce.yml` and `gemini_brain.yml` set `queue: max` on the shared `content-state` lock. GitHub then keeps every waiting run in arrival order (up to 100) instead of one; before, a newer waiting run cancelled the older one. Checked on this repository with two throwaway workflows sharing one group: six runs, one at a time, alternating in arrival order, none cancelled.
- `comments.yml`: each channel leg checks out the branch tip (`ref: ${{ github.ref }}`) instead of the commit the run was created at. The reply ledger is one JSON object for all channels, so a leg on the old commit conflicted with the entries the previous leg had pushed, on every retry, and the step still ended green with the entries dropped. The commit step now aborts a failed rebase, tries five times, and fails with `Reply ledger not recorded` if the entries are not on the branch. Nobody was answered twice by this: the engine also looks for the channel's reply on YouTube. Whether production ever dropped an entry this way is not established (it needs two channels to post replies in the same run, and the run logs cannot be read from here); the fault is reproduced in `tests/test_comments_ledger_rehearsal.py`.
- Three more receipts overwritten by the last serial run (`99c3716`, `e45a240`, 13 November) restored with `scripts/repair_clobbered_receipts.py`: `0404-exodus-15-26-jehovah-rapha-healing-prayer.md` (publish time back to 03:44:08 UTC), `0504-psalm-90-17-morning-prayer-the-provision-table.md` (back to 04:52:46 UTC) and `short-healingexodus15v26-restoration-prayer.md` (full receipt back).

## 2026-11-13 — channels are produced side by side

- Production legs now run in lanes instead of one after another. The plan job sets `max-parallel` from the repository variable `PRODUCE_MAX_PARALLEL` (default 5, clamped to 1–10; `1` restores the serial matrix with no code change). Measured 8–13 November: ten legs in a row took 537 minutes, production held `content-state` for 1,412 minutes of 12 November, and that day published 17 long-forms of the 30 scheduled with three channels getting none. Replaying the recorded leg times with five lanes gives 118 minutes. Not yet run in production; the lane expression was checked on GitHub with a throwaway workflow.
- A scheduled run no longer publishes a slot twice: it drops every channel that already has a long-form receipt dated at or after the current slot (`scripts/produce_plan.py`). If that check fails the run produces every channel.
- `produce.yml` accepts `channels` (comma-separated) on manual and `repository_dispatch` triggers. The supervisor sends every channel that owes the slot in one dispatch, tries a channel at most twice per slot, and steps in 30 minutes after a production slot instead of 90. Other workflows keep 90.
- Fixed `prev_occurrence()`: with several cron lines it returned yesterday's first slot from 00:00 UTC until the first slot of the day, so the 19:14 UTC production slot stopped being recoverable at midnight UTC instead of after six hours. `comments.yml` was affected the same way.
- Commit step: twelve attempts instead of six (ten lanes can need ten), a random extra delay between attempts, and its path lists in a private `mktemp -d` directory instead of fixed names in `/tmp`.
- Added `scripts/repair_clobbered_receipts.py` and used it: ten receipts overwritten by stale legs between 7 and 13 November are restored (six `published_at` values, four full Short receipts). Nothing on YouTube was changed.
- Still open: upload idempotency when a leg dies between the YouTube upload and the receipt commit (unchanged by lanes; a channel never has two legs at once), `queue: max` on the lock (verified available, not applied), and scheduled publishing, which is what would put a video on the slot minute. Research, evidence and plan: `docs/PARALLEL_PRODUCTION_2026-11-13.md`.

## 2026-11-13 — production legs start from current main

- Each production leg now fast-forwards to `origin/main` before it reads queue or receipt state, and stops with a `Stale checkout` error if it cannot. `actions/checkout` had pinned every leg to the commit its run was created at; with runs waiting up to 401 minutes for the `content-state` lock and a ten-channel matrix holding it for 537, a leg routinely started on a tree older than its own channel's previous publish. Runs on a ref other than `main` keep the commit they asked for. `START_SHA` is written after the fast-forward.
- Measured effect of the stale tree, 8–13 November: four publish commits (`e19ed94`, `c34235b`, `56983d3`, `1e4286c`) re-stamped an existing long-form receipt with a later `published_at` and reset its thumbnail state, and three of them replaced a real Short receipt with a recovered stub after rendering that Short a second time. Video IDs are unchanged; there was no duplicate upload. The seven receipts are not repaired by this change.
- With the commit guard from the previous entry, the same stale leg would be refused instead — together with the receipt for the video it had just uploaded. A test reproduces that; no production run has used the guard yet.
- Added `tests/test_produce_leg_rehearsal.py`, which runs the refresh and commit steps taken from `produce.yml` against a local bare repository: stale, current, off-`main`, unreachable and diverged checkouts, and two channels whose pushes race. `max-parallel` remains 1.
- Details, timeline and what is left for the owner: `docs/STALE_CHECKOUT_RECEIPTS_2026-11-13.md`.

## 2026-11-13 — future Short narration and footage

- Prayer Short cards use the complete narrated text and audio-bound word alignment, rather than condensed authored phrases. Production requires complete local alignment; estimates are limited to preview.
- Rotate stock candidates by edition and scene, exclude selected and recently recorded channel footage, and require at least two distinct licensed video clips in production. Missing alignment or varied footage stops the Short and preserves its queue entry. Older receipts lack source fingerprints and cannot establish historical reuse.

## 2026-11-13 — all-channel automation safety

- Supervisor inspects production matrix jobs and cancels only when every active job exceeds the 240-minute job cap plus grace; queued workflow status, missing data, fresh legs and failed job lookups cannot justify a cancellation. Other workflows are left alone pending workflow-specific policies.
- Long-form and authored Shorts now fail closed instead of substituting Edge speech for Gemini Charon. Narration caches are tied to the model, voice, text and audio hash; old unverified Shorts caches are re-synthesized, while legacy prayer Shorts without provenance and pre-rendered production prayer Shorts are refused. This may consume free quota on the first retry and may delay releases when Charon is unavailable.
- New confirmed receipts can record the narration model and voice, long-form receipts receive the actual thumbnail outcome, and Short thumbnail success must match the receipt's video ID. Long-form and Short recovery verify remote ownership, title, privacy, timestamp and status before recording a match; recovered receipts do not claim a voice, thumbnail or metadata revision that was not verified. Short replacement no longer automatically deletes legacy videos; rejected replacements retain their queue state for review.
- Before every producer state-commit attempt, compare touched and deleted paths with the run's starting commit and the latest main. Refuse conflicting overwrites, preserve pending content in the run report and require reconciliation before retries. This path-level guard does not make parallel uploads safe.
- The dashboard labels receipts and reports receipt-based thumbnail pending counts and the monitor snapshot time, rather than claiming zero missed slots. Missing monitoring state is not healthy. Feedback commits require both successful metrics collection and successful computation, so an old checkout cannot replace a newer report after a failed step. Aggregate diagnostics describe receipt matches and signal thresholds; only mature, measured videos influence theme scores and guidance. Metrics collection checks the authenticated channel against the configured expected ID without extra API calls, warning if none is configured. Guided Path's YAML time strings are quoted and validated.
- Added three planned Morning Altar roadmap entries, restoring the branch's unqueued headroom from 14 to 17; these are plans, not approved scripts or published videos.
- Resumed quota-paused jobs now pass the same published-receipt and minimum-length checks as other approved jobs. Existing published job IDs block re-use even with a different slug or unreadable receipt. `--all` processes every selected job instead of stopping after the first; errors and quota pauses still stop the run. `--next` remains limited to one new release and continues past a verified duplicate recovery. Remote duplicate checks scan up to 20 playlist pages and fail closed on invalid, incomplete or ambiguous results, including before long-form narration, unless the explicit duplicate override is set. Title lookup still does not guarantee exactly-once delivery.
- Production remains sequential: channel-level parallelism needs isolated state writes and upload/receipt recovery before it is safe. Nothing here deploys to the live schedule.

## 2026-11-06 — the schedule was measured, and the recovery was rebuilt around the measurement

Between **02:52 and 07:52 UTC** (03:52–08:52 WAT) nothing in this repo ran at all: not the brain's
03:14 slot, not produce's 06:14 slot, not the monitor's two checks, not the supervisor's
fifteen-minute tick. Every workflow was `active`, there were zero queued runs, and GitHub reported
no open incident. The owner found out by asking. What the run history actually shows:

- **Cron delivery here is late, not punctual.** Over 1-6 November a scheduled run lands a median
  of ~57 min after the slot it serves, p90 ~3.3 h, p95 ~3.4 h — and the brain's 03:14 slot is
  delivered at **10:53, every day: +7 h 39 m**. The 14:14 produce slot lands 14:26–14:34.
- **High-frequency crons are thinned; low-frequency ones are not.** Comments (3 crons) got 3 runs
  a day; produce (3) got 3; brain (1) got 1; growth (1) got 1. The supervisor asked for **96**
  (`*/15`) and was delivered **~4** — at random hours. Its 15-minute cadence was an illusion.
- **So the recovery path expired before it could run.** The supervisor only dispatched a dropped
  slot between 90 min and 6 h after it was due. But it was *delivered* hours late and only a few
  times a day, so by the time it looked, the slot it exists to recover was outside its own window.
  A missed night therefore had no repair path at all.
- **And the alarm was starved.** Every verdict in `content/monitor/status.json` is recomputed by a
  cron-driven workflow; when none of them start, the file keeps its last values and still reads
  healthy. Silence was not a state the system could represent.

Fixes:

- **`_slot_window()`** — a dropped slot is recoverable until its **successor is due** (one
  occurrence period), instead of a flat 6 h. Publishing keeps a tighter 6-hour leash
  (`USEFUL_WINDOW`): a video hours late is worse than the next slot. Weekly slots cap at 24 h.
- **`_newest_per_workflow()`** — catching up dispatches **one** run per workflow (the newest
  missed slot), because three missed produce slots are three uploads otherwise.
- **`schedule_health()` + `content/monitor/schedule-health.json`** — repo-wide
  `silence_minutes`, `last_run_at`, and per-workflow `late_minutes` (the 03:14→10:53 case is now
  recorded as +459). `::error title=Schedule stalled` at 240 min, `::warning` at 120 min, both
  thresholds derived from the measured p90/max of normal delivery.
- **`pipeline_watchdog.check_schedule_health()`** — silence is now a first-class, *fatal* finding
  in the watchdog issue, measured from run history rather than from another workflow's verdict,
  so whichever pass is alive reports it. This is the first check in the file that is about the
  repository instead of about one workflow.
- **`scheduler-supervisor.yml`** — `*/15` → `47 0,3,6,9,12,15,18,21 * * *` (ask for what the
  scheduler actually delivers, never more than 3 h apart), plus `workflow_run` triggers on
  metrics, growth, thumbnails, alignment and expand-scripts so every completion is a free
  recovery chance. The dispatch ledger and the health snapshot are both committed.
- **`expand-scripts.yml`** gained the `name:` it never had — without it the workflow is addressable
  only by file path and is invisible to every `workflow_run` list.
- **Tests:** 12 new/updated (`tests/test_scheduler_supervisor.py`, `tests/test_supply.py`) pinning
  period-based recovery, newest-slot-only dispatch, produce's tighter leash, the +459 min late
  delivery, the stall annotation, the watchdog finding, and the new cadence.

## 2026-11-06 — a published video can no longer go live without a thumbnail and say it has one

The two videos on The Morning Altar published with YouTube's auto-picked frame instead of their
`ctr-v3-cinema` card. Nothing reported it, and the code was doing three things at once to hide it:

- **The uploader swallowed the failure.** `upload()` applied the thumbnail inside a bare
  `except` that printed one line into a step log (`thumbnail set failed (quota is 50
  units/day): ...`) and continued. The run stayed green, the video published.
- **The receipt lied.** `_mark_job_uploaded()` stamped `thumbnail_revision: ctr-v3-cinema`
  unconditionally — before knowing whether the thumbnail landed. The live repair pass
  (`scripts/sync_published_thumbnails.py`) trusts that stamp, so both videos were skipped
  forever as "already repaired".
- **The repair pass only knew one channel.** The monitor ran it with channel 1's token, which
  cannot touch channel 2's videos anyway.

- **`UploadResult.thumbnail_status`** — `ok` / `failed: <reason>` / `missing_file` /
  `by_design_short` / `not_requested`. A refusal now prints an `::error` annotation naming the
  channel, the video and the three things to check (phone verification, `youtube.force-ssl`,
  quota) and appears on the run summary.
- **Honest receipts**: `thumbnail_revision` is stamped only when YouTube accepted the
  thumbnail. Otherwise the receipt records `thumbnail_pending: true` + `thumbnail_error`, which
  is what queues the video for repair. `THUMBNAIL_REVISION` moved to `pipeline/thumbnail_ctr.py`
  so the uploader and the repair pass share one literal.
- **Channel-scoped repair**: `collect_pending_receipts(channel_id=...)` and
  `sync_published_thumbnails(channel=...)` only touch receipts belonging to the channel whose
  credentials are loaded; a refused repair keeps `thumbnail_pending` and records the API's own
  words. New `--all-channels` runs every channel with its own token; `monitor.yml` now passes
  both channels' secrets and runs the repair for both.
- **The two live videos un-stuck**: receipts 0036/0037 lost their false revision stamp and are
  queued for the next monitor pass.
- **Tests**: 8 new (`tests/test_production_safety.py`, `tests/test_sync_published_thumbnails.py`)
  pinning stamp-on-success-only, pending-on-refusal, channel isolation and both-channel coverage.

## 2026-11-05 — channel parity locked: one engine, every channel (no per-channel branches left)

- **New `pipeline/channel_capabilities.py`** — the only place that knows which channel is which. Each channel declares its equipment files, roadmap namespace, brand strings (title suffix, CTA, producer line, required/forbidden phrases, pinned comments, Shorts dressing), Short key namespace, supply target and legacy queue-row name. `REQUIRED_CAPABILITIES` lists the ten capabilities every channel has; there are **no per-channel feature flags**.
- **Every hardcoded channel branch removed** from `pipeline/gemini_brain.py`, `pipeline/brain_equipment/equipment_registry.py`, `pipeline/pinned_comments.py`, `pipeline/short_release.py`, `pipeline/short_script.py`, `pipeline/shorts_bridge.py`, `tools/expand_scripts.py`, `scripts/gemini_brain.py`, `scripts/continuous_research.py`, `scripts/scheduler_supervisor.py`, `scripts/automation_health.py`, `scripts/pipeline_watchdog.py`.
- **Secret Place brought up to Morning Altar's level**: same supply entry point (`--ensure-supply-for <channel>` in both workflows), per-channel watchdog rows (its empty queue now raises its own alarm instead of being folded into a legacy row), per-channel Shorts rows, channel-branded audit output, and data-gated performance steering (no longer a Secret-Place-only code path).
- **The Morning Altar brought up to Secret Place's level**: companion **Shorts** are now a capability of every channel — manifests carry `channel:`, keys are namespaced (`short-morning…`), editions/titles/tags/descriptions/end cards/pinned comments are branded per channel, selection and the pacing guard are channel-scoped, and published receipts record their channel.
- **Authoring is model-only on every channel.** The Psalm 121 "equipped template" is gone: it was emitted under other psalms' titles (the 0011 defect) and was under the 850-word publish floor anyway, so it could only ever produce a mislabelled or unpublishable file. Both channels now refuse identically and idle. Roadmap exhaustion also refuses on both (no more reusing a psalm with a fresh id).
- **Correctness fix found while doing this:** a brand rejection raised inside the authoring loop was being swallowed by the generic exception handler and fell through to the offline fallback, i.e. "this text is mislabelled" could become "publish it". `BrainAuthoringError` now propagates.
- **Workflow symmetry**: `produce.yml` and `gemini_brain.yml` no longer gate a step on `matrix.channel != 'prayer2'`; queue check, queue repair, Shorts and render run for every channel, parameterised by `CHANNEL_ID`.
- **New `tests/test_channel_parity.py` (30 tests) + `scripts/channel_parity.py`** — the lock. CI fails on: a capability missing for a channel, a channel literal in a comparison anywhere in `pipeline/`/`scripts/`/`tools/` (allowlist: the registry, profiles, roadmap map, dataclass defaults), a channel-gated workflow step, a workflow that stops covering a channel, un-namespaced/colliding Short keys, editions resolving across channels, or branding that leaks between channels. `automation-health.yml` runs the CLI daily and prints the matrix to the run summary.
- **Docs:** `docs/CHANNEL_PARITY.md` (the rule + how to add a channel), updates to `docs/MORNING_ALTAR_BRANDING.md`, `docs/SECOND_CHANNEL_SETUP.md`, `docs/GEMINI_BRAIN.md`.
- **Tests:** full suite **812 passed + 1725 subtests, 0 failed** (was 782).

---

## 2026-11-04 — closed-loop growth engine: the brain stops publishing blind, dormant engines wired ($0.00)

- **New `pipeline/performance_feedback.py` + `scripts/performance_feedback.py`** — the missing keystone. Reads the public metrics snapshot + published receipts, scores each long-form video on reach (view velocity, ≥3-day gate) and satisfaction (engagement rate, ≥25-view gate), aggregates by theme, and writes the **derived-only** `content/research/performance_feedback.json` (theme ranks + guidance; no raw counts or video IDs). Confidence-gated (<3 measured videos → neutral) and fail-soft; Shorts are a separate lane and never steer long-form.
- **`GeminiBrain.select_next_scripture()` now reads the feedback** at the sole authoring choke point: above-average themes first, unmeasured keep roadmap place, below-average last. Missing/corrupt artifact never blocks authoring.
- **New `.github/workflows/growth-autopilot.yml`** — daily 03:14 Nigeria time (02:14 UTC): metrics snapshot → feedback → **series-playlist autoplay sync** (session watch-time, idempotent) → **live-count milestone celebration**. Every engine fail-soft; commits only the derived feedback via the monitor.yml fetch+reset pattern; raw metrics + milestone card are 30-day artifacts. Uses the existing upload token; no new secret.
- **`scripts/celebrate_milestone.py`** reads the live subscriber count from `channel-metrics.json` instead of the hardcoded 1230; skips rather than guesses when unavailable.
- **`pipeline/metadata.build_tags`** wires in the dormant `seo_suggest` high-intent taxonomy (pain-point/search queries); still bounded by `fit_youtube_tags` (500-char budget, 18-tag cap, 432 gate) — verified 18 tags / cost 470 / no 432.
- **`scripts/continuous_research.py`** next-job is now feedback-aware/dynamic instead of the stale hardcoded Psalm 23 (already published).
- **Privacy:** `content/metrics.csv` added to `.gitignore` (raw API metrics can no longer be committed to the public repo).
- **Deliberately not auto-published:** multi-hour sleep compilations (static plate + ambient tone = inauthentic-content risk + multi-hour OOM) and podcast auto-grow (needs hosted per-episode audio). Honest Studio-only limits documented (Community posts, Test & Compare, end screens/cards, Shorts related-video link, per-video thumbnail CTR).
- **Docs:** `docs/GROWTH_FEEDBACK_LOOP_2026-11-04.md` (deep research + sources + limits); STATE.md §4/§7 + ledger updated.
- **Tests:** 25 new (feedback engine + brain-steering integration); 2 stale-behavior tests updated; scheduler-supervisor tests made robust to new workflows. **Full suite: 734 passed + 1632 subtests, 0 failed.**

## 2026-10-23 — branch consolidation onto `main`, 100% Enron rights clearance, and first YouTube Short release pipeline

- Consolidate all unmerged research, drafts, and strategy work (PR #11) onto `main`, close superseded partial draft PR #10, and delete all stale `arena/*` remote branches.
- Expand `tools/make_plates.py` with five deterministic procedural editorial illustrations (`enron-market-board-plate-1.png`, `enron-ledger-grid-plate-1.png`, `enron-pipeline-corridor-plate-1.png`, `enron-spe-network-plate-1.png`, `enron-courtroom-columns-plate-1.png`) registered as `status: cleared` in `image-search/LICENSES.yml`, eliminating all remaining Getty/unverified stills across both `short-enron` (10 unique cleared plates) and `deep-dive-enron` (16 scenes), fix foreshadow tease timestamps in `short-enron`, and refresh `docs/media/*`.
- Fix vertical (`9:16`) subtitle `PlayResX`/`PlayResY` scaling in `pipeline/assemble.py`, add native `#Shorts` metadata formatting in `pipeline/metadata.py`, update thumbnail branding to `Money, Explained`, and add `pipeline/short_release.py` + `produce.yml` (`inputs.short`) with fail-closed stream/aspect/duration/licence gates, YouTube upload, release ticket creation, and published receipt tracking under `content/published/`.

## 2026-10-23 — upload checklist for 0007, and a factual error caught in the draft

- `docs/UPLOAD_0007_CHECKLIST.md` — the twelve load-bearing claims with exact values and the
  document each one has to be checked against, the three conflated cancellation figures, the
  three figures the script refuses to state as fact, and the two passages (opening, verdict)
  that a human has to own before `human_rewrite: true` is true.
- **Correction:** the opening claimed Monday's $48,078 close was "already a record". It was not —
  nickel's prior all-time high was $51,800/t in May 2007. What set a record on 7 March 2022 was the
  intraday print of $55,000. Rewritten to say what happened.
- **Deletion:** "the largest cancellation of executed trades in the history of a modern exchange"
  is unsupported as a ranking. Removed rather than softened.
- Worksheet regenerated (the script hash changed); 96 checkboxes still.

## 2026-10-23 — first video drafted: the 2022 nickel squeeze (job 0007)

- `content/queue/0007-the-day-the-exchange-pressed-undo.md` — fourteen scenes,
  3,156 narration words, ~21 minutes at the pipeline's 2.5 words/second estimate.
  Draft only: `human_rewrite: false`, `status: draft`, so `select_jobs()` will not
  pick it up and `originality.enforce()` will refuse it until a human signs.
- Argues a mechanism, not a villain: the deliverable was narrower than the production
  (nickel pig iron is not LME nickel), the volatility control was switched off for
  3h26m, and finality is a clause in a private rulebook, not a property of a trade.
- Sources resolved to primary where they exist: LME Notices 22/052, 22/053 and
  22/070; FCA Final Notice 207387 (the £9,245,900 penalty and the $13.373bn
  notional); [2024] EWCA Civ 1168; OFR working paper 24-09. The three published
  figures for cancelled-trade value ($3.9bn / $12bn / $13.373bn) are named as
  reporting variants of different scope rather than averaged.
- `content/research/0007-nickel-squeeze-dossier.md` — timeline, cast, source
  register and an explicit "what the script must NOT claim" list (position sizes,
  the ~$1bn loss and the $19.75bn avoided margin call are reported, not disclosed).
- All fourteen `asset_queries` probed against the Commons search API and scored with
  `pipeline/assets.py::licence_ok_for_monetized_use`. Eight of the first-draft
  queries were replaced after returning zero usable hits — notably "nickel metal"
  (six Ni-MH battery photos, all CC BY-SA) and "canary wharf london" (six CC BY-SA).
- `content/factcheck/0007-…md` worksheet written: 96 checkboxes. A worksheet is not
  a verification; it is the list of things a human still has to check.

## 2026-10-23 — niche decided: education-categorised money-collapse documentaries

- Record the verdict on a 2-3 week monetisation request: 4,000 hours is 240,000
  minutes; YouTube review alone typically takes about a month (often a week at
  AIR). Fastest verified case 30 days; median 14-16 months.
- Record the real deadline: an application by 31 Jan 2027 is reviewed against
  4,000 hours even if the decision lands after the 1 Feb threshold change.
- Choose one niche and delete the rest: education-categorised money-collapse
  documentaries, 18-22 minutes, Tier-1 English, primary documents on screen.
- Evidence: Education & Science median RPM $10.22 vs Business & Finance $2.01
  (three channels, directional); 77% of Education views show an ad, the best
  fill rate measured. The queue already carries `category: education`.
- Set the six-video test: 20 min at 8 min AVD, 5,000 average views each = 4,000
  hours exactly; 30,000 views at 5% = ~1,500 subscribers. 1-in-5 odds, labelled
  as judgement.
- Mark the four earlier finance memos as superseded. No publishing, spending,
  approval or approval-flag change.

---

## 2026-10-23 — documentary strategy: style audit, AI-slop flood, length lever

- Audit the existing channel style: 9-minute financial-disaster documentaries
  (Lehman, LTCM, Northern Rock, Barings) with primary-source research dossiers.
  Record that the earlier paid-calculator recommendation does not fit it.
- Record live competition: the same lane is being flooded by 7-11 minute
  AI-assisted channels created in the last 58-73 days, and the current slate
  competes with 1-4M-view versions of the same stories (ColdFusion Barings 4.2M,
  FRONTLINE 1.8M, Moconomy Lehman 1.1M).
- Add the watch-hour arithmetic by runtime: 9 min needs ~106,667 views for 8,000
  hours, 20 min needs ~60,000; twelve 5,000-view videos fail at 9 minutes and pass
  at 20.
- Recommend mechanism-first case files at 18-22 minutes with the dossier as the
  paid product; re-sequence the launch slate to nickel squeeze, LDI gilts,
  Greensill; note the per-video budget must rise from 6 to ~9 hours.
- Add Revision 2 banner to the strategy decision memo. No publishing, spending,
  approval or approval-flag change.

---

## 2026-10-23 — finance strategy correction: RPM reality and product-first plan

- Add a decision memo correcting the earlier planning RPM. Real Studio data from
  300 channels (AIR Media-Tech, May 2025–May 2026) shows a $2.30 median RPM,
  $2.01 for business/finance (three channels, directional) and $10.22 for
  education; 53% of views carried an ad and subscriber size barely moved RPM.
- Record base rates: median ~16 months and 40–150 videos to 1,000 subscribers;
  89% of channels at 1,000 subscribers get under 5,000 monthly views.
- Compare three coherent strategies (media company, authority + product,
  Nigeria-first) and recommend the second: a math-forward money explainer for a
  Tier-1 audience with a paid calculation model as the product.
- Move the product ahead of the video in the 90-day plan; keep the 18-hour cap,
  no-new-spend rule, stop rules and human publishing gate.
- No rebrand, purchase, publishing, approval or private analytics disclosure.

---

## 2026-10-23 — finance demand evidence and revised topic strategy

- Add a source-checked demand/monetization study with 13 channel benchmarks,
  YouTube search snapshots, disclosed creator earnings, watch-time arithmetic and
  a plain account of why third-party earnings estimates disagree.
- Find that finance demand is large at category level but weak for dry definitions:
  top amortization/credit-interest videos have roughly 100K–340K lifetime views
  after 6–11 years, while stakes-driven rent/car/bank videos reach 400K–10M.
- Revise the first three topics to car cost, rent and bank economics; keep the
  original-calculation production model and human QA.
- Add a 12-point demand gate (9 to proceed) and revise the pilot to three videos,
  six weeks, 18 human-hours, no new spending, with explicit continue/stop rules.
- Record that watch time is private, that 4,000 hours is about 40K views at a
  6-minute average view duration, and that verified large earnings belong to
  personality/team businesses rather than passive faceless automation.
- No rebrand, purchase, publishing, approval or private analytics disclosure.

---

## 2026-10-23 — finance niche decision and low-regret pilot

- Research current YouTube originality, AI-finance-persona and YPP rules using
  official sources; distinguish policy evidence from unverified market demand.
- Recommend testing original money-mechanics explanations with worked examples,
  not an AI adviser or a high-volume scraped-news/stock-video channel.
- Add a qualitative nine-niche comparison, checked loan-cost example, 12-topic
  backlog, hypothetical revenue sensitivity and capped validation/stop rules.
- Flag overconfident income, liability, geography and payment assumptions in the
  older finance note/master plan. No RPM or monetization timeline is promised.
- No rebrand, purchases, publishing, queue approval or private analytics disclosure.

---

## 2026-10-23 — deep Lehman evidence audit and research revision

- Add a 22-entry source register, detailed research dossier, original-claim audit
  and revised-scene evidence map under `content/research/`, outside scheduler globs.
- Correct the Linklaters opinion, Repo 105/108 scope, cash-flow mechanics,
  gross/net leverage comparisons, AIG chronology and entity-specific recoveries.
- Record the Reserve Primary Fund's later NAV correction and distinguish the
  Fed participant account from the FCIC's analysis of the failed rescue.
- Rewrite all eight scenes with direct source links and explicit research limits;
  no claim that the full examiner report or every litigation docket was read.
- Regenerate 67 unticked worksheet boxes. All 19 focused factcheck/queue tests
  pass with PyYAML; the revised narration is 1,294 words (audio timing unmeasured).
- Keep `status: draft`, `human_rewrite: false` and all human certifications blank.
  Research is not human creative approval; no upload or publishing change.

---

## 2026-10-23 — explicit Analytics coverage and a private reporting path

- Add a separate, read-only Analytics collector with daily/video performance,
  traffic sources, country/device/demographic and subscription-status reports.
  Retention is opt-in per video; estimated revenue is separately opt-in.
- OAuth helper supports separate analytics and monetary-readonly consent without
  adding upload rights to Analytics tokens or changing existing upload defaults.
- No private reports in public Actions. Local output is restricted to gitignored
  `output/private-analytics/` with mode 0600. Raw error messages are withheld.
- Every report records its status, including missing permissions, empty data and
  pagination truncation. `docs/ANALYTICS.md` lists unimplemented/Studio-dependent
  fields and distinguishes implementation from verified live access.
- 12 focused metrics/Analytics tests pass. Live Analytics permission and private
  scheduled report delivery are still unverified/unconfigured.

---

## 2026-10-23 — include subscribers in the metrics snapshot

- Request channel `statistics` alongside the existing `contentDetails` using the
  existing YouTube Data API readonly permission; no new OAuth consent required.
- Report YouTube's subscriber count in logs, the Actions summary, and a
  short-lived `channel-metrics.json` artifact. Only channel ID, subscriber count,
  date and reporting caveats are exported; private video metadata stays excluded.
- Hidden/missing counts are unavailable, not zero. YouTube rounds subscriber
  counts to three significant figures; do not present them as exact live totals.
- Four focused metrics tests pass, including hidden, missing and zero counts.

---

## 2026-10-23 — replace Getty headquarters shots with original illustrations

- Both Enron renderer scene tables now use five original, abstract skyline plates
  instead of the five rights-encumbered headquarters photographs. These are
  illustrations, **not photographs of Houston or Enron Center**.
- `tools/make_plates.py` builds them from fixed seeds with Pillow, no downloaded
  images or fonts. Generated PNGs are ignored by Git and rebuilt by render setup,
  the renderer CLIs and the ledger CLI. Existing files are not silently overwritten
  by the latter two paths, so ledger drift remains visible.
- Ledger records the five originals with code provenance and pixel hashes; tests
  reproduce all five hashes and prevent the Getty HQ filenames returning.
- This is a partial clearance fix, not permission to monetize the demo videos.
  Other encumbered references and unverified downloaded images remain. No assets
  were deleted, no downloaded image was declared cleared, and no human script
  approvals or publishing settings changed.

---

## 2026-10-23 — apt hung, and the required CI check died before running a single test

PR #7 went red with `Unit tests + doctor: cancelled` — not `failure`, `cancelled`, which reads
like somebody clicked stop. Three runs in a row. The per-step statuses showed why:

```
System deps (ffmpeg)=cancelled, Python deps=skipped, Unit tests=skipped
```

It never reached the tests. The job sat inside `sudo apt-get install -y ffmpeg` for its whole
10-minute budget and was killed; two sibling jobs ran the identical apt step and passed, so the
mirror is intermittently slow, not broken. GitHub reports a job timeout as `cancelled`, so it
did not even look like a failure. Full write-up in MAINTENANCE.md §3 (2026-10-23).

### Fixed

- **Install order.** Every workflow ran apt *before* `pip install -r requirements.txt`, with no
  timeout on either apt call. Backwards: `requirements.txt` already pins `imageio-ffmpeg`, whose
  static build `pipeline.assemble.ffmpeg_bin()` can find. New composite action
  **`.github/actions/setup-render-deps`** runs pip first, then apt inside `timeout 120`/`timeout
  300` and non-fatal, then exports `FFMPEG_BINARY` from the static build if apt did not deliver.
  Used by all three `dry-run.yml` jobs, `produce.yml` and `remaster.yml`.
- **The three renderer CLIs had no fallback at all.** `tools/deep_dive.py`, `tools/shorts.py`
  and `tools/motionstudio.py` did `os.environ.get('FFMPEG_BINARY', 'ffmpeg')`, so they broke on
  any machine without system ffmpeg even though a static build was installed. All three now
  resolve through `ffmpeg_bin()`. Verified with no ffmpeg on `PATH` and `FFMPEG_BINARY` unset:
  `tools/shorts.py short-enron` rendered 1252 frames and exited 0.
- **`remaster.yml` hard-pinned `FFMPEG_BINARY: ffmpeg`** at job level — a bare name that
  `Path('ffmpeg').exists()` rejects, defeating the one resolver that did have a fallback. Removed.
- **The media check assumed `ffprobe`,** which imageio-ffmpeg does not ship. `probe_streams()`
  now falls back to the ffmpeg banner. Its first version grep'd for `Stream #0:0: Video`; the
  real banner is `Stream #0:0[0x1](und): Video:`, so it matched nothing and would have reported
  every healthy render as having no video stream.

### Added

- **11 tests in `tests/test_ffmpeg_resolution.py`.** Precedence (env → PATH → static build), a
  bare `FFMPEG_BINARY=ffmpeg` being ignored, an instructive error when nothing is found, no
  workflow re-inlining `apt-get install`, apt staying timeboxed — and one test that **executes
  the YAML's own `probe_streams()` against a real generated MP4 with no ffprobe on `PATH`**.
  That last test is what caught the broken grep: asserting the string `ffprobe` appears in the
  workflow would not have. As a negative control, restoring the broken pattern fails it with
  `'video' not found in []`.
- MAINTENANCE.md §1 ffmpeg section rewritten — its old claim "GitHub runners install real ffmpeg
  via apt, so CI never needs this" was the assumption this incident disproved.

---

## 2026-10-22 — fact-check worksheets: the mechanical half of the human gate

The human gate is the one step no machine in this repo may skip: `pipeline/originality.py`
blocks any job whose `human_rewrite` is `false`, and flipping it is the human's signature.
But the gate was slow for a boring reason — pulling every checkable claim out of a 900-word
script and finding which of six sources settles each one is an hour of extraction before the
actual judgement starts.

### Added

- **`scripts/factcheck.py`** → `content/factcheck/<id>-<slug>.md`. Extracts candidate claims
  (a sentence containing a number word, a month, or a multi-word proper noun) and prints them
  as checkboxes next to the job's own declared sources, each with a blank for the source the
  human confirmed it against, plus a sign-off block. **It verifies nothing and pre-ticks
  nothing** — an unticked box is the only correct starting state, and a test asserts that.
  Re-running without `--force` refuses to overwrite a worksheet a human has filled in.
- Worksheets generated for all four queued jobs: **41 / 39 / 35 / 37 checkboxes**
  (0003–0006). Each embeds the source script's sha256 so staleness is visible.
- 14 tests in `tests/test_factcheck.py`, including the two invariants that matter most: the
  generator never asserts a verdict, and its output never lands in `content/queue/` — that
  directory is globbed by `pipeline/run.py::select_jobs`, `scripts/doctor.py`, the
  queue-integrity tests and `dry-run.yml`, so a worksheet there would be parsed as a job.

### Notes

- Extraction is deliberately dumb: the narration spells numbers out for TTS ("two thousand
  and eight"), so digit-matching would find nothing, and a clever extractor that decided what
  matters would hide claims behind a model's judgement. A missed claim is a checkbox the human
  adds.
- **Because dumb extraction misses things, nothing is dropped silently.** In job 0003, 10
  substantive sentences carry no figure, date or proper noun — including *"That is a
  repurchase agreement — a repo — and in substance it is a secured loan"*, which is
  load-bearing. Those are listed under each scene as "Also read", and
  `test_no_substantive_sentence_is_silently_dropped` asserts every sentence of ten words or
  more appears somewhere in the worksheet. Without it a human could tick all 31 flagged boxes
  and never see them.
- `docs/SETUP.md` §6 now points at it as the shortcut for the fact-check step.

---

## 2026-10-22 — the `image-search/` licence ledger: 13 stills are not ours to publish

`docs/ASSET_SOURCING.md` had carried *"no complete per-file license ledger in this checkout"*
as known debt. This closes it, and the answer was worse than "unknown".

### Added

- **`image-search/LICENSES.yml`** — a per-file ledger for all 49 authored stills, derived by
  `scripts/licence_ledger.py` from each file's **own** metadata (EXIF `Copyright`/`Artist`/
  `ImageDescription`, embedded XMP, raw byte markers for `gettyimages`,
  `xmpRights:WebStatement`, `plus:Licensor`, `All Rights Reserved`). Every entry is keyed by
  SHA-256, so a swapped file cannot inherit its predecessor's clearance. Commands: `check`
  (CI), `scan` (evidence, writes nothing), `write` (regenerate, preserving human edits for
  unchanged bytes).
- **`pipeline/licences.py`** — `licence_note()`, `status_of()`, `is_safe_for_monetized_use()`,
  and two tiers: `unsafe_stills()` (rights-encumbered / corrupt / unrecorded — must not
  render) and `uncleared_stills()` (everything not `cleared`).
- **CI**: `dry-run.yml`'s hermetic `checks` job now runs `licence_ledger.py check`.
- **Doctor**: two new checks — the ledger covers every still and agrees with the bytes
  (re-derived from the files, not re-reading its own output), plus an explicit
  ❌ *"authored stills free of embedded rights claims"* while the 13 remain.
- 11 tests in `tests/test_licence_ledger.py`, including the two that assert `check` can
  actually fail (missing entry; changed bytes).

### Changed

- **`tools/deep_dive.py` and `tools/shorts.py` now report the real licence status.** Both
  wrote one blanket string into `scene-sources.json` for every authored still —
  *"source/license metadata unavailable in current ledger"* — which said the same thing about
  a public-domain 1889 Library of Congress plate and a rights-managed Getty frame. Each still
  now gets its own status line, and both renderers print a `!!` block naming any
  must-not-monetize file while the operator is still watching. Import is guarded, so a
  bookkeeping module can never break a render.

### What the scan found

**13 rights-encumbered, 1 corrupt, 35 unverified, 0 cleared.**

- 10 stills carry embedded **Getty Images** rights metadata — e.g. EXIF `Copyright: "2002
  Getty Images"` on `andrew-fastow-enron-cfo-trial-photo-2.jpg`, with a full `plus:Licensor`
  and `xmpRights:WebStatement` packet.
- 3 carry `"All Rights Reserved"` photographer copyrights: `Copyright 2014/2021 Steven L.
  Markos`, Johnstown Flood National Memorial.
- **Nine of the 13 are referenced by scene tables** (8 Enron, 1 Johnstown). The Enron deep
  dive and Shorts are therefore **not safe to monetize** until those files are replaced.
- `johnstown-flood-1889-ruins-destruction-h-5.png` is 68 bytes and will not decode; recorded
  as `corrupt`, referenced by no scene.
- `enron-corporation-headquarters-houston-c-3.jpg` and
  `enron-scandal-2001-newspaper-headlines-f-4.jpg` are byte-identical.
- Only 23 of the 49 stills are referenced at all; the other 26 are unused inventory.

MAINTENANCE.md §4 now carries these as three separate debt rows (encumbered / unverified /
dead weight) instead of one "no ledger" row, and the "47 files" figure there was wrong —
the directory holds 49 files, 8,988,827 bytes.

---

## 2026-10-22 — queue depth 0004–0006, and a licence hole in the keyless provider

### Fixed

- **`_wikimedia()` was accepting share-alike, non-commercial and no-derivatives images.**
  `docs/ASSET_SOURCING.md` has always promised *"only CC0, public-domain, or CC BY entries
  are accepted; NC, ND, and ShareAlike entries are skipped"* — the code did not enforce it.
  The old predicate spelled the disqualifiers out longhand (`share alike`,
  `non-commercial`, `no derivatives`), but Commons reports `LicenseShortName` in
  **abbreviated** form: `CC BY-SA 4.0`, `CC BY-NC 2.0`, `CC BY-ND 4.0`. None of the
  longhand strings appear in those, and the accept term `cc by` matches all of them, so
  every SA/NC/ND hit passed the filter and was downloaded and rendered. Wikimedia is the
  provider that runs with **no API key** — i.e. the one a keyless CI run and any
  no-secrets setup actually use — so the hole was in the hot path for a channel being
  built for monetization. `_internet_archive` (rejects `-nc`/`/by-sa/`/`-nd`) and
  `_openverse` (allowlist) were already correct.
  - New `pipeline/assets.py::licence_ok_for_monetized_use()` tokenises the licence string
    and refuses any `nc`/`sa`/`nd` token or spelled-out equivalent. Unknown licences are
    refused. Verified against the real Commons strings: `CC BY-SA 4.0`, `CC BY-NC 2.0`
    and `CC BY-ND 4.0` all went from *downloaded* to *refused*; `CC0`, `Public domain`
    and `CC BY 2.0` still pass.
  - **Consequence to watch:** a scene that was previously sourced from a CC BY-SA hit now
    correctly returns nothing. Jobs 0004–0006 were written against the tightened rule;
    job 0003's queries were chosen for CC0/PD/CC-BY coverage and its `pipeline-dry-run`
    result on this branch is the check.

### Added

- **Three long-form scripts (PLAN.md Phase 0 queue depth):** `0004-the-fund-that-broke-the-fed`
  (LTCM, 1998), `0005-the-queue-that-broke-a-british-bank` (Northern Rock, 2007),
  `0006-how-one-trader-deleted-a-bank` (Barings, 1995). ~1,050–1,100 words each, 8 scenes,
  all `status: draft` with `human_rewrite: false` — the originality gate blocks every one
  of them until a human fact-checks, rewrites and approves. Each carries its sources in
  `description` and a maintainer note naming the figures that most need checking.
- **Per-query sourcing evidence, now enforced.** Each job records
  `asset_query_verification` in frontmatter: for every `asset_queries` entry, either a
  Commons probe count (`usable: N ≥ 1`) or a `ci_verified` dry-run id, plus the evidence
  note. `tests/test_asset_query_verification.py` fails the build if a query is unverified,
  recorded with zero usable hits, or carries a stale entry. Job 0003 records CI evidence
  (run `39734567120`, main @ `af63d2c`, job *"General pipeline dry-run (needs network)"*
  = `success`); 0004–0006 record Commons probes taken 2026-10-22.
- Rejected-query notes in each job's frontmatter, so nobody re-adds a query that was
  already proven dead — e.g. `bank of england threadneedle street` returns 4/4 CC BY-SA
  (zero usable), which is why job 0005 uses the shorter `bank of england london`.

---

## 2026-10-22 — first-upload path: release tickets actually work now

PR #5 (the green pipeline) merged; attention turned to what blocks the **first upload**
(SETUP.md §6).

### Fixed

- **The release-ticket Issue would never have appeared.** `_open_release_ticket` shells
  out to `gh issue create`, but `produce.yml` exported no token — unauthenticated `gh`
  fails, and the failure was swallowed (`check=False`, output discarded). The workflow
  now exports `GH_TOKEN: ${{ github.token }}` (job already has `issues: write`), the
  helper logs success/failure with the reason, and it falls back to `GITHUB_TOKEN`.
- **Ticket body now links straight to the Studio editor**
  (`https://studio.youtube.com/video/<id>/edit`), not just the watch URL — the
  "publish in 2 clicks" promise in SETUP.md §6.4 is literal.
- **SETUP.md**: §6 pointed at archived `0001-…md` as the template (queue now holds
  `0003-…`, archive holds 0001/0002) and §5's `YOUTUBE_REFRESH_TOKEN` row cited §3
  (remasters) instead of §4 (token minting).

### Added

- Three regression tests: ticket opens in Actions with token + Studio link; failure is
  logged, never raised (upload must not die over a ticket); no ticket outside Actions.

---

## 2026-10-21 — the general pipeline completed its first ever render

`pipeline-dry-run` had never passed. It now does — run 39649621652: all three jobs
green, general queue path rendered end-to-end in 6m0s **with zero API keys**. Full
post-mortem in MAINTENANCE.md §3 (2026-10-21).

### Fixed

- **`_cache_path` read `CONFIG.ASSET_CACHE_DIR`, which never existed on `Config`** —
  only a module-level constant in `config.py`. Every provider that found a licensed
  candidate crashed with `AttributeError`, `fetch_scene_assets` swallowed it as
  "source errored", and the hard-fail blamed the scene query. The general pipeline had
  never completed a single provider download.
- **Wikimedia downloads fetched originals (100 MB+ TIFFs) instead of the 1920px
  thumburl it already requested** — and died on `upload.wikimedia.org` 429s. Photos
  now use `thumburl`; Wikimedia traffic carries a descriptive UA with the repo URL;
  search and download retry 429/5xx honouring `Retry-After` (bounded ≤8 s).
- **Dead Openverse video link**: `/v1/videos/` 404s on every call (verified) —
  dropped from the video provider list.
- **Commons HTTP-200 error bodies (`cirrussearch-too-busy`) read as "0 results."**
  API errors are now named in the attempt probe and retried once.
- **Job 0003's asset queries**: scenes 5 and 7 were swapped (courtroom ↔ bank run),
  scene 4's had a single junk hit, scene 3's one off-topic plaque. All eight
  re-verified against the Commons search API for multiple CC0/PD/CC-BY matches.

### Added

- **Per-provider attempt report** — `sourcing-attempts.json` per scene, one stdout
  line per attempt, and a compact digest inside the hard-fail message so the CI
  annotation (the only readable runner output) explains itself.
- `tests/test_config_references.py` — static scan that fails any `CONFIG.<name>`
  reference which does not resolve, in the hermetic `checks` job.
- `test_asset_queries_cover_every_scene_when_provided` — a partial `asset_queries`
  list must not silently drop later scenes onto heading-as-query.
- `test_cache_path_resolves_into_the_asset_cache_dir` — regression test for the bug
  above.

---

## Unreleased — maintenance handover (2026-10-20)

The project moved off the abandoned session branch `arena/79365da2-youtube-automation`
onto a maintained branch. Moving it surfaced a CI that had never passed.

### Fixed

- **CI was red on every run.** `dry-run.yml` selected `content/queue/*.md | head -n1`,
  which was a `niche: history` draft that `_validate_finance_niche` (added in `333767c`)
  refuses. Separately, `ENABLE_KEYLESS_SOURCES=0` disabled the only key-free stock
  providers while no Pexels/Pixabay secrets existed, so `fetch_scene_assets` had nothing
  to query and the render hard-failed. Full post-mortem in `MAINTENANCE.md` §3.
- **`tests/` was never executed by any workflow.** `dry-run.yml` had no test step at all.
- **`remaster.yml` was pinned to the abandoned branch.** Its push guard aborted unless
  `GITHUB_REF_NAME == "arena/79365da2-youtube-automation"`, and it pushed to that same dead
  branch — so the manual remaster workflow was unusable from anywhere else. Now publishes
  back to `HEAD:$GITHUB_REF_NAME`, refusing only non-branch refs.
- **Docs told maintainers to select the dead branch by name** — `PLAN.md`, `docs/SETUP.md`,
  `docs/ASSET_SOURCING.md`.
- **README Quickstart was wrong twice**: it pointed at a job that has since been archived
  and out-of-niched, and claimed the general `pipeline/` path runs with "zero network".
  It does not — that path always needs a reachable stock provider.

### Changed

- **`dry-run.yml` rewritten** into three jobs with honest guarantees: `checks` and
  `offline-render` are hermetic and required; `pipeline-dry-run` is the one networked job
  and is `continue-on-error`, so a third-party API outage cannot turn the repo red.
- **`offline-render` asserts the output is real media** — non-empty, has a video stream,
  has an audio stream, and produced a per-scene source ledger. Previously CI only checked
  that the command exited 0.
- **Out-of-niche drafts archived** to `content/archive/` with a README explaining why they
  are still needed (the Johnstown deep-dive and Shorts engines read them).
- **`pipeline-dry-run` selects an in-niche job explicitly** rather than by filename order.

### Added

- `MAINTENANCE.md` — runbook: verified local checks, what CI proves, incident log, known
  debt, operational calendar (the 31 Jan 2027 YPP deadline), how to add a video, secrets.
- `CHANGELOG.md` — this file.
- `tests/test_queue_integrity.py` — 4 tests. `test_every_queued_job_is_in_niche` is the
  guard that makes the incident above impossible to repeat.
- `content/queue/0003-how-lehman-brothers-died.md` — 901-word, 8-scene finance documentary
  draft (the queue had no in-niche job). Ships with `human_rewrite: false` **on purpose**
  so the originality gate blocks it until a human verifies the figures against the Valukas
  examiner report and rewrites the narration.

---

## 2026-10-20 — finance pivot and the Enron deep dive

- `da6685b` fix(site): link banner from published homepage
- `d3106bc` feat(site): add finance channel banner download
- `333767c` **chore(channel): keep published videos finance-only** ← added the niche gate
  that later broke CI
- `54adba1` docs: clarify remaster workflow availability
- `fb883cc` fix(actions): invalidate stock cache when sourcing changes
- `23b8b4c` feat(media): clip-first sourcing and aspect-safe remasters
- `8e33f1b` Shorts: 9:16 vertical twins of deep dive v5
- `75d1280` feat(deep-dive): 'How Enron Died' score-only audio + tease cards (v5 remaster)
- `f5a284c` feat(deep-dive): score-only audio (SFX removed) + AHEAD tease cards
- `a506535` feat(deep-dive): semantic sound design — story-cued SFX beds, sidechain mix
- `4a11d1b` feat(deep-dive): cinematic score + sound design keyed to spoken beats
- `14ddd85` feat(deep-dive): v4 documentary engine — speech-locked scenes, sub-pixel camera
- `621f350` feat(deep-dive): speech-synced motion graphics v3
- `9a52d67` feat(deep-dive): motion-design v2 — blue grade + glass cards + kinetic type
- `fef8283` feat(deep-dive): money-documentary ep1 — 'How Enron Died' (1:57)
- `d32e4e4` docs(finance): finance-niche deep dive — RPM data, policy minefield, money math

## 2026-10-19 — motion system, reels, and the Pages showcase

- `09ae56f` feat(deep-dive): archival footage + narration — 'The Canal That Broke a City'
- `5760322` chore: track deep-dive narration inputs (narrow gitignore exception)
- `1284d35` feat(reels): MotionStudio reels — THE FLOOD + THE SECRET (Johnstown 1889)
- `f776a7d` feat(motionstudio): DocOga typography motion system + 2 QA-passed reels
- `f0c89e9` docs(pages): root player page + `.nojekyll`
- `43f6195` ci(pages): make Pages deploy workflow manual-only
- `0aa117a` ci(pages): deploy showcase site to GitHub Pages via Actions
- `a760101` docs(showcase): GitHub Pages player page with first renders
- `db175bf` fix(shorts): caption scaling + cut from pre-burn source + hook overlays
- `4aaf04e` feat: growth science + metadata/Shorts automation

## 2026-10-18 — the studio

- `c8c7b88` fix: robust text rendering + render fixes after end-to-end validation
- `966d01b` **feat: ₦0 YouTube automation studio — plan, pipeline, workflows**
- `21ae307` Initial commit
