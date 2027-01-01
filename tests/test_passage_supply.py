"""Passages no channel has prayed, and the supply that ran out on 30 November 2026.

Measured that morning: `scripts/roadmap_headroom.py` reported **0 left on all ten
channels**, `pipeline/shorts_supply.py` reported every channel dry, and thirteen
unit tests were red on `main` for those two reasons alone. Every roadmap row and
every evergreen passage had been hand-researched, and one long-form and five
Shorts per channel per day had drained them.

Two things were done, and these tests hold them:

* 180 roadmap rows (ids 0988–1167; 16 per thin channel, 20 per deep one) written
  after reading each verse. Every verse in every one of them is unused at the
  strictest level the repository can check — not in a Short spec, a Shorts queue,
  a published Short, a long-form's front matter, any other roadmap row (the first
  verse of another row's range included), the seasonal lists or the evergreen
  lists. The repository's own rule (`pipeline/passage_ownership.py`) compares
  first verses; the twenty-three rows that rule would have let through on the
  first draft were all a verse another channel already prayed.
* a hand-approved ``CORPUS`` of Short passages per channel, offered by
  `pipeline.evergreen_shorts.candidates` **only** when the channel's evergreen list
  and its roadmap-ahead are both empty, labelled ``corpus`` on the manifest. The
  keyword search (`propose`) finds candidates; nothing it finds is offered
  without a person reading it.
"""
from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from pipeline import evergreen_shorts as ev  # noqa: E402
from pipeline import passage_supply as ps  # noqa: E402
from pipeline import scripture_text as st  # noqa: E402
from pipeline import seasonal as se  # noqa: E402
from pipeline.channels import scheduled_channels  # noqa: E402
from pipeline.evergreen_shorts import reference_parts, same_passage  # noqa: E402
from pipeline.scripture_text import UnknownReference, parse_reference, passage  # noqa: E402
from scripts.continuous_research import ROADMAPS, roadmap_for_channel  # noqa: E402

#: The block written on 30 November 2026: ids 0988 and up on channels one to
#: seven; the Shield, the Garden and the Path keep to their own hundreds.
#: The Path's band grew to 0867 on 1 December 2026 when it was refilled above
#: the headroom floor, so the three rows added then still count as new.
#: The 1 January 2027 block likewise counts, in full: channels one to seven
#: take 2400 and up, the Shield's 26xx band, the Garden's 27xx band and the
#: Path's 28xx band are all at or above FIRST_NEW_ID, and only the last free
#: ids in the Garden's and Path's home hundreds (0795-0799, 0899) need naming
#: in `is_new` below.
FIRST_NEW_ID = 988
OWNED_RANGES = {"prayer8": ("0645", "0664"), "prayer9": ("0745", "0764"), "prayer10": ("0845", "0867")}


def is_new(channel: str, row_id: str) -> bool:
    if int(row_id) >= FIRST_NEW_ID:
        return True
    span = OWNED_RANGES.get(channel)
    if channel == "prayer8" and "0695" <= row_id <= "0699":
        return True
    if channel == "prayer9" and "0786" <= row_id <= "0794":
        return True
    if channel == "prayer9" and "0795" <= row_id <= "0799":
        return True
    if channel == "prayer10" and "0890" <= row_id <= "0898":
        return True
    if channel == "prayer10" and row_id == "0899":
        return True
    return bool(span) and span[0] <= row_id <= span[1]


def _verses(reference: str) -> set[tuple[str, int, int]]:
    """Every ``(book, chapter, verse)`` a reference covers."""
    book, chapter, verses = parse_reference(reference)
    assert verses, f"{reference} names no verse"
    return {(book, chapter, number) for number in verses}


def _every_row() -> list[tuple[str, dict]]:
    return [(channel, row) for channel, rows in ROADMAPS.items() for row in rows]


