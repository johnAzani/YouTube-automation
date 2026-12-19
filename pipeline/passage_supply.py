"""Passages no channel has prayed, found in the Bible the repository already ships.

Why this exists. On 30 November 2026 every channel's roadmap was exhausted and
every evergreen list was empty: `scripts/roadmap_headroom.py` reported **0 left
on all ten channels**, `pipeline/shorts_supply.py` reported every channel
**dry**, and thirteen unit tests were red on `main` for those two reasons alone.
Shorts had stopped going out; long-forms were still publishing from a queue of
13 to 29 approved scripts, and nothing could write another one.

The system had said so in good time. Issue #473 opened on 19 November and
named the date each channel would run dry, and every date came true. What was
missing was not the warning but the supply: a roadmap row and an evergreen
passage were both hand-researched, so refilling them was a session of reading
the Bible with a concordance — done twice in a week (21 and 25 November, six
and eight rows), and drained again in days at one long-form and five Shorts per
channel per day.

This module does the concordance work. For each channel it reads the 31,102
verses bundled at `assets/scripture/kjv.json.gz` and finds the verses that are
*about that channel's need* and that *no channel has prayed anywhere* — not in a
Short spec, not in a Shorts queue, not in a long-form's front matter, not on any
of the ten roadmaps. It writes the list with the verses' own words so a person
can see what would be planned before it is.

It proposes; it does not plan. A roadmap row still carries a theme, a hook and an
intent in the channel's voice, and those are written by a person who has read
the verse. What this removes is the search. The one place it feeds Shorts is as
a last resort: when a channel's evergreen list and its roadmap-ahead are both
empty, `pipeline/evergreen_shorts.candidates` offers the channel's ``CORPUS``
passages — verses found here, then read and approved by a person — labelled
``corpus`` on every manifest written from them
(`GeminiBrain.generate_standalone_short`). The brain still authors the Short;
`pipeline/scripture_text.quote_problems` still refuses a narration that misquotes
the verse; the first-frame guard still applies. A keyword match is never offered
on its own.

What a "fit" is. Each channel names its need in a few word stems (``NEEDS``).
A verse fits when it carries two or more of them, is between 8 and 60 words, and
carries none of the words in ``UNSUITABLE`` — the verses of the Bible that are
about something no prayer channel prays. Matches are ranked by how many stems
they carry, then by how familiar the book is (``BOOK_WEIGHT``), then by how close
the verse is to twenty-two words. A match is **not** a claim that the verse is
well known or often searched: that is the evergreen lists' standard, and a
keyword cannot see it. It is a claim that the verse is unused and on subject.

Standard library only, like every reading the daily growth job runs.

    python -m pipeline.passage_supply                 # the table
    python -m pipeline.passage_supply --json          # the same, as JSON
    python -m pipeline.passage_supply --channel prayer4 --per-channel 30
"""
from __future__ import annotations

import argparse
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterable

from pipeline.books import split_reference
from pipeline.evergreen_shorts import used_references
from pipeline.scripture_text import _bible

ROOT = Path(__file__).resolve().parents[1]
REPORT_PATH = ROOT / "content" / "research" / "passage_supply.json"
QUEUE_DIR = ROOT / "content" / "queue"
PUBLISHED_DIR = ROOT / "content" / "published"

