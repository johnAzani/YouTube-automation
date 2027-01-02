# Where each channel stands (YouTube Analytics)

Written by `scripts/analytics_reader.py`. Do not edit: the next run rewrites it.
YouTube's figures run about two days behind. Revenue is never written here.

## Where the counted watch hours come from

Written by `pipeline/growth_score.py`; the detail is in `content/research/growth_score.json`. Hours watched in the Shorts feed do not count toward the Partner Program, so the doors below are the ones that do.

| Door | Hours, shared window |
| :--- | ---: |
| suggested | 6.9 |
| Shorts feed — does not count | 27.1 |
| yt search | 1.2 |
| home subs | 0.85 |
| other pages | 0.98 |
| playlist | 0.18 |
| notifications | 0 |
| ext url | 0.1 |
| direct unknown | 0.17 |
| channel page | 0.1 |
| sound pages | 0 |

**Counted: 8.3 hours (22% of all watch hours read).**

The threshold asks 135 hours a day for the 29 days left before it doubles; the channels run at 1.4 a day.

**Release length: 8 minutes.** the median view of a measured video is 8.8 minutes (across 13 videos); a release is not built longer than that

Night tail: `hold` — kept.

Long-form retention, median of videos with a reading: **15.8% watched**. A Short is excluded from this figure: a looping Short reports past 100%.

### Which thumbnail concept earns the click

Written by `pipeline/thumbnail_campaign.py`. The pack renders three concepts; a rotation puts a different one live on each release, so the click rate that follows can be compared across videos. A per-video Test & Compare is Studio-only: the Data API can neither open one nor read which variant won.

| Concept | Videos | Impressions | Click rate |
| :--- | ---: | ---: | ---: |
| hook | 413 | 7,177 | 0% |
| quiet | 58 | 1,075 | 0% |
| poster | 27 | 701 | 0% |

Leader: **hook** at 0% click rate.

### How long a release should be

A view is watched for a median of **8.8 minutes** across 13 measured videos. A release is not built longer than that, so length outside the prayer is time nobody spends.

The night tail is the problem: `8` — 95.1% of every published minute is never watched.

### What is actually reachable

Written by `pipeline/realistic_ceiling.py`. Every figure below is measured or is a documented level, never a promise.

| Lever | Hours a day |
| :--- | ---: |
| as it stands | 1.4 |
| click rate to 4% | 2.7 |
| watch time to 3 minutes and a 4% click rate | 2.7 |

The threshold asks 137.93 hours a day; the channels produce 1.44. With both format levers at their documented levels it would be 2.703. To reach the threshold at a 4% click rate and the measured watch time, YouTube would have to serve 23,555 impressions a day where it serves 461. Impressions are chosen by YouTube's recommendation system from how viewers respond, so that is the honest distance: it is reach, not metadata.

## Toward the Partner Program

| Channel | Subscribers (need 1,000) | Watch hours, 365 days (need 4,000) | Shorts views, 90 days (need 10,000,000) | Long-form hours a day, last 28 days (need 11) | Read |
| :--- | ---: | ---: | ---: | ---: | :--- |
| The Secret Place | 1,330 | 91 | 15,711 | 0.33 | 2027-01-02 |

Ads need the subscribers and either the watch hours or the Shorts views. Watch hours counted here are long-form and live only: time watched in the Shorts feed does not count. A year of the daily figure in the last column is what the 365-day total becomes. YouTube Studio's Earn page holds the official count.

Not granted Analytics access yet: The Morning Altar, The Midday Watch, The Midnight Watch, The Family Altar, The Healing Balm, The Provision Table, The Covenant Shield, The Praise Garden, The Guided Path.

## The Secret Place

Last 28 days (2026-12-05 to 2027-01-02): 7,609 views, 35.1 watch hours (9.2 long-form and live, 25.9 Shorts). Over 365 days: 91 hours long-form and live, 110 hours Shorts.

