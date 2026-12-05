"""CTR pack — three thumbnail concepts built to win a *dark-mode* feed.

What this adds over `thumbnail_studio`
-------------------------------------
`thumbnail_studio` fixed legibility: contrast >= 7:1, a hero that survives 168 px,
safe zones, no duration-badge collisions. Measuring the frames it produced showed
three defects that legibility rules do not catch:

1. **The frame dissolves into the app.** YouTube's dark-mode page is #0F0F0F.
   The studio vignette crushes the corners to ~(2, 5, 14) — *darker* than the
   page behind it — so the thumbnail has no visible edge and reads as a hole in
   the feed rather than an object in it. A thumbnail has to be a lit object
   sitting on a near-black surface. Every frame here is lifted to sit clearly
   above #0F0F0F at the border (`EDGE_LUMA_MIN`).

2. **The focal mass was too small.** In the 500-thumbnail breakout study a tight
   chin-to-brow crop (>=40% of frame height) peaks at 7.6% CTR against 4.3% for
   a full-body subject. The moon is this channel's only "face", so it is scaled
   to 37-44% of frame height instead of 29%, with a halo that bleeds off-frame.

3. **The copy competed with the title.** The published title already reads
   "Psalm 121: He Who Keeps You Will Neither Slumber Nor Sleep — Night Prayer
   for Sleep…". "THE LORD IS YOUR KEEPER" and "HE NEVER SLEEPS" both restate it,
   which wastes the strongest surface on the page. The three concepts here carry
   copy the title does *not*: an imperative, a curiosity clause, or no copy at
   all.

The three concepts are deliberately different, because Test & Compare decides by
watch-time share and only accepts three variants:

* ``hook``   — "PRAY THIS TONIGHT"  (imperative + tonight; conversion play)
* ``quiet``  — "WHILE YOU SLEEP"    (curiosity; the title's promise inverted)
* ``poster`` — no text at all       (28% of breakout thumbnails use none; maximum
                                     differentiation in a text-dense niche)

Metrics reported per frame: mean and border luminance, bright mass, ink share in
the text box, text contrast, safe-zone and badge clearance, file size.
"""
from __future__ import annotations

# One revision string for the whole pipeline. A receipt carrying it claims the
# cinema thumbnail is LIVE on YouTube; it is written only after the uploader
# confirms `thumbnails.set` succeeded (pipeline/run.py), and it is what
# scripts/sync_published_thumbnails.py checks before spending 50 quota units.
THUMBNAIL_REVISION = "ctr-v3-cinema"

import dataclasses
import hashlib
import json
import math
import random
import re
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass, field
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageStat

from .thumbnail_studio import (
    CANVAS,
    MAX_LINES,
    MIN_CONTRAST,
    MIN_HERO_PX,
    Palette,
    _font,
    _mean_colour,
    _screen,
    _stars,
    _vertical_gradient,
    badge_zone_clear,
    box_within_safe,
    contrast_ratio,
    layout_hero,
)

# YouTube's dark-mode page colour. A frame whose border sits at or below this
# value has no visible edge in the app.
UI_DARK = 15
EDGE_LUMA_MIN = 26.0

# Bright ("ink") pixels: what survives the downscale to 168x94.
INK_THRESHOLD = 150


# --------------------------------------------------------------------------- #
# Palettes — nocturnal (night), sunrise (dawn), and midday (noon)
# --------------------------------------------------------------------------- #
NIGHT_LAMP = Palette("night-lamp", (5, 11, 28), (26, 52, 96), (255, 208, 128),
                     (255, 202, 74), (255, 250, 238))
NIGHT_STILL = Palette("night-still", (4, 9, 24), (18, 40, 80), (214, 232, 255),
                      (255, 214, 92), (255, 250, 238))
NIGHT_DAWN = Palette("night-dawn", (9, 15, 38), (82, 64, 82), (255, 194, 124),
                     (255, 210, 92), (255, 250, 238))

DAWN_GOLD = Palette("dawn-gold", (18, 10, 30), (118, 58, 42), (255, 204, 114),
                    (255, 212, 84), (255, 251, 240))
DAWN_ROSE = Palette("dawn-rose", (14, 9, 26), (92, 46, 54), (255, 190, 142),
                    (255, 214, 92), (255, 250, 240))
DAWN_HORIZON = Palette("dawn-horizon", (20, 12, 34), (136, 72, 46), (255, 214, 126),
                       (255, 214, 88), (255, 251, 240))

NOON_GOLD = Palette("noon-gold", (14, 20, 30), (106, 74, 34), (255, 218, 124),
                    (255, 216, 78), (255, 252, 242))
NOON_AMBER = Palette("noon-amber", (12, 17, 26), (82, 60, 32), (255, 208, 116),
                     (255, 218, 84), (255, 251, 240))
NOON_SANCTUARY = Palette("noon-sanctuary", (16, 22, 32), (124, 86, 38), (255, 224, 136),
                         (255, 218, 86), (255, 252, 242))

MIDNIGHT_INDIGO = Palette("midnight-indigo", (7, 9, 30), (42, 34, 96), (255, 208, 118),
                          (255, 206, 82), (255, 250, 238))
MIDNIGHT_CROWN = Palette("midnight-crown", (6, 8, 26), (30, 28, 82), (226, 220, 255),
                         (255, 214, 92), (255, 250, 238))
MIDNIGHT_SANCTUARY = Palette("midnight-sanctuary", (9, 11, 34), (58, 42, 92), (255, 202, 118),
                             (255, 210, 90), (255, 250, 238))

HEARTH_EMERALD = Palette("hearth-emerald", (9, 22, 15), (68, 54, 26), (252, 216, 132),
                         (248, 206, 94), (254, 249, 238))
HEARTH_OLIVE = Palette("hearth-olive", (11, 25, 17), (86, 64, 30), (255, 224, 148),
                       (252, 212, 96), (254, 249, 238))
HEARTH_SANCTUARY = Palette("hearth-sanctuary", (12, 26, 18), (102, 72, 34), (255, 226, 152),
                           (250, 210, 96), (254, 249, 238))

BALM_AZURE = Palette("balm-azure", (8, 30, 44), (24, 88, 108), (248, 222, 148),
                     (246, 206, 102), (252, 248, 240))
BALM_ALABASTER = Palette("balm-alabaster", (10, 34, 50), (32, 98, 118), (252, 230, 164),
                         (248, 212, 108), (252, 248, 240))
BALM_SANCTUARY = Palette("balm-sanctuary", (9, 32, 46), (38, 106, 124), (254, 232, 172),
                         (250, 214, 112), (252, 248, 240))

HARVEST_BURGUNDY = Palette("harvest-burgundy", (30, 11, 17), (108, 56, 28), (254, 222, 142),
                           (250, 206, 90), (254, 249, 238))
HARVEST_BRONZE = Palette("harvest-bronze", (26, 10, 15), (92, 48, 26), (255, 228, 156),
                         (252, 212, 96), (254, 249, 238))
HARVEST_SANCTUARY = Palette("harvest-sanctuary", (34, 13, 19), (122, 66, 32), (255, 232, 166),
                            (252, 214, 102), (254, 249, 238))

FORTRESS_AMETHYST = Palette("fortress-amethyst", (22, 10, 36), (86, 44, 104), (254, 224, 146),
                            (250, 208, 92), (254, 250, 240))
FORTRESS_BRONZE = Palette("fortress-bronze", (20, 9, 32), (76, 40, 92), (255, 228, 156),
                          (252, 212, 98), (254, 250, 240))
FORTRESS_SANCTUARY = Palette("fortress-sanctuary", (26, 12, 42), (96, 50, 114), (255, 232, 168),
                             (252, 216, 104), (254, 250, 240))

GARDEN_TERRACOTTA = Palette("garden-terracotta", (20, 30, 19), (140, 74, 46), (255, 236, 200),
                            (250, 210, 104), (255, 248, 233))
GARDEN_SAGE = Palette("garden-sage", (18, 28, 18), (98, 110, 84), (255, 238, 204),
                      (252, 214, 108), (255, 248, 233))
GARDEN_SANCTUARY = Palette("garden-sanctuary", (24, 34, 22), (156, 86, 54), (255, 240, 210),
                           (252, 216, 112), (255, 248, 233))

PATHWAY_TEAL = Palette("pathway-teal", (7, 32, 36), (28, 94, 96), (252, 232, 176),
                       (250, 208, 98), (254, 250, 240))
PATHWAY_SAGE = Palette("pathway-sage", (8, 30, 32), (72, 108, 92), (254, 236, 184),
                       (252, 212, 102), (254, 250, 240))
PATHWAY_SANCTUARY = Palette("pathway-sanctuary", (9, 36, 40), (36, 106, 106), (255, 238, 190),
                            (252, 216, 108), (254, 250, 240))

# The one hero box a `thumb_text` has to survive: the narrowest and shortest of the
# three concepts (hook, the frame the pipeline uploads). `gemini_brain`'s clamp and
# every test that says "this line fits" must measure against *this* box, or the
# guarantee is about a box nothing draws into — the 660x492 phantom the clamp used
# until 17 November validated lines at 105 px that the 604x386 frame could only
# draw by dropping a word.
HERO_TEXT_BOX = (86, 84, 690, 470)

_NOCTURNAL_GRADES = ("night", "midnight")


@dataclass(frozen=True)
class CtrVariant:
    label: str
    concept: str
    hero: str | None              # None = textless poster
    palette: Palette
    moon: tuple[float, float]     # centre as a fraction of the canvas
    moon_scale: float             # radius as a fraction of min(w, h)
    horizon: float                # ridge baseline as a fraction of height
    dawn: float                   # warm horizon band strength, 0..1
    rays: bool
    seed: int
    text_box: tuple[int, int, int, int]
    house: tuple[float, float] | None = None   # (x fraction, height fraction of h)
    accent_last: bool = True
    grade: str = "night"


CTR_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — PRAY THIS TONIGHT",
        hero="PRAY THIS TONIGHT", palette=NIGHT_LAMP,
        moon=(0.775, 0.41), moon_scale=0.205, horizon=0.735, dawn=0.70,
        rays=True, seed=101, text_box=(86, 84, 690, 470), house=(0.315, 0.150),
    ),
    CtrVariant(
        label="quiet", concept="curiosity — WHILE YOU SLEEP",
        hero="WHILE YOU SLEEP", palette=NIGHT_STILL,
        moon=(0.800, 0.36), moon_scale=0.185, horizon=0.780, dawn=0.20,
        rays=False, seed=202, text_box=(86, 84, 706, 470), house=(0.300, 0.152),
    ),
    CtrVariant(
        label="poster", concept="textless — maximal differentiation",
        hero=None, palette=NIGHT_DAWN,
        moon=(0.545, 0.455), moon_scale=0.240, horizon=0.700, dawn=0.85,
        rays=True, seed=303, text_box=(0, 0, 0, 0), house=(0.205, 0.170),
    ),
)

