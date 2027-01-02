"""Tests for the closed-loop performance feedback engine ($0.00 lock)."""
from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import pytest

from pipeline.performance_feedback import (
    MIN_VIDEOS_FOR_SIGNAL,
    VideoPerformance,
    aggregate_themes,
    build_feedback_report,
    candidate_theme,
    classify_theme,
    compute_video_performance,
    extract_scripture,
    load_feedback_report,
    rank_candidates,
    write_feedback_report,
)


TODAY = date(2026, 11, 4)


def _snap(vid, title, views, likes, comments, published="2026-10-20", snapshot="2026-11-03"):
    return {
        "video_id": vid, "title": title, "views": views, "likes": likes,
        "comments": comments, "published_at": published, "snapshot_date": snapshot,
    }


def _index(vid, title, fmt="longform", published="2026-10-20"):
    return {
        "title": title, "format": fmt, "scripture": extract_scripture(title),
        "theme": classify_theme(title), "published_on": published,
    }


class TestClassification:
    def test_scripture_reference_wins_over_generic_keyword(self):
        # Psalm 91 is protection even though the title also says "peace".
        assert classify_theme("Psalm 91: Night Prayer of Peace and Protection") == "protection"

    def test_peace_rest_theme(self):
        assert classify_theme("Psalm 23: The Lord Is My Shepherd — Rest & Peace") == "peace_rest"

    def test_stillness_refuge(self):
        assert classify_theme("Psalm 46: Be Still & Know — God Is Our Refuge") == "stillness_refuge"

    def test_anxiety_peace_new_testament(self):
        assert classify_theme("Philippians 4: The Peace That Guards Heart and Mind") == "anxiety_peace"

    def test_fallback_general(self):
        assert classify_theme("A Random Title With No Scripture") == "general_prayer"

    def test_extract_scripture_normalises(self):
        assert extract_scripture("Psalms 91: Divine Protection") == "Psalm 91"
        assert extract_scripture("psalm 23 the lord is my shepherd") == "Psalm 23"
        assert extract_scripture("no scripture here") == ""