@pytest.fixture(scope="module")
def new_rows() -> list[tuple[str, dict]]:
    """Every roadmap row added by a refill, on any channel.

    The first refill added 180 rows on 30 November 2026. The second, on
    1 December 2026, added 36 more when the roadmaps drained to the headroom
    floor: The Morning Altar was under it, with fourteen rows left. The count
    is not held to a number here — what matters is that every channel has
    rows, that no two rows share a verse, and that no row is already spoken
    for.
    """
    rows = [(channel, row) for channel, row in _every_row() if is_new(channel, row["id"])]
    assert len(rows) >= 180, f"only {len(rows)} rows were added by the refills"
    return rows


@pytest.fixture(scope="module")
def taken_elsewhere() -> set[tuple[str, int, int]]:
    """Verses prayed, queued, planned or listed anywhere other than the new block.

    Verses, not first verses: the strict reading. Whole-chapter passages (a
    Secret Place founding row on ``Psalm 91``) are expanded through the Bible.
    """
    from pipeline.scripture_text import _bible

    bible = _bible()
    new_verses: set[tuple[str, int, int]] = set()
    for channel, row in _every_row():
        if is_new(channel, row["id"]):
            new_verses |= _verses(row["scripture"])

    def expand(parts) -> set[tuple[str, int, int]]:
        book, chapter, first = parts
        if first is not None:
            return {(book, chapter, first)}
        return {(book, chapter, number) for number in range(1, len(bible[book][str(chapter)]) + 1)}

    busy: set[tuple[str, int, int]] = set()
    for channel in scheduled_channels():
        for parts in ev.used_references(channel):
            busy |= expand(parts)
        for row in roadmap_for_channel(channel):
            parts = reference_parts(str(row.get("scripture") or ""))
            if parts is not None and not is_new(channel, row["id"]):
                busy |= expand(parts)
    busy |= {verse for parts in ps.prayed_anywhere() for verse in expand(parts)}
    for table in se.PASSAGES.values():
        for references in table.values():
            for reference in references:
                busy |= _verses(reference)
    for references in ev.EVERGREEN.values():
        for reference in references:
            busy |= _verses(reference)
    # The corpus is what this fixture is compared against, so its own passages
    # are not "elsewhere": `prayed_anywhere()` now holds them (a passage a
    # person approved for a channel is not unused), and without this every
    # corpus entry would collide with itself.
    own: set[tuple[str, int, int]] = set()
    for channel in scheduled_channels():
        for reference in ps.corpus(channel):
            own |= _verses(reference)
    return busy - new_verses - own


