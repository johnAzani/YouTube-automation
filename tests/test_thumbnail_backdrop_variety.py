"""Locking tests: thumbnail backdrops must not continually repeat on long-form or Shorts."""
from __future__ import annotations

import hashlib
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest import mock

import yaml
from PIL import Image, ImageDraw

from pipeline import assets as A
from pipeline import prayer_pipeline, run
from pipeline import shorts_poster as sp
from pipeline import thumbnail_ctr as ctr
from pipeline.script_doc import Scene, ScriptDoc, parse_script
from pipeline.thumbnail_studio import MIN_CONTRAST
from scripts import channel_protection as cp
from scripts import sync_published_thumbnails as spt

REPO_ROOT = Path(__file__).resolve().parents[1]


def _make_photo(path: Path, size: tuple[int, int], seed: int, bright: bool = True) -> Path:
    """Create a rich, high-contrast synthetic photo so `_score_backdrop_image` scores it well."""
    w, h = size
    img = Image.new("RGB", (w, h), (18, 28, 52))
    draw = ImageDraw.Draw(img)
    base_r = 160 + (seed * 29) % 85 if bright else 35
    base_g = 135 + (seed * 43) % 95 if bright else 38
    base_b = 95 + (seed * 59) % 120 if bright else 45
    for i in range(0, w, max(8, w // 24)):
        shade = (i + seed * 17) % 90
        draw.rectangle(
            [i, 0, i + max(8, w // 24), h],
            fill=(max(10, base_r - shade), max(10, base_g - shade // 2), max(10, base_b - shade // 3)),
        )
    # Bright focal sun/moon mass on the right side
    cx = int(w * (0.62 + (seed % 4) * 0.06))
    cy = int(h * (0.28 + (seed % 3) * 0.12))
    rad = min(w, h) // 5
    draw.ellipse([cx - rad, cy - rad, cx + rad, cy + rad], fill=(248, 232, 178))
    draw.rectangle([0, int(h * 0.68), w, h], fill=(22, 34, 48))
    path.parent.mkdir(parents=True, exist_ok=True)
    img.save(path, "JPEG", quality=88)
    return path


def _fake_resp(payload: dict, content_type: str = "application/json"):
    return SimpleNamespace(
        json=lambda: payload,
        headers={"content-type": content_type},
    )


class TestStockSourcingPaginationAndExclusion(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_pexels_paginates_when_first_page_is_all_excluded_and_stops_on_repeat_page(self):
        page1 = [
            {
                "id": f"p1_{i}",
                "url": f"https://www.pexels.com/photo/p1-{i}/",
                "width": 1920,
                "height": 1080,
                "src": {"large2x": f"https://img.example/p1_{i}.jpg"},
            }
            for i in range(A._STOCK_PER_PAGE)
        ]
        page2_fresh = [
            {
                "id": "p2_fresh",
                "url": "https://www.pexels.com/photo/p2-fresh/",
                "width": 1920,
                "height": 1080,
                "src": {"large2x": "https://img.example/p2_fresh.jpg"},
            }
        ]
        excluded = {A._visual_source_id(item["url"]) for item in page1}
        seen_pages: list[int] = []

        def fake_get(url, params=None, headers=None):
            p = int((params or {}).get("page", 1))
            seen_pages.append(p)
            return _fake_resp({"photos": page1 if p == 1 else page2_fresh})

        def fake_dl(url, dest):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"x" * 2048)
            return True

        with mock.patch.object(A, "ASSET_CACHE_DIR", self.tmp / "cache"), \
             mock.patch.object(A.CONFIG, "pexels_api_key", "key"), \
             mock.patch.object(A, "_http_get", side_effect=fake_get), \
             mock.patch.object(A, "_download", side_effect=fake_dl):
            got = A._pexels("golden sunrise", False, 1280, 720,
                            exclude_sources=excluded, selection_seed="ch:001")
        self.assertIsNotNone(got)
        self.assertEqual(got.origin_url, "https://www.pexels.com/photo/p2-fresh/")
        self.assertEqual(seen_pages, [1, 2])

        # Server that ignores `page` and echoes page 1 must break after page 2 (not loop endlessly)
        repeat_pages: list[int] = []

        def repeat_get(url, params=None, headers=None):
            repeat_pages.append(int((params or {}).get("page", 1)))
            return _fake_resp({"photos": page1})

        with mock.patch.object(A, "ASSET_CACHE_DIR", self.tmp / "cache2"), \
             mock.patch.object(A.CONFIG, "pexels_api_key", "key"), \
             mock.patch.object(A, "_http_get", side_effect=repeat_get), \
             mock.patch.object(A, "_download", side_effect=fake_dl):
            none_got = A._pexels("golden sunrise", False, 1280, 720, exclude_sources=excluded)
        self.assertIsNone(none_got)
        self.assertEqual(repeat_pages, [1, 2])
        self.assertIn("all excluded", A._PROBE.get("Pexels photo", ""))

    def test_pixabay_paginates_past_excluded_page(self):
        page1 = [
            {
                "id": f"x1_{i}",
                "pageURL": f"https://pixabay.com/photos/x1-{i}/",
                "imageWidth": 1920,
                "imageHeight": 1080,
                "largeImageURL": f"https://img.example/x1_{i}.jpg",
            }
            for i in range(A._STOCK_PER_PAGE)
        ]
        page2 = [
            {
                "id": "x2_new",
                "pageURL": "https://pixabay.com/photos/x2-new/",
                "imageWidth": 1920,
                "imageHeight": 1080,
                "largeImageURL": "https://img.example/x2_new.jpg",
            }
        ]
        excluded = {A._visual_source_id(h["pageURL"]) for h in page1}

        def fake_get(url, params=None):
            p = int((params or {}).get("page", 1))
            return _fake_resp({"hits": page1 if p == 1 else page2})

        def fake_dl(url, dest):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"y" * 2048)
            return True

        with mock.patch.object(A, "ASSET_CACHE_DIR", self.tmp / "cache"), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", "key"), \
             mock.patch.object(A, "_http_get", side_effect=fake_get), \
             mock.patch.object(A, "_download", side_effect=fake_dl):
            got = A._pixabay("quiet valley", False, 1280, 720,
                             exclude_sources=excluded, selection_seed="ch:002")
        self.assertIsNotNone(got)
        self.assertEqual(got.origin_url, "https://pixabay.com/photos/x2-new/")

    def test_keyless_providers_skip_excluded_urls(self):
        def fake_dl(url, dest):
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(b"z" * 2048)
            return True

        ov_items = [
            {"id": "ov1", "url": "https://ov.example/1.jpg", "foreign_landing_url": "https://ov.example/p/1",
             "license": "cc0", "mimetype": "image/jpeg", "width": 1600, "height": 900},
            {"id": "ov2", "url": "https://ov.example/2.jpg", "foreign_landing_url": "https://ov.example/p/2",
             "license": "cc0", "mimetype": "image/jpeg", "width": 1600, "height": 900},
        ]
        wm_pages = {
            "1": {"pageid": 1, "title": "File:A.jpg", "imageinfo": [{
                "url": "https://wm.example/a.jpg", "thumburl": "https://wm.example/a_t.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:A.jpg",
                "mime": "image/jpeg", "width": 1600, "height": 900,
                "extmetadata": {"LicenseShortName": {"value": "CC0"}},
            }]},
            "2": {"pageid": 2, "title": "File:B.jpg", "imageinfo": [{
                "url": "https://wm.example/b.jpg", "thumburl": "https://wm.example/b_t.jpg",
                "descriptionurl": "https://commons.wikimedia.org/wiki/File:B.jpg",
                "mime": "image/jpeg", "width": 1600, "height": 900,
                "extmetadata": {"LicenseShortName": {"value": "CC0"}},
            }]},
        }
        nasa_items = [
            {"href": "https://nasa.example/1", "data": [{"nasa_id": "N1", "width": 1600, "height": 900}],
             "links": [{"render": "image", "href": "https://nasa.example/1.jpg"}]},
            {"href": "https://nasa.example/2", "data": [{"nasa_id": "N2", "width": 1600, "height": 900}],
             "links": [{"render": "image", "href": "https://nasa.example/2.jpg"}]},
        ]
        ia_search = {"response": {"docs": [
            {"identifier": "ia1", "licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/"},
            {"identifier": "ia2", "licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/"},
        ]}}
        ia_meta = {
            "metadata": {"licenseurl": "https://creativecommons.org/publicdomain/zero/1.0/"},
            "files": [{"name": "still.jpg", "format": "JPEG", "size": 5000, "width": 1600, "height": 900}],
        }

        with mock.patch.object(A, "ASSET_CACHE_DIR", self.tmp / "kcache"), \
             mock.patch.object(A, "_download", side_effect=fake_dl):
            with mock.patch.object(A, "_http_get", return_value=_fake_resp({"results": ov_items})):
                got = A._openverse("stars", False, 1280, 720,
                                   exclude_sources={A._visual_source_id("https://ov.example/p/1")},
                                   selection_seed="seed-ov")
                self.assertEqual(got.origin_url, "https://ov.example/p/2")

            with mock.patch.object(A, "_http_get", return_value=_fake_resp({"query": {"pages": wm_pages}})):
                got = A._wikimedia("stars", False, 1280, 720,
                                   exclude_sources={A._visual_source_id("https://commons.wikimedia.org/wiki/File:A.jpg")},
                                   selection_seed="seed-wm")
                self.assertEqual(got.origin_url, "https://commons.wikimedia.org/wiki/File:B.jpg")

            with mock.patch.object(A, "_http_get", return_value=_fake_resp({"collection": {"items": nasa_items}})):
                got = A._nasa("stars", False, 1280, 720,
                              exclude_sources={A._visual_source_id("https://nasa.example/1")},
                              selection_seed="seed-nasa")
                self.assertEqual(got.origin_url, "https://nasa.example/2")

            def fake_ia(url, params=None):
                return _fake_resp(ia_search if "advancedsearch" in url else ia_meta)

            with mock.patch.object(A, "_http_get", side_effect=fake_ia):
                got = A._internet_archive(
                    "stars", False, 1280, 720,
                    exclude_sources={A._visual_source_id("https://archive.org/details/ia1")},
                    selection_seed="seed-ia",
                )
                self.assertEqual(got.origin_url, "https://archive.org/details/ia2")

    def test_fetch_scene_assets_handles_4arg_mocks_and_prefers_fresh_provider(self):
        p_old = self.tmp / "old.jpg"
        p_new = self.tmp / "new.jpg"
        p_old.write_bytes(b"old-bytes" * 300)
        p_new.write_bytes(b"new-bytes" * 300)
        a_old = A.Asset(p_old, "pexels", "https://pexels.com/old", "ok", "image", "q", 1280, 720)
        a_new = A.Asset(p_new, "pixabay", "https://pixabay.com/new", "ok", "image", "q", 1280, 720)
        excluded = A.asset_fingerprints(a_old)

        with mock.patch.object(A, "_pexels", lambda q, v, w, h: a_old if not v else None), \
             mock.patch.object(A, "_pixabay", lambda q, v, w, h: a_new if not v else None), \
             mock.patch.object(A.CONFIG, "enable_keyless_sources", False):
            got = A.fetch_scene_assets(
                "dawn sky", 1, self.tmp / "out", count=1,
                exclude_sources=excluded, selection_seed="ch:001",
            )
        self.assertEqual(len(got), 1)
        self.assertEqual(got[0].origin_url, "https://pixabay.com/new")

        # When ONLY the excluded hit exists across all providers, repeat fallback avoids crashing render
        with mock.patch.object(A, "_pexels", lambda q, v, w, h: a_old if not v else None), \
             mock.patch.object(A, "_pixabay", lambda q, v, w, h: None), \
             mock.patch.object(A.CONFIG, "enable_keyless_sources", False):
            got_fb = A.fetch_scene_assets(
                "dawn sky", 2, self.tmp / "out", count=1,
                exclude_sources=excluded, selection_seed="ch:002",
            )
        self.assertEqual(len(got_fb), 1)
        self.assertEqual(got_fb[0].origin_url, "https://pexels.com/old")

    def test_fetch_thumbnail_backdrop_zero_network_without_keys_and_strict_no_repeat(self):
        with mock.patch.object(A.CONFIG, "pexels_api_key", ""), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", ""), \
             mock.patch.object(A, "_http_get", side_effect=AssertionError("must not hit network")):
            self.assertIsNone(
                A.fetch_thumbnail_backdrop(
                    ["golden dawn"], self.tmp / "out",
                    target_width=1280, target_height=720,
                )
            )

        white_img = self.tmp / "white.jpg"
        Image.new("RGB", (1280, 720), (252, 252, 252)).save(white_img, "JPEG")
        good_img = _make_photo(self.tmp / "good.jpg", (1280, 720), seed=3)
        a_white = A.Asset(white_img, "pexels", "https://pexels.com/white", "ok", "image", "q", 1280, 720)
        a_good = A.Asset(good_img, "pixabay", "https://pixabay.com/good", "ok", "image", "q", 1280, 720)

        with mock.patch.object(A.CONFIG, "pexels_api_key", "k1"), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", "k2"), \
             mock.patch.object(A, "_pexels", return_value=a_white), \
             mock.patch.object(A, "_pixabay", return_value=a_good):
            picked = A.fetch_thumbnail_backdrop(
                ["mountain mist"], self.tmp / "thumb_out",
                target_width=1280, target_height=720,
                selection_seed="prayer2:0100",
            )
        self.assertIsNotNone(picked)
        self.assertEqual(picked.origin_url, "https://pixabay.com/good")

        # Strict: once `a_good` is excluded, returns None (never repeats!)
        with mock.patch.object(A.CONFIG, "pexels_api_key", "k1"), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", "k2"), \
             mock.patch.object(A, "_pexels", return_value=None), \
             mock.patch.object(A, "_pixabay", return_value=a_good):
            again = A.fetch_thumbnail_backdrop(
                ["mountain mist"], self.tmp / "thumb_out",
                target_width=1280, target_height=720,
                exclude_sources=A.asset_fingerprints(a_good),
                selection_seed="prayer2:0101",
            )
        self.assertIsNone(again)


class TestLongformBackdropRotation(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_lru_curated_rotation_zero_adjacent_repeats_and_full_pool_cycle(self):
        for ch, pool_size, forbid_night in (
            ("secret-place", len(ctr._ALL_CURATED_PLATES), False),
            ("prayer2", len(ctr._DAYLIGHT_CURATED_PLATES), True),
            ("prayer3", len(ctr._DAYLIGHT_CURATED_PLATES), True),
        ):
            recent: list[str] = []
            picked_names: list[str] = []
            for i in range(28):
                plate = ctr.curated_backdrop_for(f"{1000 + i:04d}", channel_id=ch, exclude=recent)
                self.assertIsNotNone(plate)
                if forbid_night:
                    self.assertNotEqual(plate.name, "long-prayer-scene-04.jpg")
                picked_names.append(plate.name)
                recent.insert(0, f"plate:{plate.name}")
            # First `pool_size` videos must use EVERY distinct plate once!
            self.assertEqual(len(set(picked_names[:pool_size])), pool_size, f"{ch}: {picked_names[:pool_size]}")
            # Zero adjacent repeats across all 28 consecutive releases!
            for a, b in zip(picked_names, picked_names[1:]):
                self.assertNotEqual(a, b, f"{ch} repeated adjacent plate {a}")

    def test_curated_backdrop_respects_exclude_even_on_pinned_keys_and_differs_across_channels(self):
        pinned = ctr.CURATED_SANCTUARY_PLATES["0008"]
        rotated = ctr.curated_backdrop_for("0008", channel_id="secret-place", exclude=[f"photo:{pinned}"])
        self.assertIsNotNone(rotated)
        self.assertNotEqual(rotated.name, pinned)

        across = {
            ctr.curated_backdrop_for("0999", channel_id=ch).name
            for ch in ("secret-place", "prayer2", "prayer3", "prayer4", "prayer5",
                       "prayer6", "prayer7", "prayer8", "prayer9", "prayer10")
        }
        self.assertGreaterEqual(len(across), 4, f"channels collapsed onto too few plates: {across}")

    def test_pick_backdrop_choice_prefers_fresh_and_spreads_across_strong_assets(self):
        photos = [_make_photo(self.tmp / f"s{i}.jpg", (1280, 720), seed=i + 1) for i in range(4)]
        first = ctr.pick_backdrop_choice(photos, doc_key="prayer2:0001")
        self.assertIsNotNone(first)
        self.assertTrue(first.is_fresh)

        # Excluding the first photo forces a different fresh photo immediately
        second = ctr.pick_backdrop_choice(photos, exclude=[first.label], doc_key="prayer2:0001")
        self.assertIsNotNone(second)
        self.assertTrue(second.is_fresh)
        self.assertNotEqual(second.source_path, first.source_path)

        # Across 16 doc_keys with identical strong photos, `doc_key` spreads across multiple photos
        distinct = {
            ctr.pick_backdrop_choice(photos, doc_key=f"prayer2:{i:04d}").source_path.name
            for i in range(16)
        }
        self.assertGreaterEqual(len(distinct), 3, f"expected spread across strong photos, got {distinct}")

        # Excluding all 4 ordered most-recent-first returns the least-recently-used (`photos[3]`)
        ordered_exclude = [f"photo:{p.name}" for p in photos]
        lru = ctr.pick_backdrop_choice(photos, exclude=ordered_exclude, doc_key="prayer2:0099")
        self.assertIsNotNone(lru)
        self.assertFalse(lru.is_fresh)
        self.assertEqual(lru.source_path.name, photos[-1].name)

    def test_mark_job_uploaded_stamps_backdrop_only_on_ok_and_clears_on_recovery(self):
        qdir = self.tmp / "queue"
        pdir = self.tmp / "published"
        qdir.mkdir()
        pdir.mkdir()

        def _make_job(name: str, extra: str = "") -> Path:
            p = qdir / name
            p.write_text(
                "---\n"
                'id: "0999"\n'
                "slug: test-prayer\n"
                'title: "Test Prayer"\n'
                "status: approved\n"
                "format: longform\n"
                "niche: prayer\n"
                "channel: prayer2\n"
                f"{extra}"
                "---\nBody.\n",
                encoding="utf-8",
            )
            return p

        with mock.patch.object(run, "PUBLISHED_DIR", pdir):
            j_ok = _make_job("0999-ok.md")
            dest_ok = run._mark_job_uploaded(
                j_ok, parse_script(j_ok), "vidOK123456", "ok",
                thumbnail_backdrop="video:pexels_123.mp4",
                thumbnail_backdrop_id="url:" + "a" * 64,
                extra_fields={"longform_visual_fingerprints": ["url:" + "a" * 64]},
            )
            m_ok = parse_script(dest_ok).meta
            self.assertEqual(m_ok.get("thumbnail_backdrop"), "video:pexels_123.mp4")
            self.assertEqual(m_ok.get("thumbnail_backdrop_id"), "url:" + "a" * 64)
            self.assertEqual(m_ok.get("longform_visual_fingerprints"), ["url:" + "a" * 64])

            j_fail = _make_job("0999-fail.md")
            dest_fail = run._mark_job_uploaded(
                j_fail, parse_script(j_fail), "vidFL123456", "HttpError 403",
                thumbnail_backdrop="video:pexels_123.mp4",
                thumbnail_backdrop_id="url:" + "a" * 64,
            )
            m_fail = parse_script(dest_fail).meta
            self.assertIsNone(m_fail.get("thumbnail_backdrop"))
            self.assertIsNone(m_fail.get("thumbnail_backdrop_id"))
            self.assertTrue(m_fail.get("thumbnail_pending"))

            j_rec = _make_job(
                "0999-rec.md",
                extra='thumbnail_backdrop: "plate:stale.jpg"\nthumbnail_backdrop_id: "plate:stale.jpg"\n',
            )
            dest_rec = run._mark_job_uploaded(
                j_rec, parse_script(j_rec), "vidRC123456", "ok",
                recovered_video={
                    "video_id": "vidRC123456",
                    "privacy_status": "public",
                    "upload_status": "processed",
                    "published_at": "2026-12-01T10:00:00Z",
                },
                thumbnail_backdrop="plate:should-not-stamp.jpg",
            )
            m_rec = parse_script(dest_rec).meta
            self.assertIsNone(m_rec.get("thumbnail_backdrop"))
            self.assertIsNone(m_rec.get("thumbnail_backdrop_id"))

    def test_resolve_longform_backdrop_rotates_away_from_repeated_scene_assets(self):
        same_scene = _make_photo(self.tmp / "same_scene.jpg", (1280, 720), seed=5)
        recent_labels: list[str] = []
        recent_ids: list[str] = []
        chosen_labels: list[str] = []
        with mock.patch.object(A.CONFIG, "pexels_api_key", ""), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", ""):
            for i in range(12):
                doc = ScriptDoc(
                    self.tmp / f"0{i:03d}.md",
                    {"id": f"0{i:03d}", "slug": f"s-{i}", "channel": "prayer4", "niche": "prayer"},
                    [Scene(1, "One", "text", asset_query="golden sunrise")],
                )
                _p, lbl, bid = prayer_pipeline._resolve_longform_backdrop(
                    doc, [same_scene], self.tmp / f"out_{i}",
                    recent_labels=list(recent_labels),
                    recent_ids=list(recent_ids),
                )
                self.assertTrue(lbl)
                chosen_labels.append(lbl)
                recent_labels.insert(0, lbl)
                if bid:
                    recent_ids.insert(0, bid)
        # Video 0 uses the fresh scene photo; videos 1..6 rotate through all 6 daylight plates without repeating!
        self.assertEqual(chosen_labels[0], "photo:same_scene.jpg")
        for a, b in zip(chosen_labels, chosen_labels[1:]):
            self.assertNotEqual(a, b, f"adjacent long-form backdrop repeat: {chosen_labels}")


class TestShortsBackdropRotation(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)

    def tearDown(self):
        self._tmp.cleanup()

    def test_all_curated_short_plates_exist_are_cleared_and_retire_legacy_default(self):
        self.assertEqual(len(sp.CURATED_SHORT_PLATES), 6)
        self.assertNotIn(sp.DEFAULT_PLATE, sp.CURATED_SHORT_PLATES)
        self.assertTrue((sp.PLATE_DIR / sp.DEFAULT_PLATE).is_file())
        ledger = yaml.safe_load((REPO_ROOT / "image-search" / "LICENSES.yml").read_text(encoding="utf-8"))
        entries = ledger.get("files") if isinstance(ledger, dict) else ledger
        if isinstance(entries, dict):
            by_name = entries
        else:
            by_name = {Path(str(row.get("file") or row.get("path") or "")).name: row for row in (entries or []) if isinstance(row, dict)}
        for name in sp.CURATED_SHORT_PLATES:
            self.assertTrue((sp.PLATE_DIR / name).is_file(), f"missing {name}")
            if by_name:
                self.assertEqual(by_name.get(name, {}).get("status"), "cleared", f"{name} not cleared")

    def test_short_curated_rotation_zero_adjacent_repeats_and_full_cycle(self):
        recent: list[str] = []
        picked: list[str] = []
        for i in range(24):
            p = sp.curated_short_plate_for(f"short-key-{i}", channel_id="prayer5", exclude=recent)
            self.assertIsNotNone(p)
            self.assertNotEqual(p.name, sp.DEFAULT_PLATE)
            picked.append(p.name)
            recent.insert(0, p.name)
        self.assertEqual(len(set(picked[:6])), 6)
        for a, b in zip(picked, picked[1:]):
            self.assertNotEqual(a, b, f"adjacent Short plate repeat: {a}")

    def test_render_shorts_poster_supports_external_photo_and_preserves_default_without_doc_key(self):
        ext = _make_photo(self.tmp / "portrait_stock.jpg", (1080, 1920), seed=9)
        r_ext = sp.render_shorts_poster(
            self.tmp / "p_ext.jpg",
            lines=("THE LORD IS", "MY SHEPHERD", "PSALM 23:1", "THE SECRET PLACE"),
            channel_id="prayer2",
            plate=ext,
            plate_label="photo:portrait_stock.jpg",
            backdrop_id="url:" + "b" * 64,
        )
        self.assertEqual(r_ext.plate, "photo:portrait_stock.jpg")
        self.assertEqual(r_ext.backdrop_id, "url:" + "b" * 64)
        self.assertGreaterEqual(r_ext.contrast, MIN_CONTRAST)
        self.assertTrue(r_ext.safe_zone_ok)

        # No plate & no doc_key preserves legacy DEFAULT_PLATE contract
        r_def = sp.render_shorts_poster(
            self.tmp / "p_def.jpg",
            lines=("BE STILL", "AND KNOW", "PSALM 46:10", ""),
            channel_id="secret-place",
        )
        self.assertEqual(r_def.plate, sp.DEFAULT_PLATE)

        # Synthetic display labels never resolve as local filenames
        self.assertIsNone(sp._plate_image("video:pexels_123.mp4"))
        self.assertIsNone(sp._plate_image("photo:pexels_456.jpg"))

    def test_pick_short_backdrop_ignores_fallback_rows_and_excludes_recent(self):
        fb = _make_photo(self.tmp / "fallback.jpg", (1080, 1920), seed=1)
        c1 = _make_photo(self.tmp / "clip1.jpg", (1080, 1920), seed=2)
        c2 = _make_photo(self.tmp / "clip2.jpg", (1080, 1920), seed=3)
        fp1 = "url:" + hashlib.sha256(b"https://pexels.com/1").hexdigest()
        fp2 = "url:" + hashlib.sha256(b"https://pexels.com/2").hexdigest()
        rows = [
            {"scene": 1, "media": "image", "fallback": True, "file": str(fb)},
            {"scene": 2, "media": "image", "fallback": False, "file": str(c1), "source_fingerprints": [fp1]},
            {"scene": 3, "media": "image", "fallback": False, "file": str(c2), "source_fingerprints": [fp2]},
        ]
        choice = sp.pick_short_backdrop(rows, exclude=[fp1], doc_key="secret-place:short-a")
        self.assertIsNotNone(choice)
        self.assertTrue(choice.is_fresh)
        self.assertEqual(choice.source_path, c2)
        self.assertEqual(choice.backdrop_id, fp2)

    def test_short_release_wires_backdrop_rotation_and_receipt_id(self):
        src = (REPO_ROOT / "pipeline" / "short_release.py").read_text(encoding="utf-8")
        for token in (
            "recent_short_backdrops",
            "pick_short_backdrop",
            "curated_short_plate_for",
            "fetch_thumbnail_backdrop",
            "thumbnail_backdrop_id",
        ):
            self.assertIn(token, src)


class TestSyncWorkflowsAndChannelProtection(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.tmp = Path(self._tmp.name)
        self.pub = self.tmp / "published"
        self.out = self.tmp / "out"
        self.pub.mkdir()

    def tearDown(self):
        self._tmp.cleanup()

    def _write_receipt(self, name: str, meta: dict) -> Path:
        p = self.pub / name
        lines = []
        for k, v in meta.items():
            lines.append(f"{k}: {json.dumps(v)}")
        p.write_text("---\n" + "\n".join(lines) + "\n---\nBody.\n", encoding="utf-8")
        return p

    def test_sync_assigns_distinct_backdrops_for_longform_and_shorts_and_blocks_traversal(self):
        for i in range(6):
            self._write_receipt(
                f"010{i}-prayer-{i}.md",
                {
                    "id": f"010{i}",
                    "slug": f"prayer-{i}",
                    "title": f"Psalm {i + 1} | Morning Prayer",
                    "thumb_text": f"PEACE TODAY {i + 1}",
                    "format": "longform",
                    "niche": "faith-prayer",
                    "channel": "prayer2",
                    "privacy": "public",
                    "status": "published",
                    "youtube_video_id": f"LFVID00000{i}",
                    "published_at": f"2026-12-01T0{i}:00:00Z",
                    "thumbnail_pending": True,
                },
            )
            self._write_receipt(
                f"short-010{i}-short-{i}.md",
                {
                    "id": f"short-010{i}",
                    "slug": f"short-{i}",
                    "title": f"Psalm {i + 1} prayer #Shorts",
                    "format": "short",
                    "niche": "faith-prayer",
                    "channel": "prayer2",
                    "status": "published",
                    "youtube_video_id": f"SHVID00000{i}",
                    "published_at": f"2026-12-01T0{i}:30:00Z",
                    "thumbnail_pending": True,
                    "thumbnail_poster": [f"TRUST GOD {i + 1}", "THIS MORNING", f"PSALM {i + 1}", "THE MORNING ALTAR"],
                    "thumbnail_kicker": "BEGIN YOUR DAY IN PRAYER",
                    # Mix legacy hardcoded default and a malicious traversal string
                    "thumbnail_plate": "../../etc/passwd" if i == 0 else sp.DEFAULT_PLATE,
                },
            )

        fake_yt = mock.MagicMock()
        fake_yt.videos.return_value.list.return_value.execute.return_value = {
            "items": [
                {
                    "id": f"LFVID00000{i}",
                    "snippet": {"title": f"t{i}", "description": "d", "categoryId": "22"},
                    "status": {"privacyStatus": "public", "uploadStatus": "processed"},
                    "contentDetails": {"duration": "PT8M0S"},
                }
                for i in range(6)
            ]
        }

        with mock.patch.object(A.CONFIG, "pexels_api_key", ""), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", ""), \
             mock.patch.object(spt, "apply_shorts_thumbnail", return_value="ok"):
            rows = spt.sync_published_thumbnails(
                published_dir=self.pub,
                out_root=self.out,
                youtube_client=fake_yt,
                thumb_setter=lambda vid, p: "ok",
                channel="prayer2",
                limit=6,
            )

        lf_rows = [r for r in rows if r.get("format") != "short"]
        sh_rows = [r for r in rows if r.get("format") == "short"]
        self.assertEqual(len(lf_rows), 6)
        self.assertEqual(len(sh_rows), 6)

        lf_backdrops = [r["backdrop"] for r in lf_rows]
        sh_plates = [r["poster"]["plate"] for r in sh_rows]
        self.assertEqual(len(set(lf_backdrops)), 6, f"long-form repeats in batch: {lf_backdrops}")
        self.assertEqual(len(set(sh_plates)), 6, f"short repeats in batch: {sh_plates}")
        self.assertNotIn(sp.DEFAULT_PLATE, sh_plates)
        self.assertNotIn("../../etc/passwd", sh_plates)

        # Receipts were stamped with backdrop provenance
        lf_meta = parse_script(self.pub / "0100-prayer-0.md").meta
        self.assertEqual(lf_meta.get("thumbnail_backdrop"), lf_backdrops[0])
        self.assertTrue(str(lf_meta.get("thumbnail_backdrop_id") or "").startswith("plate:"))
        sh_meta = parse_script(self.pub / "short-0100-short-0.md").meta
        self.assertEqual(sh_meta.get("thumbnail_plate"), sh_plates[0])
        self.assertTrue(str(sh_meta.get("thumbnail_backdrop_id") or "").startswith("plate:"))

        # channel_protection counts 0 adjacent repeats across both long-form & Shorts!
        lf_stats = cp.backdrop_plates(published_dir=self.pub)
        sh_stats = cp.short_backdrop_plates(published_dir=self.pub)
        self.assertEqual(lf_stats["stamped_videos"], 6)
        self.assertEqual(lf_stats["adjacent_repeats"], 0)
        self.assertEqual(sh_stats["shorts"], 6)
        self.assertEqual(sh_stats["legacy_default_count"], 0)
        self.assertEqual(sh_stats["adjacent_repeats"], 0)
        report_md = cp.render(
            [],
            {"plates": lf_stats, "short_plates": sh_stats},
        )
        self.assertIn("#### Thumbnail backdrops", report_md)
        self.assertIn("#### Short poster backdrops", report_md)

        # --force rotates AWAY from the receipt's previous backdrop
        prev_lf = lf_meta["thumbnail_backdrop"]
        prev_sh = sh_meta["thumbnail_plate"]
        with mock.patch.object(A.CONFIG, "pexels_api_key", ""), \
             mock.patch.object(A.CONFIG, "pixabay_api_key", ""), \
             mock.patch.object(spt, "apply_shorts_thumbnail", return_value="ok"):
            forced = spt.sync_published_thumbnails(
                published_dir=self.pub,
                out_root=self.out / "forced",
                youtube_client=fake_yt,
                thumb_setter=lambda vid, p: "ok",
                channel="prayer2",
                force=True,
                limit=1,
            )
        forced_lf = [r for r in forced if r.get("format") != "short"][0]
        forced_sh = [r for r in forced if r.get("format") == "short"][0]
        self.assertNotEqual(forced_lf["backdrop"], prev_lf)
        self.assertNotEqual(forced_sh["poster"]["plate"], prev_sh)

    def test_workflows_wire_stock_api_keys_for_thumbnail_sync(self):
        monitor = (REPO_ROOT / ".github" / "workflows" / "monitor.yml").read_text(encoding="utf-8")
        set_thumb = (REPO_ROOT / ".github" / "workflows" / "set-thumbnail.yml").read_text(encoding="utf-8")
        for label, text in (("monitor.yml", monitor), ("set-thumbnail.yml", set_thumb)):
            self.assertIn("PEXELS_API_KEY", text, label)
            self.assertIn("PIXABAY_API_KEY", text, label)
        self.assertIn("fetch_thumbnail_backdrop", set_thumb)
        self.assertIn("recent_longform_backdrops", set_thumb)


if __name__ == "__main__":
    unittest.main()
