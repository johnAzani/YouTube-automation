# Where each channel stands (YouTube Analytics)

Written by `scripts/analytics_reader.py`. Do not edit: the next run rewrites it.
YouTube's figures run about two days behind. Revenue is never written here.

## Where the counted watch hours come from

Written by `pipeline/growth_score.py`; the detail is in `content/research/growth_score.json`. Hours watched in the Shorts feed do not count toward the Partner Program, so the doors below are the ones that do.

| Door | Hours, shared window |
| :--- | ---: |
| suggested | 58.7 |
| Shorts feed — does not count | 24.6 |
| yt search | 1.3 |
| home subs | 1.5 |
| other pages | 3.4 |
| playlist | 0 |
| notifications | 0.1 |
| ext url | 1.2 |
| direct unknown | 2 |
| channel page | 0.4 |
| sound pages | 0 |

**Counted: 60 hours (64.3% of all watch hours read).**

The threshold asks 71.2 hours a day for the 55 days left before it doubles; the channels run at 3.6 a day.

**Release length: 10 minutes.** the median view of a measured video is 10.6 minutes (across 11 videos); a release is not built longer than that

Night tail: `hold` — kept.

Long-form retention, median of videos with a reading: **10.8% watched**. A Short is excluded from this figure: a looping Short reports past 100%.

### Which thumbnail concept earns the click

Written by `pipeline/thumbnail_campaign.py`. The pack renders three concepts; a rotation puts a different one live on each release, so the click rate that follows can be compared across videos. A per-video Test & Compare is Studio-only: the Data API can neither open one nor read which variant won.

| Concept | Videos | Impressions | Click rate |
| :--- | ---: | ---: | ---: |
| hook | 58 | 1,315 | 1.7% |
| quiet | 58 | 1,041 | 1.4% |
| poster | 27 | 679 | 1.5% |

Leader: **hook** at 1.7% click rate.

### How long a release should be

A view is watched for a median of **10.6 minutes** across 11 measured videos. A release is not built longer than that, so length outside the prayer is time nobody spends.

The night tail is the problem: `10` — 94.1% of every published minute is never watched.

### What is actually reachable

Written by `pipeline/realistic_ceiling.py`. Every figure below is measured or is a documented level, never a promise.

| Lever | Hours a day |
| :--- | ---: |
| as it stands | 0.99 |
| click rate to 4% | 3.2 |
| watch time to 3 minutes and a 4% click rate | 3.2 |

The threshold asks 72.73 hours a day; the channels produce 0.986. With both format levers at their documented levels it would be 3.208. To reach the threshold at a 4% click rate and the measured watch time, YouTube would have to serve 10,324 impressions a day where it serves 455. Impressions are chosen by YouTube's recommendation system from how viewers respond, so that is the honest distance: it is reach, not metadata.

## Toward the Partner Program

| Channel | Subscribers (need 1,000) | Watch hours, 365 days (need 4,000) | Shorts views, 90 days (need 10,000,000) | Long-form hours a day, last 28 days (need 11) | Read |
| :--- | ---: | ---: | ---: | ---: | :--- |
| The Secret Place | 1,280 | 82.8 | 9,471 | 2.4 | 2026-12-08 |

Ads need the subscribers and either the watch hours or the Shorts views. Watch hours counted here are long-form and live only: time watched in the Shorts feed does not count. A year of the daily figure in the last column is what the 365-day total becomes. YouTube Studio's Earn page holds the official count.

Not granted Analytics access yet: The Morning Altar, The Midday Watch, The Midnight Watch, The Family Altar, The Healing Balm, The Provision Table, The Covenant Shield, The Praise Garden, The Guided Path.

## The Secret Place

Last 28 days (2026-11-10 to 2026-12-08): 7,848 views, 97.1 watch hours (68 long-form and live, 29.1 Shorts). Over 365 days: 82.8 hours long-form and live, 88.8 hours Shorts.

Where viewers came from, last 28 days:

| Source | Views | Watch hours |
| :--- | ---: | ---: |
| Shorts feed | 6,962 | 27.5 |
| YouTube search | 351 | 1.3 |
| Suggested videos | 283 | 59.4 |
| Home and subscriptions | 121 | 1.5 |
| Other YouTube pages | 59 | 3.5 |
| Channel page | 22 | 0.4 |
| Other sites and apps | 21 | 1.3 |
| Notifications | 10 | 0.1 |
| Direct or unknown | 7 | 2 |
| Playlists | 3 | 0 |
| Shorts sound pages | 1 | 0 |

What viewers typed into YouTube search to find this channel, last 90 days:

| Words typed | Views | Watch hours |
| :--- | ---: | ---: |
| psalm 91 | 8 | 0.02 |
| psalm 31 | 7 | 0.15 |
| grace for purpose night prayer today | 5 | 0.08 |
| psalm 27 explained | 4 | 0.05 |
| divine office night prayer for today | 2 | 0.02 |
| night prayer before going to bed | 2 | 0 |
| numbers 6 24 26 | 2 | 0 |
| psalm 34 | 2 | 0 |
| psalm 42 | 2 | 0 |
| psalms 91 | 2 | 0 |
| psalmul 91 | 2 | 0 |
| 91 psalm | 1 | 0 |
| 91 psalm prayer | 1 | 0 |

12 other search(es) in YouTube's top 25 were not about prayer or scripture and are not listed.

Videos by watch time, 365 days (up to 50):