#: Words that mark a verse as being about a channel's need, and how strongly.
#: Matched as word prefixes, lower-cased ("rest" also matches "resteth";
#: "trust" matches "trusteth"). 3 is the channel's own subject, 2 is adjacent,
#: 1 is a word many devotional verses carry. A verse's fit is the sum of the
#: weights of the distinct words it carries.
NEEDS: dict[str, dict[str, int]] = {
    # The Secret Place: the bed, the dark, the mind that will not stop.
    "secret-place": {
        "sleep": 3, "lie down": 3, "liest down": 3, "lieth down": 3,
        "lay me down": 3, "in peace": 3, "couch": 3, "lay down": 2, "rest": 2,
        "peace": 2, "quiet": 2, "refuge": 2, "trust": 2, "fear not": 2,
        "safety": 2, "sweet": 2, "wait upon": 2, "still": 1, "dwell": 1,
        "shadow": 1, "afraid": 1, "keepeth": 1, "preserv": 1, "safe": 1,
        "satisf": 1, "hide": 1, "abide": 1, "night": 1, "bed": 1, "dwelling": 1,
    },
    # The Morning Altar: the first minutes of the day.
    "prayer2": {
        "morning": 3, "early": 2, "dawn": 3, "sunris": 3, "awake": 2,
        "awaketh": 2, "mercies": 2, "dew": 2, "arise": 1, "first": 1, "light": 2,
        "glad": 1, "rejoice": 1, "strength": 1, "voice": 1, "cry": 1, "hear": 1,
        "direct": 1, "path": 1, "new": 1, "day": 1, "hand": 1, "shew": 1,
        "lovingkindness": 2, "faithful": 1, "uphold": 1, "satisf": 1, "trust": 1,
    },
    # The Midday Watch: the middle of the working day, strength running low.
    "prayer3": {
        "strength": 3, "weary": 3, "faint": 2, "labour": 2, "labor": 2,
        "refresh": 2, "yoke": 2, "burden": 2, "rest": 2, "persever": 2,
        "endure": 2, "reward": 2, "diligent": 1, "hands": 1, "abound": 1,
        "bear": 1, "carry": 1, "satisf": 1, "bread": 1, "work": 1, "toil": 1,
        "renew": 2, "wait upon": 2, "not faint": 2, "prosper": 1, "heavy": 2,
        "strengthen": 2, "mount up": 2, "run": 1, "walk": 1, "slack": 2,
        "hand of the diligent": 3, "diligence": 2, "labour of": 1, "weary and heavy": 3,
        "come unto me": 3, "rest unto": 2, "burden is": 1, "easy": 1, "light": 1,
        "fruit": 1, "work of": 1, "doeth": 1, "prospereth": 2, "whatsoever he doeth": 2,
        "plenteous": 2, "rich": 1, "want": 1, "no want": 2, "diligent in": 2,
        "ironsharpens": 0, "sharpeneth": 1, "counteth": 0, "stirreth": 0,
    },
    # The Midnight Watch: the hour of the long fight — standing, kept, until morning.
    "prayer4": {
        "watch": 3, "midnight": 3, "at midnight": 3, "fourth watch": 3,
        "night": 1, "by night": 2, "night season": 2, "dark": 1, "darkness": 1,
        "fight": 2, "battle": 2, "overcome": 2, "victory": 2, "prevail": 2,
        "wrestle": 2, "endure": 2, "faint not": 2, "faint": 1, "weary": 1,
        "armour": 2, "armor": 2, "shield": 2, "arise": 2, "awake": 1, "cry": 1,
        "deliver": 2, "snare": 1, "stand": 2, "stand still": 2, "enemy": 1,
        "keep": 1, "terror": 1, "counsellor": 1, "with thee": 2, "with you": 2,
        "i am with": 3, "strengthen": 2, "hold": 1, "help": 1, "strong": 1,
        "good courage": 3, "courage": 2, "fear not": 2, "afraid": 1,
        "patience": 2, "longsuffering": 1, "wait": 2, "hope": 2, "trust": 1,
        "salvation": 1, "light": 1, "morning": 2, "dawn": 2, "joy cometh": 3,
        "weeping": 1, "endureth": 2, "holdeth": 1, "slumber": 2, "sleepeth": 2,
        "keepeth israel": 3, "prayed": 2, "praying": 2, "pray": 1, "give thanks": 2,
        "songs in the night": 3, "in the night": 2, "candle": 1, "lamp": 1,
        "burning": 1, "cock": 1, "second watch": 3, "third watch": 3,
        "refuge": 1, "hold up": 1, "uphold": 1, "not be moved": 2, "not fear": 2,
    },
    # The Family Altar: the home, the marriage, the children. "House", "son" and
    # "seed" are in a thousand verses of genealogy and war, so they weigh one;
    # the words that name a household at rest weigh three.
    "prayer5": {
        "household": 3, "children": 3, "family": 3, "olive plants": 3,
        "round about thy table": 3, "children's children": 3, "thy house": 3,
        "dwell together": 3, "in unity": 3, "buildeth the house": 3,
        "commandeth his children": 3, "household of": 3, "thy seed": 2,
        "wife": 2, "husband": 2, "inherit": 2, "mother": 2, "father": 2,
        "child": 2, "home": 2, "generation": 2, "brethren": 2, "marriage": 2,
        "widow": 1, "fatherless": 2, "orphan": 2, "depart not": 1, "old men": 2,
        "boys and girls": 3, "playing": 1, "streets of": 1, "table": 1,
        "house": 1, "seed": 1, "son": 1, "daughter": 1, "together": 1,
        "dwell": 1, "peace": 1, "bless": 1, "love": 1, "kind": 1, "merciful": 1,
        "establish": 1, "sure house": 3, "build": 1, "labour": 1, "heritage": 2,
        "inheritance of the lord": 3, "reward": 1, "arrow": 0, "quiver": 2,
        "happy": 1, "blessed": 1, "generation of": 1, "seed shall": 2,
    },
    # The Healing Balm: the body and the heart that hurt.
    "prayer6": {
        "heal": 3, "health": 3, "sick": 2, "sickness": 2, "disease": 2,
        "physician": 3, "restore": 2, "recover": 2, "mend": 2, "whole": 1,
        "pain": 2, "hurt": 1, "wounded": 1, "broken": 1, "infirm": 2,
        "strength": 1, "bear": 1, "carry": 1, "grief": 2, "sorrow": 2,
        "comfort": 2, "mercy": 1, "touch": 1, "cure": 2, "trouble": 1,
        "heavy": 2, "weary": 1, "afflict": 1, "bind up": 2, "healed": 2,
    },
    # The Provision Table: work, bread, money, an open door.
    "prayer7": {
        "bread": 3, "provision": 3, "provide": 2, "plenty": 2, "abundance": 3,
        "abundant": 2, "rich": 1, "riches": 1, "wealth": 2, "treasure": 1,
        "storehouse": 2, "increase": 2, "prosper": 3, "bounty": 2, "open door": 3,
        "work": 1, "hands": 1, "seed": 1, "harvest": 2, "satisf": 1,
        "overflow": 2, "filled": 1, "give": 1, "give thee": 2,
        "want no good thing": 3, "food": 1, "feed": 1, "poor": 1, "need": 1,
    },
    # The Covenant Shield: fear, danger, the journey.
    "prayer8": {
        "protect": 3, "refuge": 2, "fortress": 3, "shield": 2, "preserv": 2,
        "danger": 2, "arrow": 2, "snare": 2, "terror": 2, "journey": 2,
        "fear": 1, "afraid": 2, "trust": 2, "hide": 1, "shadow": 1, "keep": 2,
        "safe": 2, "deliver": 2, "enemy": 1, "way": 1, "path": 1, "tent": 1,
        "dwelling": 1, "no evil": 3, "buckler": 2, "strong hold": 2,
        "go out": 1, "come in": 1, "wings": 1, "cover": 1, "preserveth": 2,
    },
    # The Praise Garden: thanks and praise.
    "prayer9": {
        "praise": 3, "thank": 3, "thanks": 3, "sing": 2, "rejoice": 2, "joy": 2,
        "glad": 2, "glory": 1, "worship": 2, "magnify": 2, "bless": 2,
        "shout": 1, "timbrel": 1, "harp": 1, "psaltery": 1, "song": 2,
        "musick": 1, "music": 1, "dance": 1, "gladness": 2, "mercy": 1,
        "goodness": 2, "give thanks": 3, "bless the lord": 3, "praises": 2,
        "joyful": 2, "rejoiceth": 1, "new song": 2, "strings": 1, "sing unto": 2,
    },
    # The Guided Path: guidance, wisdom, the decision in front of you.
    "prayer10": {
        "guide": 3, "lead": 2, "wisdom": 3, "counsel": 2, "direct": 2,
        "instruct": 2, "teach": 2, "discern": 2, "acknowledge": 2, "path": 2,
        "steps": 2, "understand": 2, "shew": 1, "show": 1, "knowledge": 2,
        "trust": 2, "go": 1, "walk": 1, "light": 1, "upright": 1, "way": 1,
        "lead me": 3, "guide me": 3, "thy way": 1, "direct thy": 2,
        "understanding": 2, "wise": 1, "ordered": 1, "establish": 1, "plain": 1,
    },
}

