"""Measure, every day, how much the channels look made from one template.

Why this exists. Three YouTube rules bear on ten channels run by one program
(read 16 November 2026, quoted in docs/PROTECTION_AND_REVENUE_RESEARCH_2026-11-16.md):

* the monetisation policy refuses channels whose "content feels interchangeable
  from video to video" or "looks like it was made with a template";
* the spam policy covers "coordinated networks of channels" and names
  "using automated tools or AI to churn out high volumes of similar content
  with minimal changes" as a reason to suspend monetisation or end a channel;
* a termination is of the owner, not of one channel.

None of them gives a number, so nothing here is "YouTube's limit". These are
the repository's own measures of the things those rules describe, taken from
what was actually published (`content/published/`) and written
(`content/shorts-scripts/`), so that a drift toward sameness is seen the day it
starts and a fix can be shown to have worked:

* uploads per channel per day (the "high volumes" half);
* how many of a channel's recent Short titles say nothing of their own after
  the bar (the same question `short_release.hook_adds_nothing` asks when a
  title is built);
* titles used more than once on a channel;
* the long-prayer titles, which earn the hours that count: how many still carry
  the old form that opens with the passage, whether one opening word begins too
  many of a channel's titles, and needs worded almost alike on two channels
  (`pipeline/title_variety.py` holds the marks and refuses the same things when
  a title is written);
* prayer sentences, other than scripture and the closing invitation, spoken
  on more than one channel (the "coordinated network" half);
* passages prayed on more than one channel — the clearest form of "many
  similar videos across linked channels", counted from the network's own
  passage ledger (``pipeline/passage_ownership.py``), together with the
  unwritten roadmap entries that still name one of them;
* the photographs the thumbnails fall back to — one cleared 16:9 plate is
  chosen per job by hashing its id, so a small pool puts the same photograph
  on several channels at once (``pipeline/thumbnail_ctr.py``);
* the colour the frames are given — the thumbnail and the poster are graded per
  channel, but a Short's video scenes take the night channel's sanctuary grade
  whenever the scene's file name contains ``prayer`` or ``psalm`` (the names are
  the Short's own key), every clip is the documentary blue, and every long-form
  frame is one grade for the whole network
  (``pipeline/shorts_poster.plate_grade_name``).

    python -m scripts.channel_protection          # table, and a step summary in Actions
    python -m scripts.channel_protection --json   # the same as JSON

It reports and never fails a run for what it finds: a figure over its mark is
a `::warning::`, because publishing is not what is broken. A crash is not
hidden and exits non-zero.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from collections import Counter, defaultdict
from dataclasses import asdict, dataclass, field
from datetime import datetime, timedelta, timezone
from pathlib import Path

from pipeline.gemini_brain import _BOOK_RE

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

PUBLISHED_DIR = ROOT / "content" / "published"
QUEUE_DIR = ROOT / "content" / "queue"
SPEC_DIR = ROOT / "content" / "shorts-scripts"
SHORTS_QUEUE_DIR = ROOT / "content" / "shorts-queue"

#: A channel's most recent Shorts whose titles are read.
RECENT_TITLES = 20
#: Fewer than this and a share means nothing yet.
MIN_TITLES = 8
#: The repository's own mark, not a YouTube figure: more than a quarter of the
#: recent titles saying nothing of their own is reported.
WEAK_TITLE_SHARE = 0.25
#: A Short's title is `<what the channel says> | <its own hook>`. The words before
#: the bar are set per channel (`Brand.short_title_template`) and never vary, so
#: this is the share of a channel's recent Short titles built on one frame above
#: which it is said out loud. Three quarters, not one: the frame is the channel's
#: own wording, and the point is that it is the *only* one it has.
FRAME_SHARE = 0.75
#: A sentence shorter than this is too common a phrase to count as shared.
MIN_SENTENCE_WORDS = 8
#: Days averaged for the upload rate.
RATE_DAYS = 7

_FRONT = re.compile(r"\A---\s*\n(.*?)\n---\s*\n", re.S)
#: A scripture reference, as written in a title. Book-aware on purpose: the
#: first version accepted any capitalised word before a number, so
#: "Say This 1 Peter 5:7 Prayer Before You Sleep" read its passage as "This 1",
#: and 19 published Short titles were measured against the wrong passage (§
#: "the measure undercounted"). `gemini_brain._BOOK_RE` is the one list of book
#: names in the repository, and `evergreen_shorts.reference_parts` reads it too.
_REFERENCE = _BOOK_RE


@dataclass(frozen=True)
class Receipt:
    channel: str
    title: str
    day: str          # YYYY-MM-DD (UTC)
    short: bool


@dataclass
class Row:
    channel: str
    name: str
    long_last_day: int = 0
    shorts_last_day: int = 0
    per_day: float = 0.0
    titles_read: int = 0
    weak_titles: int = 0
    repeated_titles: int = 0
    shared_sentences: int = 0
    #: Long-prayer titles: published ones still in the old form, the need-first
    #: titles read (published and queued), the opening used too often, needs
    #: worded almost as another channel words one, and queued titles the
    #: variety gate would refuse today (``pipeline/queue_titles.py``).
    old_form_titles: int = 0
    need_titles: int = 0
    tired_opening: str = ""
    tired_opening_uses: int = 0
    needs_alike_elsewhere: list[str] = field(default_factory=list)
    queued_refused: int = 0
    #: Passages prayed on more than one channel (``pipeline/passage_ownership.py``):
    #: this channel's videos whose passage another channel also has a video of,
    #: its unwritten roadmap entries that name one of those passages, and whether
    #: the prayer the brain would have written next for it is one of them.
    passages_shared: int = 0
    roadmap_shared: int = 0
    next_prayer_shared: int = 0
    #: The frame a Short's title is built on — everything before the bar, less the
    #: reference. ``frame_titles`` of the ``titles_read`` recent titles use the
    #: channel's most-used one, and ``frames_used`` is how many it has in total.
    frame_titles: int = 0
    frames_used: int = 0
    frame_text: str = ""
    #: The colour a channel's still images are given, against the colour its
    #: frames get instead. ``thumb_grade`` / ``poster_grade`` are the channel's
    #: own (ten distinct); ``scene_sanctuary`` / ``scene_blue`` count the Short
    #: scenes the file-name rule grades, which is not the channel's
    #: (``pipeline/shorts_poster.plate_grade_name``).
    thumb_grade: str = ""
    poster_grade: str = ""
    scene_sanctuary: int = 0
    scene_blue: int = 0
    notes: list[str] = field(default_factory=list)

    @property
    def weak_share(self) -> float:
        return self.weak_titles / self.titles_read if self.titles_read else 0.0


def _field(head: str, *names: str) -> str:
    for name in names:
        match = re.search(rf"^{name}:\s*[\"']?(.*?)[\"']?\s*$", head, re.M)
        if match and match.group(1).strip():
            return match.group(1).strip()
    return ""


def read_receipts(published_dir: Path | None = None) -> list[Receipt]:
    """Every published faith video with a channel, a title and a day."""
    from pipeline.channels import normalize_channel_id

    out: list[Receipt] = []
    folder = PUBLISHED_DIR if published_dir is None else published_dir
    for path in sorted(folder.glob("*.md")):
        match = _FRONT.match(path.read_text(encoding="utf-8", errors="replace"))
        if not match:
            continue
        head = match.group(1)
        if "faith" not in _field(head, "niche").lower():
            continue
        day = _field(head, "published_at", "published_on")[:10]
        title = _field(head, "title")
        if not re.fullmatch(r"\d{4}-\d\d-\d\d", day) or not title:
            continue
        out.append(Receipt(
            channel=normalize_channel_id(_field(head, "channel") or None),
            title=title, day=day,
            short=_field(head, "format").lower() == "short" or path.name.startswith("short-"),
        ))
    return out


def split_title(title: str) -> tuple[str, str]:
    """(the reference in the title, the words after the bar) of a Short's title."""
    body = re.sub(r"\s*#shorts\s*$", "", title, flags=re.I)
    stem, _, hook = body.partition(" | ")
    found = _REFERENCE.search(stem)
    return (found.group(0) if found else ""), hook.strip()


