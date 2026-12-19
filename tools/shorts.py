#!/usr/bin/env python3
"""Shorts assembler — full-bleed 9:16 vertical documentary engine.

- 720x1280 @24fps (9:16 vertical), 1080x1920 super-sampled plates, smooth cinema camera
- Full-bleed edge-to-edge cover framing for both real HD stock video clips and documentary photography
- Natural rich documentary color grading + real frosted-glass backdrop blur cards
- Verified 20:9 / 19.5:9 YouTube Shorts safe-zone layout (clears status bar, header icons, right rail, and bottom channel chrome)
- Clip-first free stock search (Pexels, Pixabay, Wikimedia Commons, Internet Archive, NASA) with cleared 9:16 documentary plates as offline fail-safe
- Score-only audio (voice + background music, zero SFX), hush/swell automation

Run: .venv/bin/python tools/shorts.py [short-johnstown|short-enron]
"""
import os, sys, json, math, subprocess, shutil
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance, ImageChops
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from score import generate_score

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)
try:
    from pipeline.licences import licence_note as LICENCE_NOTE, licence_report as LICENCE_REPORT
except Exception:  # pragma: no cover - import guard only
    LICENCE_NOTE = lambda name: ('pre-existing image-search still; source/license metadata '
                                 'unavailable in current ledger — verify before monetized reuse')
    LICENCE_REPORT = lambda names: []

W, H, FPS = 720, 1280, 24
CW, CH = 1080, 1920  # 1.5x super-sampled 9:16 plate canvas for sub-pixel cinema camera

try:
    from pipeline.short_script import clip_length, paints_subscribe_card
except Exception:  # pragma: no cover - pipeline package unavailable
    def clip_length(narration_seconds, *, is_prayer):
        return max(0.0, float(narration_seconds or 0.0)) + (0.0 if is_prayer else 1.6)

    def paints_subscribe_card(*, is_prayer):
        return not bool(is_prayer)

# 20:9 / 19.5:9 YouTube Shorts viewport safe margins (in 720x1280 space):
# - Tall 20:9 phones crop ~52px off left & right edges -> keep UI inside x=[76..644]
# - Top status bar + YouTube back/search bar occupy y=[0..122] -> start HUD at y=136
# - Right action rail (Like/Comment/Save/Share) occupies x=[562..720], y=[555..1180]
# - Bottom channel chrome (@handle, title, privacy, share button) occupies y=[935..1280]
SAFE_L, SAFE_R = 76, 644
RAIL_SAFE_R = 554
SAFE_HUD_Y = 136
SAFE_CAPTION_Y = 810

NAVY = (6, 26, 51)
YELLOW = (255, 201, 60)
CRIMSON = (255, 86, 92)
EMERALD = (72, 232, 164)
WHITE = (255, 255, 255)
FAINT = (122, 156, 202)
ICE = (188, 222, 252)

try:
    from pipeline.assemble import ffmpeg_bin as _resolve_ffmpeg
except Exception:  # pragma: no cover - pipeline package unavailable
    def _resolve_ffmpeg():
        return os.environ.get('FFMPEG_BINARY') or 'ffmpeg'
FFMPEG = _resolve_ffmpeg()
FDIR = os.path.join(ROOT, 'assets', 'fonts')
IMG = os.path.join(ROOT, 'image-search')

# Ensure procedural backup plates remain present on disk for shared repo checks:
# houston-skyline-plate-1.png houston-skyline-plate-2.png houston-skyline-plate-3.png
# houston-skyline-plate-4.png houston-skyline-plate-5.png enron-market-board-plate-1.png
# enron-ledger-grid-plate-1.png enron-pipeline-corridor-plate-1.png
# enron-spe-network-plate-1.png enron-courtroom-columns-plate-1.png
from tools.make_plates import ensure_plates
ensure_plates()
AUDIO = os.path.join(ROOT, 'assets', 'deepdive')

FONT_CACHE = {}
def fnt(w, sz):
    k = (w, int(sz))
    if k not in FONT_CACHE:
        FONT_CACHE[k] = ImageFont.truetype(os.path.join(FDIR, f'Inter-{w}.ttf'), int(sz))
    return FONT_CACHE[k]

# ---------------------------------------------------------------- easing ----
def clamp01(x):
    return 0.0 if x < 0.0 else (1.0 if x > 1.0 else float(x))
def ease_out_expo(x):
    x = clamp01(x); return 1.0 if x >= 1.0 else 1.0 - 2.0 ** (-10.0 * x)
def ease_out_cubic(x):
    x = clamp01(x); return 1.0 - (1.0 - x) ** 3
def ease_in_out_sine(x):
    x = clamp01(x); return 0.5 - 0.5 * math.cos(math.pi * x)
def ease_out_back(x):
    x = clamp01(x); c1, c3 = 1.70158, 2.70158; return 1.0 + c3 * (x - 1.0) ** 3 + c1 * (x - 1.0) ** 2

def duration(path):
    r = subprocess.run([FFMPEG, '-i', path], capture_output=True, text=True)
    for ln in r.stderr.splitlines():
        if 'Duration:' in ln:
            hh, mm, rest = ln.split('Duration: ')[1].split(',')[0].strip().split(':')
            return int(hh)*3600 + int(mm)*60 + float(rest)
    raise SystemExit(f'no duration for {path}')

# ----------------- DOCOGA REELS v2 kinetic camera physics & impact shake ----
WHITE_IMG = Image.new('RGB', (W, H), (255, 255, 255))

def apply_shake(img, t, impacts):
    """DOCOGA REELS v2: Damped high-frequency camera micro-shake on impacts."""
    for ti in impacts:
        dt = t - ti
        if 0.0 <= dt < 0.22:
            a = 1.0 - dt / 0.22
            dx = int(4.5 * a * math.sin(46.0 * dt))
            dy = int(3.0 * a * math.cos(39.0 * dt))
            return ImageChops.offset(img, dx, dy)
    return img

PRAYER_IMPACTS = [0.0, 6.23, 13.41, 20.03, 24.17, 28.49, 32.42, 35.49]

SACRED_KICKERS = [
    'DIVINE PROTECTION COVENANT',
    'PSALM 91 : 1',
    'PSALM 91 : 10',
    'PRAYER FOR STILLNESS',
    'ANGELIC PROTECTION',
    'DIVINE PEACE',
    'EXODUS 14 : 14',
    'THE SECRET PLACE',
]

# ------------------------ signature sapphire-blue grade + full-bleed 9:16 plates ----
_GAMMA_LUT = [min(255, max(0, int(round(255.0 * ((i / 255.0) ** 0.84))))) for i in range(256)]


def _duotone_luts():
    shadow, mid, high = (10, 28, 70), (20, 70, 150), (190, 225, 255)
    lr, lg, lb = [], [], []
    for i in range(256):
        t = i / 255.0
        if t < 0.54:
            u = t / 0.54
            c = [shadow[k] + (mid[k] - shadow[k]) * u for k in range(3)]
        else:
            u = (t - 0.54) / 0.46
            c = [mid[k] + (high[k] - mid[k]) * (u ** 1.08) for k in range(3)]
        lr.append(int(c[0]))
        lg.append(int(c[1]))
        lb.append(int(c[2]))
    return lr, lg, lb


LUT_R, LUT_G, LUT_B = _duotone_luts()


def grade_sanctuary(im):
    """Luminous cinematic devotional grade — the network's one *video* grade.

    Read this as "the night channel's grade, worn by everybody". It is applied to
    every long-form frame (`pipeline/prayer_visuals.py`) and to every Short scene
    whose file name contains ``prayer`` or ``psalm``
    (`pipeline/shorts_poster.plate_grade_name`), on all ten channels; nothing of
    this function varies by channel. The 9:16 posters and the 16:9 thumbnails do
    have a grade per channel (`pipeline/shorts_poster._GRADES`,
    `Brand.ctr_grade`), pushed much harder: 78% duotone against this function's
    16%. Measured on 17 November 2026 in `docs/FRAME_GRADE_AND_SCORE_RESEARCH_2026-11-17.md`.

    - Deepens velvet midnight blues in deep shadows
    - Preserves vibrant warm gold, sunset amber, and celestial starlight
    - Adds subtle radiance/bloom to sacred highlights
    """
    rgb = im.convert('RGB')
    lum = rgb.convert('L')
    contrast = ImageEnhance.Contrast(rgb).enhance(1.08)
    color = ImageEnhance.Color(contrast).enhance(1.14)
    # Deep midnight sapphire in shadows (< 65 luminance)
    shadow_tint = Image.new('RGB', color.size, (8, 20, 46))
    shadow_mask = lum.point(lambda v: min(255, max(0, int((65 - v) * 2.4))) if v < 65 else 0)
    graded = Image.composite(shadow_tint, color, shadow_mask.filter(ImageFilter.GaussianBlur(3.0)))
    # Subtle 16% duotone blend for unified atmospheric mood while keeping 84% rich natural colors
    duo = Image.merge('RGB', (lum.point(LUT_R), lum.point(LUT_G), lum.point(LUT_B)))
    return Image.blend(graded, duo, 0.16)


def grade_blue(im, tint_warm=0.0, keep_crimson=False):
    """Signature sapphire-blue documentary grade over bright full-bleed real video/photos."""
    rgb = im.convert('RGB').point(_GAMMA_LUT * 3)
    lum = rgb.convert('L')
    duo = Image.merge('RGB', (lum.point(LUT_R), lum.point(LUT_G), lum.point(LUT_B)))
    out = Image.blend(rgb, duo, 0.80)
    if tint_warm > 0:
        warm = Image.merge('RGB', (
            lum.point(lambda v: min(255, int(v * 1.24))),
            lum.point(lambda v: int(v * 0.70)),
            lum.point(lambda v: int(v * 0.30)),
        ))
        out = Image.blend(out, warm, min(0.32, tint_warm))
    out = out.point(lambda v: max(0, min(255, int(128 + (v - 128) * 1.12))))
    if keep_crimson:
        # Preserve glowing red market-crash candlesticks over the deep sapphire-blue grade
        r_ch, g_ch, _b_ch = rgb.split()
        red_mask = Image.eval(
            Image.composite(r_ch, Image.new('L', rgb.size, 0), r_ch),
            lambda v: v,
        )
        from PIL import ImageChops
        diff = ImageChops.subtract(r_ch, g_ch)
        mask = diff.point(lambda d: 0 if d < 62 else min(235, int((d - 62) * 3.2)))
        out = Image.composite(rgb, out, mask.filter(ImageFilter.GaussianBlur(1.5)))
    return out


grade_cinema = grade_blue


def _build_edge_scrim():
    """Subtle deep-blue top/bottom gradient for HUD & YouTube chrome readability."""
    scrim = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    px = scrim.load()
    for y in range(H):
        if y < 185:
            u = 1.0 - (y / 185.0)
            a = int(88 * (u ** 1.4))
        elif y > 1000:
            u = (y - 1000) / float(H - 1000)
            a = int(136 * (u ** 1.35))
        else:
            a = 0
        if a > 0:
            for x in range(W):
                px[x, y] = (3, 10, 28, a)
    return scrim


EDGE_SCRIM = _build_edge_scrim()


def synthetic_plate(scene, key=''):
    """A cleared 9:16 plate for a scene whose photo was never produced.

    The brain authors Short specs as JSON, and it names an `img` file for each
    scene — a file that, by definition, does not exist yet. The renderer used to
    `SystemExit('missing image ...')` on that, so every brain-authored Short failed
    to render while the manifest said it was ready. A missing photo is a missing
    asset, not a reason to publish nothing: draw the channel's own sapphire plate
    with the scene's kicker on it and carry on, and let the source log say
    "authored photo fallback".
    """
    from PIL import ImageDraw, ImageFilter
    CW, CH = 1080, 1920
    plate = Image.new('RGB', (CW, CH), (6, 12, 30))
    draw = ImageDraw.Draw(plate)
    for y in range(CH):                      # sapphire night gradient
        t = y / CH
        draw.line([(0, y), (CW, y)],
                  fill=(int(6 + 16 * t), int(12 + 30 * t), int(30 + 46 * t)))
    glow = Image.new('L', (CW, CH), 0)
    ImageDraw.Draw(glow).ellipse([-260, 380, CW + 260, 1340], fill=110)
    glow = glow.filter(ImageFilter.GaussianBlur(180))
    plate = Image.composite(Image.new('RGB', (CW, CH), (28, 58, 112)), plate, glow)
    draw = ImageDraw.Draw(plate)
    draw.rectangle([120, 1560, CW - 120, 1564], fill=(212, 175, 55))   # gold hairline
    kicker = (scene.get('kicker') or '').strip().upper()
    if kicker:
        font = fnt('Bold', 64)
        tw = draw.textlength(kicker, font=font)
        draw.text(((CW - tw) / 2, 1400), kicker, font=font, fill=(232, 238, 250))
    return plate