#: A fit is the sum of its words' weights; below this it is a coincidence.
MIN_SCORE = 5

#: A verse about prayer speaks to or of God. One of these must be in it, which
#: is what keeps Job's lament ("neither had I rest, neither was I quiet") and
#: "peace and safety; then sudden destruction" out of a bedtime list.
GOD_WORDS = (
    "lord", "god", "thou", "thee", "thy", "thine", "christ", "jesus", "most high",
    "almighty", "father", "him", "his", "hath", "spirit", "saviour", "savior",
    "shepherd", "maker", "redeemer", "refuge", "strong hold", "habitation",
)

#: Verses with any of these are about something no prayer channel prays, however
#: well the rest of the verse fits: the body's shame, violence done, judgment
#: falling, and the narrative of a battle that is somebody else's. Matched as
#: word prefixes like the need words. Kept to what is plainly unsuitable; tone
#: is read by a person.
UNSUITABLE = (
    "slay", "slain", "kill", "murder", "whore", "harlot", "whoredom", "bastard",
    "pisseth", "dung", "nakedness", "foreskin", "menstru", "rape", "adulter",
    "prostitut", "begat", "gore", "bladder", "bowel", "privy", "stink",
    "sword", "spear", "chariot", "horsemen", "watchtower", "scabbard", "woe",
    "destruction", "devour", "beast", "heathen", "travail", "burden of",
    "prepare the table", "lion", "spoiled", "spoiling", "smote", "plague",
    "captivity", "blood", "venom", "poison", "witch", "familiar spirit",
    "necro", "grove", "idol", "graven", "molten", "baal", "asherah", "chemosh",
    "milcom", "molech", "sodom", "gomorrah", "concubine", "paramour", "leprosy",
    "unclean", "abomination", "curse", "cursed", "damn", "hell", "sheol",
    # Census, tribal and genealogy text: "the children of Israel... by the house
    # of their fathers... from twenty years old and upward". National, never a
    # household, however many family words it carries.
    "children of israel", "house of their fathers", "house of his father",
    "house of our fathers", "house of thy father", "generations", "tribe",
    "polls", "twenty years old", "thousand", "thousands",
)