class TestVerseLevelClassification:
    """A theme tied to one verse must not swallow the rest of its chapter.

    On 1 December 2026 five published long-forms on The Morning Altar fell into
    `general_prayer`, the bucket the system uses when it cannot tell what a
    video is about. A video in that bucket is skipped by the theme ranking
    (`short_passage_ratio`, `rank_candidates`), so the automation could not
    learn from it and could not steer the brain by it. The fix names the
    passages. These tests hold the naming to the verse, so a later passage
    cannot quietly widen the theme.
    """

    def test_psalm_86_11_is_guidance(self):
        assert classify_theme(
            "Focus When Your Mind Is Scattered: Psalm 86:11 | The Morning Altar"
        ) == "daily_guidance_wisdom"

    def test_psalm_86_12_is_not_swept_into_that_theme(self):
        # Psalm 86:12 is a verse of praise ("With the upright shall I dwell"),
        # not a prayer to be taught the way. It must keep its own bucket.
        assert classify_theme(
            "Pray This Psalm 86:12 Prayer of Thanksgiving | Whole Heart #Shorts"
        ) != "daily_guidance_wisdom"

    def test_psalm_86_3_is_not_swept_into_that_theme(self):
        # Psalm 86:3 asks to be preserved in lovingkindness.
        assert classify_theme(
            "Say This Psalm 86:3 Prayer for Fresh Start at Sunrise | A Short Prayer"
        ) != "daily_guidance_wisdom"

    def test_ecclesiastes_11_6_is_a_morning_verse(self):
        # "In the morning sow thy seed..." (Ecclesiastes 11:6)
        assert classify_theme(
            "Faithful Work Today: Ecclesiastes 11:6 | The Morning Altar"
        ) == "morning_mercy_renewal"

    def test_job_38_12_is_a_morning_verse(self):
        # "Hast thou commanded the morning since thy days..." (Job 38:12)
        assert classify_theme(
            "Order for Your Day Before it Begins: Job 38:12 | The Morning Altar"
        ) == "morning_mercy_renewal"

    def test_genesis_28_16_is_a_morning_verse(self):
        # "Jacob rose up early in the morning" (Genesis 28:16-18)
        assert classify_theme(
            "The Presence of God in Your Morning: Genesis 28:16-18"
        ) == "morning_mercy_renewal"

    def test_psalm_17_15_is_a_morning_verse(self):
        # "I shall be satisfied, when I awake, with thy likeness" (Psalm 17:15)
        assert classify_theme(
            "Satisfied When I Awake: Psalm 17:15 | The Morning Altar"
        ) == "morning_mercy_renewal"

    def test_psalm_130_5_is_a_morning_verse(self):
        # "My soul waiteth for the Lord more than they that watch for the
        # morning" (Psalm 130:5) — the verse the morning is named after.
        assert classify_theme(
            "More Than They That Watch for the Morning: Psalm 130:5-6 | The Morning Altar"
        ) == "morning_mercy_renewal"

    def test_psalm_17_3_is_not_swept_into_that_theme(self):
        # Psalm 17:3 is a verse of accusation ("The adversary of my soul"), not
        # a prayer of satisfaction on waking. It must keep its own bucket.
        assert classify_theme(
            "Cleared of Accusation at Midnight: Psalm 17:3 | The Midnight Watch"
        ) != "morning_mercy_renewal"

    def test_a_chapter_reference_does_not_match_a_verse_keyword(self):
        # A title that names only the chapter must not be claimed by a theme
        # that was written for one verse of it.
        assert classify_theme("Ecclesiastes 11 Morning Prayer") != "morning_mercy_renewal"

    @pytest.mark.parametrize("title", [
        "The Promise to Those Who Seek Him First: Proverbs 8:17",
        "Man Goeth Forth Unto His Work: Psalm 104:22-23 | The Morning Altar",
    ])
    def test_new_morning_passages_are_ranked(self, title):
        assert classify_theme(title) == "morning_mercy_renewal"

    @pytest.mark.parametrize("title", ["Proverbs 8:18", "Psalm 104:21"])
    def test_new_morning_passages_do_not_claim_neighboring_verses(self, title):
        assert classify_theme(title) != "morning_mercy_renewal"

    def test_no_published_long_form_is_left_unranked(self):
        """The whole catalogue, not one title: every published long-form must
        land in a bucket the system can rank and steer by."""
        from pipeline.performance_feedback import load_published_index

        for cid in ("secret-place", "prayer2", "prayer3", "prayer4", "prayer5",
                    "prayer6", "prayer7", "prayer8", "prayer9", "prayer10"):
            index = load_published_index(channel_id=cid)
            longforms = [v for v in index.values() if v["format"] != "short"]
            assert longforms, f"{cid} published no long-forms to check"
            for video in longforms:
                assert video["theme"] != "general_prayer", (
                    f"{cid} video {video['title']!r} fell into unranked general_prayer"
                )
                assert video["scripture"], (
                    f"{cid} video {video['title']!r} extracted blank scripture"
                )


@pytest.mark.parametrize(("title", "theme"), [
    ("When You Have Seen Great and Sore Troubles: Psalm 71:20-21", "healing_recovery"),
    ("Healing Every Sickness and Every Disease: Matthew 9:35", "healing_recovery"),
    ("Gathering the Fragments of Honest Labour: John 6:11-13", "provision_work"),
    ("Plenteous in Every Work of Thine Hand: Deuteronomy 30:9", "provision_work"),
    ("The God Who Sustains You in the Wilderness: Deuteronomy 2:7", "provision_work"),
])
def test_specific_ministry_titles_are_ranked(title, theme):
    assert classify_theme(title) == theme


def test_whispers_alone_does_not_claim_another_ministry():
    assert classify_theme(
        "Say This Mark 16:9 Prayer for Fresh Start at Sunrise | When Shame Still Whispers #Shorts"
    ) != "midnight_vigil"


@pytest.mark.parametrize("reference", ["Psalm 71:20-21", "Matthew 9:35", "John 6:11-13", "Deuteronomy 2:7"])
def test_ministry_title_matches_do_not_claim_passages(reference):
    assert classify_theme(reference) not in {"healing_recovery", "provision_work"}