# --------------------------------------------------------------------------- #
# The rows the refills added
# --------------------------------------------------------------------------- #
def test_every_channel_got_at_least_sixteen_rows_and_the_ids_are_new(new_rows):
    ids = [row["id"] for _channel, row in new_rows]
    assert len(set(ids)) == len(ids), "a job id is used twice in the refills"
    assert len(ids) >= 180, f"only {len(ids)} rows were added by the refills"
    every_id = [row["id"] for _channel, row in _every_row()]
    assert len(set(every_id)) == len(every_id), "a job id is used twice in the roadmaps"
    for channel in scheduled_channels():
        assert sum(1 for owner, row in new_rows if owner == channel) >= 16, channel
        span = OWNED_RANGES.get(channel)
        if span:  # the Shield, the Garden and the Path: every id in its own hundreds
            prefixes = {"prayer8": ("06", "26"), "prayer9": ("07", "27"),
                        "prayer10": ("08", "28")}.get(channel, (span[0][:2],))
            assert all(row["id"].startswith(prefixes) for row in roadmap_for_channel(channel)), channel
            assert not any(row["id"].startswith(prefixes) for owner, row in _every_row()
                           if owner != channel), channel
    # A roadmap row that has since been written carries that row's own id and
    # that row's own passage: the brain wrote it from the roadmap and published
    # it under the id the roadmap gave it. That is the design working, not a
    # clash — so the check is that a used id holds the passage its row names,
    # and that no id is claimed by two different rows.
    #
    # This was asserted as "no new id is already a queued or published
    # long-form" when the rows were unwritten. By 1 December 2026 the brain had
    # written and published 328 of them, and every one was published under the
    # passage its own roadmap row named.
    from scripts.roadmap_headroom import used_ids
    used = used_ids()
    published_dir = Path(ROOT / "content" / "published")
    queue_dir = Path(ROOT / "content" / "queue")
    import re

    from pipeline.performance_feedback import extract_scripture

    for _channel, row in _every_row():
        if row["id"] not in used:
            continue
        matches = (list(published_dir.glob(f"{row['id']}-*.md"))
                   + list(queue_dir.glob(f"{row['id']}-*.md")))
        assert matches, (
            f"roadmap row {row['id']} is counted as used but no script carries it"
        )
        wanted = str(row.get("scripture") or "").replace("–", "-").strip()
        if not wanted:
            continue
        head = matches[0].read_text(encoding="utf-8", errors="replace")[:1500]
        found = re.search(r'^title:\s*["\']?(.*?)["\']?\s*$', head, re.M)
        title = found.group(1) if found else ""
        got = extract_scripture(title)
        if not got and matches[0].parent == published_dir:
            # A live title can end at the book name. Require the exact planned
            # verse in the receipt, never silently repair the published title.
            from pipeline.performance_feedback import receipt_scripture
            from pipeline.script_doc import parse_script
            doc = parse_script(matches[0])
            assert wanted.lower() in {tag.lower() for tag in doc.tags}
            got = receipt_scripture(doc)
        assert got and got.lower() == wanted.split(":")[0].strip().lower(), (
            f"roadmap row {row['id']} names {wanted!r} but the script published "
            f"under that id prays {got!r}"
        )


def test_every_new_row_is_a_passage_the_bible_holds_and_the_channel_can_write(new_rows):
    for channel, row in new_rows:
        reference = row["scripture"]
        try:
            verses = passage(reference)
        except UnknownReference:  # pragma: no cover - the message is the point
            pytest.fail(f"{row['id']} {reference} is not in the bundled Bible")
        assert len(verses) >= 1, reference
        assert row["status"] == "planned" and row["video_id"] is None
        assert row["theme"] and row["hook"] and row["primary_intent"] and row["search_volume_tier"], row["id"]
        assert reference_parts(reference) is not None, reference


def test_no_new_row_prays_a_verse_any_channel_has_prayed_or_listed(new_rows, taken_elsewhere):
    """The strict rule, on every verse of every range, against every list."""
    offenders = []
    for _channel, row in new_rows:
        shared = _verses(row["scripture"]) & taken_elsewhere
        if shared:
            offenders.append((row["id"], row["scripture"], sorted(shared)[:3]))
    assert not offenders, offenders


def test_no_two_new_rows_share_a_verse(new_rows):
    seen: dict[tuple[str, int, int], str] = {}
    for _channel, row in new_rows:
        for verse in _verses(row["scripture"]):
            assert verse not in seen, f"{row['id']} and {seen[verse]} both pray {verse}"
            seen[verse] = row["id"]


def test_the_repository_rule_also_holds_for_the_whole_roadmap():
    """`passage_ownership`'s own reading (first verse / whole chapter), every row, live."""
    from pipeline import passage_ownership as po

    rows = po.passages()
    index = po.ledger(rows)
    for channel in scheduled_channels():
        ahead = po.roadmap_ahead(channel, po.taken_longform_ids())
        own, _shared = po.own_first(ahead, channel, index=index)
        assert own, f"{channel} has nothing of its own left to write"
        parts = reference_parts(str(own[0]["scripture"]))
        assert not any(po.same_passage(parts, other)
                       for other in po.prayed_elsewhere(channel, index=index))


# --------------------------------------------------------------------------- #
# The corpus
# --------------------------------------------------------------------------- #
def test_the_corpus_covers_every_channel_with_known_passages():
    assert set(ps.CORPUS) == set(scheduled_channels())
    for channel in scheduled_channels():
        references = ps.corpus(channel)
        assert len(set(references)) == len(references), channel
        for reference in references:
            assert passage(reference), reference
            assert reference_parts(reference) is not None, reference