#: Words that mark a verse as somebody's story rather than a promise or a prayer
#: ("and it came to pass", "rose up", "took"). Two points off the fit for each
#: one, four at most — enough to drop a narrative verse below a devotional one
#: of the same need words, not enough to refuse it.
NARRATIVE = (
    "and it came to pass", "came to pass", "rose up", "arose", "went ", "went out",
    "went up", "went his way", "took ", "behold", "spake", "said unto", "answered",
    "asked", "returned", "departed", "entered", "came down", "came near", "came to",
    "sent ", "called", "fled", "fell ", "fought", "smote", "stood by", "sitteth",
    "sitting", "saw ", "sawest", "looked", "returned", "passed", "passed over",
    "they say", "they said", "he said", "she said", "spake unto", "went away",
    "took him", "took them", "gave him", "gave them", "led them", "brought",
    "carried", "brought forth", "bare ", "conceived", "dwelt", "sojourned",
)
NARRATIVE_PENALTY = 2
NARRATIVE_MAX = 4

#: How familiar a book is to a listener, lower first. Only a tie-break between
#: verses that fit equally well.
BOOK_WEIGHT: dict[str, int] = {
    "psalm": 0, "proverbs": 0, "isaiah": 0, "matthew": 1, "mark": 1, "luke": 1,
    "john": 1, "romans": 1, "1 corinthians": 1, "2 corinthians": 1, "galatians": 1,
    "ephesians": 1, "philippians": 1, "colossians": 1, "1 thessalonians": 1,
    "2 thessalonians": 1, "1 timothy": 1, "2 timothy": 1, "titus": 1,
    "philemon": 1, "hebrews": 1, "james": 1, "1 peter": 1, "2 peter": 1,
    "1 john": 1, "2 john": 1, "3 john": 1, "jude": 1, "acts": 1, "ruth": 1,
    "nehemiah": 1, "daniel": 1, "jonah": 1, "micah": 1, "habakkuk": 1,
    "zephaniah": 1, "haggai": 1, "zechariah": 1, "malachi": 1, "joel": 1,
    "amos": 1, "obadiah": 1, "genesis": 2, "exodus": 2, "deuteronomy": 2,
    "job": 2, "ecclesiastes": 2, "lamentations": 2, "jeremiah": 2, "ezekiel": 2,
    "hosea": 2, "joshua": 2, "judges": 2, "esther": 2, "ezra": 2,
    "1 samuel": 3, "2 samuel": 3, "1 kings": 3, "2 kings": 3,
    "1 chronicles": 3, "2 chronicles": 3, "leviticus": 3, "numbers": 3,
    "song of solomon": 9, "revelation": 4,
}