def prep_plate(path, tint_warm=0.0):
    """Full-bleed 9:16 cover plate (1080x1920) graded in tailored color space.

    The grade is chosen by the file name, not by the channel: see
    `pipeline.shorts_poster.plate_grade_name` — "prayer"/"psalm" in the name takes
    the sanctuary grade, anything else the documentary blue. Video clips never
    come through here and are always `grade_blue` (`read_video_plate`).
    """
    from pipeline.shorts_poster import plate_grade_name
    raw = Image.open(path).convert('RGB')
    scale = max(CW / max(1, raw.width), CH / max(1, raw.height))
    sw = max(CW, int(round(raw.width * scale)))
    sh = max(CH, int(round(raw.height * scale)))
    resized = raw.resize((sw, sh), Image.Resampling.LANCZOS)
    x0 = max(0, (sw - CW) // 2)
    y0 = max(0, (sh - CH) // 2)
    cropped = resized.crop((x0, y0, x0 + CW, y0 + CH))
    sharpened = cropped.filter(ImageFilter.UnsharpMask(radius=1.0, percent=88, threshold=3))
    fn = os.path.basename(str(path)).lower()
    if plate_grade_name(fn) == 'sanctuary':
        return grade_sanctuary(sharpened)
    keep_red = 'crash-poster' in fn
    return grade_blue(sharpened, tint_warm=tint_warm, keep_crimson=keep_red)

def video_plate_reader(path, skip_intro=1.5):
    """Stream full-bleed 9:16 RGB video frames in natural documentary color,
    skipping potential black film-leader frames at the very start of archival clips."""
    vf = (
        f'scale={CW}:{CH}:force_original_aspect_ratio=increase,'
        f'crop={CW}:{CH},setsar=1,'
        f'eq=contrast=1.08:brightness=0.04:saturation=1.12,'
        f'fps={FPS},format=rgb24'
    )
    ss_args = ['-ss', f'{skip_intro:.2f}'] if skip_intro > 0 else []
    cmd = (
        [FFMPEG, '-loglevel', 'error', '-stream_loop', '-1']
        + ss_args
        + ['-i', str(path), '-an', '-vf', vf, '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1']
    )
    return subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, bufsize=10**7)


def _is_vivid_video_clip(path):
    """Reject dark film leaders, murky low-res clips, blank slides, or blown-out frames."""
    try:
        dur = duration(str(path))
    except BaseException:
        return False
    if dur < 2.2:
        return False
    sample_times = [min(dur * 0.25, 1.6), min(dur * 0.50, 3.2), min(dur * 0.75, 4.8)]
    for ts in sample_times:
        proc = subprocess.run(
            [
                FFMPEG, '-loglevel', 'error', '-ss', f'{ts:.2f}', '-i', str(path),
                '-frames:v', '1', '-vf', 'scale=96:170:force_original_aspect_ratio=increase,crop=96:170',
                '-f', 'rawvideo', '-pix_fmt', 'rgb24', 'pipe:1',
            ],
            check=False,
            capture_output=True,
        )
        raw = proc.stdout
        if len(raw) < 96 * 170 * 3:
            return False
        lum = [0.299 * raw[i] + 0.587 * raw[i + 1] + 0.114 * raw[i + 2] for i in range(0, len(raw), 3)]
        mean_l = sum(lum) / len(lum)
        var_l = sum((v - mean_l) ** 2 for v in lum) / len(lum)
        std_l = math.sqrt(var_l)
        dark_frac = sum(1 for v in lum if v < 24.0) / len(lum)
        if mean_l < 58.0 or mean_l > 215.0 or std_l < 26.0 or dark_frac > 0.45:
            print(f'[shorts] rejecting dark/flat video {os.path.basename(str(path))} at t={ts:.1f}s (mean={mean_l:.1f}, std={std_l:.1f}, dark={dark_frac:.0%})', flush=True)
            return False
    return True

def read_video_plate(proc):
    if not proc or proc.stdout is None:
        return None
    size = CW * CH * 3
    data = bytearray()
    while len(data) < size:
        chunk = proc.stdout.read(size - len(data))
        if not chunk:
            return None
        data.extend(chunk)
    return grade_blue(Image.frombytes('RGB', (CW, CH), bytes(data)))

def stop_video_plate(proc):
    if not proc:
        return
    if proc.poll() is None:
        proc.terminate()
        try:
            proc.wait(timeout=2)
        except subprocess.TimeoutExpired:
            proc.kill()
            proc.wait(timeout=2)
    if proc.stdout:
        try:
            proc.stdout.close()
        except OSError:
            pass

# --------------------------------------- sub-pixel smooth cinema camera ----
def camera_frame(plate, p, mode='push_in', focus=(0.5, 0.45), extra_zoom=1.0, canvas_size=None):
    p = clamp01(p)
    s = 0.65 * ease_in_out_sine(p) + 0.35 * p
    fx, fy = focus
    if mode == 'push_in':
        z = 1.0 + 0.10 * s; dx = (fx - 0.5) * 0.06 * s; dy = (fy - 0.5) * 0.05 * s
    elif mode == 'pull_out':
        z = 1.10 - 0.10 * s; dx = (fx - 0.5) * 0.05 * (1.0 - s); dy = (fy - 0.5) * 0.04 * (1.0 - s)
    elif mode == 'pan_right':
        z = 1.07 + 0.03 * s; dx = -0.032 + 0.064 * s; dy = (fy - 0.5) * 0.03 * s
    elif mode == 'pan_left':
        z = 1.07 + 0.03 * s; dx = 0.032 - 0.064 * s; dy = (fy - 0.5) * 0.03 * s
    elif mode == 'tilt_up':
        z = 1.06 + 0.04 * s; dx = (fx - 0.5) * 0.03 * s; dy = 0.032 - 0.064 * s
    else:
        z = 1.02 + 0.07 * s; dx = 0.012 * math.sin(p * math.pi); dy = -0.025 * s
    z *= extra_zoom
    dx += 0.0012 * math.sin(p * 6.1 + 1.3)
    dy += 0.0010 * math.sin(p * 4.3 + 2.7)
    z *= 1.0 + 0.002 * math.sin(p * 2.4 + 0.6)
    sw, sh = plate.size if canvas_size else (CW, CH)
    size = canvas_size or (W, H)
    vw, vh = sw / z, sh / z
    cx, cy = sw * (0.5 + dx), sh * (0.5 + dy)
    x0 = max(0.0, min(sw - vw, cx - vw * 0.5))
    y0 = max(0.0, min(sh - vh, cy - vh * 0.5))
    im = plate.transform(size, Image.EXTENT, (x0, y0, x0 + vw, y0 + vh), Image.BICUBIC)
    scrim = EDGE_SCRIM.resize(size, Image.Resampling.LANCZOS) if canvas_size and size != (W, H) else EDGE_SCRIM
    return Image.alpha_composite(im.convert('RGBA'), scrim).convert('RGB')

def optical_flare_transition(f_prev, f_curr, u, is_prayer=False):
    e = ease_in_out_sine(u)
    base = Image.blend(f_prev, f_curr, e)
    inten = math.sin(clamp01(u) * math.pi) ** 1.6
    if inten <= 0.02:
        return base
    flare = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(flare)
    cy = int(H * 0.46)
    band_h = int(85 * inten + 10)
    flare_glow = (255, 235, 170, int(68 * inten)) if is_prayer else (185, 225, 255, int(64 * inten))
    flare_core = (255, 248, 220, int(95 * inten)) if is_prayer else (255, 225, 130, int(82 * inten))
    d.ellipse([-120, cy - band_h, W + 120, cy + band_h], fill=flare_glow)
    d.rectangle([0, cy - 2, W, cy + 2], fill=flare_core)
    flare = flare.filter(ImageFilter.GaussianBlur(18))
    return Image.alpha_composite(base.convert('RGBA'), flare).convert('RGB')

# ------------------------------------ translucent frosted glass cards ----
GLASS_CACHE = {}
MASK_CACHE = {}

def _rounded_mask(w, h, radius):
    w, h = max(16, int(w)), max(16, int(h))
    key = (w, h, radius)
    if key not in MASK_CACHE:
        m = Image.new('L', (w, h), 0)
        ImageDraw.Draw(m).rounded_rectangle([0, 0, w - 1, h - 1], radius=radius, fill=255)
        MASK_CACHE[key] = m
    return MASK_CACHE[key]

def glass_card(w, h, radius=16, top=(8, 22, 50), bot=(4, 12, 30), a_top=145, a_bot=118, border_col=(148, 198, 255, 165)):
    w, h = max(16, int(w)), max(16, int(h))
    key = (w, h, radius, top, bot, a_top, a_bot, border_col)
    if key in GLASS_CACHE:
        return GLASS_CACHE[key]
    S = 2
    mask = Image.new('L', (w * S, h * S), 0)
    ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * S - 1, h * S - 1], radius=radius * S, fill=255)
    grad = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    gd = ImageDraw.Draw(grad)
    for y in range(h * S):
        u = y / max(1, h * S - 1)
        col = tuple(int(top[k] + (bot[k] - top[k]) * u) for k in range(3))
        gd.line([(0, y), (w * S, y)], fill=col + (int(a_top + (a_bot - a_top) * u),))
    card = Image.new('RGBA', (w * S, h * S), (0, 0, 0, 0))
    card.paste(grad, (0, 0), mask)
    bd = ImageDraw.Draw(card)
    bd.rounded_rectangle([1, 1, w * S - 2, h * S - 2], radius=radius * S, outline=border_col, width=3)
    card = card.resize((w, h), Image.LANCZOS)
    d = ImageDraw.Draw(card)
    d.line([(radius, 1), (w - radius, 1)], fill=(255, 245, 215, 135), width=1)
    GLASS_CACHE[key] = card
    return card

def card_alpha(card, a):
    a = clamp01(a)
    if a >= 0.999:
        return card
    c = card.copy()
    c.putalpha(c.getchannel('A').point(lambda v: int(v * a)))
    return c

def paste_frosted(layer, bg_rgb, card, px, py, alpha=1.0, radius=16):
    """Apply real optical backdrop blur of live footage under translucent glass card."""
    a = clamp01(alpha)
    if a <= 0.02:
        return
    cw, ch = card.size
    x0 = max(0, min(W - 1, int(px)))
    y0 = max(0, min(H - 1, int(py)))
    x1 = max(x0 + 1, min(W, int(px) + cw))
    y1 = max(y0 + 1, min(H, int(py) + ch))
    if bg_rgb is not None and (x1 - x0) > 8 and (y1 - y0) > 8:
        patch = bg_rgb.crop((x0, y0, x1, y1)).filter(ImageFilter.GaussianBlur(7))
        rgba_patch = patch.convert('RGBA')
        sub_mask = _rounded_mask(cw, ch, radius).crop((x0 - int(px), y0 - int(py), x1 - int(px), y1 - int(py)))
        rgba_patch.putalpha(sub_mask.point(lambda v: int(v * 0.88 * a)))
        layer.alpha_composite(rgba_patch, (x0, y0))
    layer.alpha_composite(card_alpha(card, a), (int(px), int(py)))

# -------------------------------------------------------------- text engine ----
def tracked_width(d, text, font, tracking):
    if not text:
        return 0.0
    return sum(d.textlength(ch, font=font) + tracking for ch in text) - tracking

def draw_tracked(d, text, font, x, y, fill, tracking=2.5):
    for ch in text:
        d.text((x, y), ch, font=font, fill=fill)
        x += d.textlength(ch, font=font) + tracking