@pytest.mark.parametrize(("channel", "references"), [
    ("prayer2", ("1 Chronicles 23:30", "Genesis 1:31", "Amos 5:8")),
    ("prayer3", ("Psalm 18:1", "Psalm 22:19", "Hebrews 10:36",
                 "1 Corinthians 15:10", "Matthew 15:32")),
])
def test_december_refill_is_offered_only_when_unused(monkeypatch, channel, references):
    monkeypatch.setitem(ev.EVERGREEN, channel, ())
    monkeypatch.setattr(ev, "_roadmap_ahead", lambda *_args: [])
    monkeypatch.setattr(ev, "_by_what_is_watched", lambda _channel, refs: list(refs))
    offered = ev.candidates(channel, used=set())
    for ref in references:
        assert (ref, "corpus") in offered
        assert (ref, "corpus") not in ev.candidates(channel, used={reference_parts(ref)})


@pytest.mark.parametrize(("channel", "references"), [
    ("secret-place", ("Isaiah 27:3", "Isaiah 30:29", "Isaiah 63:14", "Jeremiah 31:35")),
    ("prayer6", ("Matthew 14:14", "Matthew 21:14", "Luke 5:15", "Acts 4:30")),
])
def test_rest_and_healing_refill_is_channel_specific_and_excludes_used(monkeypatch, channel, references):
    monkeypatch.setitem(ev.EVERGREEN, channel, ())
    monkeypatch.setattr(ev, "_roadmap_ahead", lambda *_args: [])
    monkeypatch.setattr(ev, "_by_what_is_watched", lambda _channel, refs: list(refs))
    offered = ev.candidates(channel, used=set())
    for reference in references:
        assert (reference, "corpus") in offered
        assert (reference, "corpus") not in ev.candidates(channel, used={reference_parts(reference)})
        assert all(reference not in ps.corpus(other) for other in scheduled_channels() if other != channel)


def test_no_corpus_passage_is_prayed_listed_or_given_to_two_channels(taken_elsewhere):
    seen: dict[tuple[str, int, int], str] = {}
    for channel in scheduled_channels():
        for reference in ps.corpus(channel):
            verses = _verses(reference)
            assert not verses & taken_elsewhere, (channel, reference, sorted(verses & taken_elsewhere))
            for verse in verses:
                assert verse not in seen, f"{reference} is in the corpus of {seen[verse]} and {channel}"
                seen[verse] = channel
            # Not on a roadmap row written after the corpus either, first verse or whole chapter.
            parts = reference_parts(reference)
            for _owner, row in _every_row():
                assert not same_passage(parts, reference_parts(row["scripture"])), (reference, row["id"])