#: A verse shorter than this has nothing to pray; longer than this cannot be
#: held in one breath or one Short.
#: Passages a person has read and approved for Shorts, offered only when a
#: channel's evergreen list and its roadmap-ahead are both empty (30 November
#: 2026). Every one was read against the channel's need and checked, verse by
#: verse, against every list the repository holds — Short specs, Shorts queues,
#: published Shorts, long-form front matter, every roadmap row, the seasonal
#: lists and the evergreen lists — at the moment of writing;
#: `tests/test_passage_supply.py` holds the same check against the live
#: repository, so a later roadmap row that takes one of these is caught.
#:
#: This is not a proposal list and `propose` does not write to it. The keyword
#: search above was run to find candidates; what is here is what survived being
#: read. A Short made from a corpus passage is labelled ``corpus`` on its
#: manifest. Order is the order they are offered.
CORPUS: dict[str, tuple[str, ...]] = {
    # The Secret Place: rest, peace, the quiet of night.
    "secret-place": (
        "Psalm 31:19", "Psalm 142:3", "Genesis 28:11", "Deuteronomy 33:28",
        "Isaiah 7:4", "1 Timothy 2:2", "1 Samuel 22:23",
        # Read and added 1 December 2026 (docs/corpus_additions_2026-12-01.md).
        "Genesis 28:21", "Job 24:23", "Genesis 15:15", "1 Kings 2:6",
        "Malachi 2:6",
        # Read in context; see docs/corpus_additions_2026-12-08.md.
        "Isaiah 27:3", "Isaiah 30:29", "Isaiah 63:14", "Jeremiah 31:35",
    ),
    # The Morning Altar: the day begun with God.
    "prayer2": (
        "Psalm 28:2", "Exodus 16:7", "Genesis 22:3", "Genesis 1:5", "Mark 16:9",
        "Psalm 119:149", "Psalm 95:7", "Psalm 40:11",
        # Read and added 1 December 2026.
        "Isaiah 26:19", "Hosea 6:4",
        # Context reviewed against the bundled KJV; see docs/corpus_additions_2026-12-07.md.
        "1 Chronicles 23:30", "Genesis 1:31", "Amos 5:8",
    ),
    # The Midday Watch: strength for the work in front of you.
    "prayer3": (
        "Philippians 2:14", "Romans 12:11", "1 Corinthians 16:14",
        "Psalm 89:21", "2 Chronicles 24:13", "Revelation 3:2", "Ezra 7:28",
        "2 Chronicles 1:1", "Zechariah 10:6", "Isaiah 54:2",
        # Read and added 1 December 2026.
        "Ephesians 3:16", "Psalm 41:3", "Psalm 1:3",
        # Context reviewed against the bundled KJV; see docs/corpus_additions_2026-12-07.md.
        "Psalm 18:1", "Psalm 22:19", "Hebrews 10:36", "1 Corinthians 15:10",
        "Matthew 15:32",
    ),
    # The Midnight Watch: the Lord with you in the night.
    "prayer4": (
        "Jeremiah 1:8", "Isaiah 43:5", "2 Timothy 4:5", "Psalm 39:12",
        "2 Timothy 4:17", "Mark 11:25", "Colossians 1:3", "Jeremiah 32:16",
        # Read and added 1 December 2026.
        "2 Chronicles 20:17", "Ezra 10:4", "Genesis 26:24", "Luke 2:8",
        # Read and added 1 December 2026, later the same day.
        "1 Samuel 4:13", "1 Kings 3:20", "1 Samuel 14:16", "Ezekiel 7:6",
    ),
    # The Family Altar: the household and its children.
    "prayer5": (
        "Jeremiah 49:11", "1 Timothy 5:4", "Genesis 47:12", "Matthew 21:15-16",
        "2 Timothy 3:15", "Ruth 4:14-15",
        # Read and added 1 December 2026.
        "Psalm 128:3", "Matthew 19:29", "Joshua 2:18",
    ),
    # The Healing Balm: healing.
    "prayer6": (
        "John 11:41-44", "Luke 18:43", "Psalm 41:4", "Matthew 9:28-30",
        "John 4:50-53", "Matthew 8:13", "Matthew 12:13", "Luke 7:21",
        "Matthew 4:23-24",
        # Read and added 1 December 2026.
        "Proverbs 3:8", "Psalm 67:2", "Mark 1:34",
        # Read in context; see docs/corpus_additions_2026-12-08.md.
        "Matthew 14:14", "Matthew 21:14", "Luke 5:15", "Acts 4:30",
    ),
    # The Provision Table: God's supply.
    "prayer7": (
        "John 6:35", "Genesis 45:5-11", "Mark 10:29-30", "Jeremiah 31:14",
        "Proverbs 28:27", "Ezekiel 34:26-27", "Deuteronomy 8:4", "Haggai 2:19",
        "Nehemiah 9:20-21", "2 Kings 4:43-44", "Psalm 37:16",
        # Read and added 1 December 2026.
        "Genesis 27:28", "Isaiah 45:3", "Proverbs 22:16",
        # Read and added 1 December 2026, later the same day, when the
        # channel was left with four Short passages.
        "Deuteronomy 11:14", "2 Corinthians 8:15", "Acts 17:25",
        "1 Samuel 30:19", "2 Samuel 9:7", "1 Samuel 1:11",
        "1 Kings 18:41", "1 Kings 18:44",
    ),
    # The Covenant Shield: protection and fearlessness.
    "prayer8": (
        "Psalm 59:1-4", "Psalm 140:1-4", "Psalm 37:32-33", "Matthew 10:28-31",
        "Luke 21:18-19", "Acts 18:9-10", "Proverbs 21:31", "Proverbs 16:17",
        "Proverbs 2:8", "Zechariah 9:8", "Malachi 3:6", "Hosea 2:18",
        # Read and added 1 December 2026.
        "Psalm 115:11", "Psalm 18:30", "Psalm 25:20", "Job 5:19",
        "Jeremiah 16:19",
        # Read and added 1 December 2026, later the same day.
        "1 Peter 3:14", "1 Samuel 24:18", "1 Samuel 30:23",
        "1 Samuel 23:12", "1 Samuel 14:10",
    ),
    # The Praise Garden: thanks and praise.
    "prayer9": (
        "Psalm 111:1-4", "Psalm 115:17-18", "Psalm 116:17-19", "Psalm 146:5-10",
        "Psalm 118:1-4", "Psalm 118:28-29", "Jeremiah 33:10-11", "Revelation 15:3-4",
        "Revelation 19:5-8", "2 Samuel 22:4", "Ezra 3:10-11", "Nehemiah 12:27-43",
        "Colossians 2:6-7",
        # Read and added 1 December 2026.
        "Psalm 30:12", "Psalm 149:3", "Isaiah 42:10", "Psalm 95:2",
    ),
    # The Guided Path: guidance, wisdom, the decision in front of you.
    "prayer10": (
        "Proverbs 2:9-12", "Luke 11:9-10", "Matthew 10:19-20", "1 Samuel 16:7",
        "2 Samuel 5:19-25", "Numbers 9:15-23", "Deuteronomy 1:30-33",
        "Psalm 119:9-11", "Psalm 119:66-67", "Psalm 119:97-104", "Proverbs 12:15",
        "Proverbs 19:20", "Exodus 31:3",
        # Read and added 1 December 2026.
        "Psalm 25:5", "Proverbs 15:21", "Proverbs 21:30",
    ),
}