@pytest.mark.parametrize(("title", "expected"), [
    ("Asking God to Bless Your Day: 1 Chronicles 4:10 | The Morning Altar", "morning_mercy_renewal"),
    ("Redeeming the Time Today: Ephesians 5:14-16 | The Morning Altar", "morning_mercy_renewal"),
    ("Waking Up to a New Purpose: Romans 13:11-12 | The Morning Altar", "morning_mercy_renewal"),
    ("The Dayspring From on High: Luke 1:78-79 | The Morning Altar", "morning_mercy_renewal"),
    ("Morning Worship and Your Day With God: Psalm 71:15 | The Morning Altar", "morning_mercy_renewal"),
    ("The Great Physician and the Balm of Gilead: Jeremiah 8:22", "healing_recovery"),
    ("When You Talk of His Wondrous Works: 1 Chronicles 16:8-10", "thanksgiving_praise"),
    ("The Standard Lifted Against the Flood: Isaiah 59:19", "midnight_vigil"),
    # Published since the last ranking pass; each is its own channel's subject,
    # checked against the whole catalogue before its words were added.
    ("Stopping the Busy Cycle of Your Mind: Exodus 20:11 | The Secret Place", "peace_rest"),
    ("Morning Provision in the Wilderness: Genesis 21:14 | The Morning Altar", "morning_mercy_renewal"),
    ("The Discipline of Remaining Steadfast: 1 Corinthians 16:13", "midnight_vigil"),
    ("When the World Feels Stronger Than Your Faith: 1 John 5:4", "midnight_vigil"),
    ("When God Calls Your Name in the Dark: Genesis 46:2", "midnight_vigil"),
    ("Longing to See a Loved One Again: 1 Thessalonians 3:10", "midnight_vigil"),
    ("Joy in Your Marriage Under the Sun: Ecclesiastes 9:9", "family_household"),
    ("The Faithful Work of Raising Children: 1 Samuel 2:19", "family_household"),
    ("Honoring the Mothers Who Nurture Beyond Blood: Romans 16:13", "family_household"),
    ("Finding Comfort When No One Understands: Psalm 69:20", "healing_recovery"),
    ("When You Need a Friend Beside You: 2 Corinthians 7:6", "healing_recovery"),
    ("Finding a Way Through When Friends Carry You: Mark 2:4", "healing_recovery"),
    ("Supplying the Need Through Faithful Service: 2 Corinthians 9:12", "provision_work"),
    ("The Forgotten Sheaf and God's Bounty: Deuteronomy 24:19", "provision_work"),
    ("Offering Firstfruits in Honest Labour: 2 Kings 4:42", "provision_work"),
    ("Finding Harmony When Voices Differ: 2 Chronicles 5:13", "thanksgiving_praise"),
    ("Comfort When Faith Travels Both Ways: 1 Thessalonians 3:7", "healing_recovery"),
])
def test_new_published_titles_are_ranked(title, expected):
    assert classify_theme(title) == expected


def test_generic_flood_and_worship_do_not_claim_another_ministry():
    assert classify_theme("When Enemies Press In Like a Flood: Isaiah 59:19 | The Covenant Shield") != "midnight_vigil"
    assert classify_theme("Morning Worship and Your Day With God: Psalm 71:15 | The Morning Altar") != "thanksgiving_praise"