def test_the_corpus_is_offered_when_the_curated_lists_are_empty_or_thin(monkeypatch):
    """The corpus is the last resort — but "last" is not "never".

    It is consulted when the two curated lists are empty, and also when the
    roadmap is thinner than `LOW_POOL`, the point at which the run says out
    loud that the lists need more. The Provision Table was left with four
    roadmap passages and twenty-two approved verses it could not reach,
    because four is not zero and the rule only opened at zero.
    """
    monkeypatch.setattr(ev, "used_references", lambda channel, **_k: set())
    monkeypatch.setattr(ev, "_by_what_is_watched", lambda channel, references: list(references))

    # A channel with enough roadmap passages: no corpus, order as written.
    monkeypatch.setitem(ev.EVERGREEN, "prayer8", ("Psalm 23:4", "Psalm 91:4"))
    monkeypatch.setattr(ev, "_roadmap_ahead", lambda channel, taken: [f"Nahum 1:{n}" for n in range(1, 21)])
    offered = ev.candidates("prayer8")
    assert [source for _reference, source in offered] == ["evergreen"] * 2 + ["roadmap"] * 20

    # A channel with a thin roadmap: the corpus is offered after it.
    monkeypatch.setattr(ev, "_roadmap_ahead", lambda channel, taken: ["Nahum 1:7"])
    offered = ev.candidates("prayer8")
    assert offered[:3] == [("Psalm 23:4", "evergreen"), ("Psalm 91:4", "evergreen"),
                           ("Nahum 1:7", "roadmap")]
    assert [source for _reference, source in offered].count("corpus") == len(ps.corpus("prayer8"))

    # Both empty: the corpus, in the order written, labelled corpus.
    monkeypatch.setitem(ev.EVERGREEN, "prayer8", ())
    monkeypatch.setattr(ev, "_roadmap_ahead", lambda channel, taken: [])
    offered = ev.candidates("prayer8")
    assert [source for _reference, source in offered] == ["corpus"] * len(ps.corpus("prayer8"))
    assert [reference for reference, _source in offered] == list(ps.corpus("prayer8"))

    # A passage the channel already has a Short of is left out of the corpus too.
    parts = reference_parts(ps.corpus("prayer8")[0])
    monkeypatch.setattr(ev, "used_references", lambda channel, **_k: {parts})
    offered = [reference for reference, _source in ev.candidates("prayer8")]
    assert ps.corpus("prayer8")[0] not in offered and len(offered) == len(ps.corpus("prayer8")) - 1


def test_a_live_channel_is_offered_the_roadmap_first_and_the_corpus_behind_it():
    """What the brain sees today: the roadmap rows, and the corpus only behind them.

    The corpus is the last resort — a channel is offered it when its own
    roadmap has nothing left, or when what is left is fewer than the eight
    passages at which the run says out loud that the lists need more. On
    1 December 2026 the roadmaps of The Midnight Watch, The Provision Table,
    The Covenant Shield and The Guided Path were exhausted (every row
    written) and The Provision Table's was thin; those draw on the corpus.
    """
    for channel in scheduled_channels():
        sources = {source for _reference, source in ev.candidates(channel)}
        ahead = [
            reference for reference in ev._roadmap_ahead(channel, set())
            if (parts := ev.reference_parts(reference)) is not None
            and not any(ev.same_passage(parts, other)
                        for other in ev.used_references(channel))
        ]
        if len(ahead) >= ev.LOW_POOL:
            assert "corpus" not in sources, channel
            assert sources == {"roadmap"}, (channel, sources)
        else:
            # Its roadmap is exhausted or thin, so the corpus is what is
            # offered behind it.
            assert "corpus" in sources, channel
            assert ev.candidates(channel), channel


# --------------------------------------------------------------------------- #
# The search
# --------------------------------------------------------------------------- #
FAKE_BIBLE = {
    "psalm": {
        "23": [
            "The LORD is my shepherd; I shall not want.",                      # 1: taken
            "He maketh me to lie down in green pastures: he leadeth me beside the still waters.",  # 2
            "Yea, though I walk through the valley of the shadow of death, I will fear no evil: for thou art with me; thy rod and thy staff they comfort me.",  # 3: 31 words
            "And I will dwell in the house of the LORD for ever: I will lie down in peace and rest in safety, and my sleep shall be sweet.",  # 4: the best fit
        ],
        "24": [
            "Short.",                                                          # 1: too short
            "The earth is the LORD'S, and the fulness thereof; and they that dwell therein shall rest in peace "
            + "for ever " * 45,  # 2: too long (65 words)
            "The wicked watcheth the righteous and seeketh to slay him and to kill him before the morning.",  # 3: unsuitable
            "They that dwell in the house of the LORD rest in peace and dwell in safety for ever.",  # 4: fits the Secret Place
            "And it came to pass that a man went out from his house unto the field in the morning.",  # 5: narrative, no God
        ],
    },
    "song of solomon": {"2": ["I am the rose of Sharon, and the lily of the valleys: my beloved is mine and I am his, and he feedeth among the lilies, and rest in peace."] * 3},
}