def _before_the_bar(title: str) -> str:
    """Everything in a Short's title before the bar, without the #Shorts tag."""
    body = re.sub(r"\s*#shorts\s*$", "", str(title or ""), flags=re.I)
    return body.partition(" | ")[0]


def short_frame(title: str) -> str:
    """The frame a Short's title is built on: before the bar, less the reference.

    ``"Say This Psalm 91 Prayer Before You Sleep | Divine Protection #Shorts"``
    gives ``"say this prayer before you sleep"``: two Shorts on different passages
    are built on the same frame, and that is the thing a reviewer sees when they
    read a channel's uploads in a row.
    """
    stem = _before_the_bar(title)
    found = _REFERENCE.search(stem)
    if found:
        stem = f"{stem[:found.start()]} {stem[found.end():]}"
    return " ".join(re.findall(r"[a-z0-9']+", stem.lower()))


def frame_text(title: str) -> str:
    """The frame as a reader sees it, with the passage left as a slot."""
    stem = _before_the_bar(title)
    found = _REFERENCE.search(stem)
    if found:
        stem = f"{stem[:found.start()]}{{passage}}{stem[found.end():]}"
    return " ".join(stem.split()).strip(" ,:;—-")


def opener(title: str) -> str:
    """The first two words of a Short's title, lower-cased."""
    words = re.findall(r"[a-z0-9']+", str(title or "").lower())
    return " ".join(words[:2])


#: Characters that stand for an apostrophe. Narrators write the curly one — the
#: specs are full of "name\u2019s" — while the KJV corpus is straight. Comparing
#: one against the other made scripture look like unauthored prayer.
_APOSTROPHES = str.maketrans({c: "'" for c in "\u2018\u2019\u02bc" + chr(0x2019)})