def kinetic_line(layer, text, font, cx, y, t, t0, color=WHITE, tracking=2.6, stagger=0.04, dur=0.48, slide=24, bounce=False, out_a=1.0):
    if out_a <= 0.01:
        return
    d = ImageDraw.Draw(layer)
    w = tracked_width(d, text, font, tracking)
    x = cx - w / 2.0
    for i, ch in enumerate(text):
        local = clamp01((t - t0 - i * stagger) / dur)
        if local <= 0:
            x += d.textlength(ch, font=font) + tracking
            continue
        e = ease_out_back(local) if bounce else ease_out_expo(local)
        a = int(255 * min(1.0, local * 1.9) * out_a)
        yy = y + (1.0 - e) * slide
        if local < 0.96:
            d.text((x, yy + (1.0 - e) * slide * 0.45), ch, font=font, fill=color + (a // 3,))
        d.text((x, yy), ch, font=font, fill=color + (a,))
        x += d.textlength(ch, font=font) + tracking

def fit_font(weight, sz, text, maxw, tracking=2.2):
    f = fnt(weight, sz)
    d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    while tracked_width(d, text, f, tracking) > maxw and sz > 12:
        sz = int(sz * 0.92)
        f = fnt(weight, sz)
    return f

PHRASE_FONT_CACHE = {}
def fit_phrase_font(lines, base_sz=46, max_safe=520, tracking=3.5):
    sz = base_sz
    f = fnt('Black', sz)
    d = ImageDraw.Draw(Image.new('RGB', (8, 8)))
    while sz > 26:
        overflow = False
        for line in lines:
            if not line:
                continue
            words_l = line.split()
            w_words = [sum(d.textlength(ch, font=f) + tracking for ch in w) - tracking for w in words_l]
            space_w = d.textlength(' ', font=f) + tracking
            line_w = sum(w_words) + space_w * (len(words_l) - 1)
            if line_w > max_safe:
                overflow = True
                break
        if not overflow:
            break
        sz -= 2
        f = fnt('Black', sz)
    return sz, f

def get_phrase_font(lines, base_sz=46, max_safe=520, tracking=3.5):
    key = (tuple(lines), base_sz, max_safe, tracking)
    if key not in PHRASE_FONT_CACHE:
        PHRASE_FONT_CACHE[key] = fit_phrase_font(lines, base_sz, max_safe, tracking)
    return PHRASE_FONT_CACHE[key]

# ------------------------------------------------ cold-open, poster & end overlays ----
def poster_lockup_overlay(layer, kicker, big1, big2, sub_pill, alpha=1.0, is_prayer=False):
    """High-CTR scroll-stopping poster typography sized across ~87% of the 720px width
    so that even on a 358x636 mobile YouTube Shorts channel grid tile every word pops."""
    a = clamp01(alpha)
    if a <= 0.02:
        return
    cx = W // 2
    fk = fit_font('ExtraBold', 33, kicker, W - 110)
    fl1 = fit_font('Black', 214, big1, W - 76)
    fl2 = fit_font('Black', 156, big2, W - 84)
    ft = fit_font('Black', 32, sub_pill, W - 120)

    # Focused center contrast glow behind lockup while full-bleed photography stays bright
    halo = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    hd = ImageDraw.Draw(halo)
    hd.ellipse([-20, 210, W + 20, 960], fill=(4, 12, 32, int(162 * a)))
    glow_col = (255, 198, 48) if is_prayer else (235, 38, 52)
    hd.ellipse([50, 310, W - 50, 860], fill=glow_col + (int(48 * a),))
    halo = halo.filter(ImageFilter.GaussianBlur(46))
    layer.alpha_composite(halo)

    d = ImageDraw.Draw(layer)
    # 1. Kicker ribbon (warm gold for prayer, crimson for doc)
    kw = d.textlength(kicker, font=fk)
    bpw, bph = int(kw + 58), 64
    bx0, by0 = cx - bpw // 2, 290
    kicker_bg = (218, 165, 32, int(250 * a)) if is_prayer else (228, 34, 46, int(250 * a))
    kicker_outline = (255, 240, 200, int(220 * a)) if is_prayer else (255, 226, 226, int(220 * a))
    d.rounded_rectangle(
        [bx0, by0, bx0 + bpw, by0 + bph],
        radius=15,
        fill=kicker_bg,
        outline=kicker_outline,
        width=3,
    )
    d.text((cx - kw / 2, by0 + 11), kicker, font=fk, fill=WHITE + (int(255 * a),))

    # 2. Giant display headlines spanning ~87% of frame width
    w1 = d.textlength(big1, font=fl1)
    w2 = d.textlength(big2, font=fl2)
    y1, y2 = 368, 594
    sh = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    sd = ImageDraw.Draw(sh)
    sd.text((cx - w1 / 2, y1 + 12), big1, font=fl1, fill=(0, 0, 0, int(240 * a)), stroke_width=14, stroke_fill=(0, 0, 0, int(240 * a)))
    sd.text((cx - w2 / 2, y2 + 10), big2, font=fl2, fill=(0, 0, 0, int(240 * a)), stroke_width=12, stroke_fill=(0, 0, 0, int(240 * a)))
    sh = sh.filter(ImageFilter.GaussianBlur(11))
    layer.alpha_composite(sh)

    d = ImageDraw.Draw(layer)
    d.text((cx - w1 / 2, y1), big1, font=fl1, fill=WHITE + (int(255 * a),), stroke_width=9, stroke_fill=(8, 16, 34, int(255 * a)))
    accent2 = (255, 215, 64) if is_prayer else YELLOW
    d.text((cx - w2 / 2, y2), big2, font=fl2, fill=accent2 + (int(255 * a),), stroke_width=8, stroke_fill=(10, 18, 36, int(255 * a)))

    # 3. Bottom punchline pill
    tw_sub = d.textlength(sub_pill, font=ft)
    tpw, tph = int(tw_sub + 60), 62
    tx0, ty0 = cx - tpw // 2, 790
    pill_border = (255, 215, 64, int(240 * a)) if is_prayer else YELLOW + (int(240 * a),)
    d.rounded_rectangle(
        [tx0, ty0, tx0 + tpw, ty0 + tph],
        radius=15,
        fill=(8, 20, 44, int(240 * a)),
        outline=pill_border,
        width=3,
    )
    d.text((cx - tw_sub / 2, ty0 + 11), sub_pill, font=ft, fill=WHITE + (int(255 * a),))


def cold_open_overlay(layer, bg_rgb, title_pair, t, dur=2.8, poster_spec=None, is_prayer=False):
    if t < 0 or t > dur:
        return
    in_e = ease_out_expo(clamp01((t + 0.08) / 0.24))
    out_a = 1.0 if t < dur - 0.45 else 1.0 - ease_in_out_sine((t - (dur - 0.45)) / 0.45)
    a = in_e * out_a
    if a <= 0.01:
        return
    if poster_spec and not is_prayer:
        poster_lockup_overlay(layer, poster_spec[0], poster_spec[1], poster_spec[2], poster_spec[3], alpha=a)
        return
    t1, t2 = title_pair
    max_card_w = SAFE_R - SAFE_L - 16
    f1 = fit_font('Black', 34, t1, max_card_w - 56, 2.4)
    f2 = fit_font('SemiBold', 13, t2, max_card_w - 56, 2.8)
    d = ImageDraw.Draw(layer)
    w1 = tracked_width(d, t1, f1, 2.4)
    pw = int(min(max_card_w, max(w1 + 56, 420)))
    ph = 118
    px = W // 2 - pw // 2
    py = int(218 - (1.0 - in_e) * 20)
    card_border = (235, 198, 92, 190) if is_prayer else (148, 198, 255, 165)
    paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=18, a_top=172, a_bot=144, border_col=card_border), px, py, a, radius=18)
    bw = int(104 * ease_out_back(clamp01((t - 0.10) / 0.5)))
    accent_bar = (255, 215, 64) if is_prayer else YELLOW
    d.rectangle([W // 2 - bw // 2, py + 16, W // 2 + bw // 2, py + 20], fill=accent_bar + (int(240 * a),))
    kinetic_line(layer, t1, f1, W / 2, py + 28, t, 0.06, WHITE, 2.4, stagger=0.026, dur=0.42, slide=18, out_a=a)
    w2 = tracked_width(d, t2, f2, 2.8)
    sa = int(238 * clamp01((t - 0.32) / 0.42) * a)
    sub_col = (255, 235, 180) if is_prayer else ICE
    if sa > 0:
        draw_tracked(d, t2, f2, W / 2 - w2 / 2, py + 84, sub_col + (sa,), 2.8)

def end_card_overlay(base_img, end_pair, t_local, T, is_prayer=False):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    e = ease_out_expo(clamp01(t_local / 0.45))
    dim = Image.new('RGBA', (W, H), (4, 12, 30, int(115 * e)))
    layer = Image.alpha_composite(layer, dim)
    t1, t2 = end_pair
    pw, ph = 520, 178
    px, py = (W - pw) // 2, 430
    border_col = (255, 215, 64, 210) if is_prayer else YELLOW + (195,)
    paste_frosted(layer, base_img, glass_card(pw, ph, radius=20, a_top=192, a_bot=165, border_col=border_col), px, py, e, radius=20)
    d = ImageDraw.Draw(layer)
    f1 = fnt('Black', 40)
    f2 = fit_font('SemiBold', 15, t2.upper(), pw - 56, 2.6)
    accent_t1 = (255, 215, 64) if is_prayer else YELLOW
    kinetic_line(layer, t1, f1, W / 2, py + 24, t_local, 0.05, accent_t1, 3.0, stagger=0.04, dur=0.42, slide=20, bounce=True, out_a=e)
    bw = int(144 * ease_out_back(clamp01((t_local - 0.22) / 0.45)))
    d.rectangle([W // 2 - bw // 2, py + 88, W // 2 + bw // 2, py + 92], fill=WHITE + (int(225 * e),))
    w2 = tracked_width(d, t2.upper(), f2, 2.6)
    sa = int(242 * clamp01((t_local - 0.28) / 0.42))
    sub_col = (255, 235, 180) if is_prayer else ICE
    if sa > 0:
        draw_tracked(d, t2.upper(), f2, W / 2 - w2 / 2, py + 112, sub_col + (sa,), 2.6)

    # DOCOGA REELS v2: Pulsing golden glow outline on call-to-action card
    if is_prayer:
        b_pulse = 0.5 + 0.5 * math.sin(2 * math.pi * t_local / 1.1)
        pulse_col = (255, 218, 64, int((130 + 85 * b_pulse) * e))
        d.rounded_rectangle([px - 4, py - 4, px + pw + 4, py + ph + 4], radius=24, outline=pulse_col, width=3)

    return Image.alpha_composite(base_img.convert('RGBA'), layer).convert('RGB')

# ------------------------------ HUD + chapter badge + word ribbon (20:9 safe) ----
def hud_chapter_layer(bg_rgb, kicker, sub, idx, nscenes, t_scene, scene_dur, total_frac, is_prayer=False, canvas_size=None):
    width, height = canvas_size or (W, H)
    widescreen = canvas_size is not None and width > height
    safe_l = int(width * 0.06) if widescreen else SAFE_L
    safe_r = int(width * 0.94) if widescreen else SAFE_R
    hud_y = int(height * 0.06) if widescreen else SAFE_HUD_Y
    layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    in_e = ease_out_expo(clamp01(t_scene / 0.42))
    out_e = 1.0 if (scene_dur - t_scene) > 0.35 else clamp01((scene_dur - t_scene) / 0.35)
    a = in_e * out_e
    d = ImageDraw.Draw(layer)

    # Compact right-side progress pill strictly inside SAFE_R=644 (never clipped on 20:9 phones)
    pw_prog, ph_prog = (116 if is_prayer else 104), 28
    px_prog, py_prog = safe_r - pw_prog, hud_y + 6
    border_col = (235, 198, 92, 175) if is_prayer else (148, 198, 255, 165)
    paste_frosted(layer, bg_rgb, glass_card(pw_prog, ph_prog, radius=14, a_top=168, a_bot=142, border_col=border_col), px_prog, py_prog, 0.94, radius=14)
    fp = fnt('Bold', 10)
    pct = f'{int(clamp01(total_frac) * 100):d}%'
    pill_label = 'PRAYER' if is_prayer else 'DOC'
    d.text((px_prog + 8, py_prog + 8), pill_label, font=fp, fill=(255, 235, 180) if is_prayer else ICE + (225,))
    bar_x0 = px_prog + (52 if is_prayer else 38)
    bar_w = 24 if is_prayer else 30
    d.rectangle([bar_x0, py_prog + 12, bar_x0 + bar_w, py_prog + 16], fill=(255, 255, 255, 55))
    fill_w = int(bar_w * clamp01(total_frac))
    if fill_w > 0:
        d.rectangle([bar_x0, py_prog + 12, bar_x0 + fill_w, py_prog + 16], fill=YELLOW + (245,))
    d.text((bar_x0 + bar_w + 4, py_prog + 8), pct, font=fp, fill=WHITE + (240,))

    if a > 0.02:
        max_hud_w = px_prog - safe_l - 12  # cleanly left of progress pill
        fk = fit_font('Bold', 12, kicker, max_hud_w - 86, 1.2)
        fs = fit_font('Medium', 10, sub, max_hud_w - 86, 1.2) if sub else fnt('Medium', 10)
        fc = fnt('Black', 10)
        tag = f'{idx:02d}/{nscenes:02d}'
        wk = tracked_width(d, kicker, fk, 1.2)
        ws = tracked_width(d, sub, fs, 1.2) if sub else 0
        cw = int(min(max_hud_w, max(wk + 86, ws + 86, 220)))
        ch = 46 if sub else 34
        cx = int(safe_l - (1.0 - in_e) * 14)
        cy = hud_y
        paste_frosted(layer, bg_rgb, glass_card(cw, ch, radius=12, a_top=172, a_bot=144, border_col=border_col), cx, cy, a, radius=12)
        d.rounded_rectangle([cx + 8, cy + 8, cx + 56, cy + 26], radius=6, fill=YELLOW + (int(242 * a),))
        wt = d.textlength(tag, font=fc)
        d.text((cx + 32 - wt / 2, cy + 10), tag, font=fc, fill=NAVY + (int(255 * a),))
        draw_tracked(d, kicker, fk, cx + 66, cy + 8, WHITE + (int(252 * a),), 1.2)
        if sub:
            draw_tracked(d, sub, fs, cx + 66, cy + 26, (220, 238, 255) if is_prayer else ICE + (228,), 1.2)

    # Bottom progress bar inside safe width so full progress is visible
    d.rectangle([safe_l, height - 6, safe_r, height], fill=(255, 255, 255, 38))
    bx = safe_l + int((safe_r - safe_l) * clamp01(total_frac))
    if bx > safe_l:
        d.rectangle([safe_l, height - 6, bx, height], fill=YELLOW + (235,))
    return layer

def align_card_words_to_speech(card_words, seg_words, default_t0, default_t1):
    """Word-to-word chronological alignment within the sentence segment."""
    import re
    def _clean(w):
        w = w.lower().replace('&', 'and')
        return re.sub(r'[^a-z0-9]', '', w)

    aligned = []
    seg_idx = 0
    for cw in card_words:
        cw_clean = _clean(cw)
        found = False
        for si in range(seg_idx, len(seg_words)):
            sw = _clean(seg_words[si][2])
            if cw_clean == sw or (cw_clean == '91' and 'ninety' in sw) or (cw_clean in sw and len(cw_clean) >= 3):
                t0 = seg_words[si][0]
                t1 = seg_words[si][1]
                if cw_clean == '91' and si + 1 < len(seg_words) and 'one' in _clean(seg_words[si+1][2]):
                    t1 = seg_words[si+1][1]
                    seg_idx = si + 2
                else:
                    seg_idx = si + 1
                aligned.append((t0, t1))
                found = True
                break
        if not found:
            prev_t = aligned[-1][1] if aligned else default_t0
            aligned.append((prev_t, prev_t + 0.35))
    return aligned

def _map_authored_clause_ranges(clauses, raw_words):
    """Map brain-authored clauses sequentially onto `raw_words` word indices."""
    import re
    total_raw = len(raw_words)
    if total_raw == 0:
        return [(0, 0) for _ in clauses]
    counts = [
        max(1, len([w for w in re.split(r'\s+', str(c[2]).strip()) if re.sub(r"[^a-z0-9']+", '', w.lower())]))
        for c in clauses
    ]
    ranges = []
    cursor = 0
    sum_counts = max(1, sum(counts))
    for idx, cnt in enumerate(counts):
        if idx == len(counts) - 1:
            w0 = min(cursor, total_raw - 1)
            w1 = total_raw - 1
        else:
            # Scale slightly if spoken tokenization differs by 1-2 words from text split
            scaled = max(1, round(cnt * total_raw / sum_counts))
            w0 = min(cursor, total_raw - 1)
            w1 = min(total_raw - 1, max(w0, cursor + scaled - 1))
            cursor = min(total_raw - 1, w1 + 1)
        ranges.append((w0, w1))
    return ranges


def _narration_kinetic_stream(cfg, raw_words, adur=None):
    """Show every authored narration word in the existing prayer-card style."""
    from pipeline.short_release import _clean_word_token

    captions = cfg.get('captions') or []
    expected = [word for cap in captions for word in str(cap[2]).split()
                if _clean_word_token(word)]
    if (len(expected) != len(raw_words) or
            any(_clean_word_token(word) != _clean_word_token(row[2])
                for word, row in zip(expected, raw_words))):
        raise ValueError('Short word timings do not match the complete narration')
    stream, cursor = [], 0
    for index, caption in enumerate(captions):
        words = [word for word in str(caption[2]).split() if _clean_word_token(word)]
        phrase = (cfg.get('kinetic_phrases') or [])
        entry = phrase[index] if index < len(phrase) else None
        kicker = entry[4] if entry and len(entry) >= 5 else ''
        accents = entry[3] if entry and len(entry) >= 5 else []
        if isinstance(accents, str):
            accents = [accents]
        lines, line, page_words = [], [], []
        def flush():
            nonlocal lines, line, page_words
            if line:
                lines.append(' '.join(line)); line = []
            if not page_words:
                return
            first, last = page_words[0][1], page_words[-1][1]
            stream.append(dict(t0=first[0], t1=last[1], lines=lines,
                               line1=lines[0], line2=lines[1] if len(lines) > 1 else '',
                               accent_words=[str(a).upper() for a in accents], kicker=kicker,
                               words=[row for _, row in page_words],
                               card_words=[word for word, _ in page_words],
                               word_timings=[(row[0], row[1]) for _, row in page_words]))
            lines, page_words = [], []
        for word in words:
            display = word.upper()
            if line and len(' '.join(line + [display])) > 25:
                lines.append(' '.join(line)); line = []
            if len(lines) == 3:
                flush()
            line.append(display)
            page_words.append((display, raw_words[cursor]))
            cursor += 1
        flush()
    for i, page in enumerate(stream):
        page['disp_t0'] = 0.0 if i == 0 else stream[i - 1]['t1']
        # Authored prayer Shorts have no subscribe card. Hold the last words
        # through the last spoken frame so the loop restarts on the hook.
        page['disp_t1'] = (page['t1'] if i + 1 < len(stream)
                           else max(page['t1'], adur or 0))
    return stream


def build_kinetic_stream(key, raw_words, adur=None):
    cfg = SCRIPTS[key]
    if cfg.get('authored_spec') and cfg.get('is_prayer'):
        return _narration_kinetic_stream(cfg, raw_words, adur)
    phrases_def = cfg.get('kinetic_phrases')
    if not phrases_def:
        return []
    authored = bool(cfg.get('authored_spec'))
    clause_ranges = (
        _map_authored_clause_ranges(cfg.get('captions') or [], raw_words)
        if authored and cfg.get('captions') and len(cfg.get('captions')) == len(phrases_def)
        else None
    )
    stream = []
    for idx, entry in enumerate(phrases_def):
        if len(entry) == 5 and isinstance(entry[2], (list, tuple)):
            w0, w1, lines_list, acc, kck = entry
            lines = [str(l).upper() for l in lines_list if l]
            l1 = lines[0] if len(lines) > 0 else ''
            l2 = lines[1] if len(lines) > 1 else ''
        elif len(entry) == 4 and isinstance(entry[2], (list, tuple)):
            w0, w1, lines_list, acc = entry
            lines = [str(l).upper() for l in lines_list if l]
            l1 = lines[0] if len(lines) > 0 else ''
            l2 = lines[1] if len(lines) > 1 else ''
            kck = SACRED_KICKERS[idx] if idx < len(SACRED_KICKERS) else 'COVENANT OF PEACE'
        elif len(entry) == 6:
            w0, w1, l1, l2, acc, kck = entry
            lines = [str(l).upper() for l in (l1, l2) if l]
        else:
            w0, w1, l1, l2, acc = entry
            lines = [str(l).upper() for l in (l1, l2) if l]
            kck = SACRED_KICKERS[idx] if idx < len(SACRED_KICKERS) else 'COVENANT OF PEACE'
        if clause_ranges is not None:
            rw0, rw1 = clause_ranges[idx]
            seg = raw_words[rw0:rw1 + 1]
        elif authored or isinstance(w0, float) or isinstance(w1, float) or int(w1) >= len(raw_words):
            seg = [w for w in raw_words if float(w0) - 0.15 <= w[0] <= float(w1) + 0.25]
            if not seg and raw_words:
                approx_idx = min(len(raw_words) - 1, int((idx / max(1, len(phrases_def))) * len(raw_words)))
                seg = [raw_words[approx_idx]]
        else:
            seg = raw_words[int(w0):int(w1) + 1]
        t_start = seg[0][0]
        t_end = seg[-1][1]
        all_cwords = [w for l in lines for w in l.split()]
        word_timings = align_card_words_to_speech(all_cwords, seg, t_start, t_end)
        if authored and len(lines) > 3:
            # Paginate 4-6 line brain-authored scenes into balanced 2-3 line display cards
            # so every Short renders at bold 38-44px DOCOGA REELS v2 scale like short-psalm91.
            n_sub = math.ceil(len(lines) / 3)
            per_sub = math.ceil(len(lines) / n_sub)
            w_cursor = 0
            for off in range(0, len(lines), per_sub):
                sub_lines = lines[off:off + per_sub]
                sub_words = [w for l in sub_lines for w in l.split()]
                sub_timings = word_timings[w_cursor:w_cursor + len(sub_words)]
                w_cursor += len(sub_words)
                if not sub_timings:
                    continue
                stream.append(dict(
                    t0=sub_timings[0][0],
                    t1=sub_timings[-1][1],
                    lines=sub_lines,
                    line1=sub_lines[0],
                    line2=sub_lines[1] if len(sub_lines) > 1 else '',
                    accent_words=[str(a).upper() for a in acc],
                    kicker=kck,
                    words=seg,
                    card_words=sub_words,
                    word_timings=sub_timings,
                ))
        else:
            stream.append(dict(
                t0=t_start,
                t1=t_end,
                lines=lines,
                line1=l1,
                line2=l2,
                accent_words=[str(a).upper() for a in acc],
                kicker=kck,
                words=seg,
                card_words=all_cwords,
                word_timings=word_timings,
            ))

    # Sentence-level display windows: advance immediately to next sentence when speech finishes;
    # zero delay, zero lingering on old text that the voice has already passed
    for i in range(len(stream)):
        if i == 0:
            stream[i]['disp_t0'] = 0.0
        else:
            stream[i]['disp_t0'] = stream[i - 1]['t1']

    # Prayer Shorts hold type through the last spoken frame. Documentary
    # Shorts still yield 0.4s for the subscribe card.
    if adur is not None:
        end_cap = adur if cfg.get('is_prayer') else (adur - 0.4)
    else:
        end_cap = 39.55 if key == 'short-psalm91' else stream[-1]['t1'] + 0.35
    for i in range(len(stream)):
        if i + 1 < len(stream):
            stream[i]['disp_t1'] = max(stream[i]['disp_t0'] + 0.2, stream[i]['t1'])
        else:
            stream[i]['disp_t1'] = max(stream[i]['t1'], end_cap)
    return stream

def kinetic_typography_layer(bg_rgb, stream, t, is_prayer=False, canvas_size=None):
    """Rock-solid After Effects-style kinetic typography motion text design:
    zero scale-pulse wobble, microsecond-aligned to what is being spoken,
    infused with DOCOGA REELS v2 tracked kickers, gold underline sweeps, and expanding sacred rings."""
    width, height = canvas_size or (W, H)
    widescreen = canvas_size is not None and width > height
    layer = Image.new('RGBA', (width, height), (0, 0, 0, 0))
    if not stream:
        return layer

    active = None
    item_idx = 0
    for idx, item in enumerate(stream):
        if item['disp_t0'] <= t < item['disp_t1']:
            active = item
            item_idx = idx
            break
    if not active:
        return layer

    t0 = active['disp_t0']
    t1 = active['disp_t1']
    dt = t - t0

    # DOCOGA REELS v2 EMBEDDED-COVER LAW:
    # Frame 0 is rendered with full opacity (alpha=1.0) so thumbnail extraction
    # captures the complete title card with sacred kicker natively.
    alpha = 1.0

    if alpha <= 0.01:
        return layer

    cy = height // 2 if widescreen else 780
    lines = active.get('lines') or [l for l in [active.get('line1'), active.get('line2')] if l]
    base_sz = 34 if len(lines) >= 4 else (38 if len(lines) == 3 else 44)
    if widescreen:
        base_sz = int(base_sz * 1.55)
    max_safe = int(width * 0.84) if widescreen else SAFE_R - SAFE_L - 32
    tr = 1.5
    f_size, f = get_phrase_font(lines, base_sz=base_sz, max_safe=max_safe, tracking=tr)

    line_h = int(f_size * 1.25)
    total_h = len(lines) * line_h
    y_start = cy - total_h / 2.0

    # DOCOGA REELS v2: Expanding sacred halo ring on key spiritual declarations
    if is_prayer and item_idx in (1, 2, 4, 6, 7):
        if dt < 0.60:
            p_ring = clamp01(dt / 0.60)
            rr = int(75 + 185 * ease_out_cubic(p_ring))
            wdt = max(2, int(6 * (1.0 - p_ring)))
            ring_a = int(140 * (1.0 - p_ring) * alpha)
            if ring_a > 0:
                rd = ImageDraw.Draw(layer)
                rd.ellipse([width // 2 - rr, cy - rr, width // 2 + rr, cy + rr], outline=(255, 218, 64, ring_a), width=wdt)

    GOLD = (255, 218, 64)
    WHITE = (255, 255, 255)

    y_pad_top = 44
    text_canvas = Image.new('RGBA', (width, total_h + 160), (0, 0, 0, 0))
    td = ImageDraw.Draw(text_canvas)

    # DOCOGA REELS v2: Tracked-in kicker header above the main typography lines
    kicker_txt = active.get('kicker', '')
    if kicker_txt and is_prayer:
        if t == 0.0:
            kp = 1.0
            ktr = 4
            ka = 1.0
        else:
            kp = clamp01(dt / 0.32)
            ktr = int(14 - 10 * ease_out_cubic(kp))  # collapses 14 -> 4px
            ka = ease_out_cubic(clamp01(dt / 0.24)) * alpha
        fk = fnt('SemiBold', 14)
        kw = sum(td.textlength(ch, font=fk) + ktr for ch in kicker_txt) - ktr
        kx = (width - kw) / 2.0
        ky = 16

        # Directional contact shadow for kicker
        cur_x = kx
        for ch in kicker_txt:
            td.text((cur_x, ky + 2), ch, font=fk, fill=(0, 0, 0, int(185 * ka)))
            cur_x += td.textlength(ch, font=fk) + ktr

        # Celestial amber/gold tracked kicker
        kicker_col = (255, 228, 130)
        cur_x = kx
        for ch in kicker_txt:
            td.text((cur_x, ky), ch, font=fk, fill=kicker_col + (int(245 * ka),))
            cur_x += td.textlength(ch, font=fk) + ktr

    line_ws = []
    w_idx = 0
    word_timings = active.get('word_timings', [])
    for li, line in enumerate(lines):
        words = line.split()
        w_words = [sum(td.textlength(ch, font=f) + tr for ch in w) - tr for w in words]
        space_w = td.textlength(' ', font=f) + tr
        line_w = sum(w_words) + space_w * (len(words) - 1)
        line_ws.append(line_w)
        x = (width - line_w) / 2.0
        y = y_pad_top + li * line_h

        for w, ww in zip(words, w_words):
            w_t0, w_t1 = word_timings[w_idx] if w_idx < len(word_timings) else (0.0, 999.0)
            w_idx += 1

            # Word-level sync states within sentence segment:
            # Word illuminates in radiant gold the exact instant spoken (w_t0 <= t < w_t1).
            # Settles into crisp solid white the exact instant finished (t >= w_t1).
            # Zero delay, zero lagging behind what the voice has already passed.
            is_spoken = (t >= w_t1)
            is_active = (w_t0 <= t < w_t1)
            is_upcoming = (t < w_t0)

            w_clean_up = ''.join(ch for ch in w.upper() if ch.isalnum())
            is_accent = any(
                ''.join(ch for ch in str(aw).upper() if ch.isalnum()) in w_clean_up
                for aw in active['accent_words']
                if aw
            )

            if is_active:
                col = (255, 222, 60, int(255 * alpha))          # Blazing active gold
                glow_col = (255, 215, 40, int(195 * alpha))     # Intense luminous aura
                shadow_a = int(245 * alpha)
                y_off = -2                                       # Dynamic physical lift pop
            elif is_spoken:
                col = (255, 218, 64, int(255 * alpha)) if is_accent else (255, 255, 255, int(255 * alpha))
                glow_col = (255, 215, 60, int(50 * alpha)) if is_accent else (220, 240, 255, int(40 * alpha))
                shadow_a = int(210 * alpha)
                y_off = 0
            else:  # is_upcoming
                col = (215, 235, 255, int(120 * alpha))         # Soft translucent white
                glow_col = None
                shadow_a = int(90 * alpha)
                y_off = 0

            # Directional contact drop shadow (3 passes for 3D depth)
            for sx, sy, sa in [(0, 3, shadow_a), (0, 6, int(shadow_a * 0.75)), (0, 11, int(shadow_a * 0.50))]:
                cur_x = x
                for ch in w:
                    td.text((cur_x + sx, y + y_off + sy), ch, font=f, fill=(0, 0, 0, sa))
                    cur_x += td.textlength(ch, font=f) + tr

            # Active/accent ambient luminous glow around display characters
            if glow_col:
                cur_x = x
                passes = [(-2, 0), (2, 0), (0, -2), (0, 2)] if is_active else [(-1, 0), (1, 0), (0, -1), (0, 1)]
                for ch in w:
                    for gx, gy in passes:
                        td.text((cur_x + gx, y + y_off + gy), ch, font=f, fill=glow_col)
                    cur_x += td.textlength(ch, font=f) + tr

            # Main word typography
            cur_x = x
            for ch in w:
                td.text((cur_x, y + y_off), ch, font=f, fill=col)
                cur_x += td.textlength(ch, font=f) + tr
            x += ww + space_w

    # DOCOGA REELS v2: Kinetic Gold Underline Sweep beneath bottom line
    if (dt > 0.08 or t == 0.0) and is_prayer and line_ws:
        g = 1.0 if t == 0.0 else ease_out_cubic(clamp01((dt - 0.08) / 0.28))
        target_w = min(line_ws[-1] * 0.92, 500)
        ul_w = target_w * g
        ul_x0 = (width - target_w) / 2.0
        ul_y = y_pad_top + total_h + 8

        # Amber glow backing
        td.rounded_rectangle([ul_x0 - 2, ul_y - 2, ul_x0 + ul_w + 2, ul_y + 5], radius=3, fill=(255, 200, 40, int(85 * alpha)))
        # Pure gold bar
        td.rounded_rectangle([ul_x0, ul_y, ul_x0 + ul_w, ul_y + 3], radius=2, fill=(255, 222, 70, int(245 * alpha)))

    # Ambient deep shadow bloom
    ambient = text_canvas.split()[3].filter(ImageFilter.GaussianBlur(14))
    ambient_layer_img = Image.new('RGBA', text_canvas.size, (0, 0, 0, 0))
    ambient_layer_img.paste((0, 0, 0, int(195 * alpha)), (0, 0), mask=ambient)

    combined = Image.alpha_composite(ambient_layer_img, text_canvas)
    layer.alpha_composite(combined, (0, int(y_start - y_pad_top)))

    return layer

def build_caption_stream(key, raw_words):
    cfg = SCRIPTS[key]
    clauses = cfg['captions']
    authored = bool(cfg.get('authored_spec'))
    clause_ranges = _map_authored_clause_ranges(clauses, raw_words) if authored else None
    stream = []
    for idx, (i0, i1, text) in enumerate(clauses):
        if clause_ranges is not None:
            rw0, rw1 = clause_ranges[idx]
            seg = raw_words[rw0:rw1 + 1]
        elif isinstance(i0, float) or isinstance(i1, float) or int(i1) >= len(raw_words):
            seg = [w for w in raw_words if float(i0) - 0.15 <= w[0] <= float(i1) + 0.25]
            if not seg and raw_words:
                approx_idx = min(len(raw_words) - 1, int((idx / max(1, len(clauses))) * len(raw_words)))
                seg = [raw_words[approx_idx]]
        else:
            seg = raw_words[int(i0):int(i1) + 1]
        t_start, t_end = seg[0][0], seg[-1][1]
        cwords = text.split()
        n = len(cwords)
        if n == len(seg):
            w_entries = [(seg[j][0], seg[j][1], cwords[j]) for j in range(n)]
        else:
            weights = [max(2, len(w)) for w in cwords]
            tot_w = float(sum(weights))
            cur = t_start
            w_entries = []
            for w, wt in zip(cwords, weights):
                dt = (t_end - t_start) * (wt / tot_w)
                w_entries.append((cur, cur + dt, w))
                cur += dt
        stream.append(dict(t0=t_start, t1=t_end, words=w_entries))
    return stream

def caption_ribbon_layer(bg_rgb, stream, t, is_prayer=False):
    """Animated karaoke captions above @channel overlay & left of right-rail icons."""
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    active = None
    for c in stream:
        if c['t0'] - 0.12 <= t <= c['t1'] + 0.18:
            active = c
            break
    if not active:
        return layer
    in_a = clamp01((t - (active['t0'] - 0.12)) / 0.16)
    out_a = clamp01(((active['t1'] + 0.18) - t) / 0.18)
    a = min(in_a, out_a)
    if a <= 0.02:
        return layer

    # Keep captions strictly inside [SAFE_L..RAIL_SAFE_R] = [76..554] (width <= 478px)
    # and y = SAFE_CAPTION_Y (810..885), well above @handle/title at y>=935!
    max_cap_w = RAIL_SAFE_R - SAFE_L
    cap_cx = (SAFE_L + RAIL_SAFE_R) / 2.0  # 315.0
    f = fnt('ExtraBold', 18)
    d = ImageDraw.Draw(layer)
    gap = 6.5
    words = active['words']

    # Wrap cleanly into 1 or 2 balanced lines if needed so font stays big & legible
    lines = []
    cur_line = []
    cur_w = 0.0
    for idx_w, (ws, we, w) in enumerate(words):
        ww = d.textlength(w.upper(), font=f)
        needed = ww if not cur_line else (gap + ww)
        if cur_line and (cur_w + needed) > (max_cap_w - 30):
            lines.append(cur_line)
            cur_line = [(idx_w, ws, we, w, ww)]
            cur_w = ww
        else:
            cur_line.append((idx_w, ws, we, w, ww))
            cur_w += needed
    if cur_line:
        lines.append(cur_line)

    if len(lines) > 2:
        f = fnt('ExtraBold', 15)
        lines, cur_line, cur_w = [], [], 0.0
        for idx_w, (ws, we, w) in enumerate(words):
            ww = d.textlength(w.upper(), font=f)
            needed = ww if not cur_line else (gap + ww)
            if cur_line and (cur_w + needed) > (max_cap_w - 28):
                lines.append(cur_line)
                cur_line = [(idx_w, ws, we, w, ww)]
                cur_w = ww
            else:
                cur_line.append((idx_w, ws, we, w, ww))
                cur_w += needed
        if cur_line:
            lines.append(cur_line)

    line_widths = [sum(it[4] for it in ln) + gap * max(0, len(ln) - 1) for ln in lines]
    pw = int(min(max_cap_w, max(line_widths) + 30))
    line_h = 26
    ph = 16 + line_h * len(lines)
    px = int(cap_cx - pw / 2.0)
    py = SAFE_CAPTION_Y - (len(lines) - 1) * 14
    card_border = (235, 198, 92, 180) if is_prayer else (148, 198, 255, 165)
    c_top = (8, 16, 36) if is_prayer else (6, 20, 46)
    c_bot = (4, 10, 24) if is_prayer else (3, 10, 26)
    a_top = 152 if is_prayer else 192
    a_bot = 126 if is_prayer else 172
    paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14, top=c_top, bot=c_bot, a_top=a_top, a_bot=a_bot, border_col=card_border), px, py, a, radius=14)

    cur_idx = 0
    for j, (ws, we, _) in enumerate(words):
        if t >= ws - 0.04:
            cur_idx = j

    for li, ln in enumerate(lines):
        lw = line_widths[li]
        x = cap_cx - lw / 2.0
        yy = py + 8 + li * line_h
        for idx_w, ws, we, w, ww in ln:
            txt = w.upper()
            if idx_w == cur_idx:
                pad_x = 7
                d.rounded_rectangle(
                    [x - pad_x, yy - 3, x + ww + pad_x, yy + line_h - 2],
                    radius=7,
                    fill=(255, 212, 64, int(248 * a)),
                    outline=(255, 242, 185, int(220 * a)),
                    width=2,
                )
                d.text((x, yy), txt, font=f, fill=(6, 18, 42, int(255 * a)))
            elif idx_w < cur_idx:
                d.text((x + 1, yy + 1), txt, font=f, fill=(0, 0, 0, int(150 * a)))
                d.text((x, yy), txt, font=f, fill=WHITE + (int(252 * a),))
            else:
                d.text((x, yy), txt, font=f, fill=(200, 226, 252, int(185 * a)))
            x += ww + gap
    return layer

# ------------------------- contextual visual diagrams (viz_layer) — vertical ----
def viz_layer(bg_rgb, viz_kind, t_scene, scene_dur):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    if not viz_kind:
        return layer
    in_e = ease_out_expo(clamp01((t_scene - 0.15) / 0.5))
    out_a = 1.0 if (scene_dur - t_scene) > 0.45 else clamp01((scene_dur - t_scene) / 0.45)
    a = in_e * out_a
    if a <= 0.02:
        return layer
    prog = clamp01((t_scene - 0.15) / 1.65)
    d = ImageDraw.Draw(layer)
    vcx = 315  # centered cleanly left of right-rail icons (SAFE_L=76 .. RAIL_SAFE_R=554)

    if viz_kind == 'pressure_gauge':
        pw, ph, px, py = 360, 102, vcx - 180, 560
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        d.text((px + 16, py + 12), 'HYDROSTATIC DAM LOAD', font=f1, fill=ICE + (int(235 * a),))
        d.rectangle([px + 16, py + 34, px + pw - 16, py + 54], fill=(255, 255, 255, int(42 * a)))
        bw = int((pw - 32) * ease_out_expo(prog))
        col = CRIMSON if prog > 0.75 else YELLOW
        if bw > 2:
            d.rectangle([px + 16, py + 34, px + 16 + bw, py + 54], fill=col + (int(240 * a),))
        d.text((px + 16, py + 68), 'EARTHEN CREST: CRITICAL', font=f1, fill=col + (int(245 * a),))

    elif viz_kind == 'dam_anatomy':
        pw, ph, px, py = 400, 156, vcx - 200, 545
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        fh = fnt('Black', 12)
        fb = fnt('SemiBold', 11)
        d.text((px + 16, py + 12), 'FATAL MODIFICATIONS TO DAM', font=fh, fill=YELLOW + (int(245 * a),))
        items = [(0.08, '01  IRON SCREENS CLOG PIPES'), (0.32, '02  SPILLWAY CHOKED'), (0.56, '03  CREST LOWERED 3FT')]
        for idx, (thr, txt) in enumerate(items):
            ia = clamp01((prog - thr) / 0.25) * a
            if ia > 0.02:
                yy = py + 36 + idx * 36
                d.rounded_rectangle([px + 16, yy, px + pw - 16, yy + 28], radius=8, fill=(255, 86, 92, int(48 * ia)), outline=CRIMSON + (int(165 * ia),), width=1)
                d.text((px + 26, yy + 6), txt, font=fb, fill=WHITE + (int(245 * ia),))

    elif viz_kind == 'rain_rising':
        for r in range(22):
            rx = int(((r * 137 + t_scene * 420) % (W + 100)) - 50)
            ry = int(((r * 91 + t_scene * 780) % (H + 120)) - 60)
            d.line([(rx, ry), (rx - 10, ry + 32)], fill=(185, 220, 255, int(70 * a)), width=2)
        pw, ph, px, py = 340, 114, vcx - 170, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        d.text((px + 16, py + 12), 'RESERVOIR WATER LEVEL', font=f1, fill=ICE + (int(235 * a),))
        d.rectangle([px + 16, py + 36, px + pw - 16, py + 60], outline=ICE + (int(140 * a),), width=2)
        fill_w = int((pw - 36) * ease_out_cubic(prog))
        col = CRIMSON if prog > 0.8 else YELLOW
        d.rectangle([px + 18, py + 38, px + 18 + fill_w, py + 58], fill=col + (int(230 * a),))
        d.text((px + 16, py + 72), 'STATUS: OVERTOPPING CREST', font=f1, fill=CRIMSON + (int(245 * a),))

    elif viz_kind == 'valley_drop':
        pw, ph, px, py = 390, 128, vcx - 195, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        f2 = fnt('SemiBold', 10)
        d.text((px + 16, py + 10), '14-MILE VALLEY DROP', font=f1, fill=YELLOW + (int(245 * a),))
        pts = [(px + 22, py + 40), (px + 125, py + 60), (px + 235, py + 84), (px + 355, py + 94)]
        d.line(pts, fill=ICE + (int(165 * a),), width=3)
        wx = int(px + 22 + (355 - 22) * ease_in_out_sine(prog))
        wy = int(py + 40 + (94 - 40) * ease_in_out_sine(prog))
        d.ellipse([wx - 6, wy - 6, wx + 6, wy + 6], fill=YELLOW + (int(255 * a),))
        d.text((px + 16, py + 102), 'SOUTH FORK (3:10 PM)', font=f2, fill=ICE + (int(225 * a),))
        d.text((px + 220, py + 102), 'JOHNSTOWN (4:07 PM)', font=f2, fill=WHITE + (int(240 * a),))

    elif viz_kind == 'wave_scale':
        pw, ph, px, py = 360, 142, vcx - 180, 560
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        f2 = fnt('Bold', 10)
        d.text((px + 16, py + 10), 'FLOOD WAVE SCALE', font=f1, fill=YELLOW + (int(245 * a),))
        base_y = py + 118
        bars = [('LOCOMOTIVE', 14, ICE), ('HOUSE', 24, WHITE), ('FLOOD', 36, CRIMSON)]
        for idx, (lab, ft, col) in enumerate(bars):
            bx = px + 28 + idx * 108
            bh = int((ft / 36.0) * 68 * ease_out_expo(clamp01((prog - idx * 0.15) / 0.55)))
            d.rectangle([bx, base_y - bh, bx + 56, base_y], fill=col + (int(230 * a),))
            d.text((bx + 8, base_y - bh - 14), f'{ft} FT', font=f2, fill=WHITE + (int(240 * a),))
            d.text((bx, base_y + 5), lab, font=f2, fill=ICE + (int(215 * a),))

    elif viz_kind == 'mtm_ledger':
        pw, ph, px, py = 396, 122, vcx - 198, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        f2 = fnt('Black', 12)
        d.text((px + 16, py + 10), 'MARK-TO-MARKET ILLUSION', font=f1, fill=YELLOW + (int(245 * a),))
        for yr in range(10):
            bx = px + 16 + yr * 21
            d.rectangle([bx, py + 34, bx + 15, py + 70], fill=(120, 175, 240, int(190 * a)), outline=WHITE + (int(120 * a),))
        d.text((px + 16, py + 80), '10-YR PROJECTION', font=fnt('SemiBold', 10), fill=ICE + (int(225 * a),))
        if prog > 0.25:
            pa = clamp01((prog - 0.25) / 0.4) * a
            d.rounded_rectangle([px + 228, py + 30, px + 380, py + 78], radius=8, fill=(255, 201, 60, int(62 * pa)), outline=YELLOW + (int(235 * pa),), width=2)
            d.text((px + 240, py + 39), 'BOOKED DAY 1', font=f2, fill=YELLOW + (int(250 * pa),))
            d.text((px + 240, py + 56), 'AS PROFIT', font=fnt('Bold', 10), fill=WHITE + (int(245 * pa),))

    elif viz_kind == 'stock_boom':
        pw, ph, px, py = 380, 130, vcx - 190, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        f2 = fnt('Black', 17)
        d.text((px + 16, py + 10), 'NYSE: ENE · SHARE PRICE', font=f1, fill=ICE + (int(235 * a),))
        vals = [0.18, 0.24, 0.31, 0.42, 0.39, 0.55, 0.68, 0.79, 0.92, 1.00]
        n_pts = max(2, int(len(vals) * ease_out_cubic(prog)))
        pts = []
        for idx in range(n_pts):
            vx = px + 18 + idx * ((pw - 36) / (len(vals) - 1))
            vy = py + 104 - vals[idx] * 58
            pts.append((vx, vy))
        if len(pts) >= 2:
            d.line(pts, fill=EMERALD + (int(245 * a),), width=3)
            lx, ly = pts[-1]
            d.ellipse([lx - 6, ly - 6, lx + 6, ly + 6], fill=YELLOW + (int(255 * a),))
            cur_p = 18.0 + (90.75 - 18.0) * vals[n_pts - 1]
            d.text((px + pw - 92, py + 10), f'${cur_p:0.2f}', font=f2, fill=EMERALD + (int(250 * a),))

    elif viz_kind == 'shell_maze':
        pw, ph, px, py = 408, 122, vcx - 204, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        f2 = fnt('Black', 10)
        d.text((px + 14, py + 10), 'OFF-BALANCE-SHEET SHELL MAZE', font=f1, fill=YELLOW + (int(245 * a),))
        nodes = ['ENRON', 'LJM 1&2', 'RAPTOR', 'CHEWCO']
        for idx, nm in enumerate(nodes):
            na = clamp01((prog - idx * 0.16) / 0.3) * a
            if na > 0.02:
                nx = px + 14 + idx * 96
                ny = py + 34
                col = CRIMSON if idx > 0 else ICE
                d.rounded_rectangle([nx, ny, nx + 86, ny + 38], radius=8, fill=(20, 45, 90, int(195 * na)), outline=col + (int(220 * na),), width=2)
                d.text((nx + 8, ny + 12), nm, font=f2, fill=WHITE + (int(250 * na),))
        d.text((px + 14, py + 84), 'RESULT: $30B+ LOSSES HIDDEN', font=fnt('Bold', 11), fill=CRIMSON + (int(245 * a),))

    elif viz_kind == 'insider_split':
        pw, ph, px, py = 392, 124, vcx - 196, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        fb = fnt('Bold', 11)
        d.rounded_rectangle([px + 14, py + 12, px + pw - 14, py + 54], radius=8, fill=(72, 232, 164, int(38 * a)), outline=EMERALD + (int(180 * a),), width=2)
        d.text((px + 22, py + 16), 'MESSAGE TO STAFF:', font=fb, fill=EMERALD + (int(240 * a),))
        d.text((px + 22, py + 31), '"KEEP BUYING ENRON"', font=fnt('Black', 12), fill=WHITE + (int(250 * a),))
        if prog > 0.30:
            sa = clamp01((prog - 0.30) / 0.35) * a
            d.rounded_rectangle([px + 14, py + 62, px + pw - 14, py + 108], radius=8, fill=(255, 86, 92, int(48 * sa)), outline=CRIMSON + (int(210 * sa),), width=2)
            d.text((px + 22, py + 68), 'EXECUTIVES DID:', font=fb, fill=CRIMSON + (int(245 * sa),))
            d.text((px + 22, py + 84), 'CASHED OUT $1.1B', font=fnt('Black', 12), fill=YELLOW + (int(250 * sa),))

    elif viz_kind == 'stock_crash':
        pw, ph, px, py = 380, 130, vcx - 190, 565
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, a)
        f1 = fnt('Bold', 12)
        f2 = fnt('Black', 17)
        d.text((px + 16, py + 10), 'NYSE: ENE · COLLAPSE', font=f1, fill=ICE + (int(235 * a),))
        vals = [1.0, 0.88, 0.74, 0.58, 0.42, 0.28, 0.15, 0.06, 0.01, 0.003]
        n_pts = max(2, int(len(vals) * ease_out_cubic(prog)))
        pts = []
        for idx in range(n_pts):
            vx = px + 18 + idx * ((pw - 36) / (len(vals) - 1))
            vy = py + 104 - vals[idx] * 58
            pts.append((vx, vy))
        if len(pts) >= 2:
            d.line(pts, fill=CRIMSON + (int(250 * a),), width=3)
            lx, ly = pts[-1]
            d.ellipse([lx - 6, ly - 6, lx + 6, ly + 6], fill=CRIMSON + (int(255 * a),))
            cur_p = 90.75 * vals[n_pts - 1]
            d.text((px + pw - 92, py + 10), f'${cur_p:0.2f}', font=f2, fill=CRIMSON + (int(250 * a),))
    return layer

# ---------------------------------------------------------- word sync ----
def load_words(key):
    path = os.path.join(AUDIO, f'words-{key}.json')
    return json.load(open(path))

def _norm_anchor_token(tok):
    import re
    return re.sub(r"[^a-z0-9']+", '', str(tok).lower()).strip("'")


def find_phrase(words, phrase, occ=0):
    ws = [_norm_anchor_token(t) for t in str(phrase).split()]
    ws = [t for t in ws if t]
    if not ws or not words:
        return None
    norm_words = [_norm_anchor_token(w[2]) for w in words]
    # Try full normalized phrase first, then progressive prefix down to 2 words
    min_len = 1 if len(ws) == 1 else 2
    for span in range(len(ws), min_len - 1, -1):
        target = ws[:span]
        hits = []
        for i in range(len(words) - span + 1):
            if norm_words[i:i + span] == target:
                hits.append(words[i:i + span])
        if len(hits) > occ:
            return hits[occ]
        if hits and occ > 0:
            return hits[-1]
    # Last-resort single distinctive word (>=4 chars)
    for tok in ws:
        if len(tok) >= 4:
            hits = [[words[i]] for i, nw in enumerate(norm_words) if nw == tok]
            if hits:
                return hits[min(occ, len(hits) - 1)]
    return None

def resolve_beats(key, words):
    authored = bool(SCRIPTS[key].get('authored_spec'))
    beats = []
    for b in SCRIPTS[key]['beats']:
        hit = find_phrase(words, b['a'], b.get('occ', 0))
        if not hit:
            if authored:
                print(f'  [shorts] skipping unmatched authored beat anchor in {key}: {b["a"]!r}')
                continue
            raise SystemExit(f'beat anchor not found in words-{key}.json: {b["a"]!r}')
        b2 = dict(b)
        b2['t0'] = hit[0][0]
        b2['t1'] = hit[-1][1]
        b2['wtimes'] = [w[0] for w in hit]
        beats.append(b2)
    beats.sort(key=lambda b: b['t0'])
    for i, b in enumerate(beats):
        natural_end = b['t1'] + b.get('hold', 2.4)
        if i + 1 < len(beats):
            latest_end = beats[i + 1]['t0'] - 0.64
            b['end_t'] = max(b['t0'] + 0.35, min(natural_end, latest_end))
        else:
            b['end_t'] = natural_end
    return beats

def resolve_scenes(key, words, total_dur):
    authored = bool(SCRIPTS[key].get('authored_spec'))
    raw_scenes = SCRIPTS[key]['scenes']
    n_sc = max(1, len(raw_scenes))
    resolved = []
    for idx, sc in enumerate(raw_scenes):
        sc2 = dict(sc)
        if idx == 0 or not sc.get('a'):
            sc2['t0'] = 0.0
        else:
            hit = find_phrase(words, sc['a'], sc.get('occ', 0))
            if not hit:
                if authored:
                    prev_t = resolved[-1]['t0']
                    est_t = max(prev_t + 1.2, (total_dur * idx) / n_sc)
                    print(f'  [shorts] interpolating scene {idx + 1} anchor in {key}: {sc["a"]!r} -> {est_t:.2f}s')
                    sc2['t0'] = min(max(0.5, total_dur - 1.5), est_t)
                else:
                    raise SystemExit(f'scene anchor not found in words-{key}.json: {sc["a"]!r}')
            else:
                sc2['t0'] = max(0.0, hit[0][0] - 0.15)
        resolved.append(sc2)
    for idx in range(1, len(resolved)):
        if resolved[idx]['t0'] <= resolved[idx - 1]['t0']:
            if authored:
                next_bound = (
                    resolved[idx + 1]['t0']
                    if idx + 1 < len(resolved) and resolved[idx + 1]['t0'] > resolved[idx - 1]['t0'] + 1.0
                    else total_dur - 0.8
                )
                resolved[idx]['t0'] = min(
                    max(resolved[idx - 1]['t0'] + 0.8, (resolved[idx - 1]['t0'] + next_bound) / 2.0),
                    max(resolved[idx - 1]['t0'] + 0.4, total_dur - 0.6),
                )
            else:
                raise SystemExit(
                    f"scene order error in {key}: {resolved[idx]['kicker']!r} t0={resolved[idx]['t0']:.2f} "
                    f"<= previous {resolved[idx - 1]['t0']:.2f} — list scenes in spoken order"
                )
    for idx in range(len(resolved)):
        resolved[idx]['t1'] = resolved[idx + 1]['t0'] if idx + 1 < len(resolved) else total_dur
    return resolved

# --------------------------------------------------- speech-synced beats ----
def build_music_plan(key, words, beats):
    authored = bool(SCRIPTS[key].get('authored_spec'))
    hushes, swells = [], []
    for b in beats:
        if b.get('kind') == 'count':
            big = b.get('num', 0) >= 1000 or 'txt' in b
            if big:
                swells.append(b['t0'] + b.get('dur', 1.35))
        elif b.get('kind') in ('quote', 'date'):
            swells.append(b['t0'] + (0.3 if b['kind'] == 'date' else 0.0))
    for cue in SCRIPTS[key].get('sfx_cues', []):
        if 'hush' not in cue:
            continue
        h = dict(cue['hush'])
        hit = find_phrase(words, h['a'], h.get('occ', 0))
        if not hit:
            if authored:
                continue
            raise SystemExit(f"hush anchor not found: {h['a']!r}")
        hushes.append(dict(t=hit[0][0], dur=h.get('dur', 1.2), depth=h.get('depth', 0.85), lead=h.get('lead', 0.5)))
    return hushes, swells

# Hero beats sit cleanly in upper-middle safe frame (y=340..445), leaving center & lower viewport open for real video/photography
SLOT_MAP = {'C': (360, 392), 'TC': (360, 342), 'BC': (360, 442)}
SLOT_CYCLE = ['C', 'TC', 'C', 'BC', 'C']

def _word_times(b, n):
    if n == len(b['wtimes']):
        return list(b['wtimes'])
    if n <= 1:
        return [b['t0']] * n
    span = max(0.25, b['t1'] - b['t0'])
    return [b['t0'] + span * i / (n - 1) for i in range(n)]

def _flash_ring(layer, t, t0, cx, cy):
    dt = t - t0
    if dt < 0 or dt > 0.48:
        return
    e = clamp01(dt / 0.48)
    r = 34 + 74 * ease_out_expo(e)
    a = int(135 * (1.0 - e))
    if a <= 2:
        return
    ring = Image.new('L', (int(r * 2) + 8, int(r * 2) + 8), 0)
    ImageDraw.Draw(ring).ellipse([0, 0, ring.width - 1, ring.height - 1], fill=a)
    ImageDraw.Draw(ring).ellipse([10, 10, ring.width - 11, ring.height - 11], fill=0)
    ring = ring.filter(ImageFilter.GaussianBlur(2))
    col = Image.new('RGBA', ring.size, YELLOW + (255,))
    col.putalpha(ring)
    layer.alpha_composite(col, (int(cx - ring.width / 2), int(cy - ring.height / 2)))

def _beat_envelope(b, t, pre=0.22, fade_out=0.32):
    t0, end_t = b['t0'], b['end_t']
    if t < t0 - pre or t > end_t + fade_out:
        return 0.0, 0.0
    ea = ease_out_expo(clamp01((t - (t0 - pre)) / 0.36))
    out_a = 1.0 if t <= end_t else 1.0 - ease_in_out_sine((t - end_t) / fade_out)
    return ea, out_a

def beat_count(layer, bg_rgb, b, t, cx, cy):
    ea, out_a = _beat_envelope(b, t)
    if ea * out_a <= 0.01:
        return
    t0 = b['t0']
    dur = min(b.get('dur', 1.25), max(0.45, b['end_t'] - t0))
    local = clamp01((t - t0) / dur)
    if 'txt' in b:
        shown = b['txt']
        pop = 0.92 + 0.08 * ease_out_back(clamp01((t - (t0 - 0.1)) / 0.38))
    else:
        val = b.get('num', 0) * ease_out_expo(local)
        shown = f"{b.get('pre', '')}{val:,.{b.get('dec', 0)}f}{b.get('suf', '')}"
        pop = 0.92 + 0.08 * ease_out_back(clamp01((t - (t0 - 0.1)) / 0.35))
    fnum = fnt('Black', 52 if b.get('big', True) else 44)
    fnote = fnt('Bold', 12)
    d = ImageDraw.Draw(layer)
    wnum = d.textlength(shown, font=fnum)
    label = b.get('label', '')
    wlab = tracked_width(d, label, fnote, 1.8) if label else 0
    panel_w = int(min(SAFE_R - SAFE_L - 20, max(wnum + 52, wlab + 52, 240)))
    panel_h = 118 if label else 90
    px = int(cx - panel_w / 2)
    py = int(cy - panel_h / 2 - (1.0 - out_a) * 16)
    paste_frosted(layer, bg_rgb, glass_card(panel_w, panel_h, radius=18), px, py, ea * out_a, radius=18)
    d.rectangle([px + 18, py + 11, px + 18 + int((panel_w - 36) * ease_out_expo(local)), py + 15], fill=YELLOW + (int(240 * ea * out_a),))
    im = Image.new('RGBA', (int(wnum) + 20, 74), (0, 0, 0, 0))
    ImageDraw.Draw(im).text((10, 4), shown, font=fnum, fill=WHITE + (255,))
    if abs(pop - 1.0) > 0.01:
        nw, nh = max(2, int(im.width * pop)), max(2, int(im.height * pop))
        im = im.resize((nw, nh), Image.BICUBIC)
    im.putalpha(im.getchannel('A').point(lambda v: int(v * ea * out_a)))
    layer.alpha_composite(im, (int(cx - im.width / 2), int(py + 16)))
    if label:
        la = clamp01((t - (t0 + 0.15)) / 0.42) * ea * out_a
        if la > 0.02:
            draw_tracked(d, label, fnote, cx - wlab / 2, py + panel_h - 24, ICE + (int(245 * la),), 1.8)
    _flash_ring(layer, t, t0 + dur * 0.85, cx, cy)

def beat_phrase(layer, bg_rgb, b, t, cx, cy, is_prayer=False):
    ea, out_a = _beat_envelope(b, t, pre=0.24)
    if ea * out_a <= 0.01:
        return
    disp = b['words']
    ts = _word_times(b, len(disp))
    max_w = SAFE_R - SAFE_L - 28  # <= 540px
    f = fnt('Black', 24)
    tr = 4.5
    d = ImageDraw.Draw(layer)
    widths = [d.textlength(w, font=f) + tr for w in disp]
    total = sum(widths) - tr
    if total > max_w - 44:
        f = fnt('Black', 19)
        widths = [d.textlength(w, font=f) + tr for w in disp]
        total = sum(widths) - tr
    pw = int(min(max_w, total + 44))
    ph = 72
    px = int(cx - pw / 2)
    py = int(cy - ph / 2 - (1.0 - out_a) * 16)
    card_border = (235, 198, 92, 185) if is_prayer else (148, 198, 255, 165)
    paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14, border_col=card_border), px, py, ea * out_a, radius=14)
    x0 = cx - total / 2.0
    x = x0
    hi = b.get('hi', -1)
    accent_col = (255, 215, 64) if is_prayer else YELLOW
    for i, (w, wt) in enumerate(zip(disp, ts)):
        local = clamp01((t - (wt - 0.18)) / 0.38)
        if local > 0:
            e = ease_out_expo(local)
            a = int(255 * min(1.0, local * 1.9) * out_a)
            col = accent_col if i == hi else WHITE
            yy = py + 18 + (1.0 - e) * 16
            d.text((x, yy), w, font=f, fill=col + (a,))
        x += widths[i]
    prog = clamp01((t - (b['t0'] - 0.08)) / max(0.35, b['t1'] - b['t0'] + 0.25))
    if prog > 0:
        uw = total * ease_out_expo(prog)
        d.rectangle([x0, py + ph - 14, x0 + uw, py + ph - 10], fill=accent_col + (int(235 * ea * out_a),))

def beat_quote(layer, bg_rgb, b, t, cx, cy, is_prayer=False):
    ea, out_a = _beat_envelope(b, t, pre=0.30)
    if ea * out_a <= 0.01:
        return
    disp = b['words']
    ts = _word_times(b, len(disp))
    max_w = SAFE_R - SAFE_L - 20
    fq = fnt('Bold', 18 if len(disp) > 6 else 22)
    fmark = fnt('Black', 60)
    fat = fnt('SemiBold', 11)
    d = ImageDraw.Draw(layer)
    mid = (len(disp) + 1) // 2
    lines = [disp[:mid], disp[mid:]]
    lts = [ts[:mid], ts[mid:]]
    line_w = [sum(d.textlength(w, font=fq) + 6 for w in lw) - 6 for lw in lines if lw]
    pw = int(min(max_w, max(line_w) + 84))
    ph = 130 if len(lines) > 1 and lines[1] else 94
    px = int(cx - pw / 2)
    py = int(cy - ph / 2 - (1.0 - out_a) * 16)
    card_border = (235, 198, 92, 195) if is_prayer else (148, 198, 255, 165)
    paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=18, border_col=card_border), px, py, ea * out_a, radius=18)
    ma = int(245 * ea * out_a)
    accent_col = (255, 215, 64) if is_prayer else YELLOW
    d.text((px + 12, py + 8), '\u201c', font=fnt('Black', 42), fill=accent_col + (ma,))
    for li, (lw, lt) in enumerate(zip(lines, lts)):
        widths = [d.textlength(w, font=fq) + 6 for w in lw]
        total = sum(widths) - 6
        x = max(px + 42, cx - total / 2.0 + 14)
        y = py + 24 + li * 30
        for w, wt in zip(lw, lt):
            local = clamp01((t - (wt - 0.18)) / 0.42)
            if local > 0:
                e = ease_out_expo(local)
                a = int(255 * min(1.0, local * 1.9) * out_a)
                yy = y + (1.0 - e) * 12
                d.text((x, yy), w, font=fq, fill=WHITE + (a,))
            x += d.textlength(w, font=fq) + 6
    if b.get('attrib'):
        la = clamp01((t - (b['t0'] + 0.25)) / 0.48) * ea * out_a
        if la > 0.02:
            aw = tracked_width(d, b['attrib'], fat, 1.6)
            if is_prayer:
                div_w = int(min(pw - 36, aw + 48))
                d.line([(cx - div_w // 2, py + ph - 26), (cx + div_w // 2, py + ph - 26)], fill=(235, 198, 92, int(115 * la)), width=1)
            draw_tracked(d, b['attrib'], fat, cx - aw / 2, py + ph - 21, accent_col + (int(240 * la),), 1.6)

def beat_date(layer, bg_rgb, b, t, cx, cy):
    ea, out_a = _beat_envelope(b, t, pre=0.24)
    if ea * out_a <= 0.01:
        return
    t0 = b['t0']
    fm = fnt('Black', 30)
    fs = fnt('Bold', 12)
    d = ImageDraw.Draw(layer)
    wm = tracked_width(d, b['main'], fm, 2.0)
    ws = tracked_width(d, b.get('sub', ''), fs, 2.2) if b.get('sub') else 0
    pw, ph = int(min(SAFE_R - SAFE_L - 24, max(wm, ws) + 50)), 84
    px = int(cx - pw / 2)
    py = int(cy - ph / 2 - (1.0 - out_a) * 16)
    paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=14), px, py, ea * out_a, radius=14)
    bl = int(13 * ea)
    ba = int(235 * ea * out_a)
    for bx, by, dx, dy in ((px + 6, py + 6, 1, 1), (px + pw - 7, py + 6, -1, 1), (px + 6, py + ph - 7, 1, -1), (px + pw - 7, py + ph - 7, -1, -1)):
        x_a, x_b = sorted([bx, bx + bl * dx])
        y_a, y_b = sorted([by, by + bl * dy])
        d.rectangle([x_a, by, x_b, by + 2], fill=YELLOW + (ba,))
        d.rectangle([bx, y_a, bx + 2, y_b], fill=YELLOW + (ba,))
    kinetic_line(layer, b['main'], fm, cx, py + 13, t, t0 - 0.18, WHITE, 2.0, stagger=0.03, dur=0.42, slide=14, out_a=ea * out_a)
    if b.get('sub'):
        la = clamp01((t - (t0 + 0.18)) / 0.42) * ea * out_a
        if la > 0.02:
            draw_tracked(d, b['sub'], fs, cx - ws / 2, py + 50, ICE + (int(240 * la),), 2.2)

BEAT_KINDS = {'count': beat_count, 'phrase': beat_phrase, 'quote': beat_quote, 'date': beat_date}

def tease_layer(bg_rgb, teases, t):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    tcx = (SAFE_L + RAIL_SAFE_R) // 2
    max_tw = RAIL_SAFE_R - SAFE_L - 8
    for tr in teases:
        t0 = tr['t']
        if t < t0 or t > t0 + 2.8:
            continue
        ea = ease_out_expo(clamp01((t - t0) / 0.5))
        out_a = 1.0 - clamp01((t - (t0 + 2.2)) / 0.5)
        dy = (1 - ea) * -22
        ftag = fnt('Black', 11)
        ftxt = fit_font('Bold', 13, tr['text'], max_tw - 84, 1.2)
        d = ImageDraw.Draw(layer)
        wtag = tracked_width(d, 'AHEAD', ftag, 2.0)
        wtxt = tracked_width(d, tr['text'], ftxt, 1.2)
        pw = int(min(max_tw, wtag + wtxt + 48))
        ph = 34
        px = int(tcx - pw // 2)
        py = int(736 + dy)
        paste_frosted(layer, bg_rgb, glass_card(pw, ph, radius=10, a_top=178, a_bot=152), px, py, ea * out_a, radius=10)
        a = int(255 * out_a)
        d.rounded_rectangle([px + 8, py + 7, px + 18 + wtag, py + 27], radius=5, fill=YELLOW + (int(238 * ea * out_a),))
        d.text((px + 12, py + 9), 'AHEAD', font=ftag, fill=NAVY + (a,))
        draw_tracked(d, tr['text'], ftxt, px + 26 + wtag, py + 9, WHITE + (a,), 1.2)
    return layer

def beats_layer(bg_rgb, beats, t, expire_t, is_prayer=False):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    for i, b in enumerate(beats):
        if b['t0'] > expire_t:
            continue
        slot_key = b.get('slot', SLOT_CYCLE[i % len(SLOT_CYCLE)])
        cx, cy = SLOT_MAP[slot_key]
        kind = b['kind']
        if kind in ('phrase', 'quote'):
            BEAT_KINDS[kind](layer, bg_rgb, b, t, cx, cy, is_prayer=is_prayer)
        else:
            BEAT_KINDS[kind](layer, bg_rgb, b, t, cx, cy)
    return layer

# --------------------------------------------------------- ambient layer ----
DUST = [((i * 149.3) % W, (i * 83.7) % H, 0.15 + (i % 5) * 0.04, 3 + (i % 3) * 2) for i in range(12)]
CELESTIAL_MOTES = [
    (
        int((i * 187.3 + 47) % (W - 30) + 15),
        int((i * 131.9 + 63) % (H - 40) + 20),
        0.14 + (i % 6) * 0.035,
        2 + (i % 4),
        (i * 1.05) % (math.pi * 2),
        (
            (255, 238, 185) if i % 3 == 0 else
            (255, 252, 242) if i % 3 == 1 else
            (205, 235, 255)
        )
    )
    for i in range(32)
]

def ambient_layer(t, is_prayer=False):
    layer = Image.new('RGBA', (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)
    if is_prayer:
        # Volumetric divine light ray sweeping softly across the heavens
        ray_cx = int(W * 0.72 + math.sin(t * 0.45) * 60)
        d.polygon([
            (ray_cx - 140, -40), (ray_cx + 140, -40),
            (ray_cx - 40, int(H * 0.72)), (ray_cx - 240, int(H * 0.72))
        ], fill=(255, 235, 175, int(15 + 6 * math.sin(t * 0.8))))

        # Gentle floating celestial star motes with soft horizontal sinusoidal breathing
        for x0, y0, sp, sz, ph, col in CELESTIAL_MOTES:
            sway = math.sin(t * 0.75 + ph) * 16.0
            x = int((x0 + sway) % W)
            y = int((y0 - t * sp * 28.0) % H)
            alpha = int((42.0 + 32.0 * math.sin(t * 1.6 + ph)) * clamp01(y / float(H * 0.88)))
            if alpha > 4:
                d.ellipse([x, y, x + sz, y + sz], fill=col + (alpha,))
                if sz >= 4:
                    d.ellipse([x - 2, y - 2, x + sz + 2, y + sz + 2], fill=col + (alpha // 3,))
        # Soft ethereal celestial top sheen
        sheen_a = int(18 + 8 * math.sin(t * 0.6))
        d.ellipse([-80, -60, W + 80, 160], fill=(255, 230, 160, sheen_a))
    else:
        for x0, y0, sp, sz in DUST:
            x = int((x0 + t * sp * 22) % W)
            y = int((y0 - t * sp * 30) % H)
            d.ellipse([x, y, x + sz, y + sz], fill=(205, 230, 255, 22))
    return layer

# ------------------------------------------------------------------ scripts ----
SCRIPTS = {
    'short-johnstown': dict(
        title=('THE CANAL THAT BROKE A CITY', 'CONEMAUGH VALLEY · MAY 31, 1889'),
        end=('FOLLOW', 'Full documentaries + Shorts weekly'),
        out='short-johnstown.mp4',
        narration='short-johnstown.mp3',
        stock_queries=[
            'South Fork Dam Lake Conemaugh Pennsylvania reservoir archival',
            'historic Pennsylvania fishing hunting club lake 1880s',
            'dam spillway screens fish reservoir water',
            'heavy rain reservoir flood dam overflow',
            'historic dam failure flood valley Pennsylvania',
            'flood water train wreckage river debris',
            'historic flood rubble stone bridge fire aftermath',
            'Red Cross disaster relief volunteers historic Pennsylvania',
            'historic courtroom negligence civil liability trial',
        ],
        scenes=[
            dict(a='', img='south-fork-dam-lake-conemaugh-johnstown--3.jpg', kicker='MAY 31, 1889', sub='14 MILES ABOVE JOHNSTOWN', cam='push_in', focus=(0.5, 0.42)),
            dict(a='wealthy pittsburgh', img='south-fork-fishing-and-hunting-club-club-3.jpg', kicker='A FISHING CLUB PLAYGROUND', sub='SOUTH FORK CLUB', cam='push_in', focus=(0.5, 0.40)),
            dict(a='they filled the spillway', img='south-fork-dam-lake-conemaugh-johnstown--3.jpg', kicker='THE FATAL MODIFICATIONS', sub='SCREENS · CHOKED SPILLWAY · LOWERED CREST', cam='pan_left', focus=(0.5, 0.45), viz='dam_anatomy'),
            dict(a='six to eight inches', img='south-fork-dam-lake-conemaugh-johnstown--3.jpg', kicker='6–8 INCHES IN 24 HOURS', sub='NOWHERE LEFT TO GO', cam='pull_out', focus=(0.5, 0.42), viz='rain_rising'),
            dict(a='three ten in the often', img='south-fork-dam-lake-conemaugh-johnstown--4.jpg', kicker='3:10 PM · THE DAM FAILS', sub='20M TONS UNLEASHED', cam='push_in', focus=(0.52, 0.45), viz='valley_drop'),
            dict(a='twenty million pounds of water', img='johnstown-train-clean.jpg', kicker='36-FOOT WALL OF WATER', sub='HOMES · TRAINS · 10M LBS DEBRIS', cam='pan_right', focus=(0.52, 0.45), viz='wave_scale'),
            dict(a='the wreckage', img='johnstown-flood-1889-ruins-destruction-h-1.jpg', kicker='62 ACRES BURNED 3 DAYS', sub='THE STONE BRIDGE INFERNO', cam='push_in', focus=(0.48, 0.45), warm=0.18),
            dict(a='the club', img='south-fork-dam-lake-conemaugh-johnstown--1.jpg', kicker='2,209 LIVES LOST', sub='NEVER HELD RESPONSIBLE', cam='pull_out', focus=(0.5, 0.42)),
            dict(a='an act of god', img='south-fork-dam-lake-conemaugh-johnstown--2.jpg', kicker='COURT: "ACT OF GOD"', sub='DAMS FAIL BY DECISIONS', cam='push_in', focus=(0.5, 0.42)),
        ],
        teases=[
            dict(t=10.5, text='THE DAM BREAKS AT 3:10 PM'),
            dict(t=24.0, text='A 36-FOOT WALL OF WATER'),
            dict(t=34.0, text='THE VERDICT THAT NEVER CAME'),
        ],
        sfx_cues=[
            dict(hush=dict(a='twenty million pounds of water', lead=0.55, dur=1.2, depth=0.88)),
            dict(hush=dict(a='an act of god', lead=0.45, dur=1.3, depth=0.88)),
        ],
        beats=[
            dict(a='two thousand dollar', kind='count', num=2000, pre='$', label='BOUGHT FOR — PITTSBURGH BARONS', dur=1.2, slot='C'),
            dict(a='two thousand two hundred', kind='count', num=2209, label='PEOPLE KILLED', dur=1.3, big=True, slot='C'),
            dict(a='private fishing', kind='phrase', words=['PRIVATE', 'FISHING', 'LAKE'], hi=2, slot='TC'),
            dict(a='spillway', kind='phrase', words=['SPILLWAY', 'CHOKED'], hi=0, slot='C'),
            dict(a='drain pipes', kind='phrase', words=['SCREENS', 'ON', 'DRAIN', 'PIPES'], hi=0, slot='C'),
            dict(a='six to eight inches', kind='count', txt='6–8 IN', label='OF RAIN IN 24 HOURS', dur=1.0, slot='C'),
            dict(a='three ten in the often', kind='date', main='3:10 PM', sub='SOUTH FORK DAM FAILS', slot='C'),
            dict(a='twenty million pounds of water', kind='count', num=20, suf='M', label='TONS OF WATER UNLEASHED', dur=1.3, slot='C'),
            dict(a='wall fell to six', kind='count', txt='36 FT', label='WALL OF WATER', dur=1.0, slot='C'),
            dict(a='three days', kind='date', main='3 DAYS', sub='FIRES BURNED AT STONE BRIDGE', slot='C'),
            dict(a='five months', kind='date', main='5 MONTHS', sub='CLARA BARTON & RED CROSS', slot='C'),
            dict(a='an act of god', kind='quote', words=['AN', 'ACT', 'OF', 'GOD'], attrib='— COURT RULING · $0 LIABILITY', slot='C'),
            dict(a='fail by decisions', kind='phrase', words=['FAIL', 'BY', 'DECISIONS'], hi=2, slot='C'),
        ],
        captions=[
            (0, 16, 'In 1889, a $2,000 dam killed 2,209 people.'),
            (17, 24, 'Wealthy Pittsburgh industrialists bought the South Fork Dam'),
            (25, 31, 'just to keep a private fishing lake.'),
            (32, 39, 'They filled the spillway to widen the road,'),
            (40, 53, 'and covered the drain pipes with screens so the game fish could not escape.'),
            (54, 65, 'Then 6 to 8 inches of rain fell in 24 hours.'),
            (66, 77, 'And at 3:10 in the afternoon, the dam gave way.'),
            (78, 89, '20 million tons of water dropped 14 miles in under an hour —'),
            (90, 95, 'a wall 36 feet high.'),
            (96, 101, 'The wreckage burned for 3 days.'),
            (102, 108, 'Clara Barton stayed 5 months.'),
            (109, 114, 'And the club? Never held responsible.'),
            (115, 123, 'For the courts called it an act of God.'),
            (124, 130, 'But dams do not fail by accident.'),
            (131, 134, 'They fail by decisions.'),
        ],
    ),
    'short-enron': dict(
        title=('HOW ENRON DIED', 'HOUSTON, TEXAS · DEC 2, 2001'),
        poster=("WALL STREET'S LIE", '$70B', 'FRAUD', 'GONE IN 24 DAYS'),
        midpoint_poster_window=(23.6, 27.6),
        end=('FOLLOW', 'Money, Explained — new every week'),
        out='short-enron.mp4',
        narration='short-enron.mp3',
        # Live-CI verified documentary video & photography queries (Pexels/Pixabay portrait HD video + Wikimedia/Archive)
        stock_queries=[
            'financial district night city',
            'new york stock exchange trading floor',
            'financial district skyscraper manhattan',
            'newspaper headlines',
            'ledger accounting book',
            'steel mill factory',
            'financial district skyscraper manhattan',
            'bank run',
            'abandoned office room',
            'courtroom judge bench',
        ],
        scenes=[
            dict(a='', img='short-enron-broll-01.jpg', lock_plate=True, kicker='WINTER 2001 · HOUSTON', sub='MOST INNOVATIVE COMPANY UNRAVELS', cam='tilt_up', focus=(0.5, 0.45)),
            dict(a='ninety dollars', img='short-enron-broll-02.jpg', kicker='PEAK: $90.75 / SHARE', sub='NYSE: ENE · AUG 2000', cam='push_in', focus=(0.5, 0.45), viz='stock_boom'),
            dict(a='fortune my busy nostra', img='short-enron-broll-03.jpg', kicker='FORTUNE · 6 YEARS RUNNING', sub='"MOST INNOVATIVE COMPANY"', cam='pull_out', focus=(0.5, 0.45)),
            dict(a='is enron overpriced', img='short-enron-broll-04.jpg', kicker='MAR 2001 · BETHANY McLEAN', sub='"IS ENRON OVERPRICED?"', cam='pan_right', focus=(0.5, 0.48)),
            dict(a='the profits were fiction', img='short-enron-broll-05.jpg', kicker='CFO ANDREW FASTOW', sub='ARCHITECT OF THE ILLUSION', cam='push_in', focus=(0.48, 0.48)),
            dict(a='mom to market accounting', img='short-enron-broll-06.jpg', kicker='MARK-TO-MARKET', sub='10 YRS PROFIT BOOKED DAY ONE', cam='pan_left', focus=(0.5, 0.45), viz='mtm_ledger'),
            dict(a='off the books', img='short-enron-crash-poster.jpg', lock_plate=True, kicker='LJM · RAPTOR · CHEWCO', sub='$30B+ DEBT IN SHELL ENTITIES', cam='push_in', focus=(0.5, 0.45), viz='shell_maze'),
            dict(a='december second', img='short-enron-broll-08.jpg', lock_plate=True, kicker='DEC 2, 2001 · CHAPTER 11', sub='$63.4B RECORD CH. 11 AT FILING', cam='pull_out', focus=(0.5, 0.45), viz='stock_crash'),
            dict(a='twenty thousand employees', img='short-enron-broll-09.jpg', kicker='20,000 JOBS & PENSIONS GONE', sub='85,000 AT ANDERSEN DISSOLVED', cam='pan_right', focus=(0.52, 0.48)),
            dict(a='they called themselves', img='short-enron-broll-10.jpg', kicker='THE RECKONING', sub='FASTOW & SKILLING IMPRISONED', cam='push_in', focus=(0.48, 0.45)),
        ],
        teases=[
            dict(t=6.2, text='ONE QUESTION ENDS IT ALL'),
            dict(t=11.6, text='10 YRS PROFIT BOOKED DAY 1'),
            dict(t=22.0, text='DEC 2 — $63.4B CHAPTER 11'),
        ],
        sfx_cues=[
            dict(hush=dict(a='is enron overpriced', lead=0.50, dur=1.2, depth=0.88)),
            dict(hush=dict(a='december second', lead=0.55, dur=1.3, depth=0.90)),
            dict(hush=dict(a='the company cannot', lead=0.50, dur=1.4, depth=0.85)),
        ],
        beats=[
            dict(a='six years in a row', kind='phrase', words=['6', 'YEARS', 'IN', 'A', 'ROW'], hi=0, slot='C'),
            dict(a='ninety dollars', kind='count', num=90.75, dec=2, pre='$', label='PEAK SHARE PRICE', dur=1.0, slot='C'),
            dict(a='seventy billion dollars', kind='count', num=70, pre='$', suf='B', label='PEAK VALUATION', dur=1.2, slot='C'),
            dict(a='is enron overpriced', kind='quote', hold=3.0, words=['IS', 'ENRON', 'OVERPRICED?'], attrib='— BETHANY McLEAN, FORTUNE', slot='C'),
            dict(a='the profits were fiction', kind='phrase', words=['PROFITS', 'WERE', 'FICTION'], hi=2, slot='C'),
            dict(a='mom to market accounting', kind='phrase', words=['MARK-TO-MARKET'], hi=0, size=26, slot='C'),
            dict(a='off the books partnerships', kind='phrase', words=['OFF-BOOKS', 'PARTNERSHIPS'], hi=0, slot='C'),
            dict(a='december second', kind='date', main='DEC 2, 2001', sub='CHAPTER 11 FILED', slot='C'),
            dict(a='sixty three billion dollars', kind='count', num=63.4, pre='$', suf='B', dec=1, label='IN ASSETS WIPED OUT', dur=1.3, slot='C'),
            dict(a='twenty thousand employees', kind='count', num=20000, label='JOBS & PENSIONS GONE', dur=1.2, slot='C'),
            dict(a='eighty five thousand', kind='count', num=85000, label='AT ANDERSEN DISSOLVED', dur=1.2, slot='C'),
            dict(a='the smartest guys in the room', kind='quote', words=['SMARTEST', 'GUYS', 'IN', 'THE', 'ROOM'], attrib='— ENRON SLOGAN', slot='C'),
            dict(a='it is not making money', kind='quote', words=['IF', 'IT', 'CANNOT', 'EXPLAIN', 'IT,', 'IT\'S', 'NOT', 'MAKING', 'MONEY.'], attrib='— THE LESSON', slot='C'),
        ],
        captions=[
            (0, 11, "Enron was voted America's most innovative company, 6 years in a row."),
            (12, 15, 'Its stock hit $90.'),
            (16, 22, 'The market value passed $70 billion.'),
            (23, 29, 'Then Fortune magazine asked one question:'),
            (30, 32, 'Is Enron overpriced?'),
            (33, 36, 'The profits were fiction'),
            (37, 47, '— projected decades of earnings, booked the day the deal was signed.'),
            (48, 51, 'Mark-to-market accounting,'),
            (52, 57, 'hidden in off-the-books partnerships,'),
            (58, 63, 'run by the chief financial officer.'),
            (64, 73, 'On Dec 2, 2001, Enron filed for bankruptcy.'),
            (74, 79, '$63 billion in assets.'),
            (80, 88, '20,000 employees lost their jobs & pensions.'),
            (89, 96, 'Arthur Andersen — 85,000 people —'),
            (97, 99, 'dissolved overnight.'),
            (100, 108, 'They called themselves the smartest guys in the room.'),
            (109, 117, 'If a company cannot explain how it makes money,'),
            (118, 122, 'it is not making money.'),
            (123, 127, 'Follow for Money, Explained.'),
        ],
    ),
    'short-psalm91': dict(
        title=('THE SECRET PLACE', 'PSALM 91 · NIGHT PRAYER'),
        poster=("PRAYER BEFORE SLEEP", 'PSALM 91', 'PROTECTION', 'DIVINE SHIELD TONIGHT'),
        midpoint_poster_window=None,
        end=('SUBSCRIBE', 'The Secret Place — prayers every day'),
        out='short-psalm91.mp4',
        narration='short-prayer-psalm91.mp3',
        stock_queries=[
            'calm mountain lake sunset water reflection',
            'sun rays breaking clouds mountains',
            'ancient castle mountain starry night',
            'candle burning dark room night prayer',
            'milky way galaxy starry night sky',
            'candle burning dark room night prayer',
            'golden sunrise lake mist morning',
            'calm mountain lake sunset water reflection',
        ],
        scenes=[
            dict(a='', img='short-prayer-scene-01.jpg', kicker='PSALM 91:1', sub='NIGHT PROTECTION PRAYER', cam='tilt_up', focus=(0.5, 0.45)),
            dict(a='he who dwells', img='short-prayer-scene-02.jpg', kicker='HE WHO DWELLS', sub='IN THE SECRET PLACE', cam='push_in', focus=(0.5, 0.45)),
            dict(a='no evil shall', img='short-prayer-scene-05.jpg', kicker='PSALM 91:10', sub='NO EVIL SHALL BEFALL YOU', cam='push_in', focus=(0.5, 0.42)),
            dict(a='heavenly father', img='short-prayer-scene-03.jpg', kicker='PRAYER FOR PEACE', sub='QUIET EVERY ANXIOUS THOUGHT', cam='pan_right', focus=(0.5, 0.48)),
            dict(a='send your angels', img='short-prayer-scene-06.jpg', kicker='ANGELIC PROTECTION', sub='GUARD THIS HOME', cam='pull_out', focus=(0.48, 0.48)),
            dict(a='let your divine peace', img='short-prayer-scene-03.jpg', kicker='DIVINE PEACE', sub='FILL THIS ROOM WALL TO WALL', cam='tilt_up', focus=(0.5, 0.50)),
            dict(a='sleep in peace', img='short-prayer-scene-04.jpg', kicker='REST IN GOD', sub='HE FIGHTS YOUR BATTLES', cam='pan_left', focus=(0.5, 0.45)),
            dict(a='receive this protection', img='short-prayer-scene-01.jpg', kicker='DIVINE SHIELD', sub='TYPE AMEN & SUBSCRIBE', cam='push_in', focus=(0.5, 0.45)),
        ],
        teases=[],
        sfx_cues=[
            dict(hush=dict(a='he who dwells', lead=0.35, dur=1.0, depth=0.85)),
            dict(hush=dict(a='heavenly father', lead=0.35, dur=1.0, depth=0.85)),
            dict(hush=dict(a='sleep in peace', lead=0.35, dur=1.0, depth=0.85)),
        ],
        beats=[
            dict(a='secret place', kind='quote', words=['SECRET', 'PLACE', 'OF', 'THE', 'MOST', 'HIGH'], attrib='— PSALM 91:1', slot='C'),
            dict(a='under the shadow', kind='phrase', words=['UNDER', 'HIS', 'SHADOW'], hi=0, slot='C'),
            dict(a='no evil shall', kind='phrase', words=['NO', 'EVIL', 'SHALL', 'BEFALL', 'YOU'], hi=0, slot='C'),
            dict(a='heavenly father', kind='phrase', words=['QUIET', 'EVERY', 'ANXIOUS', 'THOUGHT'], hi=0, slot='C'),
            dict(a='send your angels', kind='phrase', words=['ANGELS', 'GUARD', 'THIS', 'HOME'], hi=0, slot='C'),
            dict(a='god is fighting', kind='quote', words=['GOD', 'IS', 'FIGHTING', 'YOUR', 'BATTLES'], attrib='— EXODUS 14:14', slot='C'),
            dict(a='type amen', kind='phrase', words=['TYPE', 'AMEN', 'TO', 'RECEIVE'], hi=1, slot='C'),
        ],
        captions=[
            (0, 19, 'Before you close your eyes tonight, take a deep breath, and place your home and family under Psalm 91.'),
            (20, 38, 'He who dwells in the secret place of the Most High shall abide under the shadow of the Almighty.'),
            (39, 51, 'No evil shall befall you, nor shall any plague come near your dwelling.'),
            (52, 58, 'Heavenly Father, quiet every anxious thought tonight.'),
            (59, 69, 'Send your angels to guard this home, wash away every fear,'),
            (70, 81, 'and let your divine peace fill this room from wall to wall.'),
            (82, 92, 'Sleep in peace tonight, knowing that God is fighting your battles.'),
            (93, 107, 'If you receive this protection, type Amen, and subscribe to pray with us every day.'),
        ],
        kinetic_phrases=[
            (0, 19, [
                'BEFORE YOU CLOSE',
                'YOUR EYES TONIGHT',
                'TAKE A DEEP BREATH',
                'AND PLACE YOUR HOME & FAMILY',
                'UNDER PSALM 91',
            ], ['CLOSE', 'EYES', 'TONIGHT', 'BREATH', 'PSALM', '91'], 'DIVINE PROTECTION COVENANT'),
            (20, 38, [
                'HE WHO DWELLS',
                'IN THE SECRET PLACE',
                'OF THE MOST HIGH',
                'SHALL ABIDE UNDER THE SHADOW',
                'OF THE ALMIGHTY',
            ], ['DWELLS', 'SECRET', 'PLACE', 'MOST', 'HIGH', 'SHADOW', 'ALMIGHTY'], 'PSALM 91 : 1'),
            (39, 51, [
                'NO EVIL SHALL BEFALL YOU',
                'NOR SHALL ANY PLAGUE',
                'COME NEAR YOUR DWELLING',
            ], ['NO', 'EVIL', 'BEFALL', 'PLAGUE', 'DWELLING'], 'PSALM 91 : 10'),
            (52, 58, [
                'HEAVENLY FATHER',
                'QUIET EVERY ANXIOUS',
                'THOUGHT TONIGHT',
            ], ['HEAVENLY', 'FATHER', 'QUIET', 'ANXIOUS', 'TONIGHT'], 'PRAYER FOR STILLNESS'),
            (59, 69, [
                'SEND YOUR ANGELS',
                'TO GUARD THIS HOME',
                'WASH AWAY EVERY FEAR',
            ], ['ANGELS', 'GUARD', 'HOME', 'WASH', 'FEAR'], 'ANGELIC PROTECTION'),
            (70, 81, [
                'AND LET YOUR DIVINE PEACE',
                'FILL THIS ROOM',
                'FROM WALL TO WALL',
            ], ['DIVINE', 'PEACE', 'ROOM', 'WALL'], 'DIVINE PEACE'),
            (82, 92, [
                'SLEEP IN PEACE TONIGHT',
                'KNOWING THAT GOD',
                'IS FIGHTING YOUR BATTLES',
            ], ['PEACE', 'GOD', 'FIGHTING', 'BATTLES'], 'EXODUS 14 : 14'),
            (93, 107, [
                'IF YOU RECEIVE THIS PROTECTION',
                'TYPE AMEN AND SUBSCRIBE',
                'TO PRAY WITH US EVERY DAY',
            ], ['PROTECTION', 'TYPE', 'AMEN', 'SUBSCRIBE', 'PRAY'], 'THE SECRET PLACE'),
        ],
    ),
}

# Brain-authored Shorts live as validated JSON specs (content/shorts-scripts/*.json),
# so a new Short no longer needs a code change. Invalid specs are skipped with a
# printed reason rather than breaking every render.
try:
    from pipeline.short_script import load_authored as _load_authored_shorts
    SCRIPTS.update(_load_authored_shorts())
except Exception as _authored_exc:  # pragma: no cover - defensive
    print(f'[shorts] authored specs unavailable: {_authored_exc!r}')


def _asset_fingerprints(asset):
    import hashlib
    from pipeline.assets import _visual_source_id
    ids = {_visual_source_id(asset.origin_url)} - {''}
    try:
        h = hashlib.sha256()
        with open(asset.path, 'rb') as fh:
            for chunk in iter(lambda: fh.read(1024 * 1024), b''):
                h.update(chunk)
        ids.add('sha256:' + h.hexdigest())
    except OSError:
        pass
    return ids


def _acquire_short_asset(query, scene_no, stock_dir, *, exclude_sources=(), selection_seed=''):
    """Clip-first acquisition tailored for full-bleed 9:16 Shorts.

    Prefers real moving video clips across all providers (Pexels, Pixabay,
    Wikimedia Commons, Internet Archive, NASA) and high-res portrait stock photos
    (Pexels/Pixabay); avoids replacing crisp 9:16 documentary plates with tiny or
    white-background flat scan diagrams when a scene has no matching video clip.
    """
    from pipeline import assets as A
    from pipeline.config import CONFIG

    q = query.strip() or 'financial district skyline'
    excluded = set(exclude_sources)
    video_fns = [
        ('Pexels video', lambda: A._pexels(q, True, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
        ('Pixabay video', lambda: A._pixabay(q, True, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
    ]
    photo_fns = [
        ('Pexels photo', lambda: A._pexels(q, False, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
        ('Pixabay photo', lambda: A._pixabay(q, False, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
    ]
    if CONFIG.enable_keyless_sources:
        video_fns += [
            ('Wikimedia video', lambda: A._wikimedia(q, True, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
            ('Internet Archive video', lambda: A._internet_archive(q, True, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
            ('NASA video', lambda: A._nasa(q, True, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
        ]
        photo_fns += [
            ('Wikimedia photo', lambda: A._wikimedia(q, False, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
            ('Openverse photo', lambda: A._openverse(q, False, W, H, exclude_sources=excluded, selection_seed=selection_seed)),
        ]

    for name, fn in video_fns:
        # Keyed providers can skip a rejected hit and try another; keyless
        # providers return only one hit, so repeating their query is pointless.
        for _ in range(3 if name.startswith(('Pexels', 'Pixabay')) else 1):
            try:
                got = fn()
            except Exception as exc:
                print(f'[shorts] {name} errored on scene {scene_no}: {exc!r}', flush=True)
                break
            if not got:
                break
            fingerprints = _asset_fingerprints(got)
            duplicate = bool(fingerprints & excluded)
            too_small = bool(got.width and got.height and min(got.width, got.height) < 540)
            if duplicate or too_small or not _is_vivid_video_clip(got.path):
                print(f'[shorts] skipping repeated or unsuitable clip on scene {scene_no}', flush=True)
                excluded.update(fingerprints)
                continue
            got.query = q
            print(f'[shorts] scene {scene_no}: VIDEO from {got.source} ({got.width}x{got.height})', flush=True)
            return got

    # If keyed stock photo exists, or high-res keyless photograph (>=800px) exists:
    for name, fn in photo_fns:
        try:
            got = fn()
        except Exception as exc:
            print(f'[shorts] {name} errored on scene {scene_no}: {exc!r}', flush=True)
            got = None
        if got and (got.source in ('pexels', 'pixabay') or (got.width >= 900 and got.height >= 700)):
            fps = _asset_fingerprints(got)
            if fps & excluded:
                continue
            # Verify downloaded photo is photographic (not flat white chart/page scan)
            try:
                sample = Image.open(got.path).convert('RGB').resize((64, 64))
                white_frac = sum(1 for r, g, b in sample.getdata() if r > 235 and g > 235 and b > 235) / 4096.0
                if white_frac > 0.35:
                    print(f'[shorts] skipping flat white scan {got.path.name} ({white_frac:.0%} white); keeping full-bleed documentary plate', flush=True)
                    excluded.update(fps)
                    continue
            except Exception:
                continue
            got.query = q
            print(f'[shorts] scene {scene_no}: PHOTO from {got.source} ({got.width}x{got.height})', flush=True)
            return got
    return None

# -------------------------------------------------------------------- main ----
def main(key):
    cfg = SCRIPTS[key]
    out = os.path.join(ROOT, 'social', cfg['out'])
    os.makedirs(os.path.dirname(out), exist_ok=True)
    nar_src = os.path.join(AUDIO, cfg['narration'])
    nar = os.path.join(AUDIO, f'narration-{key}.m4a')
    shutil.copy(nar_src, '/tmp/_short_in.mp3')
    cmd = [FFMPEG, '-y', '-i', '/tmp/_short_in.mp3', '-c:a', 'aac', '-b:a', '160k', nar]
    subprocess.run(cmd, check=True, capture_output=True)
    adur = duration(nar)
    is_prayer = bool(cfg.get('is_prayer')) or (key == 'short-psalm91' or 'psalm' in key or 'prayer' in key)
    total = clip_length(adur, is_prayer=is_prayer)
    n = int(total * FPS)
    words = load_words(key)
    beats = resolve_beats(key, words)
    scenes = resolve_scenes(key, words, total)
    cap_stream = build_caption_stream(key, words)
    kinetic_stream = build_kinetic_stream(key, words, adur=adur)

    if os.environ.get('ENABLE_STOCK_BROLL', '1').strip().lower() not in ('0', 'false', 'no', 'off'):
        try:
            stock_dir = os.path.join(ROOT, 'output', 'short-stock', key)
            os.makedirs(stock_dir, exist_ok=True)
            try:
                used_sources = set(json.loads(os.environ.get('SHORT_RECENT_CLIP_IDS', '[]')))
            except (ValueError, TypeError):
                used_sources = set()
            for si, sc in enumerate(scenes):
                if sc.get('lock_plate'):
                    continue
                queries = cfg.get('stock_queries', [])
                query = queries[si] if si < len(queries) else sc.get('kicker', 'documentary b-roll')
                sc['stock_query'] = query
                asset = _acquire_short_asset(query, si + 1, stock_dir,
                                             exclude_sources=used_sources,
                                             selection_seed=f'{key}:{si}')
                if asset:
                    fingerprints = _asset_fingerprints(asset)
                    used_sources.update(fingerprints)
                    sc['source_fingerprints'] = sorted(fingerprints)
                    sc['media_path'] = str(asset.path)
                    sc['media_kind'] = asset.kind
                    sc['source'] = asset.source
                    sc['source_url'] = asset.origin_url
                    sc['license_note'] = asset.license_note
                    sc['source_size'] = (asset.width, asset.height)
        except Exception as exc:
            print(f'  stock sourcing unavailable; using cleared 9:16 documentary plates: {exc!r}')

    if os.environ.get('SHORT_REQUIRE_VARIED_VIDEO') == '1':
        video_ids = {next((v for v in sc.get('source_fingerprints', []) if v.startswith('sha256:')), '')
                     for sc in scenes if sc.get('media_kind') == 'video'} - {''}
        if len(video_ids) < 2:
            raise RuntimeError('At least two distinct licensed video clips are required; Short remains queued')

    print(f'[{key}] narration={adur:.1f}s total={total:.1f}s ({n}f) scenes={len(scenes)} beats={len(beats)}')
    cuts = [sc['t0'] for sc in scenes]
    hushes, swells = build_music_plan(key, words, beats)
    generate_score(key, total, cuts, [], [], hushes, swell_hits=swells)

    plate_cache = {}
    for sc in scenes:
        source_path = sc.get('media_path') or os.path.join(IMG, sc['img'])
        pkey = (source_path, sc.get('warm', 0.0))
        if sc.get('media_kind') == 'video':
            fallback = os.path.join(IMG, sc['img'])
            if not os.path.exists(fallback):
                # A stock video was found but the scene names a photo that does not
                # exist. This raised SystemExit and killed the whole render, which is
                # how a brain-authored Short failed at 10:48 on 2 November even
                # though the long-form release beside it had succeeded.
                if 'synthetic' not in plate_cache:
                    plate_cache['synthetic'] = synthetic_plate(sc, key)
                sc['fallback_plate'] = plate_cache['synthetic']
                sc['fallback_is_synthetic'] = True
                sc['plate'] = None
                print(f"  scene {sc['t0']:5.1f}-{sc['t1']:5.1f}s | PLATE "
                      f"(video scene, no photo for {sc['img']})")
                continue
            if fallback not in plate_cache:
                plate_cache[fallback] = prep_plate(fallback, sc.get('warm', 0.0))
            sc['fallback_plate'] = plate_cache[fallback]
            sc['plate'] = None
            print(f"  scene {sc['t0']:5.1f}-{sc['t1']:5.1f}s | VIDEO {sc.get('source')} {sc.get('source_size')} | {os.path.basename(source_path)}")
        else:
            if not os.path.exists(source_path):
                if 'synthetic' not in plate_cache:
                    plate_cache['synthetic'] = synthetic_plate(sc, key)
                sc['plate'] = plate_cache['synthetic']
                sc['used_synthetic_plate'] = True
                sc['img'] = sc.get('img') or ''
                print(f"  scene {sc['t0']:5.1f}-{sc['t1']:5.1f}s | PLATE "
                      f"(no photo for {os.path.basename(str(source_path))})")
                continue
            if pkey not in plate_cache:
                plate_cache[pkey] = prep_plate(source_path, sc.get('warm', 0.0))
            sc['plate'] = plate_cache[pkey]
            label = (f"{sc.get('source')} {sc.get('source_size')}" if sc.get('media_path') else sc['img'])
            print(f"  scene {sc['t0']:5.1f}-{sc['t1']:5.1f}s | PHOTO {label}")

    for _line in LICENCE_REPORT(sorted({sc['img'] for sc in scenes if not sc.get('media_path') and sc.get('img') and not sc.get('used_synthetic_plate')})):
        print(_line)

    music = os.path.join(AUDIO, f'music-{key}.wav')
    # Same voice mastering and music ducking as long-form (pipeline/voice_master.py).
    # Anything going wrong there must not cost a Short: fall back to the old mix.
    _legacy_mix = '[2:a]volume=0.58[m];[1:a]aformat=channel_layouts=stereo,volume=1.0[v];[m][v]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95[a]'
    try:
        from pipeline.voice_master import mix_filter as _mix_filter
        _audio_mix = _mix_filter(nar, 'volume=0.58')
    except Exception as _exc:  # noqa: BLE001
        print(f'[voice-master] unavailable ({_exc}); keeping the unmastered mix')
        _audio_mix = _legacy_mix
    proc = subprocess.Popen(
        [
            FFMPEG, '-y',
            '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{W}x{H}', '-r', str(FPS), '-i', '-',
            '-i', nar, '-i', music,
            '-filter_complex', _audio_mix,
            '-map', '0:v', '-map', '[a]',
            '-c:v', 'libx264', '-profile:v', 'high', '-preset', 'fast', '-crf', '20', '-maxrate', '4500k', '-bufsize', '9000k',
            '-pix_fmt', 'yuv420p',
            '-colorspace', 'bt709', '-color_primaries', 'bt709', '-color_trc', 'bt709', '-color_range', 'tv',
            '-c:a', 'aac', '-ar', '48000', '-b:a', '192k',
            '-metadata:s:v:0', 'language=eng', '-metadata:s:a:0', 'language=eng',
            '-movflags', '+faststart',
            out,
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )

    FADE = 0.42
    nscenes = len(scenes)
    expire_t = adur - 0.5
    active_video_scene = -1
    video_proc = None

    for i in range(n):
        t = i / FPS
        k = 0
        for idx, sc in enumerate(scenes):
            if t >= sc['t0']:
                k = idx
            else:
                break
        sc = scenes[k]
        sc_dur = max(0.5, sc['t1'] - sc['t0'])
        pos = t - sc['t0']
        p = clamp01(pos / sc_dur)

        if sc.get('media_kind') == 'video':
            if active_video_scene != k:
                stop_video_plate(video_proc)
                try:
                    video_proc = video_plate_reader(sc['media_path'])
                    active_video_scene = k
                except Exception as exc:
                    video_proc = None
                    active_video_scene = -1
                    print(f'  video decode fallback: {exc!r}')
            source = read_video_plate(video_proc) if video_proc else None
            if source is None:
                source = sc['fallback_plate']
                sc['media_kind'] = 'image'
                if sc.get('fallback_is_synthetic'):
                    sc['used_synthetic_plate'] = True
                else:
                    sc['used_fallback'] = True
                stop_video_plate(video_proc)
                video_proc = None
                active_video_scene = -1
        else:
            stop_video_plate(video_proc)
            video_proc = None
            active_video_scene = -1
            source = sc['plate']

        sc['last_source'] = source
        is_prayer = bool(cfg.get('is_prayer')) or (key == 'short-psalm91' or 'psalm' in key or 'prayer' in key)
        # DOCOGA REELS v2: camera punch-in on scene start (4% zoom-in easing) and accelerate-out
        punch_z = (1.0 + 0.035 * (1.0 - ease_out_cubic(clamp01(pos / 0.45)))) if is_prayer else 1.0
        accel_z = (1.0 + 0.020 * ease_out_cubic(clamp01((pos - (sc_dur - 0.20)) / 0.20))) if (is_prayer and pos > sc_dur - 0.20) else 1.0
        extra_z = 1.0 + 0.015 * (1.0 - ease_out_cubic(clamp01(pos / FADE))) if (k > 0 and pos < FADE) else 1.0
        frame = camera_frame(source, p, sc.get('cam', 'push_in'), sc.get('focus', (0.5, 0.45)), extra_zoom=extra_z * punch_z * accel_z)
        if k > 0 and pos < FADE:
            prev = scenes[k - 1]
            u = pos / FADE
            prev_z = 1.0 + 0.010 * ease_in_out_sine(u)
            prev_plate = prev.get('last_source', prev.get('plate'))
            f_prev = camera_frame(prev_plate, 1.0, prev.get('cam', 'push_in'), prev.get('focus', (0.5, 0.45)), extra_zoom=prev_z)
            frame = optical_flare_transition(f_prev, frame, u, is_prayer=is_prayer)

        # DOCOGA REELS v2: 70ms soft optical flash cut on scene cut
        if is_prayer and k > 0 and pos < 0.07:
            frame = Image.blend(frame, WHITE_IMG, 0.16 * (1.0 - pos / 0.07))

        # DOCOGA REELS v2: Cinematic camera micro-shake on spiritual declarations
        if is_prayer:
            frame = apply_shake(frame, t, PRAYER_IMPACTS)

        ov = Image.new('RGBA', (W, H), (0, 0, 0, 0))
        ov.alpha_composite(ambient_layer(t, is_prayer=is_prayer))
        mp_win = cfg.get('midpoint_poster_window')
        poster_spec = cfg.get('poster')
        in_mid_poster = bool(mp_win and poster_spec and (mp_win[0] <= t <= mp_win[1]))
        in_open_poster = bool(poster_spec and t < 2.8 and not is_prayer)
        if not in_open_poster and not in_mid_poster:
            ov.alpha_composite(viz_layer(frame, sc.get('viz'), pos, sc_dur))
            if not is_prayer:
                ov.alpha_composite(beats_layer(frame, beats, t, expire_t, is_prayer=is_prayer))
                ov.alpha_composite(tease_layer(frame, cfg.get('teases', []), t))
        if t < 2.8 and not is_prayer:
            cold_open_overlay(ov, frame, cfg['title'], t, dur=2.8, poster_spec=poster_spec, is_prayer=is_prayer)
        elif in_mid_poster:
            mw0, mw1 = mp_win
            ma_in = ease_out_expo(clamp01((t - mw0) / 0.28))
            ma_out = 1.0 if t < mw1 - 0.32 else 1.0 - ease_in_out_sine((t - (mw1 - 0.32)) / 0.32)
            poster_lockup_overlay(ov, poster_spec[0], poster_spec[1], poster_spec[2], poster_spec[3], alpha=ma_in * ma_out, is_prayer=is_prayer)
        end_start = (kinetic_stream[-1]['disp_t1'] if (is_prayer and kinetic_stream) else adur - 0.4)
        if not in_open_poster and not in_mid_poster:
            ov.alpha_composite(hud_chapter_layer(frame, sc['kicker'], sc.get('sub', ''), k + 1, nscenes, pos, sc_dur, t / total, is_prayer=is_prayer))
            if is_prayer and kinetic_stream:
                # Keep the last words on screen through the last frame so the
                # loop restarts on the hook, not on a blank or a subscribe card.
                ov.alpha_composite(kinetic_typography_layer(frame, kinetic_stream, t, is_prayer=is_prayer))
            else:
                ov.alpha_composite(caption_ribbon_layer(frame, cap_stream, t, is_prayer=is_prayer))
        frame = Image.alpha_composite(frame.convert('RGBA'), ov).convert('RGB')
        if paints_subscribe_card(is_prayer=is_prayer) and t >= end_start:
            frame = end_card_overlay(frame, cfg['end'], t - end_start, total - end_start, is_prayer=is_prayer)
        proc.stdin.write(frame.tobytes())
        if i % 360 == 0:
            print(f'  frame {i}/{n}', flush=True)

    stop_video_plate(video_proc)
    proc.stdin.close()
    if proc.wait() != 0:
        raise SystemExit('encode failed')

    report = []
    for si, sc in enumerate(scenes):
        if sc.get('used_synthetic_plate'):
            report.append(dict(
                scene=si + 1,
                query=(cfg.get('stock_queries') or [''] * len(scenes))[si],
                media='procedural sacred plate',
                provider='procedural',
                source_url='',
                license='Public Domain / 100% procedural render',
                dimensions=(W, H),
                fallback=False,
                file='',
            ))
        elif sc.get('used_fallback'):
            # A video can fail partway through. Record the actual still as well
            # as the attempted stock source, so both licences are checked.
            report.append(dict(
                scene=si + 1, media='authored photo fallback',
                provider='existing story archive', file=sc['img'],
                license=LICENCE_NOTE(sc['img']), fallback=True,
            ))
            report.append(dict(
                scene=si + 1, media='video', provider=sc.get('source', 'stock'),
                source_url=sc.get('source_url', ''), file=sc['media_path'],
                license=sc.get('license_note'), fallback=False,
                source_fingerprints=sc.get('source_fingerprints', []),
            ))
        else:
            report.append(dict(
                scene=si + 1,
                query=(cfg.get('stock_queries') or [''] * len(scenes))[si],
                media=('authored photo fallback' if not sc.get('media_path') or sc.get('used_fallback') else sc.get('media_kind')),
                provider=sc.get('source', 'existing story archive'),
                source_url=sc.get('source_url', ''),
                license=(sc.get('license_note') if sc.get('media_path') else LICENCE_NOTE(sc.get('img', ''))),
                dimensions=sc.get('source_size', None),
                fallback=(not bool(sc.get('media_path')) or bool(sc.get('used_fallback', False))),
                file=sc.get('media_path', sc.get('img', '')),
                source_fingerprints=sc.get('source_fingerprints', []),
            ))
    report_dir = os.path.join(ROOT, 'output', 'short-stock', key)
    os.makedirs(report_dir, exist_ok=True)
    with open(os.path.join(report_dir, 'scene-sources.json'), 'w', encoding='utf-8') as f:
        json.dump(report, f, indent=2, ensure_ascii=False)
    print('source log', os.path.join(report_dir, 'scene-sources.json'))
    print('done', out, os.path.getsize(out) // 1024, 'KB')

if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else 'short-johnstown'
    if arg not in SCRIPTS:
        raise SystemExit(f'unknown script {arg!r} — choose from {sorted(SCRIPTS)}')
    main(arg)