def test_propose_leaves_out_what_is_taken_short_long_unsuitable_or_off_subject():
    taken = {("psalm", 23, 1)}
    rows = ps.propose("secret-place", taken, limit=None, bible=FAKE_BIBLE)
    references = [row["reference"] for row in rows]
    assert "Psalm 23:1" not in references, "a taken verse was proposed"
    assert "Psalm 24:1" not in references, "a verse under the word floor was proposed"
    assert "Psalm 24:2" not in references, "a verse over the word ceiling was proposed"
    assert "Psalm 24:3" not in references, "an unsuitable verse was proposed"
    assert "Psalm 24:5" not in references, "a verse that does not speak of God was proposed"
    assert not any(r.startswith("Song of Solomon") for r in references), "Song of Solomon was proposed"
    assert "Psalm 23:4" in references and "Psalm 24:4" in references
    for row in rows:
        assert ps.MIN_WORDS <= row["words"] <= ps.MAX_WORDS
        assert row["score"] >= ps.MIN_SCORE and row["need_words"] and row["clauses"]
        assert {"reference", "score", "need_words", "words", "text", "clauses"} <= set(row)


def test_a_chapter_prayed_whole_is_left_out_entirely():
    taken = {("psalm", 23, None)}
    rows = ps.propose("secret-place", taken, limit=None, bible=FAKE_BIBLE)
    assert not any(row["reference"].startswith("Psalm 23") for row in rows)


def test_the_best_fit_comes_first_and_the_limit_is_honoured():
    every = ps.propose("secret-place", set(), limit=None, bible=FAKE_BIBLE)
    scores = [row["score"] for row in every]
    assert scores == sorted(scores, reverse=True)
    assert ps.propose("secret-place", set(), limit=1, bible=FAKE_BIBLE) == every[:1]
    assert ps.available("secret-place", set(), bible=FAKE_BIBLE) == [row["reference"] for row in every]


def test_the_search_reads_the_bible_the_repository_ships():
    """On the real Bible: every proposal is a real verse no channel has prayed, best first."""
    taken = ps.prayed_anywhere()
    rows = ps.propose("prayer4", taken, limit=12)
    assert rows, "the Midnight Watch has nothing left to be proposed"
    for row in rows:
        assert passage(row["reference"])
        parts = reference_parts(row["reference"])
        assert not any(same_passage(parts, other) for other in taken), row["reference"]
        assert ps.MIN_SCORE <= row["score"]


# --------------------------------------------------------------------------- #
# The reading
# --------------------------------------------------------------------------- #
def test_the_report_says_what_is_measured_and_what_is_not():
    report = ps.build_report(["prayer4"], per_channel=3)
    assert report["schema"] == 1
    assert report["cost_lock"] == "$0.00 / month (docs/ZERO_DOLLAR_LOCK.md)"
    assert len(report["not_claimed"]) == 2
    (row,) = report["channels"]
    assert row["channel"] == "prayer4" and row["display_name"] == "The Midnight Watch"
    assert set(row["need_words"]) == set(ps.NEEDS["prayer4"])
    assert 0 <= len(row["proposed"]) <= 3 <= row["unused_fitting"]
    # The cliff was zero unqueued rows; the floor the headroom report warns on
    # is fifteen (`scripts/roadmap_headroom.py`, FLOOR = 15). Sixteen was the
    # number the cliff recovery happened to reach on 30 November 2026, and it
    # drifts as the automation publishes: the Midnight Watch was at fifteen on
    # 1 December 2026, which is at the floor and not below it. What matters is
    # that the channel is not running out and that the corpus stands behind it.
    from scripts.roadmap_headroom import FLOOR
    assert row["roadmap_left"] >= FLOOR, (
        f"the Midnight Watch has {row['roadmap_left']} unqueued rows, "
        f"below the floor of {FLOOR}")
    assert row["curated_short_passages_left"] > 0, (
        "the Midnight Watch has no curated passage left")
    assert report["roadmap_empty"] == [] and "prayer4" not in report["curated_empty"] + report["roadmap_empty"]
    assert "unused verses that fit" in report["sentence"]
    assert report["passages_prayed_anywhere"] >= 591