#: The modern -or spelling a narrator writes where the KJV corpus has -our. Without
#: this, "the only wise God our Savior" (Jude 1:24, spoken word for word) failed to
#: match the corpus's "Saviour" and was counted as one channel reusing another's
#: prayer sentence. Only words that occur both ways in real narration are listed.
_MODERN_SPELLINGS = {
    "savior": "saviour", "honor": "honour", "favor": "favour", "labor": "labour",
    "armor": "armour", "behavior": "behaviour", "neighbor": "neighbour",
    "splendor": "splendour", "savor": "savour", "harbor": "harbour",
    "vigor": "vigour", "valor": "valour", "odor": "odour", "rumor": "rumour",
}


def _words(text: str) -> list[str]:
    raw = re.findall(r"[a-z']+", str(text or "").translate(_APOSTROPHES).lower())
    return [_MODERN_SPELLINGS.get(w, w) for w in raw]


def _sentences(text: str) -> list[str]:
    out = []
    for piece in re.split(r"(?<=[.!?])\s+", str(text or "")):
        words = _words(piece)
        if len(words) >= MIN_SENTENCE_WORDS:
            out.append(" ".join(words))
    return out


_BIBLE_WORDS: list[str] = []


def _is_scripture(sentence: str) -> bool:
    """True when the Bible has these words in this order, whatever its punctuation.

    A sentence may also open with the speaker's own lead-in ("Psalm 23 says, ..."),
    so the words after any run of up to six opening words are tried as well.
    """
    from pipeline import scripture_text

    if not _BIBLE_WORDS:
        _BIBLE_WORDS.append(" " + " ".join(_words(scripture_text._whole_text())) + " ")
    words = sentence.split()
    for skipped in range(0, 7):
        rest = words[skipped:]
        if len(rest) < MIN_SENTENCE_WORDS - 2:
            break
        if f" {' '.join(rest)} " in _BIBLE_WORDS[0]:
            return True
    return False