class TestMinistryBuckets:
    """A ministry bucket belongs to one channel and to no other.

    AGENTS.md forbids making the channels look alike. A theme that another
    channel's videos fall into does exactly that: it says the Midnight Watch
    and The Secret Place serve the same need, when one is a watchtower and the
    other is a bedside sanctuary. These tests hold each ministry bucket to
    its own channel, measured against the whole published catalogue.
    """

    OWNER = {
        "midnight_vigil": "prayer4",
        "family_household": "prayer5",
        "provision_work": "prayer7",
        "thanksgiving_praise": "prayer9",
        "healing_recovery": "prayer6",
    }

    def _index(self):
        from pipeline.performance_feedback import load_published_index

        return {
            cid: load_published_index(channel_id=cid)
            for cid in ("secret-place", "prayer2", "prayer3", "prayer4", "prayer5",
                        "prayer6", "prayer7", "prayer8", "prayer9", "prayer10")
        }

    def test_the_fourth_watch_belongs_to_the_midnight_watch(self):
        # "In the fourth watch of the night Jesus went unto them, walking on
        # the sea" (Matthew 14:25). The phrase is this channel's own: checked
        # against the whole catalogue, no other channel's title carries it.
        assert classify_theme(
            "When the Storm Hits the Fourth Watch: Matthew 14:25-27"
        ) == "midnight_vigil"

    def test_that_which_is_good_belongs_to_the_provision_table(self):
        # "The LORD shall give that which is good" (Psalm 85:12).
        assert classify_theme(
            "The Lord Shall Give That Which Is Good: Psalm 85:12"
        ) == "provision_work"

    def test_an_unspeakable_gift_belongs_to_the_praise_garden(self):
        # "Unspeakable gift beyond all words" (2 Corinthians 9:15).
        assert classify_theme(
            "Unspeakable Gift Beyond All Words: 2 Corinthians 9:15"
        ) == "thanksgiving_praise"

    def test_a_ministry_bucket_never_holds_another_channels_videos(self):
        index = self._index()
        for theme, owner in self.OWNER.items():
            for cid, videos in index.items():
                if cid == owner:
                    continue
                for video in videos.values():
                    assert video["theme"] != theme, (
                        f"{theme} is {owner}'s bucket but {cid} video "
                        f"{video['title']!r} fell into it"
                    )

    def test_every_ministry_bucket_is_actually_used(self):
        """A bucket nothing lands in is a bucket that cannot teach anything."""
        index = self._index()
        for theme, owner in self.OWNER.items():
            used = sum(
                1 for v in index[owner].values() if v["theme"] == theme
            )
            assert used >= 20, (
                f"{theme} ({owner}) matched only {used} videos; it is meant to "
                f"carry that channel's own ministry"
            )

    def test_the_middle_watch_belongs_to_the_middle_watch(self):
        index = self._index()
        assert any(
            v["theme"] == "midnight_vigil" for v in index["prayer4"].values()
        )
        # ...and not to the bedtime channel, which is a different ministry.
        assert not any(
            v["theme"] == "midnight_vigil" for v in index["secret-place"].values()
        )

    def test_ministry_words_beat_a_shared_verse(self):
        """The same verse is prayed by several channels on purpose, so the
        verse cannot decide whose video this is; the channel's own word can."""
        # Nahum 1:7 is prayed by The Secret Place, The Healing Balm and The
        # Covenant Shield. Each lands in its own bucket, and no two share one.
        index = self._index()
        themes = {
            cid: v["theme"]
            for cid, videos in index.items()
            for v in videos.values()
            if "Nahum 1:7" in v["title"]
        }
        assert len(set(themes.values())) == len(themes), (
            f"two channels landed in the same bucket for Nahum 1:7: {themes}"
        )

    def test_a_ministry_word_in_a_tag_does_not_claim_the_video(self):
        """Tags are the shared SEO vocabulary. "midnight prayer" is a tag on
        The Secret Place's own night videos, so a tag must not move a video
        into The Midnight Watch's ministry."""
        assert classify_theme(
            "Midnight Gratitude When Sleep Eludes You: Psalm 119:62",
            tags=["the secret place", "prayer before sleep", "midnight prayer"],
        ) != "midnight_vigil"