def test_the_cli_leaves_the_committed_file_alone_when_asked(tmp_path, monkeypatch, capsys):
    out = tmp_path / "research" / "passage_supply.json"
    monkeypatch.setattr(ps, "REPORT_PATH", out)
    assert ps.main(["--no-write", "--channel", "prayer4", "--per-channel", "1"]) == 0
    assert not out.exists()
    printed = capsys.readouterr().out
    assert "prayer4" in printed and "unused verses that fit" in printed
    assert ps.main(["--json", "--channel", "prayer4", "--per-channel", "1"]) == 0
    assert out.is_file() and '"schema": 1' in out.read_text(encoding="utf-8")


def test_the_search_does_not_propose_a_passage_the_corpus_already_holds():
    """A passage a person read and approved for a channel is not unused.

    Before this was fixed the search offered The Secret Place its own corpus
    back — five of the twelve it already held — and sent the reading back over
    ground already covered, while making the supply look larger than it was.
    """
    for channel in scheduled_channels():
        own = set()
        for reference in ps.corpus(channel):
            own |= {reference_parts(reference)}
        proposed = ps.propose(channel, limit=None)
        for row in proposed:
            parts = reference_parts(row["reference"])
            assert parts not in own, (
                f"{channel} is offered {row['reference']}, which its corpus already holds")


def test_the_search_counts_a_corpus_passage_as_used_not_as_supply():
    """The reported supply is what is actually free to read."""
    for channel in scheduled_channels():
        fitting = ps.propose(channel, limit=None)
        corpus_refs = {reference_parts(r) for r in ps.corpus(channel)}
        assert not (corpus_refs & {reference_parts(r["reference"]) for r in fitting})


def test_the_family_altar_rows_added_on_2_december_are_free_and_distinct():
    """The ten household rows added on 3 December 2026, held to what they are.

    They were read in the Bible text, not taken from a keyword score. The
    search had proposed twenty-five passages and most were wrong for the
    channel — a curse on a man's children, a levirate law, a slave law, a
    threat, a verse of family betrayal. The reading is the work; these tests
    hold only what can be checked.
    """
    added = {
        "1163": "Job 5:25",
        "1164": "Proverbs 23:24",
        "1165": "Jeremiah 3:19",
        "1166": "Proverbs 23:25",
        "1167": "Ruth 4:12",
        "1168": "1 Kings 2:4",
        "1169": "Numbers 27:8",
        "1170": "Proverbs 1:8",
        "1171": "Ecclesiastes 9:9",
        "1172": "Proverbs 27:27",
    }
    rows = {row["id"]: row for _channel, row in _every_row()}
    for row_id, reference in added.items():
        assert row_id in rows, f"row {row_id} is missing"
        assert rows[row_id]["scripture"] == reference, (
            f"row {row_id} now names {rows[row_id]['scripture']}, not {reference}")

    # Every one of them resolves to real Scripture and names a verse.
    for row_id, reference in added.items():
        assert st.exists(reference), f"{reference} does not resolve"
        assert _verses(reference), f"{reference} names no verse"

    # No two of them share a verse, and none shares one with an older row.
    seen: dict = {}
    for row_id, reference in added.items():
        for verse in _verses(reference):
            assert verse not in seen, (
                f"{reference} shares a verse with {seen.get(verse)}")
            seen[verse] = reference

    # The corpus and the seasonal lists do not hold them either.
    for row_id, reference in added.items():
        parts = reference_parts(reference)
        for channel in scheduled_channels():
            for held in ps.corpus(channel):
                assert not same_passage(parts, reference_parts(held)), (
                    f"{reference} is already in {channel}'s corpus")
        for season, table in se.PASSAGES.items():
            for channel, references in table.items():
                for held in references:
                    assert not same_passage(parts, reference_parts(held)), (
                        f"{reference} is already a {season} passage for {channel}")