MIN_WORDS, MAX_WORDS = 8, 60
#: The length a devotional verse is usually written at; the tie-break.
IDEAL_WORDS = 22
#: A book at or above this weight is never proposed (Song of Solomon).
MAX_BOOK_WEIGHT = 5
#: How many proposals per channel the reading keeps.
PER_CHANNEL = 25

_FRONT = re.compile(r"\A---\s*\n(.*?)\n---", re.S)


def display_book(book: str) -> str:
    """``"1 peter"`` -> ``"1 Peter"``; ``"psalm"`` -> ``"Psalm"``."""
    return " ".join(word if word.isdigit() else word.capitalize() for word in book.split(" "))


def reference(book: str, chapter: int, verse: int) -> str:
    return f"{display_book(book)} {chapter}:{verse}"


def corpus(channel_id: str) -> tuple[str, ...]:
    """The passages a person approved for this channel's Shorts, in order; ``()`` for a channel with none."""
    from pipeline.channels import normalize_channel_id

    return tuple(CORPUS.get(normalize_channel_id(channel_id), ()))


def _front_field(text: str, name: str) -> str:
    """One scalar front-matter field, read line-wise (no YAML in the daily job)."""
    match = _FRONT.match(text)
    head = match.group(1) if match else ""
    for line in head.splitlines():
        if line.startswith(f"{name}:"):
            value = line.split(":", 1)[1].split("#", 1)[0].strip()
            return value.strip("'\"")
    return ""


def expanded_reference(reference: str) -> set[tuple[str, int, int | None]]:
    """Expand a named passage into its verses; a bare chapter stays whole.

    Unlike split_reference, this retains every verse in a range or list. An
    unparseable reference yields no entries, just as the old reader did.
    """
    from pipeline.scripture_text import UnknownReference, parse_reference

    try:
        book, chapter, verses = parse_reference(reference)
    except (UnknownReference, ValueError, IndexError):
        return set()
    return {(book, chapter, verse) for verse in verses} if verses is not None else {(book, chapter, None)}


def _longform_parts(folder: Path) -> set[tuple[str, int, int | None]]:
    """Passages named by the long-forms in `folder`: its `scripture`, else its title."""
    found: set[tuple[str, int, int | None]] = set()
    for path in sorted(folder.glob("*.md")):
        if path.name.startswith("short-"):
            continue
        try:
            text = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        named = _front_field(text, "scripture") or _front_field(text, "title")
        found |= expanded_reference(named)
    return found