class TestPerformance:
    def test_latest_snapshot_wins(self):
        snaps = [
            _snap("v1", "Psalm 91 Prayer", 10, 1, 0, snapshot="2026-11-01"),
            _snap("v1", "Psalm 91 Prayer", 100, 8, 2, snapshot="2026-11-03"),
        ]
        idx = {"v1": _index("v1", "Psalm 91 Prayer")}
        perf = compute_video_performance(snaps, idx, TODAY)
        assert len(perf) == 1
        assert perf[0].views == 100

    def test_velocity_requires_minimum_age(self):
        # Published yesterday: velocity must be 0 (too new to be meaningful).
        snaps = [_snap("v1", "Psalm 91 Prayer", 500, 20, 5, published="2026-11-03")]
        idx = {"v1": _index("v1", "Psalm 91 Prayer", published="2026-11-03")}
        perf = compute_video_performance(snaps, idx, TODAY)
        assert perf[0].views_per_day == 0.0

    def test_engagement_requires_minimum_views(self):
        snaps = [_snap("v1", "Psalm 91 Prayer", 5, 3, 1)]  # 80% but only 5 views
        idx = {"v1": _index("v1", "Psalm 91 Prayer")}
        perf = compute_video_performance(snaps, idx, TODAY)
        assert perf[0].engagement_rate == 0.0
        assert perf[0].measured is False

    def test_age_is_measured_at_snapshot_not_at_report_date(self):
        snaps = [_snap('v1', 'Psalm 91', 100, 10, 0,
                       published='2026-10-20', snapshot='2026-10-21')]
        idx = {'v1': _index('v1', 'Psalm 91', published='2026-10-20')}
        perf = compute_video_performance(snaps, idx, TODAY)
        assert perf[0].age_days == 1
        assert not perf[0].measured

    def test_future_snapshot_never_counts_as_measured(self):
        snaps = [_snap('v1', 'Psalm 91', 100, 10, 0, snapshot='2026-11-10')]
        idx = {'v1': _index('v1', 'Psalm 91')}
        assert not compute_video_performance(snaps, idx, TODAY)[0].measured

    def test_new_or_undated_videos_do_not_count_as_measured(self):
        snaps = [
            _snap("new", "Psalm 91", 500, 20, 5, published="2026-11-03"),
            _snap("old", "Psalm 46", 100, 8, 2),
            _snap("undated", "Psalm 23", 100, 8, 2, published=""),
        ]
        idx = {"new": _index("new", "Psalm 91", published="2026-11-03"),
               "old": _index("old", "Psalm 46"),
               "undated": _index("undated", "Psalm 23", published="")}
        perf = {v.video_id: v for v in compute_video_performance(snaps, idx, TODAY)}
        assert not perf["new"].measured and perf["new"].score == 0
        assert not perf["undated"].measured and perf["undated"].score == 0
        assert perf["old"].measured and perf["old"].score == 1

    def test_score_blend_favours_reach_and_satisfaction(self):
        snaps = [
            _snap("hi", "Psalm 91 Protection", 1000, 80, 20),
            _snap("lo", "Psalm 46 Refuge", 50, 1, 0),
        ]
        idx = {
            "hi": _index("hi", "Psalm 91 Protection"),
            "lo": _index("lo", "Psalm 46 Refuge"),
        }
        perf = {v.video_id: v for v in compute_video_performance(snaps, idx, TODAY)}
        assert perf["hi"].score > perf["lo"].score

    def test_shorts_do_not_steer_longform_scores(self):
        snaps = [
            _snap("s1", "Psalm 91 Short #Shorts", 100000, 5000, 500),
            _snap("l1", "Psalm 91 Protection", 100, 8, 2),
        ]
        idx = {
            "s1": _index("s1", "Psalm 91 Short #Shorts", fmt="short"),
            "l1": _index("l1", "Psalm 91 Protection"),
        }
        perf = compute_video_performance(snaps, idx, TODAY)
        short = next(v for v in perf if v.video_id == "s1")
        assert short.score == 0.0  # Shorts are a separate lane