DAWN_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — PRAY AT SUNRISE",
        hero="PRAY AT SUNRISE", palette=DAWN_GOLD,
        moon=(0.775, 0.43), moon_scale=0.205, horizon=0.735, dawn=0.92,
        rays=True, seed=401, text_box=(86, 84, 690, 470), house=(0.315, 0.150),
        grade="dawn",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — FIRST LIGHT PEACE",
        hero="FIRST LIGHT PEACE", palette=DAWN_ROSE,
        moon=(0.800, 0.38), moon_scale=0.190, horizon=0.780, dawn=0.55,
        rays=False, seed=502, text_box=(86, 84, 706, 470), house=(0.300, 0.152),
        grade="dawn",
    ),
    CtrVariant(
        label="poster", concept="textless — sunrise sanctuary",
        hero=None, palette=DAWN_HORIZON,
        moon=(0.555, 0.465), moon_scale=0.238, horizon=0.700, dawn=0.98,
        rays=True, seed=603, text_box=(0, 0, 0, 0), house=(0.205, 0.170),
        grade="dawn",
    ),
)

NOON_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — PRAY AT NOON",
        hero="PRAY AT NOON", palette=NOON_GOLD,
        moon=(0.775, 0.37), moon_scale=0.205, horizon=0.735, dawn=0.86,
        rays=True, seed=701, text_box=(86, 84, 690, 470), house=(0.315, 0.150),
        grade="noon",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — STAND FIRM TODAY",
        hero="STAND FIRM TODAY", palette=NOON_AMBER,
        moon=(0.800, 0.34), moon_scale=0.190, horizon=0.780, dawn=0.48,
        rays=False, seed=802, text_box=(86, 84, 706, 470), house=(0.300, 0.152),
        grade="noon",
    ),
    CtrVariant(
        label="poster", concept="textless — midday sanctuary",
        hero=None, palette=NOON_SANCTUARY,
        moon=(0.555, 0.405), moon_scale=0.238, horizon=0.700, dawn=0.92,
        rays=True, seed=903, text_box=(0, 0, 0, 0), house=(0.205, 0.170),
        grade="noon",
    ),
)

MIDNIGHT_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — PRAY AT MIDNIGHT",
        hero="PRAY AT MIDNIGHT", palette=MIDNIGHT_INDIGO,
        moon=(0.775, 0.39), moon_scale=0.208, horizon=0.735, dawn=0.72,
        rays=True, seed=1001, text_box=(86, 84, 690, 470), house=(0.315, 0.150),
        grade="midnight",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — CHAINS MUST BREAK",
        hero="CHAINS MUST BREAK", palette=MIDNIGHT_CROWN,
        moon=(0.800, 0.35), moon_scale=0.192, horizon=0.780, dawn=0.34,
        rays=False, seed=1102, text_box=(86, 84, 706, 470), house=(0.300, 0.152),
        grade="midnight",
    ),
    CtrVariant(
        label="poster", concept="textless — midnight watchtower",
        hero=None, palette=MIDNIGHT_SANCTUARY,
        moon=(0.555, 0.415), moon_scale=0.238, horizon=0.700, dawn=0.84,
        rays=True, seed=1203, text_box=(0, 0, 0, 0), house=(0.205, 0.170),
        grade="midnight",
    ),
)

HEARTH_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — BLESS THIS HOME",
        hero="BLESS THIS HOME", palette=HEARTH_EMERALD,
        moon=(0.770, 0.42), moon_scale=0.205, horizon=0.725, dawn=0.78,
        rays=True, seed=1301, text_box=(86, 84, 690, 470), house=(0.320, 0.165),
        grade="hearth",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — COVER MY FAMILY",
        hero="COVER MY FAMILY", palette=HEARTH_OLIVE,
        moon=(0.795, 0.39), moon_scale=0.194, horizon=0.755, dawn=0.58,
        rays=True, seed=1402, text_box=(86, 84, 706, 470), house=(0.305, 0.168),
        grade="hearth",
    ),
    CtrVariant(
        label="poster", concept="textless — covenant family home",
        hero=None, palette=HEARTH_SANCTUARY,
        moon=(0.560, 0.43), moon_scale=0.232, horizon=0.695, dawn=0.86,
        rays=True, seed=1503, text_box=(0, 0, 0, 0), house=(0.220, 0.175),
        grade="hearth",
    ),
)

BALM_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — HEAL ME O LORD",
        hero="HEAL ME O LORD", palette=BALM_AZURE,
        moon=(0.772, 0.40), moon_scale=0.206, horizon=0.730, dawn=0.74,
        rays=True, seed=1601, text_box=(86, 84, 690, 470), house=(0.312, 0.158),
        grade="balm",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — PEACE BE STILL",
        hero="PEACE BE STILL", palette=BALM_ALABASTER,
        moon=(0.798, 0.38), moon_scale=0.192, horizon=0.760, dawn=0.52,
        rays=True, seed=1702, text_box=(86, 84, 706, 470), house=(0.302, 0.160),
        grade="balm",
    ),
    CtrVariant(
        label="poster", concept="textless — healing living waters",
        hero=None, palette=BALM_SANCTUARY,
        moon=(0.555, 0.435), moon_scale=0.234, horizon=0.698, dawn=0.82,
        rays=True, seed=1803, text_box=(0, 0, 0, 0), house=(0.215, 0.170),
        grade="balm",
    ),
)

HARVEST_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — OPEN THIS DOOR",
        hero="OPEN THIS DOOR", palette=HARVEST_BURGUNDY,
        moon=(0.774, 0.40), moon_scale=0.206, horizon=0.732, dawn=0.78,
        rays=True, seed=1901, text_box=(86, 84, 690, 470), house=(0.312, 0.158),
        grade="harvest",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — MY CUP OVERFLOWS",
        hero="MY CUP OVERFLOWS", palette=HARVEST_BRONZE,
        moon=(0.798, 0.38), moon_scale=0.192, horizon=0.762, dawn=0.56,
        rays=True, seed=2002, text_box=(86, 84, 706, 470), house=(0.302, 0.160),
        grade="harvest",
    ),
    CtrVariant(
        label="poster", concept="textless — harvest storehouse sanctuary",
        hero=None, palette=HARVEST_SANCTUARY,
        moon=(0.555, 0.435), moon_scale=0.234, horizon=0.698, dawn=0.84,
        rays=True, seed=2103, text_box=(0, 0, 0, 0), house=(0.215, 0.170),
        grade="harvest",
    ),
)

FORTRESS_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — GUARD MY STEPS",
        hero="GUARD MY STEPS", palette=FORTRESS_AMETHYST,
        moon=(0.772, 0.395), moon_scale=0.205, horizon=0.734, dawn=0.76,
        rays=True, seed=2201, text_box=(86, 84, 690, 470), house=(0.310, 0.160),
        grade="fortress",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — STRONG TOWER",
        hero="STRONG TOWER", palette=FORTRESS_BRONZE,
        moon=(0.796, 0.382), moon_scale=0.194, horizon=0.760, dawn=0.58,
        rays=True, seed=2302, text_box=(86, 84, 706, 470), house=(0.300, 0.162),
        grade="fortress",
    ),
    CtrVariant(
        label="poster", concept="textless — royal fortress watchtower sanctuary",
        hero=None, palette=FORTRESS_SANCTUARY,
        moon=(0.552, 0.432), moon_scale=0.232, horizon=0.700, dawn=0.82,
        rays=True, seed=2403, text_box=(0, 0, 0, 0), house=(0.218, 0.172),
        grade="fortress",
    ),
)

GARDEN_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — GIVE THANKS",
        hero="GIVE THANKS", palette=GARDEN_TERRACOTTA,
        moon=(0.770, 0.392), moon_scale=0.206, horizon=0.736, dawn=0.78,
        rays=True, seed=2501, text_box=(86, 84, 690, 470), house=(0.308, 0.160),
        grade="garden",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — HE IS GOOD",
        hero="HE IS GOOD", palette=GARDEN_SAGE,
        moon=(0.794, 0.384), moon_scale=0.195, horizon=0.758, dawn=0.60,
        rays=True, seed=2602, text_box=(86, 84, 706, 470), house=(0.300, 0.162),
        grade="garden",
    ),
    CtrVariant(
        label="poster", concept="textless — lamp-lit garden sanctuary in warm light",
        hero=None, palette=GARDEN_SANCTUARY,
        moon=(0.550, 0.430), moon_scale=0.232, horizon=0.702, dawn=0.84,
        rays=True, seed=2703, text_box=(0, 0, 0, 0), house=(0.218, 0.172),
        grade="garden",
    ),
)

PATHWAY_VARIANTS = (
    CtrVariant(
        label="hook", concept="imperative — DIRECT MY PATH",
        hero="DIRECT MY PATH", palette=PATHWAY_TEAL,
        moon=(0.774, 0.394), moon_scale=0.204, horizon=0.735, dawn=0.76,
        rays=True, seed=2801, text_box=(86, 84, 690, 470), house=(0.310, 0.160),
        grade="pathway",
    ),
    CtrVariant(
        label="quiet", concept="curiosity — THIS IS THE WAY",
        hero="THIS IS THE WAY", palette=PATHWAY_SAGE,
        moon=(0.796, 0.383), moon_scale=0.194, horizon=0.760, dawn=0.58,
        rays=True, seed=2902, text_box=(86, 84, 706, 470), house=(0.300, 0.162),
        grade="pathway",
    ),
    CtrVariant(
        label="poster", concept="textless — sunlit footpath through quiet hills",
        hero=None, palette=PATHWAY_SANCTUARY,
        moon=(0.552, 0.432), moon_scale=0.232, horizon=0.700, dawn=0.82,
        rays=True, seed=3003, text_box=(0, 0, 0, 0), house=(0.218, 0.172),
        grade="pathway",
    ),
)


def variants_for_channel(channel_id: str | None = None) -> tuple["CtrVariant", ...]:
    """Select the 16:9 CTR variant pack matching `channel_id`'s daypart grade."""
    if not channel_id:
        return CTR_VARIANTS
    from .channel_capabilities import brand_for

    brand = brand_for(channel_id)
    grade = (brand.ctr_grade or "night").strip().lower()
    if grade == "dawn":
        base = DAWN_VARIANTS
    elif grade == "noon":
        base = NOON_VARIANTS
    elif grade == "midnight":
        base = MIDNIGHT_VARIANTS
    elif grade == "hearth":
        base = HEARTH_VARIANTS
    elif grade == "balm":
        base = BALM_VARIANTS
    elif grade == "harvest":
        base = HARVEST_VARIANTS
    elif grade == "fortress":
        base = FORTRESS_VARIANTS
    elif grade == "garden":
        base = GARDEN_VARIANTS
    elif grade == "pathway":
        base = PATHWAY_VARIANTS
    else:
        return CTR_VARIANTS
    return (
        dataclasses.replace(base[0], hero=brand.ctr_hook_hero),
        dataclasses.replace(base[1], hero=brand.ctr_quiet_hero),
        base[2],
    )