def prayed_anywhere() -> set[tuple[str, int, int | None]]:
    """Every passage any channel has prayed, queued or planned, as `(book, chapter, verse)`.

    Short specs, queues and receipts; long-form scripts and receipts; every
    roadmap; hand-approved corpus; evergreen lists; and seasonal lists. Ranges
    are expanded into individual verses, while a bare chapter reserves all of it.
    Only references actually recorded in those sources can be counted.

    The corpus belongs here (1 December 2026): a passage a person read and
    approved for a channel is not "unused", and the search kept proposing it —
    on 1 December it offered five of The Secret Place's own corpus entries back
    to that channel, which made the supply look larger than it was and sent the
    reading back over ground already covered.
    """
    from pipeline.channels import scheduled_channels
    from pipeline.evergreen_shorts import EVERGREEN
    from pipeline.seasonal import PASSAGES
    from scripts.continuous_research import roadmap_for_channel

    taken: set[tuple[str, int, int | None]] = set()
    channels = list(scheduled_channels())
    for channel in channels:
        taken |= used_references(channel, expand_ranges=True)
        for row in roadmap_for_channel(channel):
            taken |= expanded_reference(str(row.get("scripture") or ""))
        for reference in (*CORPUS.get(channel, ()), *EVERGREEN.get(channel, ())):
            taken |= expanded_reference(str(reference))
    for table in PASSAGES.values():
        for references in table.values():
            for reference in references:
                taken |= expanded_reference(reference)
    taken |= _longform_parts(QUEUE_DIR)
    taken |= _longform_parts(PUBLISHED_DIR)
    return taken


def _clauses(text: str) -> list[str]:
    return [c.strip(" ,;:.!") for c in re.split(r"[,;:.]", text) if len(c.split()) >= 2]


def fit(low: str, weights: dict[str, int]) -> tuple[int, list[str]]:
    """``(the verse's fit, the need words it carries)`` for a lower-cased verse.

    `low` is the verse with a space on either side, so a word prefix can be
    matched at the start and the end of the verse too.
    """
    hit = sorted((stem for stem in weights if f" {stem}" in low),
                 key=lambda stem: (-weights[stem], stem))
    return sum(weights[stem] for stem in hit), hit


def speaks_of_god(low: str) -> bool:
    return any(f" {word}" in low for word in GOD_WORDS)


def index(taken: Iterable[tuple[str, int, int | None]]) -> dict[tuple[str, int], set[int | None]]:
    """``(book, chapter) -> {verses taken}``; ``None`` in the set means the whole chapter.

    The same rule as `evergreen_shorts.same_passage`, as a lookup: a verse is
    taken when its own number is in the set, or when the chapter was prayed whole.
    """
    out: dict[tuple[str, int], set[int | None]] = {}
    for book, chapter, verse in taken:
        out.setdefault((book, int(chapter)), set()).add(verse)
    return out


def propose(channel_id: str, taken: set[tuple[str, int, int | None]] | None = None,
            *, limit: int | None = PER_CHANNEL, min_score: int = MIN_SCORE,
            bible: dict[str, dict[str, list[str]]] | None = None,
            ) -> list[dict[str, Any]]:
    """The channel's best-fitting unused verses, best first.

    `taken` is `prayed_anywhere()`; a verse is left out when its chapter or its
    verse is in it, compared the way the rest of the repository compares passages.
    `limit=None` keeps every fit, for counting.
    """
    from pipeline.channels import normalize_channel_id

    channel = normalize_channel_id(channel_id)
    weights = NEEDS[channel]
    bible = bible or _bible()
    where = index(prayed_anywhere() if taken is None else taken)
    scored: list[tuple[tuple[int, int, int], dict[str, Any]]] = []
    for book, chapters in bible.items():
        weight = BOOK_WEIGHT.get(book, 2)
        if weight >= MAX_BOOK_WEIGHT:
            continue
        for chapter, verses in chapters.items():
            chapter_no = int(chapter)
            used_here = where.get((book, chapter_no), set())
            for number, text in enumerate(verses, start=1):
                if None in used_here or number in used_here:
                    continue
                words = text.split()
                if not MIN_WORDS <= len(words) <= MAX_WORDS:
                    continue
                low = f" {text.lower()} "
                if any(f" {bad}" in low for bad in UNSUITABLE):
                    continue
                if not speaks_of_god(low):
                    continue
                score, hit = fit(low, weights)
                if score < min_score:
                    continue
                told = sum(1 for word in NARRATIVE if f" {word}" in low)
                score -= min(NARRATIVE_MAX, NARRATIVE_PENALTY * told)
                if score < min_score:
                    continue
                scored.append(((score, weight, abs(len(words) - IDEAL_WORDS)), {
                    "reference": reference(book, chapter_no, number),
                    "score": score,
                    "need_words": hit,
                    "words": len(words),
                    "text": text,
                    "clauses": _clauses(text),
                }))
    scored.sort(key=lambda row: (-row[0][0], row[0][1], row[0][2]))
    rows = [row for _key, row in scored]
    return rows if limit is None else rows[:limit]