class TestAggregationAndReport:
    def _rich_data(self):
        snaps, idx = [], {}
        # Protection theme wins clearly.
        for i, (vid, views, likes) in enumerate([("p1", 900, 70), ("p2", 700, 55), ("p3", 800, 60)]):
            snaps.append(_snap(vid, f"Psalm 91 Protection {i}", views, likes, 10))
            idx[vid] = _index(vid, f"Psalm 91 Protection {i}")
        # Stillness theme is weaker.
        for i, (vid, views, likes) in enumerate([("r1", 60, 1), ("r2", 40, 0), ("r3", 55, 1)]):
            snaps.append(_snap(vid, f"Psalm 46 Refuge {i}", views, likes, 0))
            idx[vid] = _index(vid, f"Psalm 46 Refuge {i}")
        return snaps, idx

    def test_themes_ranked_best_first(self):
        snaps, idx = self._rich_data()
        perf = compute_video_performance(snaps, idx, TODAY)
        themes = aggregate_themes(perf)
        assert themes[0].theme == "protection"
        assert themes[0].avg_score > themes[-1].avg_score

    def test_report_sufficient_data_and_privacy(self):
        snaps, idx = self._rich_data()
        report = build_feedback_report(snaps, idx, TODAY)
        assert report["sufficient_data"] is True
        assert report["ranked_themes"][0] == "protection"
        # Privacy: no raw per-video views table in the committed artifact.
        assert "public_videos" not in report
        for t in report["themes"]:
            assert "views" not in t  # only aggregate scores, not raw counts

    def test_report_insufficient_data_is_neutral(self):
        snaps = [_snap("v1", "Psalm 91 Prayer", 5, 0, 0)]
        idx = {"v1": _index("v1", "Psalm 91 Prayer")}
        report = build_feedback_report(snaps, idx, TODAY)
        assert report["sufficient_data"] is False
        assert report["ranked_themes"] == []

    def test_diagnostics_distinguish_unmatched_low_views_and_young(self):
        snaps = [_snap('low', 'Psalm 91', 5, 0, 0),
                 _snap('young', 'Psalm 46', 100, 1, 0, published='2026-11-03'),
                 _snap('unknown', 'No receipt', 100, 1, 0)]
        idx = {'low': _index('low', 'Psalm 91'),
               'young': _index('young', 'Psalm 46', published='2026-11-03'),
               'missing': _index('missing', 'Psalm 23')}
        report = build_feedback_report(snaps, idx, TODAY, channel_id='prayer2')
        diag = report['input_diagnostics']
        assert (diag['snapshot_video_ids'], diag['receipt_video_ids'], diag['matched_video_ids']) == (3, 3, 2)
        assert diag['longform_below_view_threshold'] == 1
        assert diag['longform_too_young_or_undated'] == 1
        assert report['measured_longform_videos'] == 0
        assert 'unknown' not in json.dumps(report)

    def test_missing_views_are_not_mistaken_for_zero_in_diagnostics(self, tmp_path):
        from pipeline.performance_feedback import load_metric_snapshots
        path = tmp_path / 'metrics.csv'
        path.write_text('snapshot_date,video_id,title,published_at,views,likes,comments\n'
                        '2026-11-03,missing,Psalm 91,2026-10-20,,0,0\n'
                        '2026-11-03,zero,Psalm 46,2026-10-20,0,0,0\n')
        idx = {'missing': _index('missing', 'Psalm 91'), 'zero': _index('zero', 'Psalm 46')}
        report = build_feedback_report(load_metric_snapshots(path), idx, TODAY, channel_id='prayer2')
        assert report['input_diagnostics']['longform_missing_view_count'] == 1
        assert report['input_diagnostics']['longform_below_view_threshold'] == 1
        assert report['measured_longform_videos'] == 0

    def test_guidance_never_calls_unmeasured_theme_weakest(self):
        snaps = [_snap('a', 'Psalm 91', 100, 10, 0),
                 _snap('b', 'Psalm 91', 80, 8, 0),
                 _snap('c', 'Psalm 46', 40, 1, 0),
                 _snap('d', 'Psalm 23', 2, 0, 0)]
        idx = {s['video_id']: _index(s['video_id'], s['title']) for s in snaps}
        report = build_feedback_report(snaps, idx, TODAY)
        assert report['sufficient_data']
        assert 'stillness_refuge' in report['guidance'][-1]
        assert 'peace_rest' not in report['guidance'][-1]

    def test_empty_data_never_raises(self):
        report = build_feedback_report([], {}, TODAY)
        assert report["sufficient_data"] is False
        assert report["total_longform_videos"] == 0

    def test_write_and_load_roundtrip(self, tmp_path):
        snaps, idx = self._rich_data()
        report = build_feedback_report(snaps, idx, TODAY)
        p = write_feedback_report(report, tmp_path / "feedback.json")
        loaded = load_feedback_report(p)
        assert loaded["ranked_themes"] == report["ranked_themes"]

    def test_load_missing_returns_none(self, tmp_path):
        assert load_feedback_report(tmp_path / "nope.json") is None