# --------------------------------------------------------------------------- #
# Per-release variation
# --------------------------------------------------------------------------- #
def variations_for(doc_key: str, variants=CTR_VARIANTS) -> tuple["CtrVariant", ...]:
    """Re-seed the pack for one job, inside the bounds the CTR study validated.

    Two consecutive videos with the same seed and the same copy produce frames that
    are identical to the byte — which is what the channel looked like on 2 November:
    Psalm 46's thumbnail was Psalm 121's thumbnail. The composition stays in the
    measured sweet spot (moon at 66-82% width, 19-22% of frame height, ridge within
    a few percent); only the seed, the moon's placement and the ridge height move,
    deterministically from the job id, so a re-run of the same job reproduces the
    same frame.
    """
    digest = hashlib.sha1((doc_key or "default").encode("utf-8")).hexdigest()
    base = int(digest[:8], 16)
    out = []
    for index, variant in enumerate(variants):
        rng = random.Random(base + index * 17)
        moon = (min(0.820, max(0.660, variant.moon[0] + rng.uniform(-0.060, 0.060))),
                min(0.500, max(0.330, variant.moon[1] + rng.uniform(-0.055, 0.055))))
        scale = min(0.222, max(0.190, variant.moon_scale + rng.uniform(-0.012, 0.012)))
        horizon = min(0.800, max(0.680, variant.horizon + rng.uniform(-0.030, 0.030)))
        house = None
        if variant.house:
            house = (min(0.400, max(0.200, variant.house[0] + rng.uniform(-0.045, 0.045))),
                     variant.house[1])
        out.append(dataclasses.replace(
            variant, seed=variant.seed + base % 7919, moon=moon, moon_scale=scale,
            horizon=horizon, house=house))
    return tuple(out)


# --------------------------------------------------------------------------- #
# Photographic backdrops — the video's own imagery
# --------------------------------------------------------------------------- #
# On 2 November the copy changed per video but every frame was still the same
# drawing: moon, ridge, house. Re-seeding moved that drawing three percent and it
# read as the same image. A channel whose videos each show *their own* psalm should
# not have one illustrated template; the backdrop is now the footage the video is
# actually made of, graded to the same measured rules.
CURATED_SANCTUARY_PLATES: dict[str, str] = {
    "0008": "long-prayer-scene-05.jpg",   # Psalm 91 — golden wings over mountain valley
    "0009": "long-prayer-scene-01.jpg",   # Psalm 23 — still alpine waters at dawn
    "0010": "long-prayer-scene-04.jpg",   # Psalm 121 — starry night & lit cabin over lake
    "0011": "long-prayer-thumb-hero.jpg", # Psalm 27 — blazing light breaking storm clouds
    "0013": "long-prayer-scene-02.jpg",   # Psalm 46 — mountain stone fortress in sunbeams
    "0018": "long-prayer-scene-06.jpg",   # Psalm 3  — triumphant golden dawn over peaks
}

_ALL_CURATED_PLATES: tuple[str, ...] = (
    "long-prayer-thumb-hero.jpg",
    "long-prayer-scene-01.jpg",
    "long-prayer-scene-02.jpg",
    "long-prayer-scene-03.jpg",
    "long-prayer-scene-04.jpg",
    "long-prayer-scene-05.jpg",
    "long-prayer-scene-06.jpg",
)

_VIDEO_EXTS = {".mp4", ".mov", ".webm", ".mkv", ".m4v"}


_DAYLIGHT_CURATED_PLATES: tuple[str, ...] = (
    "long-prayer-thumb-hero.jpg",
    "long-prayer-scene-01.jpg",
    "long-prayer-scene-02.jpg",
    "long-prayer-scene-03.jpg",
    "long-prayer-scene-05.jpg",
    "long-prayer-scene-06.jpg",
)


_FINGERPRINT_RE = re.compile(r"^(?:url|sha256):[0-9a-f]{64}$")
_BACKDROP_PREFIXES = ("photo:", "plate:", "video:")


def normalize_backdrop_key(value: str | Path | None) -> str:
    """Canonical key for comparing thumbnail backdrops across formats.

    Strips display prefixes (`photo:`, `plate:`, `video:`), keeps validated
    `url:` / `sha256:` fingerprints intact, and collapses file paths to their
    lowercased basename so a receipt stamped `photo:long-prayer-scene-02.jpg`,
    `plate:long-prayer-scene-02.jpg`, or `long-prayer-scene-02.jpg` all match.
    """
    if value is None:
        return ""
    text = str(value).strip()
    if not text:
        return ""
    lower = text.lower()
    for prefix in _BACKDROP_PREFIXES:
        if lower.startswith(prefix):
            text = text[len(prefix):].strip()
            lower = text.lower()
            break
    if not text or lower == "procedural":
        return ""
    if lower.startswith(("url:", "sha256:")):
        return lower
    return Path(text).name.lower()


def _exclude_recency_map(exclude: Iterable[str | Path] | None) -> dict[str, int]:
    """Map normalized excluded keys to recency rank (0 = most recent)."""
    ranks: dict[str, int] = {}
    if not exclude:
        return ranks
    ordered = isinstance(exclude, Sequence) and not isinstance(exclude, (str, bytes))
    for idx, raw in enumerate(exclude):
        key = normalize_backdrop_key(raw)
        if not key:
            continue
        rank = idx if ordered else 0
        if key not in ranks or rank < ranks[key]:
            ranks[key] = rank
    return ranks


def select_lru_plate(
    available: Sequence[Path],
    seed_key: str,
    exclude: Iterable[str | Path] | None = (),
) -> "Path | None":
    """Pick a plate deterministically, preferring unseen items and then least-recently-used.

    When `exclude` is an ordered sequence (most-recent-first), consecutive videos
    cycle cleanly through every plate in `available` before any plate can repeat.
    """
    plates = [Path(p) for p in (available or ())]
    if not plates:
        return None
    seed = (seed_key or "default").strip() or "default"
    ranks = _exclude_recency_map(exclude)

    def _tie_key(path: Path) -> bytes:
        return hashlib.sha1(f"{seed}:{path.name}".encode("utf-8")).digest()

    if not ranks:
        digest = hashlib.sha1(seed.encode("utf-8")).hexdigest()
        return plates[int(digest[:8], 16) % len(plates)]

    unseen = [p for p in plates if normalize_backdrop_key(p.name) not in ranks]
    if unseen:
        return min(unseen, key=_tie_key)

    max_rank = max(ranks[normalize_backdrop_key(p.name)] for p in plates)
    oldest = [p for p in plates if ranks[normalize_backdrop_key(p.name)] == max_rank]
    return min(oldest, key=_tie_key)