def available(channel_id: str, taken: set[tuple[str, int, int | None]] | None = None,
              **kwargs: Any) -> list[str]:
    """``propose`` as references only — the list `evergreen_shorts.candidates` draws on."""
    return [row["reference"] for row in propose(channel_id, taken, **kwargs)]


def build_report(channels: list[str] | None = None, per_channel: int = PER_CHANNEL,
                 taken: set[tuple[str, int, int | None]] | None = None) -> dict[str, Any]:
    from pipeline.channel_capabilities import capabilities_for
    from pipeline.channels import scheduled_channels
    from pipeline.evergreen_shorts import candidates as curated_candidates
    from scripts.roadmap_headroom import used_ids

    names = list(scheduled_channels()) if channels is None else list(channels)
    taken = prayed_anywhere() if taken is None else taken
    used = used_ids()
    rows: list[dict[str, Any]] = []
    for name in names:
        fitting = propose(name, taken, limit=None)
        curated = curated_candidates(name, taken_longform_ids=used)
        rows.append({
            "channel": name,
            "display_name": capabilities_for(name).brand.display_name,
            "need_words": list(NEEDS[name]),
            "curated_short_passages_left": len(curated),
            "roadmap_left": sum(1 for row in _roadmap(name) if str(row.get("id")) not in used),
            "unused_fitting": len(fitting),
            "proposed": fitting[:per_channel],
        })
    empty_curated = [r["channel"] for r in rows if r["curated_short_passages_left"] == 0]
    empty_roadmap = [r["channel"] for r in rows if r["roadmap_left"] == 0]
    few = [r["channel"] for r in rows if r["unused_fitting"] < 10]
    sentence = (
        f"{len(empty_curated)} of {len(rows)} channel(s) have no curated Short passage left and "
        f"{len(empty_roadmap)} of {len(rows)} no unqueued roadmap row; the Bible holds "
        f"{min(r['unused_fitting'] for r in rows)}–{max(r['unused_fitting'] for r in rows)} "
        f"unused verses that fit each channel's need"
        + (f"; {', '.join(few)} have fewer than ten" if few else "")
        + "."
    )
    return {
        "schema": 1,
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "channels": rows,
        "passages_prayed_anywhere": len(taken),
        "curated_empty": empty_curated,
        "roadmap_empty": empty_roadmap,
        "sentence": sentence,
        "not_claimed": [
            "that a fitting verse is well known or searched for. Fit means unused and on the "
            "channel's subject; familiarity is the evergreen lists' standard and a keyword "
            "cannot see it.",
            "that a proposed passage will be watched. The reading says what can be planned, "
            "not what will be viewed.",
        ],
        "cost_lock": "$0.00 / month (docs/ZERO_DOLLAR_LOCK.md)",
    }


def _roadmap(channel_id: str) -> list[dict[str, Any]]:
    from scripts.continuous_research import roadmap_for_channel

    return roadmap_for_channel(channel_id)


def write_report(path: Path | None = None, report: dict[str, Any] | None = None) -> Path:
    out = REPORT_PATH if path is None else Path(path)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(json.dumps(report if report is not None else build_report(),
                              indent=1, sort_keys=True, ensure_ascii=False) + "\n",
                   encoding="utf-8")
    return out


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--no-write", action="store_true",
                        help="print the reading and leave the committed file alone")
    parser.add_argument("--channel", action="append", default=None,
                        help="only this channel (repeatable)")
    parser.add_argument("--per-channel", type=int, default=PER_CHANNEL)
    args = parser.parse_args(argv)
    report = build_report(args.channel, per_channel=args.per_channel)
    if args.json:
        print(json.dumps(report, indent=1, sort_keys=True, ensure_ascii=False))
    else:
        print(f'{"channel":14}{"curated":>9}{"roadmap":>9}{"fitting":>9}  best proposal')
        for row in report["channels"]:
            best = row["proposed"][0]["reference"] if row["proposed"] else "—"
            print(f'{row["channel"]:14}{row["curated_short_passages_left"]:9}'
                  f'{row["roadmap_left"]:9}{row["unused_fitting"]:9}  {best}')
        print()
        print(report["sentence"])
    if not args.no_write:
        write_report(report=report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