class TestBrainSteering:
    CANDIDATES = [
        {"id": "0100", "scripture": "Psalm 46", "theme": "Be Still — Refuge", "primary_intent": "crisis"},
        {"id": "0101", "scripture": "Psalm 91", "theme": "Divine Protection", "primary_intent": "bedtime protection"},
        {"id": "0102", "scripture": "Psalm 23", "theme": "Shepherd Rest", "primary_intent": "deep sleep"},
    ]

    def test_insufficient_data_preserves_order(self):
        feedback = {"sufficient_data": False, "themes": []}
        assert rank_candidates(self.CANDIDATES, feedback) == self.CANDIDATES

    def test_none_feedback_preserves_order(self):
        assert rank_candidates(self.CANDIDATES, None) == self.CANDIDATES

    def test_winning_theme_moves_first(self):
        feedback = {
            "sufficient_data": True,
            "themes": [
                {"theme": "protection", "avg_score": 0.9, "measured_videos": 3},
                {"theme": "stillness_refuge", "avg_score": 0.1, "measured_videos": 3},
            ],
        }
        ranked = rank_candidates(self.CANDIDATES, feedback)
        assert ranked[0]["scripture"] == "Psalm 91"  # protection wins
        # The Psalm 46 (stillness) candidate should now be last among scored.
        assert ranked[-1]["scripture"] == "Psalm 46"

    def test_unscored_themes_keep_relative_order_after_winners(self):
        feedback = {
            "sufficient_data": True,
            "themes": [{"theme": "protection", "avg_score": 0.9, "measured_videos": 3}],
        }
        ranked = rank_candidates(self.CANDIDATES, feedback)
        assert ranked[0]["scripture"] == "Psalm 91"
        # Psalm 46 then Psalm 23 keep roadmap order (both unscored).
        assert [c["scripture"] for c in ranked[1:]] == ["Psalm 46", "Psalm 23"]

    def test_candidate_theme_classification(self):
        assert candidate_theme({"scripture": "Psalm 91", "theme": "Protection", "primary_intent": ""}) == "protection"