_FM_KEY_RE = re.compile(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$")


def _parse_scalar_or_inline(raw: str):
    val = raw.strip()
    if not val:
        return ""
    if val[0] in ('"', "'", "["):
        if val[0] == "'" and val.endswith("'") and len(val) >= 2:
            return val[1:-1].replace("''", "'")
        try:
            return json.loads(val)
        except ValueError:
            pass
    low = val.lower()
    if low == "true":
        return True
    if low == "false":
        return False
    if low in ("null", "~"):
        return None
    return val


def _read_receipt_meta(path: Path, *, want_keys: frozenset[str] | None = None) -> dict:
    """Fast frontmatter reader for published receipt markdown files.

    Avoids running pure-Python `yaml.safe_load` across 1,000+ receipts when
    only top-level inline keys are needed (~100x faster). Falls back to
    `yaml.safe_load` only when a requested key uses block YAML syntax.
    """
    try:
        with path.open("r", encoding="utf-8", errors="ignore") as fh:
            head = fh.read(16384)
    except OSError:
        return {}
    if not head.startswith("---"):
        return {}
    end = head.find("\n---", 3)
    if end == -1:
        try:
            full = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            return {}
        m = re.match(r"\A---\s*\n(.*?)\n---(?:\s*\n|\Z)", full, re.S)
        if not m:
            return {}
        block = m.group(1)
    else:
        first_nl = head.find("\n")
        if first_nl == -1 or first_nl >= end:
            return {}
        block = head[first_nl + 1 : end]

    out: dict = {}
    need_yaml = False
    for line in block.splitlines():
        if not line or line[0] in (" ", "\t", "#"):
            continue
        km = _FM_KEY_RE.match(line)
        if not km:
            continue
        key, raw_val = km.group(1), km.group(2)
        if want_keys is not None and key not in want_keys:
            continue
        stripped = raw_val.strip()
        if stripped == "" or (stripped.startswith("[") and not stripped.endswith("]")) or stripped in ("|", ">", "|-", ">-"):
            need_yaml = True
            break
        out[key] = _parse_scalar_or_inline(stripped)
    if need_yaml:
        try:
            import yaml  # type: ignore

            data = yaml.safe_load(block)
            return data if isinstance(data, dict) else {}
        except Exception:
            return out
    return out


_LF_BACKDROP_KEYS = frozenset({
    "id", "slug", "format", "channel",
    "published_at", "uploaded_at", "updated_at",
    "thumbnail_backdrop", "thumbnail_backdrop_id",
    "thumbnail_revision", "thumbnail_pending",
})
_LF_VISUAL_KEYS = frozenset({
    "format", "channel",
    "published_at", "uploaded_at", "updated_at",
    "longform_visual_fingerprints", "thumbnail_backdrop_id",
})
_SHORT_BACKDROP_KEYS = frozenset({
    "format", "channel",
    "published_at", "uploaded_at", "updated_at",
    "thumbnail_plate", "thumbnail_backdrop_id",
})


def _is_short_receipt(path: Path, meta: dict) -> bool:
    fmt = str(meta.get("format") or "").strip().lower()
    if fmt == "short":
        return True
    return path.name.lower().startswith("short-")


def _receipt_sort_key(path: Path, meta: dict) -> tuple[str, str]:
    stamp = str(
        meta.get("published_at")
        or meta.get("uploaded_at")
        or meta.get("updated_at")
        or ""
    ).strip()
    return (stamp, path.name)


def recent_longform_backdrops(
    channel_id: str | None = None,
    *,
    published_dir: Path | None = None,
    limit: int = 12,
    exclude_path: Path | None = None,
) -> tuple[list[str], list[str]]:
    """Return `(recent_labels, recent_ids)` most-recent-first for published long-form videos.

    For legacy receipts synced before `thumbnail_backdrop` was stamped, falls
    back to inferring the deterministic curated plate so the very next release
    on that channel immediately rotates away from it.
    """
    pub = Path(published_dir) if published_dir is not None else (
        Path(__file__).resolve().parent.parent / "content" / "published"
    )
    if not pub.is_dir():
        return ([], [])
    target_ch = (channel_id or "").strip().lower() or None
    skip_resolved = exclude_path.resolve() if exclude_path is not None else None
    rows: list[tuple[tuple[str, str], Path, dict]] = []
    for md in pub.glob("*.md"):
        if md.name.lower().startswith("short-"):
            continue
        if skip_resolved is not None:
            try:
                if md.resolve() == skip_resolved:
                    continue
            except OSError:
                pass
        meta = _read_receipt_meta(md, want_keys=_LF_BACKDROP_KEYS)
        if not meta or _is_short_receipt(md, meta):
            continue
        ch = (str(meta.get("channel") or "secret-place")).strip().lower() or "secret-place"
        if target_ch and ch != target_ch:
            continue
        rows.append((_receipt_sort_key(md, meta), md, meta))
    rows.sort(key=lambda item: item[0], reverse=True)

    labels: list[str] = []
    ids: list[str] = []
    for _, md, meta in rows[: max(0, int(limit))]:
        raw_label = str(meta.get("thumbnail_backdrop") or "").strip()
        if raw_label and raw_label.lower() != "procedural":
            labels.append(raw_label)
        elif (
            meta.get("thumbnail_revision") == THUMBNAIL_REVISION
            and not meta.get("thumbnail_pending")
        ):
            doc_key = str(meta.get("id") or meta.get("slug") or md.stem).strip()
            ch = str(meta.get("channel") or "secret-place").strip() or "secret-place"
            inferred = curated_backdrop_for(doc_key, channel_id=ch)
            if inferred is not None:
                labels.append(f"plate:{inferred.name}")
        raw_id = str(meta.get("thumbnail_backdrop_id") or "").strip()
        if raw_id:
            ids.append(raw_id)
    return (labels, ids)


def recent_longform_visuals(
    channel_id: str | None = None,
    *,
    published_dir: Path | None = None,
    limit: int = 8,
    exclude_path: Path | None = None,
) -> set[str]:
    """Return validated `url:` / `sha256:` visual fingerprints from recent long-form receipts."""
    pub = Path(published_dir) if published_dir is not None else (
        Path(__file__).resolve().parent.parent / "content" / "published"
    )
    if not pub.is_dir():
        return set()
    target_ch = (channel_id or "").strip().lower() or None
    skip_resolved = exclude_path.resolve() if exclude_path is not None else None
    rows: list[tuple[tuple[str, str], dict]] = []
    for md in pub.glob("*.md"):
        if md.name.lower().startswith("short-"):
            continue
        if skip_resolved is not None:
            try:
                if md.resolve() == skip_resolved:
                    continue
            except OSError:
                pass
        meta = _read_receipt_meta(md, want_keys=_LF_VISUAL_KEYS)
        if not meta or _is_short_receipt(md, meta):
            continue
        ch = (str(meta.get("channel") or "secret-place")).strip().lower() or "secret-place"
        if target_ch and ch != target_ch:
            continue
        rows.append((_receipt_sort_key(md, meta), meta))
    rows.sort(key=lambda item: item[0], reverse=True)

    seen: set[str] = set()
    for _, meta in rows[: max(0, int(limit))]:
        raw_list = meta.get("longform_visual_fingerprints")
        if isinstance(raw_list, list):
            for entry in raw_list:
                s = str(entry or "").strip().lower()
                if _FINGERPRINT_RE.match(s):
                    seen.add(s)
        bid = str(meta.get("thumbnail_backdrop_id") or "").strip().lower()
        if _FINGERPRINT_RE.match(bid):
            seen.add(bid)
    return seen


def curated_backdrop_for(
    doc_key: str | None = None,
    channel_id: str | None = None,
    *,
    exclude: Iterable[str | Path] | None = (),
) -> "Path | None":
    """Deterministic cleared 16:9 sanctuary plate when stock clips yield no bright still.

    Hashes `channel_id:doc_key` when `channel_id` is supplied so two channels
    never converge on the same default plate for the same key, and cycles via
    `select_lru_plate` against `exclude` (most-recent-first) to prevent repeats.
    """
    plate_dir = Path(__file__).resolve().parent.parent / "image-search"
    clean_key = (doc_key or "").strip()
    clean_ch = (channel_id or "").strip()
    grade = "night"
    if clean_ch:
        from .channel_capabilities import brand_for

        grade = (brand_for(clean_ch).ctr_grade or "night").strip().lower()
    excluded_ranks = _exclude_recency_map(exclude)
    if grade in _NOCTURNAL_GRADES and clean_key in CURATED_SANCTUARY_PLATES:
        candidate = plate_dir / CURATED_SANCTUARY_PLATES[clean_key]
        if candidate.is_file() and normalize_backdrop_key(candidate.name) not in excluded_ranks:
            return candidate
    pool = _ALL_CURATED_PLATES if grade in _NOCTURNAL_GRADES else _DAYLIGHT_CURATED_PLATES
    available = [plate_dir / name for name in pool if (plate_dir / name).is_file()]
    if not available:
        return None
    seed_key = f"{clean_ch}:{clean_key or 'default'}" if clean_ch else (clean_key or "default")
    return select_lru_plate(available, seed_key, exclude=exclude)


def _ffmpeg_exe() -> str | None:
    import shutil

    try:
        from .assemble import ffmpeg_bin

        exe = ffmpeg_bin()
        if exe:
            return exe
    except Exception:
        pass
    try:
        import imageio_ffmpeg  # type: ignore

        exe = imageio_ffmpeg.get_ffmpeg_exe()
        if exe:
            return exe
    except Exception:
        pass
    return shutil.which("ffmpeg")


def _extract_video_frames(
    video_path: Path,
    *,
    doc_key: str = "",
    scale: str = "1280:-2",
) -> list[Path]:
    """Sample up to 4 candidate stills from a video asset so .mp4 B-roll can be scored.

    When `doc_key` is supplied, shifts sample timestamps by a deterministic
    0.0–1.8 s offset so two videos that ever share a stock clip still sample
    distinct compositions.
    """
    import subprocess

    ffmpeg = _ffmpeg_exe()
    if not ffmpeg or not video_path.is_file():
        return []
    cache_dir = video_path.parent / "_backdrop_frames"
    try:
        cache_dir.mkdir(parents=True, exist_ok=True)
    except OSError:
        return []

    offset_slot = 0
    if doc_key:
        offset_slot = int(hashlib.sha1(doc_key.encode("utf-8")).hexdigest()[:6], 16) % 5
    offset = offset_slot * 0.45
    stamps = tuple(round(base + offset, 2) for base in (0.4, 1.5, 4.0, 7.5))
    scale_tag = "" if scale == "1280:-2" else f"_s{re.sub(r'[^0-9a-z]+', '', scale.lower())}"
    off_tag = f"_o{offset_slot}" if offset_slot else ""
    frames: list[Path] = []
    for idx, sec in enumerate(stamps):
        dest = cache_dir / f"{video_path.stem}{scale_tag}{off_tag}_f{idx}.jpg"
        if not dest.is_file() or dest.stat().st_size < 1024:
            cmd = [
                ffmpeg, "-y", "-loglevel", "error",
                "-ss", f"{sec:.2f}", "-i", str(video_path),
                "-frames:v", "1", "-vf", f"scale={scale}",
                "-q:v", "3", str(dest),
            ]
            try:
                subprocess.run(cmd, check=False, capture_output=True, timeout=15)
            except Exception:
                continue
        if dest.is_file() and dest.stat().st_size >= 1024:
            frames.append(dest)
    return frames


def _percentile_from_hist(hist: list[int], pct: float) -> int:
    total = sum(hist)
    if total <= 0:
        return 0
    target = total * pct
    acc = 0
    for idx, count in enumerate(hist):
        acc += count
        if acc >= target:
            return idx
    return 255


def _score_backdrop_image(path: Path) -> tuple[float, float] | None:
    """Return (composite_score, p95_luma) for a candidate image, or None if unreadable."""
    try:
        with Image.open(path) as im:
            grey = im.convert("L")
            grey.thumbnail((320, 180))
            w, h = grey.size
            if w < 16 or h < 16:
                return None
            stddev = ImageStat.Stat(grey).stddev[0]
            full_hist = grey.histogram()
            p95 = _percentile_from_hist(full_hist, 0.95)
            right = grey.crop((int(w * 0.44), int(h * 0.08), int(w * 0.95), int(h * 0.82)))
            r_hist = right.histogram()
            r_mean = ImageStat.Stat(right).mean[0]
            r_p90 = _percentile_from_hist(r_hist, 0.90)
            r_p15 = _percentile_from_hist(r_hist, 0.15)
    except Exception:  # noqa: BLE001 - an unreadable asset is not a backdrop
        return None

    if stddev < 4.0:
        return (stddev * 0.1, float(p95))
    focal_span = max(0, r_p90 - r_p15)
    dark_penalty = 0.35 if (p95 < 55 and r_p90 < 48) else 1.0
    score = (stddev + 0.32 * focal_span + 0.16 * min(r_mean, 155.0)) * dark_penalty
    return (score, float(p95))


@dataclass(frozen=True)
class BackdropChoice:
    """Selected thumbnail backdrop still together with its source provenance."""

    path: Path
    source_path: Path
    label: str
    backdrop_id: str
    score: float
    p95: float
    is_fresh: bool = True


def _preferred_backdrop_id(source_path: Path, fingerprints: Iterable[str] = ()) -> str:
    url_id = ""
    sha_id = ""
    for fp in fingerprints or ():
        norm = str(fp or "").strip().lower()
        if norm.startswith("url:") and not url_id:
            url_id = norm
        elif norm.startswith("sha256:") and not sha_id:
            sha_id = norm
    if url_id:
        return url_id
    if sha_id:
        return sha_id
    from .assets import file_sha256_id

    computed = file_sha256_id(source_path)
    return computed or f"plate:{source_path.name}"


def pick_backdrop_choice(
    paths,
    *,
    exclude: Iterable[str | Path] | None = (),
    doc_key: str = "",
    fingerprints_by_path: Mapping[Path | str, Iterable[str]] | None = None,
    scale: str = "1280:-2",
) -> "BackdropChoice | None":
    """Pick a compelling backdrop still, preferring fresh (unexcluded) sources.

    Groups extracted video frames by their source `.mp4` so each scene asset is
    judged by its best frame. Fresh assets always beat previously used ones;
    among strong fresh sources (`score >= max(24.0, top * 0.72)` and `p95 >= 55`),
    `doc_key` breaks symmetry deterministically so two videos sharing a bright
    scene pool do not always crown the exact same clip. If every asset was used
    before, returns the least-recently-used source with `is_fresh=False`.
    """
    from .assets import file_sha256_id

    ranks = _exclude_recency_map(exclude)
    has_sha_exclude = any(k.startswith("sha256:") for k in ranks)
    fp_lookup: dict[str, list[str]] = {}
    if fingerprints_by_path:
        for k, vals in fingerprints_by_path.items():
            p = Path(k)
            items = [str(v).strip().lower() for v in (vals or ()) if str(v).strip()]
            fp_lookup[str(p)] = items
            try:
                fp_lookup[str(p.resolve())] = items
            except OSError:
                pass

    fresh: list[BackdropChoice] = []
    used: list[tuple[int, BackdropChoice]] = []
    seen_sources: set[str] = set()

    for raw in paths or ():
        src = Path(raw)
        if not src.is_file():
            continue
        try:
            src_key = str(src.resolve())
        except OSError:
            src_key = str(src)
        if src_key in seen_sources:
            continue
        seen_sources.add(src_key)

        is_video = src.suffix.lower() in _VIDEO_EXTS
        frames = _extract_video_frames(src, doc_key=doc_key, scale=scale) if is_video else [src]
        best_frame: tuple[float, float, Path] | None = None
        for cand in frames:
            scored = _score_backdrop_image(cand)
            if scored is None:
                continue
            score, p95 = scored
            if best_frame is None or score > best_frame[0]:
                best_frame = (score, p95, cand)
        if best_frame is None:
            continue
        score, p95, frame_path = best_frame
        # Reject pitch-black mud frames from live video extraction so a curated
        # plate can step in, while still allowing synthetic stills in unit tests.
        if p95 < 28.0 and "_backdrop_frames" in str(frame_path):
            continue

        fps = list(fp_lookup.get(src_key) or fp_lookup.get(str(src)) or ())
        if has_sha_exclude and not any(f.startswith("sha256:") for f in fps):
            sha_id = file_sha256_id(src)
            if sha_id:
                fps.append(sha_id)

        match_keys = {normalize_backdrop_key(src.name)}
        match_keys.update(normalize_backdrop_key(f) for f in fps)
        match_keys.discard("")
        hit_ranks = [ranks[k] for k in match_keys if k in ranks]

        prefix = "video" if is_video else "photo"
        choice = BackdropChoice(
            path=frame_path,
            source_path=src,
            label=f"{prefix}:{src.name}",
            backdrop_id=_preferred_backdrop_id(src, fps),
            score=score,
            p95=p95,
            is_fresh=not hit_ranks,
        )
        if hit_ranks:
            used.append((min(hit_ranks), choice))
        else:
            fresh.append(choice)

    seed = (doc_key or "").strip()
    if fresh:
        if seed and len(fresh) > 1:
            top = max(c.score for c in fresh)
            floor = max(24.0, top * 0.72)
            strong = [c for c in fresh if c.score >= floor and c.p95 >= 55.0]
            if strong:
                return min(
                    strong,
                    key=lambda c: hashlib.sha1(f"{seed}:{c.source_path.name}".encode("utf-8")).digest(),
                )
        return max(fresh, key=lambda c: c.score)

    if used:
        oldest_rank = max(r for r, _ in used)
        oldest = [c for r, c in used if r == oldest_rank]
        if seed and len(oldest) > 1:
            return min(
                oldest,
                key=lambda c: hashlib.sha1(f"{seed}:{c.source_path.name}".encode("utf-8")).digest(),
            )
        return max(oldest, key=lambda c: c.score)

    return None


def pick_backdrop(
    paths,
    *,
    exclude: Iterable[str | Path] | None = (),
    doc_key: str = "",
    fingerprints_by_path: Mapping[Path | str, Iterable[str]] | None = None,
) -> "Path | None":
    """The most visually compelling of the job's own assets (photos AND .mp4 clips).

    Scores both contrast and right-side focal illumination so a pitch-black night
    sky cannot beat a mountain dawn clip, and extracts candidate frames from .mp4
    video B-roll automatically. Deterministic, so a retried run picks the same frame.
    """
    choice = pick_backdrop_choice(
        paths,
        exclude=exclude,
        doc_key=doc_key,
        fingerprints_by_path=fingerprints_by_path,
    )
    return choice.path if choice is not None else None


def _night_grade(img: Image.Image, palette: Palette) -> Image.Image:
    """Adaptive exposure + split-tone nocturnal grade that preserves bright focal light.

    Previously a flat 42% blend with (5, 11, 28) crushed dark/twilight photographs
    into muddy charcoal before `_finish()`'s S-curve crushed them a second time.
    Now dark frames are lifted first, deep shadows cool to sapphire, and highlights
    stay radiant warm gold/cream so the right-hand subject pops on mobile feeds.
    """
    w, h = img.size
    right = img.convert("L").crop((int(w * 0.45), int(h * 0.08), int(w * 0.95), int(h * 0.80)))
    r_hist = right.histogram()
    r_p50 = _percentile_from_hist(r_hist, 0.50)
    r_p94 = _percentile_from_hist(r_hist, 0.94)

    # 1. Auto-expose under-lit night/dusk frames so the focal subject reads at 168 px.
    gamma = 0.88
    if r_p50 < 45:
        gamma = 0.54
    elif r_p50 < 75:
        gamma = 0.66
    elif r_p50 < 105:
        gamma = 0.78
    gain = 1.0
    if 12 < r_p94 < 205:
        gain = min(1.55, 218.0 / max(40.0, float(r_p94)))

    lut = [
        min(255, max(0, int(round(38 + (((i / 255.0) ** gamma) * 217.0 * gain)))))
        for i in range(256)
    ]
    lifted = img.point(lut * 3)

    # 2. Cool shadows toward deep sapphire while keeping highlights warm and luminous.
    lum = lifted.convert("L")
    shadow_tint = Image.new("RGB", img.size, (14, 28, 62))
    shadow_mask = lum.point(lambda v: max(0, min(135, int((155 - v) * 0.85))))
    graded = Image.composite(shadow_tint, lifted, shadow_mask)

    warm_tint = Image.new("RGB", img.size, palette.glow)
    hi_mask = lum.point(lambda v: max(0, min(95, int((v - 135) * 0.75))))
    return Image.composite(warm_tint, graded, hi_mask)


def _daypart_grade(img: Image.Image, palette: Palette, grade: str = "night") -> Image.Image:
    """Route photographic backdrops through the channel's daypart color science."""
    if grade in _NOCTURNAL_GRADES:
        return _night_grade(img, palette)

    w, h = img.size
    right = img.convert("L").crop((int(w * 0.45), int(h * 0.08), int(w * 0.95), int(h * 0.80)))
    r_hist = right.histogram()
    r_p50 = _percentile_from_hist(r_hist, 0.50)
    r_p94 = _percentile_from_hist(r_hist, 0.94)

    gamma = 0.86
    if r_p50 < 45:
        gamma = 0.52
    elif r_p50 < 75:
        gamma = 0.64
    elif r_p50 < 105:
        gamma = 0.76
    gain = 1.0
    if 12 < r_p94 < 210:
        gain = min(1.55, 224.0 / max(40.0, float(r_p94)))

    lut = [
        min(255, max(0, int(round(36 + (((i / 255.0) ** gamma) * 219.0 * gain)))))
        for i in range(256)
    ]
    lifted = img.point(lut * 3)
    lum = lifted.convert("L")

    # Warm plum-umber shadows at dawn; burnished bronze-slate shadows at noon
    shadow_rgb = (34, 16, 28) if grade == "dawn" else (28, 22, 14)
    shadow_tint = Image.new("RGB", img.size, shadow_rgb)
    shadow_mask = lum.point(lambda v: max(0, min(145, int((158 - v) * 0.88))))
    graded = Image.composite(shadow_tint, lifted, shadow_mask)

    warm_tint = Image.new("RGB", img.size, palette.glow)
    hi_mask = lum.point(lambda v: max(0, min(115, int((v - 115) * 0.82))))
    return Image.composite(warm_tint, graded, hi_mask)


def _scrim_rgb_for(grade: str) -> tuple[int, int, int]:
    if grade == "dawn":
        return (16, 9, 20)
    if grade == "noon":
        return (16, 12, 9)
    return (4, 10, 26)


def _badge_rgb_for(grade: str) -> tuple[int, int, int]:
    if grade == "dawn":
        return (36, 22, 32)
    if grade == "noon":
        return (34, 26, 20)
    return (20, 28, 50)


def _text_scrim(
    img: Image.Image,
    box,
    strength: float = 0.72,
    scrim_rgb: tuple[int, int, int] = (4, 10, 26),
) -> Image.Image:
    """Silky cosine-feathered left scrim + soft local cushion with zero hard seam."""
    w, h = img.size
    x0, y0, x1, y1 = box
    fade_start = max(0, int(w * 0.14))
    fade_end = min(w, x1 + int(w * 0.24))
    grad = Image.new("L", (w, 1), 0)
    px = grad.load()
    for x in range(w):
        if x <= fade_start:
            t = 1.0
        elif x >= fade_end:
            t = 0.0
        else:
            u = (x - fade_start) / max(1, fade_end - fade_start)
            # Smooth cosine ease-out: zero derivative at both endpoints, no visible seam
            t = 0.5 * (1.0 + math.cos(math.pi * u))
        px[x, 0] = int(255 * strength * t)
    mask = grad.resize((w, h), Image.Resampling.BILINEAR)

    # Reinforce softly right behind the text block so contrast clears 9:1 without darkening the sky
    local = Image.new("L", (w, h), 0)
    ImageDraw.Draw(local).rounded_rectangle(
        [max(0, x0 - 44), max(0, y0 - 28), min(w, x1 + 24), min(h, y1 + 28)],
        radius=72, fill=int(255 * strength * 0.55),
    )
    local = local.filter(ImageFilter.GaussianBlur(58))
    combined = ImageChops.lighter(mask, local)
    return Image.composite(Image.new("RGB", img.size, scrim_rgb), img, combined)


def _calm_badge_zone(
    img: Image.Image,
    cushion_rgb: tuple[int, int, int] = (20, 28, 50),
) -> Image.Image:
    """Soften high-frequency detail under YouTube's bottom-right duration badge."""
    w, h = img.size
    blurred = img.filter(ImageFilter.GaussianBlur(14))
    cushion = Image.blend(blurred, Image.new("RGB", img.size, cushion_rgb), 0.58)
    mask = Image.new("L", img.size, 0)
    ImageDraw.Draw(mask).rounded_rectangle([995, 565, w + 30, h + 30], radius=48, fill=235)
    mask = mask.filter(ImageFilter.GaussianBlur(24))
    return Image.composite(cushion, img, mask)


def _photo_backdrop(path, size, variant: "CtrVariant", palette: Palette) -> Image.Image:
    from PIL import ImageOps

    with Image.open(path) as src:
        fitted = ImageOps.fit(
            src.convert("RGB"), size, method=Image.LANCZOS,
            centering=(variant.moon[0], variant.moon[1]),
        )
    w, h = size
    if variant.hero:
        # Place the brightest natural light source on the right opposite the left text stack.
        grey = fitted.convert("L")
        left_p90 = _percentile_from_hist(
            grey.crop((int(w * 0.05), int(h * 0.08), int(w * 0.45), int(h * 0.75))).histogram(),
            0.90,
        )
        right_p90 = _percentile_from_hist(
            grey.crop((int(w * 0.55), int(h * 0.08), int(w * 0.95), int(h * 0.75))).histogram(),
            0.90,
        )
        if left_p90 > right_p90 + 28:
            fitted = ImageOps.mirror(fitted)

    grade = getattr(variant, "grade", "night") or "night"
    img = _daypart_grade(fitted, palette, grade)

    # Guarantee a warm celestial focal bloom on the right even if the source photo is dark.
    focal_crop = img.convert("L").crop((int(w * 0.52), int(h * 0.12), int(w * 0.94), int(h * 0.72)))
    focal_p95 = _percentile_from_hist(focal_crop.histogram(), 0.95)
    glow_centre = (int(w * variant.moon[0]), int(h * variant.moon[1]))
    glow_r = variant.moon_scale * min(w, h)
    bloom_strength = 0.42 if grade != "night" else (0.36 if focal_p95 < 135 else 0.14)
    img = _screen(img, _radial_glow(size, glow_centre, glow_r * 2.4, palette.glow, bloom_strength))
    if focal_p95 < 95 or grade != "night":
        core_strength = 0.28 if grade != "night" else 0.34
        img = _screen(img, _radial_glow(size, glow_centre, glow_r * 0.95, (255, 242, 204), core_strength))

    scrim_rgb = _scrim_rgb_for(grade)
    if variant.hero and variant.text_box[2] > variant.text_box[0]:
        img = _text_scrim(img, variant.text_box, scrim_rgb=scrim_rgb)
    elif variant.hero:
        img = _text_scrim(img, (0, 0, size[0] // 2, size[1]), scrim_rgb=scrim_rgb)
    return _calm_badge_zone(img, cushion_rgb=_badge_rgb_for(grade))


# --------------------------------------------------------------------------- #
# Art
# --------------------------------------------------------------------------- #
def _radial_glow(size, centre, radius: float, colour, strength: float) -> Image.Image:
    """One ellipse, blurred hard — cheap, smooth, and impossible to over-brighten.

    The fill value *is* the light (screen blending), so keep it small.
    """
    layer = Image.new("RGB", size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    cx, cy = centre
    d.ellipse([cx - radius, cy - radius, cx + radius, cy + radius],
              fill=tuple(int(c * strength) for c in colour))
    return layer.filter(ImageFilter.GaussianBlur(radius * 0.55))


def _moon(img: Image.Image, centre, radius: float, palette: Palette) -> Image.Image:
    """Halo, a genuine sphere (shaded limb, not a flat sticker), and a shaft."""
    cx, cy = centre
    r = int(radius)
    img = _screen(img, _radial_glow(img.size, centre, r * 4.3, palette.glow, 0.20))
    img = _screen(img, _radial_glow(img.size, centre, r * 1.45, palette.glow, 0.17))

    pad = 4
    size = (r * 2 + pad * 2, r * 2 + pad * 2)
    # fill the tile with the limb colour, never black: the paste mask is feathered
    # and any black outside the circle bleeds back as a dark ring around the moon
    disc = Image.new("RGB", size, (226, 216, 192))
    d = ImageDraw.Draw(disc)
    steps = 40
    for i in range(steps, 0, -1):
        rr = r * i / steps
        t = i / steps
        col = (int(255 - 18 * t ** 2), int(250 - 22 * t ** 2), int(236 - 34 * t ** 2))
        d.ellipse([pad + r - rr, pad + r - rr, pad + r + rr, pad + r + rr], fill=col)

    # faint maria
    rng = random.Random(5)
    maria = Image.new("L", size, 0)
    md = ImageDraw.Draw(maria)
    for _ in range(9):
        mx = pad + r + rng.uniform(-0.5, 0.5) * r
        my = pad + r + rng.uniform(-0.5, 0.5) * r
        mr = rng.uniform(0.10, 0.24) * r
        md.ellipse([mx - mr, my - mr, mx + mr, my + mr], fill=rng.randint(8, 18))
    maria = maria.filter(ImageFilter.GaussianBlur(r * 0.16))
    disc = Image.composite(Image.new("RGB", size, (216, 208, 194)), disc, maria)

    # sphere shading: light from the upper left, terminator to the lower right
    small = Image.new("L", (48, 48))
    small.putdata([max(40, min(255, int(255 - 84 * ((x / 47 * 0.40) + (y / 47 * 0.60)) ** 1.25)))
                   for y in range(48) for x in range(48)])
    shade = small.resize(size, Image.Resampling.BICUBIC)
    disc = ImageChops.multiply(disc, Image.merge("RGB", (shade, shade, shade)))

    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).ellipse([pad, pad, pad + r * 2, pad + r * 2], fill=255)
    img.paste(disc, (cx - r - pad, cy - r - pad), mask.filter(ImageFilter.GaussianBlur(3.2)))

    # a thin cloud streak across the disc gives the moon depth and scale
    streak = Image.new("RGB", img.size, (0, 0, 0))
    sd0 = ImageDraw.Draw(streak)
    sd0.polygon([(cx - r * 2.6, cy + r * 0.42), (cx + r * 2.6, cy + r * 0.10),
                 (cx + r * 2.6, cy + r * 0.30), (cx - r * 2.6, cy + r * 0.66)],
                fill=tuple(int(c * 0.10) for c in palette.glow))
    img = _screen(img, streak.filter(ImageFilter.GaussianBlur(r * 0.30)))

    # light shaft: a soft cone from the moon toward the water
    shaft = Image.new("RGB", img.size, (0, 0, 0))
    sd = ImageDraw.Draw(shaft)
    spread = r * 1.5
    sd.polygon([(cx - r * 0.5, cy), (cx + r * 0.5, cy),
                (cx + spread, img.size[1]), (cx - spread, img.size[1])],
               fill=tuple(int(c * 0.055) for c in palette.glow))
    img = _screen(img, shaft.filter(ImageFilter.GaussianBlur(r * 0.6)))
    return img


def _sun(img: Image.Image, centre, radius: float, palette: Palette, rays: bool = True) -> Image.Image:
    """Radiant sunrise/midday solar disc + corona + crepuscular beams (no lunar maria)."""
    cx, cy = centre
    r = int(radius)
    img = _screen(img, _radial_glow(img.size, centre, r * 4.4, palette.glow, 0.24))
    img = _screen(img, _radial_glow(img.size, centre, r * 1.85, (255, 224, 146), 0.24))

    if rays:
        ray_layer = Image.new("RGB", img.size, (0, 0, 0))
        rd = ImageDraw.Draw(ray_layer)
        for angle_deg in (-58, -32, -8, 16, 42):
            ang = math.radians(angle_deg + 90)
            length = max(img.size) * 0.95
            ex = cx + math.cos(ang) * length
            ey = cy + math.sin(ang) * length
            perp_x, perp_y = -math.sin(ang), math.cos(ang)
            w0, w1 = r * 0.22, r * 1.15
            rd.polygon([
                (cx - perp_x * w0, cy - perp_y * w0),
                (cx + perp_x * w0, cy + perp_y * w0),
                (ex + perp_x * w1, ey + perp_y * w1),
                (ex - perp_x * w1, ey - perp_y * w1),
            ], fill=tuple(int(c * 0.065) for c in palette.glow))
        img = _screen(img, ray_layer.filter(ImageFilter.GaussianBlur(r * 0.36)))

    pad = 6
    size = (r * 2 + pad * 2, r * 2 + pad * 2)
    disc = Image.new("RGB", size, (255, 214, 132))
    d = ImageDraw.Draw(disc)
    steps = 40
    for i in range(steps, 0, -1):
        rr = r * i / steps
        t = i / steps
        col = (
            255,
            int(253 - 34 * (t ** 1.7)),
            int(242 - 104 * (t ** 1.5)),
        )
        d.ellipse([pad + r - rr, pad + r - rr, pad + r + rr, pad + r + rr], fill=col)

    mask = Image.new("L", size, 0)
    ImageDraw.Draw(mask).ellipse([pad, pad, pad + r * 2, pad + r * 2], fill=255)
    img.paste(disc, (cx - r - pad, cy - r - pad), mask.filter(ImageFilter.GaussianBlur(5.0)))

    shaft = Image.new("RGB", img.size, (0, 0, 0))
    sd = ImageDraw.Draw(shaft)
    spread = r * 1.75
    sd.polygon([(cx - r * 0.55, cy), (cx + r * 0.55, cy),
                (cx + spread, img.size[1]), (cx - spread, img.size[1])],
               fill=tuple(int(c * 0.075) for c in palette.glow))
    return _screen(img, shaft.filter(ImageFilter.GaussianBlur(r * 0.65)))


def _ridge_mask(size, baseline: float, amp: float, side: str, seed: int,
                blur: float = 0.0) -> Image.Image:
    w, h = size
    rng = random.Random(seed)
    layer = Image.new("L", size, 0)
    d = ImageDraw.Draw(layer)
    phase = [rng.uniform(0, 6.28) for _ in range(3)]
    pts = [(0, h)]
    x = 0
    while x <= w:
        y = h * baseline
        y += h * amp * math.sin(x / w * 3.1 + phase[0])
        y += h * amp * 0.40 * math.sin(x / w * 8.3 + phase[1])
        y += h * amp * 0.14 * math.sin(x / w * 17.0 + phase[2])
        pts.append((x, y))
        x += 6
    pts.append((w, h))
    d.polygon(pts, fill=255)
    if blur:
        layer = layer.filter(ImageFilter.GaussianBlur(blur))
    return layer, pts[1:-1]


def _house(img: Image.Image, crest: list[tuple[float, float]], x_frac: float,
           height_frac: float, palette: Palette) -> Image.Image:
    """A lone lit window on the ridge.

    This is the emotional anchor. A human face lifts CTR ~33%, but this channel
    never shows faces — a single warm window implies someone asleep inside, puts
    a second small bright mass in the dead lower third, and gives the picture a
    subject at 168 px where a bare hill is just a black band.
    """
    w, h = img.size
    x = w * x_frac
    base = min(crest, key=lambda pt: abs(pt[0] - x))[1]
    height = h * height_frac
    width = height * 1.45
    body_top = base - height * 0.62
    roof_top = base - height
    dark = (7, 14, 30)

    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    d.polygon([(x - width / 2, body_top), (x + width / 2, body_top),
               (x + width / 2, base + 6), (x - width / 2, base + 6)], fill=dark + (255,))
    d.polygon([(x - width * 0.60, body_top + 2), (x + width * 0.60, body_top + 2),
               (x, roof_top)], fill=dark + (255,))
    # chimney
    d.rectangle([x + width * 0.20, roof_top + height * 0.10,
                 x + width * 0.30, roof_top + height * 0.30], fill=dark + (255,))
    img = Image.alpha_composite(img.convert("RGBA"), layer).convert("RGB")

    # roof edge catches the moonlight: the side facing the moon only
    edge = Image.new("RGB", img.size, (0, 0, 0))
    ed = ImageDraw.Draw(edge)
    face_right = x < w * 0.5
    if face_right:
        ed.line([(x, roof_top), (x + width * 0.60, body_top + 2)],
                fill=tuple(int(c * 0.30) for c in palette.glow), width=3)
        ed.line([(x + width / 2, body_top), (x + width / 2, base)],
                fill=tuple(int(c * 0.16) for c in palette.glow), width=2)
    img = _screen(img, edge.filter(ImageFilter.GaussianBlur(2.2)))

    # windows: crisp warm squares plus a contained bloom and a ground spill
    win = Image.new("RGB", img.size, (0, 0, 0))
    wd = ImageDraw.Draw(win)
    spots = []
    for wx_a, ww_a in ((0.34, 0.17), (0.63, 0.13)):
        wx = x - width / 2 + width * wx_a
        wy = body_top + height * 0.16
        ww = width * ww_a
        wh = height * 0.15
        wd.rectangle([wx, wy, wx + ww, wy + wh], fill=(255, 205, 120))
        spots.append((wx + ww / 2, wy + wh / 2, ww))
    img = _screen(img, win)
    bloom = Image.new("RGB", img.size, (0, 0, 0))
    bd = ImageDraw.Draw(bloom)
    for sx, sy, ww in spots:
        rad = ww * 2.6
        bd.ellipse([sx - rad, sy - rad, sx + rad, sy + rad],
                   fill=tuple(int(c * 0.30) for c in palette.glow))
    img = _screen(img, bloom.filter(ImageFilter.GaussianBlur(width * 0.16)))
    spill = _radial_glow(img.size, (x, base + height * 0.18), width * 1.15,
                         palette.glow, 0.13)
    return _screen(img, spill)


def _terrain(img: Image.Image, variant: "CtrVariant") -> Image.Image:
    """Dawn wash, two ridges, crest catch-light, and the house."""
    w, h = img.size
    pal = variant.palette
    if variant.dawn > 0:
        band = Image.new("RGB", img.size, (0, 0, 0))
        bd = ImageDraw.Draw(band)
        top, bottom = h * (variant.horizon - 0.36), h * (variant.horizon + 0.05)
        steps = 50
        for i in range(steps):
            t = i / (steps - 1)
            y = top + (bottom - top) * t
            bd.rectangle([0, y, w, y + 4],
                         fill=tuple(int(c * variant.dawn * 0.30 * t ** 1.8) for c in pal.glow))
        img = _screen(img, band.filter(ImageFilter.GaussianBlur(30)))

    grade = getattr(variant, "grade", "night") or "night"
    if grade == "dawn":
        ridge_far, ridge_near = (54, 30, 38), (20, 11, 22)
    elif grade == "noon":
        ridge_far, ridge_near = (52, 38, 24), (19, 15, 12)
    else:
        ridge_far, ridge_near = (24, 42, 80), (8, 16, 36)

    crest = []
    for baseline, amp, colour, seed in (
        (variant.horizon, 0.038, ridge_far, variant.seed + 2),
        (variant.horizon + 0.075, 0.026, ridge_near, variant.seed + 3),
    ):
        mask, pts = _ridge_mask(img.size, baseline, amp, "low", seed)
        img = Image.composite(Image.new("RGB", img.size, colour), img, mask)
        line = Image.new("RGB", img.size, (0, 0, 0))
        ld = ImageDraw.Draw(line)
        rim_scale = 0.30 if grade != "night" else 0.20
        ld.line(pts, fill=tuple(int(c * rim_scale) for c in pal.glow), width=3)
        img = _screen(img, line.filter(ImageFilter.GaussianBlur(2.6)))
        crest = pts   # keep the nearest ridge for house placement

    if variant.house:
        img = _house(img, crest, variant.house[0], variant.house[1], pal)
    return img


def _reflection(img: Image.Image, variant: "CtrVariant") -> Image.Image:
    """A broken vertical column of moonlight on the water, masked to the water."""
    w, h = img.size
    pal = variant.palette
    cx = int(w * variant.moon[0])
    radius = variant.moon_scale * min(w, h)
    top = h * (variant.horizon + 0.055)
    layer = Image.new("RGB", img.size, (0, 0, 0))
    d = ImageDraw.Draw(layer)
    rng = random.Random(variant.seed + 9)
    for _ in range(70):
        t = rng.random() ** 1.4
        y = top + t * (h - top) * 0.85
        half = max(3.0, radius * rng.uniform(0.15, 0.62) * (1.0 - 0.45 * t))
        dx = rng.uniform(-radius * 0.45, radius * 0.45)
        a = max(0.0, rng.uniform(0.10, 0.26) * (1.0 - t))
        d.line([(cx + dx - half, y), (cx + dx + half, y)],
               fill=tuple(int(c * a) for c in pal.glow), width=2)
    layer = layer.filter(ImageFilter.GaussianBlur(3.0))
    # fade the column out with distance from the waterline
    fade = Image.new("L", img.size, 0)
    fd = ImageDraw.Draw(fade)
    fd.rectangle([0, int(top), w, h], fill=255)
    fade = fade.filter(ImageFilter.GaussianBlur(40))
    layer = Image.composite(layer, Image.new("RGB", img.size, (0, 0, 0)), fade)
    return _screen(img, layer)


def paint_ctr_scene(variant: "CtrVariant", size=CANVAS, avoid=None,
                    backdrop=None) -> Image.Image:
    w, h = size
    pal = variant.palette
    if backdrop:
        return _photo_backdrop(backdrop, size, variant, pal)
    grade = getattr(variant, "grade", "night") or "night"
    img = _vertical_gradient(size, pal.sky_top, pal.sky_bottom)
    centre = (int(w * variant.moon[0]), int(h * variant.moon[1]))
    radius = variant.moon_scale * min(w, h)

    # atmospheric haze, low strength: depth without washing out left-side text contrast
    haze = Image.new("RGB", size, (0, 0, 0))
    hd = ImageDraw.Draw(haze)
    rng = random.Random(variant.seed + 4)
    sec_haze = (196, 118, 92) if grade == "dawn" else ((198, 152, 82) if grade == "noon" else (86, 126, 196))
    for _ in range(6):
        cx = rng.uniform(0, w)
        cy = rng.uniform(0, h * 0.7)
        rx = rng.uniform(w * 0.20, w * 0.45)
        ry = rng.uniform(h * 0.10, h * 0.28)
        tint = pal.glow if rng.random() < 0.55 else sec_haze
        hd.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                   fill=tuple(int(c * rng.uniform(0.05, 0.10)) for c in tint))
    img = _screen(img, haze.filter(ImageFilter.GaussianBlur(100)))

    if grade in _NOCTURNAL_GRADES:
        img = _stars(img, 1300 if grade == "midnight" else 1100, variant.seed, avoid=avoid)
    elif grade == "dawn":
        img = _stars(img, 140, variant.seed, avoid=avoid)
    img = _terrain(img, variant)
    if grade in _NOCTURNAL_GRADES:
        img = _moon(img, centre, radius, pal)
    else:
        img = _sun(img, centre, radius, pal, rays=variant.rays)
    img = _reflection(img, variant)

    # Ensure deep bimodal contrast behind left-side hero text on bright dawn/noon skies
    if grade not in _NOCTURNAL_GRADES and variant.hero and variant.text_box[2] > variant.text_box[0]:
        img = _text_scrim(img, variant.text_box, strength=0.46, scrim_rgb=_scrim_rgb_for(grade))

    # vignette: darken the corners, but never below YouTube's #0F0F0F page, or
    # the thumbnail loses its edge in the dark-mode feed.
    vig = Image.new("L", size, 255)
    ImageDraw.Draw(vig).ellipse(
        [-int(w * 0.18), -int(h * 0.20), int(w * 0.98), int(h * 1.10)], fill=0)
    vig = vig.filter(ImageFilter.GaussianBlur(170))
    vig_rgb = (38, 24, 34) if grade == "dawn" else ((36, 28, 22) if grade == "noon" else (23, 30, 52))
    dark = Image.new("RGB", size, vig_rgb)
    img = Image.composite(img, dark, vig.point(lambda v: 255 - v))
    return img


# --------------------------------------------------------------------------- #
# Type
# --------------------------------------------------------------------------- #
def _tracked(draw, xy, text, font, fill, tracking: float, stroke_width: int = 0,
             stroke_fill=None):
    """Draw with negative tracking — large display type needs to be tightened."""
    x, y = xy
    for ch in text:
        draw.text((x, y), ch, font=font, fill=fill,
                  stroke_width=stroke_width, stroke_fill=stroke_fill)
        x += draw.textlength(ch, font=font) + tracking
    return x


def _tracked_width(draw, text, font, tracking: float) -> float:
    return sum(draw.textlength(ch, font=font) for ch in text) + tracking * (len(text) - 1)


def _balanced_wrap(draw, words, font, tracking: float, max_w: float,
                   max_lines: int = 3) -> list[str] | None:
    """Break a short hero into lines that are *even*, not merely greedy.

    Greedy wrapping left "BE STILL / AND / KNOW" — a one-word line in the middle of
    a four-word hero, which reads as a stutter and wastes a quarter of the text box.
    For at most five words an exhaustive search is free, so pick the break that
    minimises the squared slack between lines: the block ends up rectangular, which
    is also what lets the type grow.
    """
    n = len(words)
    if n == 0:
        return None
    if n > 7:  # nothing here should ever be this long; greedy is fine
        return None
    from itertools import combinations

    best = None
    for count in range(1, min(max_lines, n) + 1):
        for breaks in combinations(range(1, n), count - 1):
            edges = (0, *breaks, n)
            lines = [" ".join(words[a:b]) for a, b in zip(edges, edges[1:])]
            widths = [_tracked_width(draw, line, font, tracking) for line in lines]
            if any(w > max_w for w in widths):
                continue
            widest = max(widths)
            slack = sum((widest - w) ** 2 for w in widths)
            score = (len(lines), slack)
            if best is None or score < best[0]:
                best = (score, lines)
    return best[1] if best else None


def _layout(draw, hero: str, box, tracking_ratio: float = -0.022):
    """Largest size that fits — preferring a block with no one-word line.

    Largest-first alone gives "BE STILL / AND / KNOW": the type is as big as it can
    be, but a lone conjunction in the middle reads as a stutter at 168 px. So the
    search keeps going a little smaller and takes the biggest size at which every
    line carries at least two words, provided that costs no more than ~15% of the
    type size. A hero that legitimately has one word per line ("PRAY THIS TONIGHT"
    at full width) still falls back to the largest fit.
    """
    x0, y0, x1, y1 = box
    max_w, max_h = x1 - x0, y1 - y0
    words = hero.split()
    best_fit = None
    clean = None
    for size in (*range(300, MIN_HERO_PX, -5), MIN_HERO_PX):
        font = _font(size)
        tracking = tracking_ratio * size
        lines = _balanced_wrap(draw, words, font, tracking, max_w, max_lines=3)
        if not lines or len(lines) > 3:
            continue
        leading = int(size * 0.94)
        if leading * len(lines) > max_h:
            continue
        if max(_tracked_width(draw, line, font, tracking) for line in lines) > max_w:
            continue
        if best_fit is None:
            best_fit = (font, lines, tracking, leading, size)
        if clean is None and min(len(line.split()) for line in lines) >= 2:
            clean = (font, lines, tracking, leading, size)
    if clean and best_fit and clean[4] >= best_fit[4] * 0.75:
        return clean
    if best_fit:
        return best_fit
    # Nothing fitted above the floor. Wrap inside the box at the floor and keep at
    # most MAX_LINES lines — never "the first three words", which used to cut
    # "COMMIT YOUR WORK AT NOON" to "COMMIT YOUR WORK" and still report 5 words.
    font = _font(MIN_HERO_PX)
    tracking = tracking_ratio * MIN_HERO_PX
    leading = int(MIN_HERO_PX * 0.94)
    lines = _balanced_wrap(draw, words, font, tracking, max_w, max_lines=MAX_LINES)
    if not lines:
        # Still nothing in three lines: allow as many lines as the box height holds
        # (the 386 px box holds four at 96 px) so a meaning-carrying word — "UNDO" in
        # "THE EXCHANGE PRESSED UNDO" — is not the price of a three-line cap.
        room = max(1, min(4, max_h // leading))
        lines = _balanced_wrap(draw, words, font, tracking, max_w, max_lines=room)
    if not lines:  # more than seven words, or a word wider than the box at the floor
        greedy, current = [], ""
        for word in words:
            candidate = f"{current} {word}".strip()
            if _tracked_width(draw, candidate, font, tracking) <= max_w:
                current = candidate
                continue
            if current:
                greedy.append(current)
            # A word wider than the whole box at 96 px cannot be drawn at any size in
            # this range; it is dropped rather than allowed to spill into the art, and
            # `hero_fit` reports the loss so the brain's clamp rejects the line.
            current = word if _tracked_width(draw, word, font, tracking) <= max_w else ""
        if current:
            greedy.append(current)
        lines = greedy[:room] or words[:1]
    return font, lines, tracking, leading, MIN_HERO_PX


def hero_fit(hero: str, box: tuple[int, int, int, int] = HERO_TEXT_BOX) -> tuple[int, int]:
    """Largest px `hero` draws at inside `box`, and how many of its words are lost.

    One function for every caller that needs to assert a line fits — the brain's
    clamp, the tests, and the report. Returns (px, dropped_words); a line that fits
    without loss has dropped_words == 0.
    """
    draw = ImageDraw.Draw(Image.new('RGB', (1280, 720)))
    _font_, lines, _tracking, _leading, px = _layout(draw, str(hero or '').upper().strip(), box)
    return px, max(0, len(str(hero or '').split()) - sum(len(line.split()) for line in lines))


def draw_ctr_hero(img: Image.Image, hero: str, variant: CtrVariant):
    draw = ImageDraw.Draw(img)
    font, lines, tracking, leading, size = _layout(draw, hero, variant.text_box)
    x0, y0, x1, y1 = variant.text_box
    block_h = leading * len(lines)
    y = y0 + (y1 - y0 - block_h) // 2

    # shadow + warm gold accent bloom pass, as one layer, so glyphs pop at 168 px
    shadow = Image.new("RGBA", img.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shadow)
    sy = y
    for i, line in enumerate(lines):
        lx = x0
        is_accent = variant.accent_last and i == len(lines) - 1
        if is_accent:
            _tracked(sd, (lx, sy), line, font, (255, 198, 56, 105), tracking)
        _tracked(sd, (lx, sy + int(size * 0.055)), line, font, (0, 0, 0, 235), tracking)
        sy += leading
    shadow = shadow.filter(ImageFilter.GaussianBlur(size * 0.058))
    img = Image.alpha_composite(img.convert("RGBA"), shadow).convert("RGB")

    draw = ImageDraw.Draw(img)
    contrast = 99.0
    sy = y
    stroke = max(3, int(size * 0.024))
    for i, line in enumerate(lines):
        lw = _tracked_width(draw, line, font, tracking)
        colour = variant.palette.accent if (variant.accent_last and i == len(lines) - 1) else variant.palette.text
        box = (int(x0), int(sy), int(x0 + lw), int(sy + leading))
        behind = _mean_colour(img, box)
        contrast = min(contrast, contrast_ratio(colour, behind))
        _tracked(draw, (x0, sy), line, font, colour, tracking,
                 stroke_width=stroke, stroke_fill=(3, 7, 18))
        sy += leading
    return img, size, len(lines), contrast, sum(len(line.split()) for line in lines)


# --------------------------------------------------------------------------- #
# Finishing + rendering
# --------------------------------------------------------------------------- #
def _finish(img: Image.Image, lift: float = 1.0) -> Image.Image:
    """Lift the black point off the app background, then grade like film.

    The histogram should end up bimodal — a deep, quiet field plus one bright
    focal mass — not the uniform mid-grey that makes thumbnails look like stock
    wallpaper at 168 px.
    """
    # 1. shadow lift: keeps the border above YouTube's #0F0F0F page colour
    level = tuple(max(1, int(c * 0.05 * lift)) for c in (34, 40, 58))
    img = _screen(img, Image.new("RGB", img.size, level))
    # 2. filmic S: crush the toe, roll off the shoulder
    def s_curve(v: int) -> int:
        t = v / 255.0
        if t < 0.55:
            out = 0.55 * (t / 0.55) ** 1.55
        else:
            out = 1.0 - 0.45 * ((1.0 - t) / 0.45) ** 1.25
        return max(0, min(255, int(round(out * 255))))
    img = img.point(s_curve)
    # 3. cool shadows, warm highlights
    warm = Image.new("RGB", img.size, (255, 234, 202))
    mask = img.convert("L").point(lambda v: max(0, min(255, int((v - 130) * 1.05))))
    img = Image.composite(Image.blend(img, warm, 0.18), img, mask)
    # 4. fine grain so it reads photographed rather than generated
    w, h = img.size
    rng = random.Random(23)
    grain = Image.new("L", (w // 2, h // 2))
    grain.putdata([128 + rng.randint(-9, 9) for _ in range((w // 2) * (h // 2))])
    grain = grain.resize(img.size, Image.Resampling.BILINEAR)
    img = Image.blend(img, Image.merge("RGB", (grain, grain, grain)), 0.04)
    # 5. print floor. The S-curve above crushes the toe back under #0F0F0F; a hard
    # floor keeps every pixel — corners included — measurably lighter than the
    # page, so the frame always has an edge in the dark-mode feed.
    floor = UI_DARK + 7
    return img.point(lambda v: v if v >= floor + 6 else int(floor + (v * 6 / (floor + 6))))


@dataclass
class CtrReport:
    path: Path
    variant: str
    concept: str
    hero: str
    hero_px: int
    lines: int
    words: int
    contrast: float
    mean_luma: float
    edge_luma: float
    bright_share: float
    border_dark: float
    file_kb: int
    safe_zone_ok: bool
    badge_zone_ok: bool
    edge_visible: bool
    backdrop: str = "procedural"     # "procedural", "photo:<file>", "video:<file>", or "plate:<file>"
    backdrop_id: str = ""            # stable provenance ID (`url:...`, `sha256:...`, or `plate:<file>`)
    notes: list[str] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {
            "file": self.path.name, "variant": self.variant, "concept": self.concept,
            "hero": self.hero, "hero_px": self.hero_px, "lines": self.lines,
            "words": self.words, "contrast": round(self.contrast, 2),
            "mean_luma": round(self.mean_luma, 1), "edge_luma": round(self.edge_luma, 1),
            "bright_share": round(self.bright_share, 3),
            "border_dark": round(self.border_dark, 4), "file_kb": self.file_kb,
            "safe_zone_ok": self.safe_zone_ok, "badge_zone_ok": self.badge_zone_ok,
            "edge_visible": self.edge_visible, "backdrop": self.backdrop,
            "backdrop_id": self.backdrop_id, "notes": self.notes,
        }


def edge_luma(img: Image.Image, band: int = 14) -> float:
    """Mean luminance of the outer border — the part that must not match the UI."""
    w, h = img.size
    g = img.convert("L")
    strips = [g.crop((0, 0, w, band)), g.crop((0, h - band, w, h)),
              g.crop((0, 0, band, h)), g.crop((w - band, 0, w, h))]
    return sum(ImageStat.Stat(s).mean[0] for s in strips) / len(strips)


def border_dark_share(img: Image.Image, band: int = 14, threshold: int = UI_DARK) -> float:
    """Share of border pixels at or below the app's own grey — should be near zero."""
    w, h = img.size
    g = img.convert("L")
    boxes = ((0, 0, w, band), (0, h - band, w, h), (0, 0, band, h), (w - band, 0, w, h))
    total = dark = 0
    for box in boxes:
        for v in g.crop(box).getdata():
            total += 1
            dark += v <= threshold
    return dark / max(1, total)


def bright_share(img: Image.Image, threshold: int = INK_THRESHOLD) -> float:
    g = img.convert("L")
    hist = g.histogram()
    return sum(hist[threshold:]) / sum(hist)


def render_ctr(variant: CtrVariant, out_path: Path, size=CANVAS,
               backdrop=None, backdrop_label: str | None = None,
               backdrop_id: str = "") -> CtrReport:
    active = variant
    if backdrop and variant.hero and variant.text_box[2] > variant.text_box[0]:
        active = dataclasses.replace(variant, text_box=(86, 76, 746, 568))
    avoid = None
    if active.hero:
        x0, y0, x1, y1 = active.text_box
        avoid = (x0 - 40, y0 - 40, x1 + 40, y1 + 40)
    img = paint_ctr_scene(active, size, avoid=avoid, backdrop=backdrop)
    notes: list[str] = []
    grade = getattr(active, "grade", "night") or "night"
    hero_px, lines, contrast, hero_words = 0, 0, 99.0, 0
    if active.hero:
        base_scene = img.copy()
        img, hero_px, lines, contrast, hero_words = draw_ctr_hero(img, active.hero, active)
        if contrast < MIN_CONTRAST:
            reinforced = _text_scrim(
                base_scene,
                active.text_box,
                strength=0.52,
                scrim_rgb=_scrim_rgb_for(grade),
            )
            img, hero_px, lines, contrast, hero_words = draw_ctr_hero(reinforced, active.hero, active)
            notes.append(f"scrim reinforced to {contrast:.1f}:1")
    img = _finish(img)
    if backdrop:
        img = _calm_badge_zone(img, cushion_rgb=_badge_rgb_for(grade))
    img = img.filter(ImageFilter.UnsharpMask(radius=2.0, percent=62, threshold=2))
    if active.hero and contrast < MIN_CONTRAST:
        notes.append(f"contrast {contrast:.1f} below {MIN_CONTRAST} — needs a scrim")
    if active.hero and hero_words < len(active.hero.split()):
        notes.append(f"hero drew {hero_words} of {len(active.hero.split())} words")
    out_path.parent.mkdir(parents=True, exist_ok=True)
    icc_bytes: bytes | None = None
    try:
        from PIL import ImageCms

        icc_bytes = ImageCms.ImageCmsProfile(ImageCms.createProfile("sRGB")).tobytes()
    except Exception:  # noqa: BLE001
        icc_bytes = None
    save_kwargs = {"optimize": True, "subsampling": 0}
    if icc_bytes:
        save_kwargs["icc_profile"] = icc_bytes
    for q in (92, 88, 84, 80, 75):
        img.save(out_path, "JPEG", quality=q, **save_kwargs)
        if out_path.stat().st_size <= 1_950_000:
            break
    el = edge_luma(img)
    return CtrReport(
        path=out_path, variant=active.label, concept=active.concept,
        hero=active.hero or "", hero_px=hero_px, lines=lines,
        words=hero_words,
        contrast=contrast if active.hero else 0.0,
        mean_luma=ImageStat.Stat(img.convert("L")).mean[0], edge_luma=el,
        bright_share=bright_share(img), border_dark=border_dark_share(img),
        file_kb=out_path.stat().st_size // 1024,
        safe_zone_ok=box_within_safe(active.text_box) if active.hero else True,
        badge_zone_ok=badge_zone_clear(img), edge_visible=el >= EDGE_LUMA_MIN,
        backdrop=(backdrop_label or (f"photo:{Path(backdrop).name}" if backdrop else "procedural")),
        backdrop_id=backdrop_id,
        notes=notes,
    )


def generate_ctr_pack(out_dir: Path, variants=CTR_VARIANTS,
                      hero_override: str | None = None,
                      doc_key: str | None = None,
                      backdrop=None,
                      channel_id: str | None = None,
                      backdrop_label: str | None = None,
                      backdrop_id: str = "") -> list[CtrReport]:
    """Render the pack for one job.

    `hero_override` replaces the copy on the text variants with the script's own
    ``thumb_text`` — the per-psalm line the brain authored, which the pipeline used
    to discard in favour of the fixed "PRAY THIS TONIGHT" on every video. The
    textless poster keeps no copy; that is the point of it. `doc_key` re-seeds the
    art so two releases never render the same frame. `channel_id` selects the
    daypart palette (`night` / `dawn` / `noon`) when custom `variants` are not passed.
    """
    if channel_id and variants is CTR_VARIANTS:
        variants = variants_for_channel(channel_id)
    if doc_key:
        variants = variations_for(doc_key, variants)

    out_dir.mkdir(parents=True, exist_ok=True)
    reports = []
    for variant in variants:
        render = variant
        if hero_override and variant.hero:
            render = dataclasses.replace(variant, hero=hero_override.upper().strip())
        reports.append(render_ctr(render, out_dir / f"thumbnail_{variant.label}.jpg",
                                  backdrop=backdrop, backdrop_label=backdrop_label,
                                  backdrop_id=backdrop_id))
    return reports


def main(argv=None) -> int:  # pragma: no cover - CLI convenience
    import argparse
    parser = argparse.ArgumentParser(description="Render the CTR thumbnail pack.")
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--mobile", action="store_true")
    args = parser.parse_args(argv)
    from .thumbnail_studio import mobile_preview
    for report in generate_ctr_pack(args.out):
        print(json.dumps(report.as_dict()))
        if args.mobile:
            mobile_preview(report.path, report.path.with_name(report.path.stem + "_mobile.png"))
    return 0


if __name__ == "__main__":  # pragma: no cover
    raise SystemExit(main())