def shared_sentences(spec_dir: Path | None = None) -> dict[str, list[str]]:
    """Per channel, its own sentences that another channel's Short also speaks.

    Scripture is left out (two channels may pray the same verse), and so is any
    sentence that names a channel (each closing invitation names its own).
    """
    from pipeline.channel_capabilities import brand_for, known_channels
    from pipeline.channels import normalize_channel_id

    names = [brand_for(cid).display_name.lower() for cid in known_channels()]
    spoken: dict[str, set[str]] = defaultdict(set)
    folder = SPEC_DIR if spec_dir is None else spec_dir
    for path in sorted(folder.glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        channel = normalize_channel_id(data.get("channel"))
        lines = " ".join(str(c[2]) for c in (data.get("captions") or []) if len(c) == 3)
        for sentence in _sentences(lines):
            if any(name in sentence for name in names):
                continue
            spoken[sentence].add(channel)
    out: dict[str, list[str]] = defaultdict(list)
    for sentence, channels in spoken.items():
        if len(channels) < 2 or _is_scripture(sentence):
            continue
        for channel in channels:
            out[channel].append(sentence)
    return out


def network_openers(*, published_dir: Path | None = None) -> dict:
    """How many of the network's Short titles open with words another channel uses.

    A frame is each channel's own — "Prayer at Sunrise" on one, "Prayer at Noon"
    on another — so the frame table can read 20 of 20 on every channel and still
    say nothing about the network. What the ten channels share is the opening:
    on 17 November 2026, 237 of 238 published Short titles began "Say This" or
    "Pray This", and no other opening was used at all.

    Read from the receipts, so the figure moves when the writing does.
    """
    receipts = read_receipts(published_dir)
    openers_of = [opener(r.title) for r in receipts if r.short]
    channels = defaultdict(set)
    for receipt in receipts:
        if receipt.short:
            channels[opener(receipt.title)].add(receipt.channel)
    shared = sum(1 for word in openers_of if len(channels.get(word, ())) > 1)
    counts = Counter(word for word in openers_of if word)
    top, uses = counts.most_common(1)[0] if counts else ("", 0)
    return {"titles": len(openers_of), "shared": shared, "opener": top, "uses": uses,
            "openings": len(counts)}


def backdrop_plates(*, published_dir: Path | None = None) -> dict:
    """The photographs the ten channels' thumbnails fall back to, and who shares them.

    `pipeline.thumbnail_ctr.curated_backdrop_for` picks a cleared 16:9 plate by
    hashing the job id, for any job whose own footage yields no usable still — and
    `set-thumbnail.yml`, the owner's manual path, passes it directly, so every
    hand-set thumbnail is one of those plates. The pool is chosen by the channel's
    grade and holds a handful of files, so the same photograph can sit on several
    channels at once. Read from the front matter of every published faith
    long-form; the figure moves when the pool or the ids do.

    Reports only. It cannot tell whether a given frame used the fallback — the
    job's own footage, when it has any, wins — so this is the fallback's worst
    case, not a count of shipped plates.
    """
    from pipeline import thumbnail_ctr
    from pipeline.channels import normalize_channel_id

    folder = PUBLISHED_DIR if published_dir is None else published_dir
    rows: list[tuple[str, str, str, str, str]] = []
    stamped_videos = 0
    for path in sorted(folder.glob("*.md")):
        match = _FRONT.match(path.read_text(encoding="utf-8", errors="replace"))
        if not match:
            continue
        head = match.group(1)
        if "faith" not in _field(head, "niche").lower():
            continue
        if _field(head, "format").lower() == "short" or path.name.startswith("short-"):
            continue
        key = _field(head, "id", "slug")
        if not key:
            continue
        channel = normalize_channel_id(_field(head, "channel") or None)
        stamp = _field(head, "published_at", "uploaded_at", "published_on")
        plate = thumbnail_ctr.curated_backdrop_for(key, channel_id=channel)
        plate_name = plate.name if plate else ""
        raw_backdrop = _field(head, "thumbnail_backdrop").strip()
        if raw_backdrop and raw_backdrop.lower() != "procedural":
            stamped_videos += 1
            effective = thumbnail_ctr.normalize_backdrop_key(raw_backdrop) or plate_name
        else:
            effective = thumbnail_ctr.normalize_backdrop_key(plate_name)
        rows.append((stamp, path.name, channel, plate_name, effective))

    used = Counter(plate for _st, _name, _ch, plate, _eff in rows if plate)
    effective_used = Counter(eff for _st, _name, _ch, _plate, eff in rows if eff)
    channels_of: dict[str, set[str]] = defaultdict(set)
    for _st, _name, channel, plate, _eff in rows:
        if plate:
            channels_of[plate].add(channel)
    pairs = shared_pairs = 0
    by_plate = defaultdict(list)
    for _st, _name, channel, plate, _eff in rows:
        by_plate[plate].append(channel)
    for plate, chans in by_plate.items():
        n = len(chans)
        pairs += n * (n - 1) // 2
        for i, a in enumerate(chans):
            shared_pairs += sum(1 for b in chans[i + 1:] if a != b)

    by_channel: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    for stamp, name, channel, _plate, eff in rows:
        by_channel[channel].append((stamp, name, eff))
    adjacent_repeats = adjacent_pairs = 0
    for items in by_channel.values():
        items.sort(key=lambda it: (it[0], it[1]))
        for prev, cur in zip(items, items[1:]):
            adjacent_pairs += 1
            if prev[2] and prev[2] == cur[2]:
                adjacent_repeats += 1

    top, top_videos = used.most_common(1)[0] if used else ("", 0)
    return {
        "videos": len(rows),
        "plates": len(used),
        "stamped_videos": stamped_videos,
        "distinct_backdrops": len(effective_used),
        "adjacent_repeats": adjacent_repeats,
        "adjacent_pairs": adjacent_pairs,
        "pool_nocturnal": len(thumbnail_ctr._ALL_CURATED_PLATES),
        "pool_daylight": len(thumbnail_ctr._DAYLIGHT_CURATED_PLATES),
        "top_plate": top,
        "top_videos": top_videos,
        "top_channels": sorted(channels_of.get(top, set())),
        "pairs": pairs,
        "shared_pairs": shared_pairs,
    }


def short_backdrop_plates(*, published_dir: Path | None = None) -> dict:
    """Count Shorts poster backdrop diversity and adjacent same-channel repeats."""
    from pipeline import shorts_poster, thumbnail_ctr
    from pipeline.channels import normalize_channel_id

    folder = PUBLISHED_DIR if published_dir is None else published_dir
    by_channel: dict[str, list[tuple[str, str, str]]] = defaultdict(list)
    used: Counter[str] = Counter()
    legacy_default = 0
    total = 0
    default_norm = thumbnail_ctr.normalize_backdrop_key(shorts_poster.DEFAULT_PLATE)
    for path in sorted(folder.glob("*.md")):
        match = _FRONT.match(path.read_text(encoding="utf-8", errors="replace"))
        if not match:
            continue
        head = match.group(1)
        if "faith" not in _field(head, "niche").lower():
            continue
        if _field(head, "format").lower() != "short" and not path.name.startswith("short-"):
            continue
        total += 1
        channel = normalize_channel_id(_field(head, "channel") or None)
        stamp = _field(head, "published_at", "uploaded_at", "published_on")
        raw_plate = _field(head, "thumbnail_plate").strip()
        norm = thumbnail_ctr.normalize_backdrop_key(raw_plate)
        if raw_plate:
            used[raw_plate] += 1
        if norm == default_norm:
            legacy_default += 1
        by_channel[channel].append((stamp, path.name, norm))

    adjacent_repeats = adjacent_pairs = 0
    for items in by_channel.values():
        items.sort(key=lambda it: (it[0], it[1]))
        for prev, cur in zip(items, items[1:]):
            adjacent_pairs += 1
            if prev[2] and prev[2] == cur[2]:
                adjacent_repeats += 1
    top, top_shorts = used.most_common(1)[0] if used else ("", 0)
    return {
        "shorts": total,
        "pool_curated": len(shorts_poster.CURATED_SHORT_PLATES),
        "distinct_plates": len(used),
        "legacy_default_count": legacy_default,
        "top_plate": top,
        "top_shorts": top_shorts,
        "adjacent_repeats": adjacent_repeats,
        "adjacent_pairs": adjacent_pairs,
    }


def scene_grades(*, spec_dir: Path | None = None) -> dict[str, list[int]]:
    """Count each channel's Short scenes by the grade their file name takes.

    ``tools/shorts.prep_plate`` grades a photograph with ``grade_sanctuary`` when
    its name contains ``prayer`` or ``psalm`` and with ``grade_blue`` otherwise,
    and the scene files are named after the Short's own key
    (``short-psalm91-scene-01.jpg``). So this is the colour the channel's frames
    actually receive, counted from the specs rather than assumed. The rule itself
    is named once, in ``pipeline/shorts_poster.plate_grade_name`` — the renderer
    and this count read the same function.
    """
    from pipeline.channels import normalize_channel_id
    from pipeline.shorts_poster import plate_grade_name

    counts: dict[str, list[int]] = defaultdict(lambda: [0, 0])
    folder = SPEC_DIR if spec_dir is None else Path(spec_dir)
    for path in sorted(folder.glob("*.json")):
        try:
            spec = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            continue
        # A spec with no channel is the first channel's, the same convention
        # `read_receipts` uses — otherwise its scenes silently leave the count.
        channel = normalize_channel_id(spec.get("channel"))
        for scene in spec.get("scenes") or []:
            name = str(scene.get("img") or "")
            if not name:
                continue
            counts[channel][0 if plate_grade_name(name) == "sanctuary" else 1] += 1
    return counts


def measure(*, today: datetime | None = None, published_dir: Path | None = None,
            spec_dir: Path | None = None, queue_dir: Path | None = None,
            shorts_queue_dir: Path | None = None) -> list[Row]:
    from pipeline import title_variety
    from pipeline.channel_capabilities import brand_for, known_channels
    from pipeline.short_release import hook_adds_nothing
    from pipeline.shorts_poster import grade_for

    if queue_dir is None:
        # A caller that names its own published folder is not shown the real queue.
        queue_dir = QUEUE_DIR if published_dir is None else Path("/nonexistent-queue")
    if shorts_queue_dir is None:
        # Nor the real network's Shorts: the passage ledger is the whole network,
        # so a measure of a named folder must read only that folder's channels.
        shorts_queue_dir = (SHORTS_QUEUE_DIR if published_dir is None
                            else Path("/nonexistent-shorts-queue"))
    long_titles = title_variety.listed(
        published_dir=PUBLISHED_DIR if published_dir is None else published_dir,
        queue_dir=queue_dir)

    now = today or datetime.now(timezone.utc)
    last_day = (now - timedelta(days=1)).strftime("%Y-%m-%d")
    window = {(now - timedelta(days=n)).strftime("%Y-%m-%d") for n in range(1, RATE_DAYS + 1)}
    receipts = read_receipts(published_dir)
    shared = shared_sentences(spec_dir)
    grades = scene_grades(spec_dir=spec_dir)
    passage_rows: list | None = None
    ledger = None

    rows: list[Row] = []
    for channel in known_channels():
        brand = brand_for(channel)
        mine = [r for r in receipts if r.channel == channel]
        row = Row(channel=channel, name=brand.display_name)
        # The colour the stills wear, and the colour the frames are given instead.
        row.thumb_grade = str(getattr(brand, "ctr_grade", "") or "")
        row.poster_grade = grade_for(channel)
        row.scene_sanctuary, row.scene_blue = grades.get(channel, [0, 0])
        row.long_last_day = sum(1 for r in mine if r.day == last_day and not r.short)
        row.shorts_last_day = sum(1 for r in mine if r.day == last_day and r.short)
        active_days = {r.day for r in mine if r.day in window}
        if active_days:
            # Over the days the channel actually published, so a channel a few
            # days old is not shown a rate diluted by days before it existed.
            row.per_day = round(sum(1 for r in mine if r.day in window) / len(active_days), 1)
        shorts = sorted((r for r in mine if r.short), key=lambda r: r.day)[-RECENT_TITLES:]
        row.titles_read = len(shorts)
        for receipt in shorts:
            label, hook = split_title(receipt.title)
            if not hook or hook_adds_nothing(hook, brand, label):
                row.weak_titles += 1
        # The frame each of those titles is built on, and how many frames the
        # channel has at all. One frame for every title is the mould YouTube's
        # inauthentic-content policy names; the hook after the bar varies, the
        # words before it do not.
        frames = [short_frame(r.title) for r in shorts]
        seen = Counter(frame for frame in frames if frame)
        row.frames_used = len(seen)
        if seen:
            common, uses = seen.most_common(1)[0]
            row.frame_titles = uses
            row.frame_text = next(frame_text(r.title) for r in shorts
                                  if short_frame(r.title) == common)
            if (row.titles_read >= MIN_TITLES
                    and uses / row.titles_read >= FRAME_SHARE):
                row.notes.append(
                    f"{uses} of its last {row.titles_read} Short titles are built on one "
                    f"frame: '{row.frame_text}'")
        counts = Counter(r.title for r in mine)
        row.repeated_titles = sum(n - 1 for n in counts.values() if n > 1)
        row.shared_sentences = len(shared.get(channel, []))
        if row.titles_read >= MIN_TITLES and row.weak_share > WEAK_TITLE_SHARE:
            row.notes.append(
                f"{row.weak_titles} of its last {row.titles_read} Short titles say nothing "
                "of their own after the bar")
        if row.shared_sentences:
            row.notes.append(
                f"{row.shared_sentences} prayer sentence(s) are also spoken on another channel")
        variety = title_variety.variety_for(channel, rows=long_titles)
        row.old_form_titles = sum(
            1 for listed in long_titles
            if listed.channel == channel and not listed.queued
            and title_variety.names_no_need(
                title_variety.need_of(listed.title, brand.display_name)))
        row.need_titles = len(variety.recent)
        for word, uses in variety.tired_openings().items():
            row.tired_opening, row.tired_opening_uses = word, uses
            row.notes.append(
                f"{uses} of its last {row.need_titles} long-prayer titles open with "
                f"'{word.capitalize()}'")
            break
        row.needs_alike_elsewhere = [
            need for need in variety.own
            if any(title_variety.alike(need, other) for other in variety.elsewhere)]
        if row.needs_alike_elsewhere:
            row.notes.append(
                f"{len(row.needs_alike_elsewhere)} long-prayer title(s) word the need "
                "almost as another channel does: "
                + "; ".join(f"'{need}'" for need in row.needs_alike_elsewhere[:3]))
        # Titles still waiting in the queue that the gate would refuse today. The
        # authoring gate keeps new ones out; this counts what was written before
        # it and would publish as it stands (``pipeline/queue_titles.py``).
        from pipeline import queue_titles
        row.queued_refused = len(queue_titles.failing(
            channel, published_dir=PUBLISHED_DIR if published_dir is None else published_dir,
            queue_dir=queue_dir, rows=long_titles))
        if row.queued_refused:
            row.notes.append(
                f"{row.queued_refused} queued title(s) would be refused by the variety "
                "gate today and publish as they stand")
        # Passages prayed on more than one channel. The seasonal lists have never
        # allowed one; the roadmaps were never compared with each other or with
        # what the channels have made, so they drifted.
        if passage_rows is None:
            # Read once for every channel: the ledger is the whole network.
            from pipeline import passage_ownership
            passage_rows = passage_ownership.passages(
                published_dir=PUBLISHED_DIR if published_dir is None else published_dir,
                queue_dir=queue_dir,
                spec_dir=spec_dir if spec_dir is not None else SPEC_DIR,
                shorts_queue_dir=shorts_queue_dir)
            ledger = passage_ownership.ledger(passage_rows)
        from pipeline import passage_ownership
        row.passages_shared = len(passage_ownership.overlaps(
            channel, rows=passage_rows, index=ledger))
        ahead = passage_ownership.roadmap_ahead(
            channel, passage_ownership.taken_longform_ids(
                queue_dir=queue_dir,
                published_dir=PUBLISHED_DIR if published_dir is None else published_dir))
        own, shared_entries = passage_ownership.own_first(ahead, channel, index=ledger)
        row.roadmap_shared = len(shared_entries)
        # The selector's own choice. It steps over a shared passage whenever the
        # channel still has one of its own unwritten, so this is 1 only when
        # nothing unique is left — the channel would then repeat a passage
        # rather than run dry.
        row.next_prayer_shared = int(bool(shared_entries) and not own)
        if row.passages_shared:
            row.notes.append(
                f"{row.passages_shared} video(s) pray a passage another channel "
                "already prays")
        if row.roadmap_shared:
            row.notes.append(
                f"{row.roadmap_shared} unwritten roadmap prayer(s) name a passage "
                "another channel already prays")
        if row.next_prayer_shared:
            row.notes.append(
                "the next prayer its roadmap would write is of a passage another "
                "channel already prays")
        rows.append(row)
    return rows


def render(rows: list[Row], network: dict | None = None) -> str:
    lines = [
        "### How alike the channels look",
        "",
        "These are this repository's own measures of what YouTube's monetisation and "
        "spam policies describe (videos that look made from a template; many similar "
        "videos across linked channels). YouTube publishes no numbers for them.",
        "",
        "| Channel | Yesterday (long + Shorts) | Per day, last "
        f"{RATE_DAYS} | Recent Short titles with nothing of their own | Titles used twice "
        "| Sentences shared with another channel |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.name} | {row.long_last_day} + {row.shorts_last_day} | {row.per_day:g} "
            f"| {row.weak_titles} of {row.titles_read} | {row.repeated_titles} "
            f"| {row.shared_sentences} |")
    total = sum(r.long_last_day + r.shorts_last_day for r in rows)
    lines += ["", f"All channels together published {total} videos yesterday (UTC)."]
    lines += [
        "",
        "#### Short titles built on one frame",
        "",
        "A Short's title is `<what the channel says> | <its own hook>`. The hook was "
        "fixed on 16 November so that it says something of its own; the words before "
        "the bar are set per channel in `pipeline/channel_capabilities.py` "
        "(`Brand.short_title_template`) and never change, so every Short on a channel "
        "is built on one frame with the passage swapped. YouTube's monetisation policy "
        "refuses content that \"feels interchangeable from video to video\", and its "
        "spam policy covers many similar videos across linked channels. No live title "
        "is edited by anything here.",
        "",
        "| Channel | Recent Short titles read | Built on the channel's one frame "
        "| Frames it has | The frame |",
        "|---|---|---|---|---|",
    ]
    for row in rows:
        frame = f"`{row.frame_text}`" if row.frame_text else "none"
        lines.append(
            f"| {row.name} | {row.titles_read} | {row.frame_titles} of {row.titles_read} "
            f"| {row.frames_used} | {frame} |")
    if network and network.get("titles"):
        lines += [
            "",
            f"Across the ten channels, **{network['shared']} of {network['titles']}** "
            f"published Short titles open with two words another channel also uses "
            f"(\"{network['opener'].title()}\", {network['uses']} of them); the network "
            f"uses {network['openings']} opening(s) in all.",
        ]
    if network and network.get("plates"):
        plates = network["plates"]
        if plates.get("videos"):
            names = ", ".join(plates["top_channels"][:3])
            more = "" if len(plates["top_channels"]) <= 3 else " and others"
            lines += [
                "",
                "#### Thumbnail backdrops",
                "",
                "When a job's own footage yields no usable still, the thumbnail falls "
                "back to a cleared 16:9 plate chosen by hashing the job id "
                "(`pipeline/thumbnail_ctr.py`). The owner's manual "
                "`set-thumbnail.yml` run always takes that path. The pool is "
                f"**{plates['pool_nocturnal']} photographs** for the night grades and "
                f"**{plates['pool_daylight']}** for the daylight ones, so the fallback "
                "repeats the same picture across channels.",
                "",
                "| | Reading |",
                "|---|---|",
                f"| Published long-forms | {plates['videos']} |",
                f"| Distinct plates they fall back to | {plates['plates']} |",
                f"| Most-used plate | `{plates['top_plate']}` — {plates['top_videos']} "
                f"video(s) on {len(plates['top_channels'])} channel(s) ({names}{more}) |",
                f"| Video pairs sharing a plate | {plates['pairs']} "
                f"({plates['shared_pairs']} of them cross-channel) |",
                f"| Receipts with stamped backdrop | {plates.get('stamped_videos', 0)} "
                f"({plates.get('distinct_backdrops', plates['plates'])} distinct) |",
                f"| Adjacent same-channel repeats | {plates.get('adjacent_repeats', 0)} / "
                f"{plates.get('adjacent_pairs', 0)} |",
                "",
                "New uploads and thumbnail syncs now exclude recent per-channel backdrops "
                "and rotate via least-recently-used ordering (`pipeline/thumbnail_ctr.py`).",
            ]
    if network and network.get("short_plates"):
        sp = network["short_plates"]
        if sp.get("shorts"):
            top_label = f"`{sp['top_plate']}` — {sp['top_shorts']} Short(s)" if sp.get("top_plate") else "none"
            lines += [
                "",
                "#### Short poster backdrops",
                "",
                "| | Reading |",
                "|---|---|",
                f"| Published Shorts | {sp['shorts']} |",
                f"| Cleared portrait rotation pool | {sp['pool_curated']} plates |",
                f"| Distinct stamped backdrops | {sp['distinct_plates']} |",
                f"| Legacy default plate (`short-prayer-cover-poster.jpg`) | {sp['legacy_default_count']} |",
                f"| Most-used stamped backdrop | {top_label} |",
                f"| Adjacent same-channel repeats | {sp['adjacent_repeats']} / {sp['adjacent_pairs']} |",
            ]
    total_sanctuary = sum(row.scene_sanctuary for row in rows)
    total_scenes = sum(row.scene_sanctuary + row.scene_blue for row in rows)
    if total_scenes:
        share = total_sanctuary / total_scenes
        agree = sum(1 for row in rows
                    if row.thumb_grade and row.thumb_grade == row.poster_grade)
        lines += [
            "",
            "#### The grades the stills wear, and the colour the frames get",
            "",
            "The still images a channel ships are its own: the 16:9 thumbnail reads "
            "`Brand.ctr_grade` and the 9:16 poster reads `shorts_poster.grade_for`, "
            "which together give ten distinct grades across ten channels. The frames "
            "underneath them are not. A Short's photographs take the night channel's "
            "sanctuary grade whenever the scene's file name contains \"prayer\" or "
            "\"psalm\" — and the files are named after the Short's own key — so the "
            "colour follows the passage, not the channel; every licensed clip is the "
            "documentary blue whichever channel it lands on; and every long-form frame "
            "is one grade for the network (`pipeline/prayer_visuals.py`). The music "
            "follows the same rule: `tools/score.py` builds every video's bed from one "
            "chord progression (`PROG`, Am–F–C–G–Am–Dm–F–E) and `generate_score`'s "
            "`key` only names the file.",
            "",
            "| Channel | Thumbnail grade | Poster grade | Short scenes given the "
            "sanctuary grade by their file name | Scenes read |",
            "|---|---|---|---|---|",
        ]
        for row in rows:
            scenes = row.scene_sanctuary + row.scene_blue
            lines.append(
                f"| {row.name} | {row.thumb_grade or 'none'} | {row.poster_grade or 'none'} "
                f"| {row.scene_sanctuary} | {scenes} |")
        lines += [
            "",
            f"{agree} of {len(rows)} channels draw their thumbnail and their poster in "
            f"the same grade; the frame rule never reads the channel, so frames whose "
            f"colour is the channel's own: **0 of {len(rows)}**. Of {total_scenes} Short "
            f"scenes, **{total_sanctuary} ({share:.0%})** take the sanctuary grade "
            "because of the words in their file name.",
        ]
    lines += [
        "",
        "#### Long-prayer titles",
        "",
        "The long prayers earn the hours that count. The old form opens with the passage "
        "(\"Psalm 23:5 Provision Prayer\") and is replaced, at most two a channel a day, "
        "once a video is a week old and unwatched. The other columns watch that the titles "
        "replacing it do not become one mould themselves, and the last counts the queued "
        "titles the gate would refuse today — the ones written before it existed.",
        "",
        "| Channel | Published titles still in the old form | Need-first titles read "
        "| Opening word used too often | Needs worded as another channel words one "
        "| Queued titles the gate would refuse |",
        "|---|---|---|---|---|---|",
    ]
    for row in rows:
        tired = (f"'{row.tired_opening.capitalize()}' ({row.tired_opening_uses})"
                 if row.tired_opening else "none")
        lines.append(
            f"| {row.name} | {row.old_form_titles} | {row.need_titles} | {tired} "
            f"| {len(row.needs_alike_elsewhere)} | {row.queued_refused} |")
    lines += [
        "",
        "#### Passages prayed on more than one channel",
        "",
        "The seasonal lists have never given one passage to two channels "
        "(``pipeline/seasonal.py``: \"ten channels praying the same verse on the "
        "same day is the templated content YouTube's inauthentic-content policy "
        "describes\"). Nothing held the roadmaps to it, so they drifted: on "
        "16 November 2026 twenty passages were prayed on more than one channel "
        "and 104 unwritten roadmap entries still named one of them. The last "
        "column is the prayer the brain would write next for the channel: "
        "``select_next_scripture`` now steps over a shared passage whenever the "
        "channel still has one of its own unwritten, so it reads 0 on every "
        "channel — it read 1 on The Midday Watch, The Provision Table, The "
        "Covenant Shield and The Praise Garden before that. The first two "
        "columns are the owner's to decide: which channel keeps a passage is a "
        "content decision, not one a program should make.",
        "",
        "| Channel | Videos praying a passage another channel prays | Unwritten "
        "roadmap prayers of a shared passage | Next prayer repeats another "
        "channel's passage |",
        "|---|---|---|---|",
    ]
    for row in rows:
        lines.append(
            f"| {row.name} | {row.passages_shared} | {row.roadmap_shared} "
            f"| {row.next_prayer_shared} |")
    shared_passages = sum(1 for row in rows if row.passages_shared)
    lines += [
        "",
        f"{shared_passages} of {len(rows)} channels pray at least one passage "
        "another channel already prays.",
    ]
    noted = [f"- **{row.name}:** {note}" for row in rows for note in row.notes]
    if noted:
        lines += ["", "Over the repository's own mark:", *noted]
    return "\n".join(lines) + "\n"


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--json", action="store_true", help="print the rows as JSON")
    args = parser.parse_args(argv)

    rows = measure()
    if not rows:
        print("::error title=Channel sameness::no channel is registered", flush=True)
        return 1
    if args.json:
        print(json.dumps([{**asdict(row), "weak_share": round(row.weak_share, 3)}
                          for row in rows], indent=2))
        return 0
    network = network_openers()
    network["plates"] = backdrop_plates()
    network["short_plates"] = short_backdrop_plates()
    report = render(rows, network)
    print(report)
    for row in rows:
        for note in row.notes:
            # A comma would end the annotation's title.
            print(f"::warning title=Channels look alike ({row.channel})::{row.name}: {note}",
                  flush=True)
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a", encoding="utf-8") as handle:
            handle.write(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