class TestBrainIntegration:
    """Prove the brain's sole authoring choke point actually reads the feedback."""

    def test_select_next_scripture_steers_toward_winning_theme(self, tmp_path, monkeypatch):
        import pipeline.gemini_brain as gb

        # Empty queue + published dirs -> every roadmap candidate is eligible.
        # The Shorts folders are emptied too: since 16 November the selector also
        # reads the network's passage ledger, and a passage another channel
        # already prays is stepped over before the steering is consulted.
        monkeypatch.setattr(gb, "QUEUE_DIR", tmp_path / "queue")
        monkeypatch.setattr(gb, "PUBLISHED_DIR", tmp_path / "published")
        monkeypatch.setattr(gb, "SPEC_DIR", tmp_path / "specs")
        monkeypatch.setattr(gb, "SHORTS_QUEUE_DIR", tmp_path / "shorts-queue")
        for folder in ("queue", "published", "specs", "shorts-queue"):
            (tmp_path / folder).mkdir()

        # Protection is the measured winner.
        winning_report = {
            "sufficient_data": True,
            "themes": [
                {"theme": "protection", "avg_score": 0.95, "measured_videos": 3},
                {"theme": "stillness_refuge", "avg_score": 0.05, "measured_videos": 3},
            ],
        }
        monkeypatch.setattr(
            "pipeline.performance_feedback.load_feedback_report", lambda *a, **k: winning_report
        )

        brain = gb.GeminiBrain()
        cand = brain.select_next_scripture()
        # Psalm 91 is the protection candidate and must now be chosen first.
        assert cand["scripture"] == "Psalm 91"

    def test_select_next_scripture_falls_back_without_feedback(self, tmp_path, monkeypatch):
        import pipeline.gemini_brain as gb

        monkeypatch.setattr(gb, "QUEUE_DIR", tmp_path / "queue")
        monkeypatch.setattr(gb, "PUBLISHED_DIR", tmp_path / "published")
        (tmp_path / "queue").mkdir()
        (tmp_path / "published").mkdir()
        monkeypatch.setattr(
            "pipeline.performance_feedback.load_feedback_report", lambda *a, **k: None
        )

        brain = gb.GeminiBrain()
        cand = brain.select_next_scripture()
        # With no feedback the roadmap order is preserved: Psalm 91 is first anyway,
        # but the key assertion is that a valid candidate is returned (never blocks).
        assert cand.get("id") and cand.get("scripture") and cand.get("theme")

    def test_malformed_feedback_never_blocks_authoring(self, tmp_path, monkeypatch):
        import pipeline.gemini_brain as gb

        monkeypatch.setattr(gb, "QUEUE_DIR", tmp_path / "queue")
        monkeypatch.setattr(gb, "PUBLISHED_DIR", tmp_path / "published")
        (tmp_path / "queue").mkdir()
        (tmp_path / "published").mkdir()

        def boom(*a, **k):
            raise RuntimeError("corrupt artifact")

        monkeypatch.setattr("pipeline.performance_feedback.load_feedback_report", boom)
        brain = gb.GeminiBrain()
        cand = brain.select_next_scripture()  # must not raise
        assert cand.get("scripture")

    def test_channel_scoped_feedback_paths_and_brain_isolation(self, tmp_path, monkeypatch):
        import pipeline.gemini_brain as gb
        from pipeline import performance_feedback as pf

        assert pf.feedback_path_for("secret-place").name == "performance_feedback.json"
        assert pf.feedback_path_for("prayer2").name == "performance_feedback_prayer2.json"
        assert pf.feedback_path_for("prayer3").name == "performance_feedback_prayer3.json"

        pub = tmp_path / "published"
        pub.mkdir()
        (pub / "0008-psalm-91.md").write_text(
            '---\nid: "0008"\ntitle: "Psalm 91 Bedtime Prayer"\nchannel: secret-place\n'
            'format: longform\nyoutube_video_id: vid_sp\npublished_on: "2026-11-01"\n---\n## S\nAmen.\n',
            encoding="utf-8",
        )
        (pub / "0045-psalm-23-midday.md").write_text(
            '---\nid: "0045"\ntitle: "Psalm 23 Midday Prayer"\nchannel: prayer3\n'
            'format: longform\nyoutube_video_id: vid_p3\npublished_on: "2026-11-01"\n---\n## S\nAmen.\n',
            encoding="utf-8",
        )
        p3_index = pf.load_published_index(published_dir=pub, channel_id="prayer3")
        assert list(p3_index) == ["vid_p3"]

        seen_channels: list[str | None] = []
        monkeypatch.setattr(gb, "QUEUE_DIR", tmp_path / "queue")
        monkeypatch.setattr(gb, "PUBLISHED_DIR", pub)
        (tmp_path / "queue").mkdir()

        def spy_load(path=None, channel_id=None):
            seen_channels.append(channel_id)
            return None

        monkeypatch.setattr("pipeline.performance_feedback.load_feedback_report", spy_load)
        brain = gb.GeminiBrain(channel_id="prayer3")
        cand = brain.select_next_scripture()
        assert cand.get("scripture")
        assert seen_channels == ["prayer3"]



def test_truncated_published_reference_requires_consistent_evidence():
    from types import SimpleNamespace
    from pipeline.performance_feedback import receipt_scripture
    doc = SimpleNamespace(title='A hard task: Deuteronomy', status='published',
                          tags=['deuteronomy 3:28'], meta={'seo_hook': 'Deuteronomy 3:28',
                                                          'description': 'Deuteronomy 3:28'})
    assert receipt_scripture(doc) == 'Deuteronomy 3'
    doc.meta['description'] = 'Deuteronomy 3:280'
    assert not receipt_scripture(doc)
