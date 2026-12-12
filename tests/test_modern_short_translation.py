"""Shorts must carry and verify their declared scripture edition."""
import json

import pytest

from pipeline import short_release, short_script
from pipeline.scripture_text import passage


def test_short_prompt_can_request_modern_words_without_silent_fallback():
    prompt = short_script.build_prompt("Psalm 23:1", channel_id="prayer2", avoid_openings=[],
                                      scripture_translation="webp")
    assert "World English Bible" in prompt
    assert "I shall lack nothing" in prompt
    assert "I shall not want" not in prompt
    with pytest.raises(short_script.ShortSpecError, match="unavailable"):
        short_script.build_prompt("Acts 8:37", channel_id="prayer2", avoid_openings=[],
                                  scripture_translation="webp")


def test_archaic_language_screen_is_a_narrow_guard_not_a_relatability_score():
    from pipeline.prayer_pacing import archaic_prayer_words
    assert archaic_prayer_words("Lord, thou knowest my heart; thy love remains.") == ["thou", "thy"]
    assert archaic_prayer_words("Lord, you know my heart and your love remains.") == []


def test_short_edition_verification_uses_declared_spec_not_manifest(tmp_path, monkeypatch):
    monkeypatch.setattr(short_script, "SPEC_DIR", tmp_path)
    path = tmp_path / "short-example.json"
    modern = passage("Psalm 23:1", translation="webp")[0].text
    legacy = passage("Psalm 23:1")[0].text

    def write(text, translation=None):
        spec = {"scripture": "Psalm 23:1", "captions": [[0, 3, text]]}
        if translation is not None:
            spec["scripture_translation"] = translation
        path.write_text(json.dumps(spec), encoding="utf-8")

    write(modern, "webp")
    assert short_release.scripture_status("short-example") == "verified"
    assert short_release.scripture_status("short-example", {"scripture_translation": "kjv"}) == "unverified"
    write(legacy, "webp")
    assert short_release.scripture_status("short-example") == "unverified"
    write(legacy)
    assert short_release.scripture_status("short-example") == "verified"
    write(modern, "not-an-edition")
    assert short_release.scripture_status("short-example") == "unverified"