Where viewers came from, last 28 days:

| Source | Views | Watch hours |
| :--- | ---: | ---: |
| Shorts feed | 7,060 | 24.8 |
| YouTube search | 297 | 1.2 |
| Suggested videos | 130 | 6.7 |
| Other YouTube pages | 52 | 0.97 |
| Home and subscriptions | 38 | 0.85 |
| Other sites and apps | 20 | 0.1 |
| Direct or unknown | 6 | 0.17 |
| Channel page | 2 | 0.1 |
| Playlists | 2 | 0.18 |
| Notifications | 1 | 0 |
| Shorts sound pages | 1 | 0 |

What viewers typed into YouTube search to find this channel, last 90 days:

| Words typed | Views | Watch hours |
| :--- | ---: | ---: |
| psalm 91 | 8 | 0.02 |
| psalm 112 | 7 | 0.17 |
| psalm 31 | 7 | 0.15 |
| grace for purpose night prayer today | 5 | 0.08 |
| bedtime prayer | 4 | 0 |
| psalm 27 explained | 4 | 0.05 |
| 5 30 time to pray | 3 | 0 |
| isaiah 27 | 3 | 0 |
| 1 timothy 2 | 2 | 0 |
| 9pm prayer | 2 | 0 |
| divine office night prayer for today | 2 | 0.02 |
| ephesians 2 | 2 | 0 |

13 other search(es) in YouTube's top 25 were not about prayer or scripture and are not listed.

Videos by watch time, 365 days (up to 50):