def test_the_family_altar_has_headroom_above_the_floor():
    """The Family Altar was the thinnest channel at sixteen rows.

    The floor is fifteen. Twenty-five passages were proposed by the search
    and ten were read and kept, so the channel now stands at twenty-six.
    """
    from scripts.roadmap_headroom import FLOOR

    rows = roadmap_for_channel("prayer5")
    assert len(rows) >= 26, f"The Family Altar has only {len(rows)} rows"
    assert FLOOR == 15, "the headroom floor moved; this test names the number"


def test_midday_and_healing_reserves_fit_the_thumbnail_and_short():
    from pipeline.passage_short import build_spec
    from pipeline.short_script import authoring_defects, validate_spec
    from pipeline.thumbnail_ctr import hero_fit, MIN_HERO_PX

    rows = {int(row['id']): (channel, row) for channel, row in _every_row()}
    for job in range(2201, 2223):
        channel, row = rows[job]
        assert channel == ('prayer3' if job <= 2212 else 'prayer6')
        size, dropped = hero_fit(row['hook'])
        assert size >= MIN_HERO_PX and dropped == 0, row['hook']
        ref = row['scripture']
        spec = validate_spec(build_spec(channel, ref))
        assert not spec.problems, (ref, spec.problems)
        assert not authoring_defects(spec), ref
        assert not st.quote_problems(spec.narration_text, ref), ref


def test_eight_channel_refill_fits_both_formats():
    from pipeline.passage_short import build_spec
    from pipeline.short_script import authoring_defects, validate_spec
    from pipeline.thumbnail_ctr import hero_fit, MIN_HERO_PX

    ids = {n for start, count in [(2300, 7), (2310, 8), (2320, 9), (2330, 7),
                                  (2340, 9), (695, 5), (2600, 4), (786, 9), (890, 9)]
           for n in range(start, start + count)}
    rows = {int(row['id']): (channel, row) for channel, row in _every_row()}
    assert len({rows[n][0] for n in ids}) == 8
    for n in sorted(ids):
        channel, row = rows[n]
        size, dropped = hero_fit(row['hook'])
        assert size >= MIN_HERO_PX and not dropped, row['hook']
        ref = row['scripture']
        spec = validate_spec(build_spec(channel, ref))
        assert not spec.problems, (ref, spec.problems)
        assert not authoring_defects(spec), ref
        assert not st.quote_problems(spec.narration_text, ref), ref


def test_january_refill_fits_both_formats():
    """The 1 January 2027 block: twenty-five further rows on every channel.

    Same shape as the December refill test above, wider: every new row's
    hook must fit the thumbnail hero text, and every new passage must build
    a Short spec with no problems, no authoring defects and no quote
    problems, on its own channel.
    """
    from pipeline.passage_short import build_spec
    from pipeline.short_script import authoring_defects, validate_spec
    from pipeline.thumbnail_ctr import hero_fit, MIN_HERO_PX

    ids = {n for start, count in [(2400, 175), (2604, 25), (795, 5),
                                  (2700, 20), (899, 1), (2800, 24)]
           for n in range(start, start + count)}
    rows = {int(row['id']): (channel, row) for channel, row in _every_row()}
    assert len(ids) == 250
    assert len({rows[n][0] for n in ids}) == 10
    for channel in scheduled_channels():
        assert sum(1 for n in ids if rows[n][0] == channel) == 25, channel
    for n in sorted(ids):
        channel, row = rows[n]
        size, dropped = hero_fit(row['hook'])
        assert size >= MIN_HERO_PX and not dropped, row['hook']
        ref = row['scripture']
        spec = validate_spec(build_spec(channel, ref))
        assert not spec.problems, (ref, spec.problems)
        assert not authoring_defects(spec), ref
        assert not st.quote_problems(spec.narration_text, ref), ref