| Video | Watch hours | Views | Average watched |
| :--- | ---: | ---: | ---: |
| [When Exhaustion Weighs on Your Soul: Isaiah 40:28-31](https://youtu.be/XLXi986WZ_k) | 20.8 | 64 | 19:51 (10.8%) |
| [Bedtime Prayer for a Troubled Heart: John 14:27 / The Secret Place](https://youtu.be/uGkV42GvplM) | 10.6 | 50 | 13:32 (7.2%) |
| [Bedtime Prayer for Anxiety and Overthinking: Philippians 4:6-7](https://youtu.be/YsHGDAO8uRE) | 7.1 | 9 | 47:33 (25.4%) |
| [Night Prayer When Dread Keeps You Awake: 2 Timothy 1:7](https://youtu.be/IhL8prNsgaU) | 6.5 | 16 | 39:08 (21%) |
| [Bedtime Prayer When You Are Worn Out: Matthew 11:28-30](https://youtu.be/EmLY_qhrc7c) | 6.3 | 32 | 19:03 (10.2%) |
| [Night Prayer to Quiet a Racing Mind: Isaiah 26:3-4 / The Secret Place](https://youtu.be/t00bsmMtC-s) | 4.8 | 70 | 8:47 (4.7%) |
| [When the Night Feels Too Dark: Psalm 139:11-12 / The Secret Place](https://youtu.be/VPAFfGNkCGs) | 2.8 | 18 | 10:34 (5.7%) |
| [Say This Psalm 23 Prayer Before You Sleep / Divine Peace #Shorts](https://youtu.be/kLgHN57fb1w) | 2.1 | 260 | 1:17 (146%) |
| [Bedtime Prayer to Let Go of Worry: 1 Peter 5:7 / The Secret Place](https://youtu.be/mzA1qTbk1Kc) | 2.1 | 19 | 5:26 (2.9%) |
| [Say This Psalm 27 Prayer Before You Sleep / Fear No Evil #Shorts](https://youtu.be/KkPAtMLoGf4) | 2 | 394 | 0:46 (75.4%) |
| [Say This Psalm 62:1-2 Prayer Before You Sleep / The Secret Place #Sho…](https://youtu.be/-kl7Qg8lQhk) | 1.9 | 111 | 3:34 (363%) |
| [Say This Psalm 16:7-8 Prayer Before You Sleep / Never Be Moved #Shorts](https://youtu.be/d0Et8L_6y1o) | 1.8 | 139 | 1:52 (191%) |
| [Say This Psalm 93:3-4 Prayer Before You Sleep / When Waves Of Worry R…](https://youtu.be/O4uINX96Gfg) | 1.7 | 502 | 0:32 (61.1%) |
| [Night Prayer When You Feel Afraid: Isaiah 41:10 / The Secret Place](https://youtu.be/nBujp4zoTCk) | 1.6 | 38 | 4:42 (2.5%) |
| [Say This John 14:27 Prayer Before You Sleep / The Secret Place #Shorts](https://youtu.be/dmwIvRt6Ve8) | 1.5 | 177 | 1:04 (109%) |
| [Say This Isaiah 4:6 Prayer Before You Sleep / Still Lingers Tonight #…](https://youtu.be/1F8xzDrq99s) | 1.4 | 243 | 1:30 (193%) |
| [Say This Psalm 42:8 Prayer Before You Sleep / He Is With You #Shorts](https://youtu.be/D4SsfbWpMK4) | 1.3 | 118 | 1:47 (238%) |
| [Say This John 14:1-3 Prayer Before You Sleep / Your Tired Soul #Shorts](https://youtu.be/SAA1fLyeNgo) | 0.98 | 241 | 0:32 (72.8%) |
| [Say This Leviticus 26:6 Prayer Before You Sleep / A Short Prayer #Sho…](https://youtu.be/c4EVIjtAmxo) | 0.92 | 221 | 0:46 (83.9%) |
| [Psalm 91:11-12 Night Prayer / Angels Guard Your Home & Sleep](https://youtu.be/dgvGl0EZyYE) | 0.92 | 26 | 2:30 (39.5%) |
| [Say This Psalm 16:9 Prayer Before You Sleep / Night Prayer #Shorts](https://youtu.be/XWHT0VMYfCI) | 0.9 | 209 | 0:40 (68.2%) |
| [Say This Psalm 56:3 Prayer Before You Sleep / The Secret Place #Shorts](https://youtu.be/uSsaVvsLsfU) | 0.9 | 195 | 0:32 (63.1%) |
| [Say This Psalm 91 Prayer Before You Sleep / Divine Protection #Shorts](https://youtu.be/SG69BbNlfRw) | 0.83 | 267 | 0:25 (64.9%) |
| [Say This Isaiah 52:12 Prayer Before You Sleep / Lay Down The Racing T…](https://youtu.be/DOQWdVgp6CU) | 0.82 | 356 | 0:27 (60.3%) |
| [Say This Isaiah 30:15 Prayer Before You Sleep / Isaiah 30:15 #Shorts](https://youtu.be/57j_VQcPFlI) | 0.77 | 82 | 1:21 (150%) |
| [Say This Psalm 18:2 Prayer Before You Sleep / Safe Stronghold #Shorts](https://youtu.be/jhOlEJvNg-0) | 0.73 | 126 | 0:54 (98.8%) |
| [Say This Matthew 14:23 Prayer Before You Sleep / Sleep In Peace #Shor…](https://youtu.be/XePg14eJEss) | 0.68 | 281 | 0:27 (60.2%) |
| [Say This Philippians 4:6-7 Prayer Before You Sleep / Tonight #Shorts](https://youtu.be/QHm6Z2sfpnc) | 0.67 | 115 | 0:45 (66%) |
| [Say This Psalm 4:4 Prayer Before You Sleep / Commune With Your Heart…](https://youtu.be/fsnBaSiXhHY) | 0.67 | 123 | 0:37 (69.5%) |
| [Say This Exodus 18:23 Prayer Before You Sleep / Release The Weight To…](https://youtu.be/2Cwr_lTZF10) | 0.65 | 210 | 0:27 (54.1%) |
| [Say This Deuteronomy 12:10 Prayer Before You Sleep / When The Noise F…](https://youtu.be/y7AnyoE8ZpU) | 0.65 | 224 | 0:41 (96.2%) |
| [Say This 1 Thessalonians 5:23 Prayer Before You Sleep / When Your Hea…](https://youtu.be/oGH9GnU6VW8) | 0.62 | 281 | 0:26 (51.4%) |
| [Psalm 91 Night Prayer for Protection While You Sleep (Full KJV)](https://youtu.be/n9-rm8KCtEk) | 0.6 | 13 | 2:49 (39.6%) |
| [Say This Psalm 31:5 Prayer Before You Sleep / Redeemed In Peace #Shor…](https://youtu.be/nHTVsgHaLpE) | 0.58 | 99 | 0:44 (70.8%) |
| [Say This 3 John 1:14 Prayer Before You Sleep / The Distance You Carry…](https://youtu.be/Xb3vGFMg8oo) | 0.58 | 180 | 0:29 (58.3%) |
| [Say This 1 Peter 5:7 Prayer Before You Sleep / 1 Peter 5:7 #Shorts](https://youtu.be/GQT7eKz9MAE) | 0.57 | 120 | 0:35 (81.3%) |
| [Say This Psalm 37:7 Prayer Before You Sleep / The Secret Place #Shorts](https://youtu.be/5ekShDmycic) | 0.53 | 55 | 1:24 (124%) |
| [Say This Psalm 34 Prayer Before You Sleep / Angels Stand Watch #Shorts](https://youtu.be/fTYu1V5GHUE) | 0.53 | 129 | 0:49 (91.9%) |
| [Say This Job 5:24 Prayer Before You Sleep / When Quiet Rooms Cannot R…](https://youtu.be/pIWre3XDB7o) | 0.53 | 234 | 0:20 (41.2%) |
| [Return Unto Thy Rest: Psalm 116:7 / The Secret Place](https://youtu.be/x5k-dNPB00A) | 0.52 | 7 | 5:15 (64.8%) |
| [Say This Psalm 139:11-12 Prayer Before You Sleep / The Secret Place #…](https://youtu.be/avnYVdvDmkc) | 0.48 | 54 | 1:02 (99.7%) |
| [Say This Psalm 103:1-5 Prayer Before You Sleep / Night Prayer #Shorts](https://youtu.be/y1Vt4YVBLdQ) | 0.47 | 78 | 0:58 (100%) |
| [The Gift of Rest When You Cannot Switch Off: Psalm 127:2](https://youtu.be/Xm-rzQ701_4) | 0.45 | 3 | 9:01 (95.4%) |
| [Say This Isaiah 41:10 Prayer Before You Sleep / The Secret Place #Sho…](https://youtu.be/nZO6mwej0Is) | 0.43 | 70 | 0:42 (68.7%) |

#### What was started, and what was actually watched

Of 7,446 plays across the 41 most-viewed videos, **2,473 were engaged views** — plays that lasted rather than started. That 33.2% is the nearest thing the Analytics API offers to YouTube Studio's "viewed vs swiped away"; Studio does not expose that figure to any API, so it is a proxy, not the number itself.

| Video | Views | Engaged | Average watched |
| :--- | ---: | ---: | ---: |
| [O4uINX96Gfg](https://youtu.be/O4uINX96Gfg) | 502 | 165 | 0:32 (61.1%) |
| [KkPAtMLoGf4](https://youtu.be/KkPAtMLoGf4) | 394 | 146 | 0:46 (75.4%) |
| [DOQWdVgp6CU](https://youtu.be/DOQWdVgp6CU) | 356 | 95 | 0:27 (60.3%) |
| [XePg14eJEss](https://youtu.be/XePg14eJEss) | 281 | 77 | 0:27 (60.2%) |
| [oGH9GnU6VW8](https://youtu.be/oGH9GnU6VW8) | 281 | 71 | 0:26 (51.4%) |
| [SG69BbNlfRw](https://youtu.be/SG69BbNlfRw) | 267 | 108 | 0:25 (64.9%) |
| [kLgHN57fb1w](https://youtu.be/kLgHN57fb1w) | 260 | 96 | 1:17 (146%) |
| [1F8xzDrq99s](https://youtu.be/1F8xzDrq99s) | 243 | 53 | 1:30 (193%) |
| [SAA1fLyeNgo](https://youtu.be/SAA1fLyeNgo) | 241 | 103 | 0:32 (72.8%) |
| [pIWre3XDB7o](https://youtu.be/pIWre3XDB7o) | 234 | 75 | 0:20 (41.2%) |
| [y7AnyoE8ZpU](https://youtu.be/y7AnyoE8ZpU) | 224 | 50 | 0:41 (96.2%) |
| [c4EVIjtAmxo](https://youtu.be/c4EVIjtAmxo) | 221 | 67 | 0:46 (83.9%) |
| [WSdd3RieIvU](https://youtu.be/WSdd3RieIvU) | 213 | 54 | 0:23 (86.9%) |
| [2Cwr_lTZF10](https://youtu.be/2Cwr_lTZF10) | 210 | 77 | 0:27 (54.1%) |
| [XWHT0VMYfCI](https://youtu.be/XWHT0VMYfCI) | 209 | 70 | 0:40 (68.2%) |

Thumbnails, 2026-10-15 to 2026-12-06 (50 days of YouTube's daily reach files): shown 22,667 times, clicked 280 times, a click rate of 1.2%.
A thumbnail is counted where YouTube shows one (search, home, suggested, the channel page). The Shorts feed shows none, so Shorts watched there are not in these figures.

Videos by times shown (up to 25):

| Video | Thumbnail shown | Clicks | Click rate |
| :--- | ---: | ---: | ---: |
| [Night Prayer to Quiet a Racing Mind: Isaiah 26:3-4 / The Secret Place](https://youtu.be/t00bsmMtC-s) | 1,866 | 19 | 1% |
| [Bedtime Prayer When You Are Worn Out: Matthew 11:28-30](https://youtu.be/EmLY_qhrc7c) | 1,796 | 14 | 0.78% |
| [Night Prayer When Dread Keeps You Awake: 2 Timothy 1:7](https://youtu.be/IhL8prNsgaU) | 1,749 | 7 | 0.4% |
| [When Exhaustion Weighs on Your Soul: Isaiah 40:28-31](https://youtu.be/XLXi986WZ_k) | 1,446 | 37 | 2.6% |
| [Bedtime Prayer for a Troubled Heart: John 14:27 / The Secret Place](https://youtu.be/uGkV42GvplM) | 1,422 | 36 | 2.5% |
| [When the Night Feels Too Dark: Psalm 139:11-12 / The Secret Place](https://youtu.be/VPAFfGNkCGs) | 1,352 | 10 | 0.74% |
| [Bedtime Prayer for Anxiety and Overthinking: Philippians 4:6-7](https://youtu.be/YsHGDAO8uRE) | 1,220 | 5 | 0.41% |
| [Night Prayer When You Feel Afraid: Isaiah 41:10 / The Secret Place](https://youtu.be/nBujp4zoTCk) | 1,104 | 18 | 1.6% |
| [Bedtime Prayer to Let Go of Worry: 1 Peter 5:7 / The Secret Place](https://youtu.be/mzA1qTbk1Kc) | 754 | 9 | 1.2% |
| [Psalm 91:11-12 Night Prayer / Angels Guard Your Home & Sleep](https://youtu.be/dgvGl0EZyYE) | 589 | 18 | 3.1% |
| [Resting in the Presence of God: Psalm 134:1-3 / The Secret Place](https://youtu.be/3b3lIx6_5rE) | 361 | 8 | 2.2% |
| [Counting Your Blessings Before You Sleep: Psalm 103:1-5](https://youtu.be/KD-wvpqKaD4) | 260 | 3 | 1.1% |
| [When Your Soul Is Exhausted: Psalm 23 / The Secret Place](https://youtu.be/LFFs7Nwy_p0) | 237 | 1 | 0.42% |
| [Overwhelmed and Weary at Night: Psalm 61:2-4 / The Secret Place](https://youtu.be/srqA20HQhko) | 217 | 1 | 0.46% |
| [Psalm 91 Night Prayer for Protection While You Sleep (Full KJV)](https://youtu.be/n9-rm8KCtEk) | 215 | 8 | 3.7% |
| [Psalm 37:7 Bedtime Prayer / Rest in the Lord & Fret Not](https://youtu.be/sAyMduXhoeQ) | 205 | 5 | 2.4% |
| [Safe in the Shadow of His Wings: Psalm 17:8 / The Secret Place](https://youtu.be/cA1314itcP8) | 200 | 4 | 2% |
| [Return Unto Thy Rest: Psalm 116:7 / The Secret Place](https://youtu.be/x5k-dNPB00A) | 197 | 3 | 1.5% |
| [Say This Psalm 121 Prayer Before You Sleep / He Who Keeps You #Shorts](https://youtu.be/xkpfupurX-0) | 179 | 0 | 0% |
| [Rest for the Mind at Midnight: Psalm 119:55 / The Secret Place](https://youtu.be/4EE5JSVJeCY) | 174 | 2 | 1.1% |
| [Say This Matthew 6:34 Prayer Before You Sleep / The Secret Place #Sho…](https://youtu.be/EiF_FNNAhCU) | 169 | 1 | 0.59% |
| [Surrendering the Weight of This Day: Psalm 141:2 / The Secret Place](https://youtu.be/txHWEggQ_XY) | 167 | 2 | 1.2% |
| [Under the Shadow of His Wings: Psalm 36:7 / The Secret Place](https://youtu.be/EtCssATiyHE) | 161 | 4 | 2.5% |
| [When Your Soul Refuses Comfort: Psalm 77:6 / The Secret Place](https://youtu.be/iloryqdQ3NY) | 156 | 6 | 3.9% |
| [pbpPdG7_DQk](https://youtu.be/pbpPdG7_DQk) | 153 | 3 | 2% |

## What each channel is trying in its titles

A phrase comes from the words viewers typed into YouTube search, or from wording shared by the titles of the most-watched videos of the channel's kind. It is offered to the title writer and judged by the channel's own long prayers, each counted once at a few days old: kept when titles with it drew clearly more views a video, dropped when they drew clearly fewer (`pipeline/lessons.py`). No two channels try the same phrase.

| Channel | Phrase | Where it came from | Now | Long prayers with / without | Views with / without | Since |
| :--- | :--- | :--- | :--- | ---: | ---: | :--- |
| The Secret Place | s presence | titles of the most-watched videos of this kind | being tried | 0 / 0 | 0 / 0 | 2026-12-08 |
| The Morning Altar | day with god | titles of the most-watched videos of this kind | being tried | 2 / 22 | 30 / 161 | 2026-11-17 |
| The Morning Altar | morning worship | titles of the most-watched videos of this kind | being tried | 0 / 24 | 0 / 191 | 2026-11-17 |
| The Morning Altar | worship songs | titles of the most-watched videos of this kind | being tried | 0 / 5 | 0 / 61 | 2026-12-01 |
| The Midday Watch | morning prayer | titles of the most-watched videos of this kind | being tried | 0 / 27 | 0 / 96 | 2026-11-17 |
| The Midday Watch | start your day | titles of the most-watched videos of this kind | being tried | 0 / 27 | 0 / 96 | 2026-11-17 |
| The Midday Watch | blessed morning | titles of the most-watched videos of this kind | being tried | 0 / 20 | 0 / 55 | 2026-11-24 |
| The Provision Table | financial breakthrough | titles of the most-watched videos of this kind | being tried | 0 / 26 | 0 / 153 | 2026-11-17 |
| The Provision Table | carry this scripture | titles of the most-watched videos of this kind | being tried | 0 / 26 | 0 / 153 | 2026-11-17 |
| The Provision Table | breakthrough comes | titles of the most-watched videos of this kind | being tried | 0 / 26 | 0 / 153 | 2026-11-17 |
| The Covenant Shield | holy spirit | titles of the most-watched videos of this kind | being tried | 0 / 18 | 0 / 60 | 2026-11-24 |
| The Covenant Shield | s protection | titles of the most-watched videos of this kind | being tried | 0 / 0 | 0 / 0 | 2026-12-08 |
| The Praise Garden | thanksgiving worship | titles of the most-watched videos of this kind | kept | 5 / 18 | 38 / 113 | 2026-11-17 |
| The Praise Garden | day with jesus | titles of the most-watched videos of this kind | being tried | 0 / 5 | 0 / 46 | 2026-12-01 |
| The Praise Garden | music for prayer | titles of the most-watched videos of this kind | being tried | 0 / 5 | 0 / 46 | 2026-12-01 |
| The Praise Garden | bible study | titles of the most-watched videos of this kind | being tried | 0 / 1 | 0 / 10 | 2026-12-04 |
| The Guided Path | prayer for peace | titles of the most-watched videos of this kind | being tried | 0 / 16 | 0 / 98 | 2026-11-24 |
| The Guided Path | train your spirit | titles of the most-watched videos of this kind | being tried | 0 / 0 | 0 / 0 | 2026-12-08 |