| Video | Watch hours | Views | Average watched |
| :--- | ---: | ---: | ---: |
| [When Exhaustion Weighs on Your Soul: Isaiah 40:28-31](https://youtu.be/XLXi986WZ_k) | 20.8 | 65 | 19:28 (10.6%) |
| [Bedtime Prayer for a Troubled Heart: John 14:27 / The Secret Place](https://youtu.be/uGkV42GvplM) | 10.6 | 50 | 13:32 (7.2%) |
| [Bedtime Prayer for Anxiety and Overthinking: Philippians 4:6-7](https://youtu.be/YsHGDAO8uRE) | 7.1 | 9 | 47:33 (25.4%) |
| [Night Prayer When Dread Keeps You Awake: 2 Timothy 1:7](https://youtu.be/IhL8prNsgaU) | 6.5 | 16 | 39:08 (21%) |
| [Bedtime Prayer When You Are Worn Out: Matthew 11:28-30](https://youtu.be/EmLY_qhrc7c) | 6.3 | 32 | 19:03 (10.2%) |
| [Night Prayer to Quiet a Racing Mind: Isaiah 26:3-4 / The Secret Place](https://youtu.be/t00bsmMtC-s) | 4.8 | 70 | 8:47 (4.7%) |
| [When the Night Feels Too Dark: Psalm 139:11-12 / The Secret Place](https://youtu.be/VPAFfGNkCGs) | 2.8 | 18 | 10:34 (5.7%) |
| [Say This Psalm 112:7 Prayer Before You Sleep / When Bad News Threaten…](https://youtu.be/eh9-JanGD34) | 2.8 | 459 | 0:54 (105%) |
| [Say This Psalm 23 Prayer Before You Sleep / Divine Peace #Shorts](https://youtu.be/kLgHN57fb1w) | 2.1 | 260 | 1:17 (146%) |
| [Bedtime Prayer to Let Go of Worry: 1 Peter 5:7 / The Secret Place](https://youtu.be/mzA1qTbk1Kc) | 2.1 | 20 | 5:03 (2.7%) |
| [Say This Psalm 27 Prayer Before You Sleep / Fear No Evil #Shorts](https://youtu.be/KkPAtMLoGf4) | 2 | 394 | 0:46 (75.4%) |
| [Say This Psalm 62:1-2 Prayer Before You Sleep / The Secret Place #Sho…](https://youtu.be/-kl7Qg8lQhk) | 1.9 | 113 | 3:31 (358%) |
| [Say This Psalm 16:7-8 Prayer Before You Sleep / Never Be Moved #Shorts](https://youtu.be/d0Et8L_6y1o) | 1.8 | 139 | 1:52 (191%) |
| [Say This Psalm 93:3-4 Prayer Before You Sleep / When Waves Of Worry R…](https://youtu.be/O4uINX96Gfg) | 1.7 | 503 | 0:32 (61.1%) |
| [Night Prayer When You Feel Afraid: Isaiah 41:10 / The Secret Place](https://youtu.be/nBujp4zoTCk) | 1.6 | 38 | 4:42 (2.5%) |
| [Say This Hebrews 4:10 Prayer Before You Sleep / Bedtime Prayer #Shorts](https://youtu.be/uExpgZeU6zk) | 1.6 | 415 | 0:30 (67.2%) |
| [Say This John 14:27 Prayer Before You Sleep / The Secret Place #Shorts](https://youtu.be/dmwIvRt6Ve8) | 1.5 | 177 | 1:04 (109%) |
| [Say This Isaiah 4:6 Prayer Before You Sleep / Still Lingers Tonight #…](https://youtu.be/1F8xzDrq99s) | 1.5 | 297 | 1:18 (167%) |
| [Say This Psalm 42:8 Prayer Before You Sleep / He Is With You #Shorts](https://youtu.be/D4SsfbWpMK4) | 1.3 | 119 | 1:47 (238%) |
| [Say This Ephesians 2:14 Prayer Before You Sleep / Tension Divides You…](https://youtu.be/lBOtD3iSuD8) | 1.2 | 197 | 0:51 (90.4%) |
| [Light in the Dark When You Are Alone: Exodus 13:21 / The Secret Place](https://youtu.be/vgtedtN7U-c) | 1.2 | 16 | 4:50 (40.3%) |
| [Say This John 13:23 Prayer Before You Sleep / Heavy Thoughts At Night…](https://youtu.be/Iwgmr9OBRss) | 1.1 | 322 | 0:29 (63.6%) |
| [Psalm 91:11-12 Night Prayer / Angels Guard Your Home & Sleep](https://youtu.be/dgvGl0EZyYE) | 1 | 29 | 2:28 (38.9%) |
| [Say This John 14:1-3 Prayer Before You Sleep / Your Tired Soul #Shorts](https://youtu.be/SAA1fLyeNgo) | 0.98 | 241 | 0:32 (72.8%) |
| [Psalm 91 Night Prayer for Protection While You Sleep (Full KJV)](https://youtu.be/n9-rm8KCtEk) | 0.97 | 17 | 3:25 (47.9%) |
| [Say This Exodus 20:11 Prayer Before You Sleep / Nighttime Prayer #Sho…](https://youtu.be/OolxLFT9uWY) | 0.97 | 183 | 0:40 (79.9%) |
| [Say This Leviticus 26:6 Prayer Before You Sleep / A Short Prayer #Sho…](https://youtu.be/c4EVIjtAmxo) | 0.9 | 219 | 0:45 (82.9%) |
| [Say This Hebrews 4:9 Prayer Before You Sleep / The Weight Still In Yo…](https://youtu.be/dp6l3_vH9xk) | 0.9 | 464 | 0:20 (42.6%) |
| [Say This Psalm 16:9 Prayer Before You Sleep / Night Prayer #Shorts](https://youtu.be/XWHT0VMYfCI) | 0.9 | 207 | 0:40 (68.2%) |
| [Say This Psalm 56:3 Prayer Before You Sleep / The Secret Place #Shorts](https://youtu.be/uSsaVvsLsfU) | 0.9 | 195 | 0:32 (63.1%) |
| [Say This Jeremiah 31:35 Prayer Before You Sleep / When The Mind Canno…](https://youtu.be/1a6o6bnCSg0) | 0.87 | 148 | 3:04 (377%) |
| [Say This Psalm 91 Prayer Before You Sleep / Divine Protection #Shorts](https://youtu.be/SG69BbNlfRw) | 0.83 | 268 | 0:25 (64.3%) |
| [Say This Psalm 9:9 Prayer Before You Sleep / When Minds Will Not Rest…](https://youtu.be/cU_hJZUjEYc) | 0.83 | 239 | 0:41 (81%) |
| [Say This Isaiah 52:12 Prayer Before You Sleep / Lay Down The Racing T…](https://youtu.be/DOQWdVgp6CU) | 0.83 | 357 | 0:27 (60.5%) |
| [Say This Psalm 142:3 Prayer Before You Sleep / When Tomorrow Feels Un…](https://youtu.be/L6sVJyZsACU) | 0.82 | 201 | 0:41 (79.4%) |
| [Say This Job 5:24 Prayer Before You Sleep / When Quiet Rooms Cannot R…](https://youtu.be/pIWre3XDB7o) | 0.78 | 272 | 0:26 (52.1%) |
| [Say This Isaiah 30:15 Prayer Before You Sleep / Isaiah 30:15 #Shorts](https://youtu.be/57j_VQcPFlI) | 0.77 | 82 | 1:21 (150%) |
| [Say This Colossians 1:20 Prayer Before You Sleep / Weighing On Your H…](https://youtu.be/E96OoeepbgE) | 0.75 | 65 | 1:43 (191%) |
| [Say This Psalm 18:2 Prayer Before You Sleep / Safe Stronghold #Shorts](https://youtu.be/jhOlEJvNg-0) | 0.73 | 126 | 0:54 (98.8%) |
| [Release What You Cannot Carry: Psalm 62:8 / The Secret Place](https://youtu.be/_RTlOit5oEQ) | 0.7 | 12 | 3:08 (38.3%) |
| [Say This Matthew 14:23 Prayer Before You Sleep / Sleep In Peace #Shor…](https://youtu.be/XePg14eJEss) | 0.68 | 280 | 0:27 (53.1%) |
| [Say This Philippians 4:6-7 Prayer Before You Sleep / Tonight #Shorts](https://youtu.be/QHm6Z2sfpnc) | 0.67 | 115 | 0:45 (66%) |
| [Say This Psalm 4:4 Prayer Before You Sleep / Commune With Your Heart…](https://youtu.be/fsnBaSiXhHY) | 0.67 | 124 | 0:37 (69.5%) |
| [Can Silence Turn To Song? / Say This Isaiah 14:7 Prayer Before You Sl…](https://youtu.be/tuWtfF31BTs) | 0.67 | 131 | 0:34 (71.1%) |
| [Say This Exodus 18:23 Prayer Before You Sleep / Release The Weight To…](https://youtu.be/2Cwr_lTZF10) | 0.65 | 207 | 0:27 (54.1%) |
| [Say This Deuteronomy 12:10 Prayer Before You Sleep / When The Noise F…](https://youtu.be/y7AnyoE8ZpU) | 0.65 | 223 | 0:41 (96.2%) |
| [Say This Genesis 28:21 Prayer Before You Sleep / A Prayer For Rest At…](https://youtu.be/mGnv9oZEPVg) | 0.65 | 242 | 0:33 (67.6%) |
| [Say This Job 11:19 Prayer Before You Sleep / When Fear Lingers #Shorts](https://youtu.be/nZ-nStQYuhw) | 0.63 | 368 | 0:28 (64.4%) |
| [Say This 1 Thessalonians 5:23 Prayer Before You Sleep / When Your Hea…](https://youtu.be/oGH9GnU6VW8) | 0.63 | 281 | 0:27 (52.2%) |
| [Surrendering the Weight of This Day: Psalm 141:2 / The Secret Place](https://youtu.be/txHWEggQ_XY) | 0.63 | 11 | 3:25 (46.4%) |

#### What was started, and what was actually watched

Of 11,142 plays across the 50 most-viewed videos, **3,585 were engaged views** — plays that lasted rather than started. That 32.2% is the nearest thing the Analytics API offers to YouTube Studio's "viewed vs swiped away"; Studio does not expose that figure to any API, so it is a proxy, not the number itself.

| Video | Views | Engaged | Average watched |
| :--- | ---: | ---: | ---: |
| [O4uINX96Gfg](https://youtu.be/O4uINX96Gfg) | 503 | 166 | 0:32 (61.1%) |
| [dp6l3_vH9xk](https://youtu.be/dp6l3_vH9xk) | 464 | 128 | 0:20 (42.6%) |
| [eh9-JanGD34](https://youtu.be/eh9-JanGD34) | 459 | 170 | 0:54 (105%) |
| [uExpgZeU6zk](https://youtu.be/uExpgZeU6zk) | 415 | 170 | 0:30 (67.2%) |
| [KkPAtMLoGf4](https://youtu.be/KkPAtMLoGf4) | 394 | 146 | 0:46 (75.4%) |
| [nZ-nStQYuhw](https://youtu.be/nZ-nStQYuhw) | 368 | 67 | 0:28 (64.4%) |
| [DOQWdVgp6CU](https://youtu.be/DOQWdVgp6CU) | 357 | 97 | 0:27 (60.5%) |
| [Iwgmr9OBRss](https://youtu.be/Iwgmr9OBRss) | 322 | 123 | 0:29 (63.6%) |
| [1F8xzDrq99s](https://youtu.be/1F8xzDrq99s) | 297 | 65 | 1:18 (167%) |
| [oGH9GnU6VW8](https://youtu.be/oGH9GnU6VW8) | 281 | 72 | 0:27 (52.2%) |
| [XePg14eJEss](https://youtu.be/XePg14eJEss) | 280 | 77 | 0:27 (53.1%) |
| [pIWre3XDB7o](https://youtu.be/pIWre3XDB7o) | 272 | 92 | 0:26 (52.1%) |
| [SG69BbNlfRw](https://youtu.be/SG69BbNlfRw) | 268 | 109 | 0:25 (64.3%) |
| [kLgHN57fb1w](https://youtu.be/kLgHN57fb1w) | 260 | 96 | 1:17 (146%) |
| [mGnv9oZEPVg](https://youtu.be/mGnv9oZEPVg) | 242 | 63 | 0:33 (67.6%) |

### Shorts by upload title, 365 days

| Opening | Shorts | Median views | Median % viewed | Subscribers gained / 1,000 views |
| :--- | ---: | ---: | ---: | ---: |
| Question first | 1 | 131 | 71.1% | 7.63 |
| Prayer first | 48 | 189.0 | 66.6% | 5.59 |

Only matched public Shorts in the top lists. Age, topic and selection can skew these results. A dash means unavailable, not zero.
Too few examples to compare: wait for at least 10 Shorts per opening.

Thumbnails, 2026-10-23 to 2026-12-31 (68 days of YouTube's daily reach files): shown 31,374 times; the click rate could not be settled from the file.
A thumbnail is counted where YouTube shows one (search, home, suggested, the channel page). The Shorts feed shows none, so Shorts watched there are not in these figures.

Videos by times shown (up to 25):

| Video | Thumbnail shown | Clicks | Click rate |
| :--- | ---: | ---: | ---: |
| [Night Prayer to Quiet a Racing Mind: Isaiah 26:3-4 / The Secret Place](https://youtu.be/t00bsmMtC-s) | 1,867 | not known | not known |
| [Bedtime Prayer When You Are Worn Out: Matthew 11:28-30](https://youtu.be/EmLY_qhrc7c) | 1,799 | not known | not known |
| [Night Prayer When Dread Keeps You Awake: 2 Timothy 1:7](https://youtu.be/IhL8prNsgaU) | 1,758 | not known | not known |
| [When Exhaustion Weighs on Your Soul: Isaiah 40:28-31](https://youtu.be/XLXi986WZ_k) | 1,447 | not known | not known |
| [Bedtime Prayer for a Troubled Heart: John 14:27 / The Secret Place](https://youtu.be/uGkV42GvplM) | 1,427 | not known | not known |
| [When the Night Feels Too Dark: Psalm 139:11-12 / The Secret Place](https://youtu.be/VPAFfGNkCGs) | 1,384 | not known | not known |
| [Bedtime Prayer for Anxiety and Overthinking: Philippians 4:6-7](https://youtu.be/YsHGDAO8uRE) | 1,225 | not known | not known |
| [Night Prayer When You Feel Afraid: Isaiah 41:10 / The Secret Place](https://youtu.be/nBujp4zoTCk) | 1,105 | not known | not known |
| [Bedtime Prayer to Let Go of Worry: 1 Peter 5:7 / The Secret Place](https://youtu.be/mzA1qTbk1Kc) | 748 | not known | not known |
| [Psalm 91:11-12 Night Prayer / Angels Guard Your Home & Sleep](https://youtu.be/dgvGl0EZyYE) | 596 | not known | not known |
| [Resting in the Presence of God: Psalm 134:1-3 / The Secret Place](https://youtu.be/3b3lIx6_5rE) | 363 | not known | not known |
| [Counting Your Blessings Before You Sleep: Psalm 103:1-5](https://youtu.be/KD-wvpqKaD4) | 339 | not known | not known |
| [Light in the Dark When You Are Alone: Exodus 13:21 / The Secret Place](https://youtu.be/vgtedtN7U-c) | 329 | not known | not known |
| [The Promise That Never Breaks: Hebrews 13:5-6 / The Secret Place](https://youtu.be/iZCi2rjW-xI) | 293 | not known | not known |
| [Say This Psalm 121 Prayer Before You Sleep / He Who Keeps You #Shorts](https://youtu.be/xkpfupurX-0) | 287 | not known | not known |
| [Release What You Cannot Carry: Psalm 62:8 / The Secret Place](https://youtu.be/_RTlOit5oEQ) | 277 | not known | not known |
| [Secure in the Dark: Job 11:18 / The Secret Place](https://youtu.be/SDvB3FJQjGY) | 262 | not known | not known |
| [The Presence of God in the Quiet Hour: 2 Corinthians 13:11](https://youtu.be/n5ZCy0kkRbI) | 252 | not known | not known |
| [When Your Soul Is Exhausted: Psalm 23 / The Secret Place](https://youtu.be/LFFs7Nwy_p0) | 238 | not known | not known |
| [Stopping the Busy Cycle of Your Mind: Exodus 20:11 / The Secret Place](https://youtu.be/Hj6Mn1Ynfs8) | 232 | not known | not known |
| [Heart Overwhelmed at Bedtime: Psalm 61:2-4 / The Secret Place](https://youtu.be/srqA20HQhko) | 223 | not known | not known |
| [Psalm 91 Night Prayer for Protection While You Sleep (Full KJV)](https://youtu.be/n9-rm8KCtEk) | 222 | not known | not known |
| [Safe in the Shadow of His Wings: Psalm 17:8 / The Secret Place](https://youtu.be/cA1314itcP8) | 215 | not known | not known |
| [Psalm 37:7 Bedtime Prayer / Rest in the Lord & Fret Not](https://youtu.be/sAyMduXhoeQ) | 208 | not known | not known |
| [Rest From Every Enemy Round About: Deuteronomy 12:10](https://youtu.be/OejSI9moULU) | 200 | not known | not known |

## What each channel is trying in its titles

A phrase comes from the words viewers typed into YouTube search, or from wording shared by the titles of the most-watched videos of the channel's kind. It is offered to the title writer and judged by the channel's own long prayers, each counted once at a few days old: kept when titles with it drew clearly more views a video, dropped when they drew clearly fewer (`pipeline/lessons.py`). No two channels try the same phrase.

| Channel | Phrase | Where it came from | Now | Long prayers with / without | Views with / without | Since |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| The Secret Place | s presence | titles of the most-watched videos of this kind | being tried | 0 / 44 | 0 / 154 | 2026-12-08 |
| The Morning Altar | day with god | titles of the most-watched videos of this kind | kept | 6 / 66 | 91 / 472 | 2026-11-17 |
| The Morning Altar | morning worship | titles of the most-watched videos of this kind | kept | 7 / 65 | 82 / 481 | 2026-11-17 |
| The Morning Altar | worship songs | titles of the most-watched videos of this kind | being tried | 0 / 53 | 0 / 433 | 2026-12-01 |
| The Midday Watch | morning prayer | titles of the most-watched videos of this kind | being tried | 0 / 74 | 0 / 292 | 2026-11-17 |
| The Midday Watch | start your day | titles of the most-watched videos of this kind | being tried | 0 / 74 | 0 / 292 | 2026-11-17 |
| The Midday Watch | blessed morning | titles of the most-watched videos of this kind | being tried | 0 / 67 | 0 / 251 | 2026-11-24 |
| The Midnight Watch | apostle joshua | titles of the most-watched videos of this kind | being tried | 0 / 28 | 0 / 73 | 2026-12-15 |
| The Family Altar | holy family | titles of the most-watched videos of this kind | being tried | 0 / 3 | 0 / 4 | 2026-12-29 |
| The Healing Balm | while you sleep | titles of the most-watched videos of this kind | being tried | 1 / 29 | 6 / 23 | 2026-12-15 |
| The Healing Balm | fall asleep | titles of the most-watched videos of this kind | being tried | 0 / 3 | 0 / 2 | 2026-12-29 |
| The Provision Table | financial breakthrough | titles of the most-watched videos of this kind | being tried | 0 / 70 | 0 / 410 | 2026-11-17 |
| The Provision Table | carry this scripture | titles of the most-watched videos of this kind | being tried | 0 / 70 | 0 / 410 | 2026-11-17 |
| The Provision Table | breakthrough comes | titles of the most-watched videos of this kind | being tried | 0 / 70 | 0 / 410 | 2026-11-17 |
| The Covenant Shield | holy spirit | titles of the most-watched videos of this kind | being tried | 0 / 59 | 0 / 209 | 2026-11-24 |
| The Covenant Shield | s protection | titles of the most-watched videos of this kind | being tried | 0 / 38 | 0 / 131 | 2026-12-08 |
| The Covenant Shield | before you start | titles of the most-watched videos of this kind | being tried | 0 / 3 | 0 / 0 | 2026-12-29 |
| The Praise Garden | thanksgiving worship | titles of the most-watched videos of this kind | kept | 8 / 62 | 43 / 297 | 2026-11-17 |
| The Praise Garden | day with jesus | titles of the most-watched videos of this kind | being tried | 0 / 52 | 0 / 235 | 2026-12-01 |
| The Praise Garden | music for prayer | titles of the most-watched videos of this kind | being tried | 0 / 52 | 0 / 235 | 2026-12-01 |
| The Praise Garden | bible study | titles of the most-watched videos of this kind | being tried | 0 / 48 | 0 / 199 | 2026-12-04 |
| The Guided Path | prayer for peace | titles of the most-watched videos of this kind | being tried | 4 / 59 | 34 / 461 | 2026-11-24 |
| The Guided Path | train your spirit | titles of the most-watched videos of this kind | being tried | 0 / 44 | 0 / 371 | 2026-12-08 |
