"""The new text is opt-in until all release paths are safely migrated."""
import gzip
import hashlib

import pytest

from pipeline import scripture_text as scripture


def test_pinned_source_and_samples():
    data = gzip.decompress(scripture.WEBP_PATH.read_bytes())
    assert hashlib.sha256(data).hexdigest() == "4c0be97a87d3213bb6b0d1e61f5bcc2cea413a99d577839eec50a655eb946525"
    bible = scripture._webp_bible()
    assert len(bible) == 66
    assert sum(len(chapters) for chapters in bible.values()) == 1189
    assert sum(len(v) for chapters in bible.values() for v in chapters.values()) == 31098
    assert scripture.passage("Psalm 23:1", translation="webp")[0].text == "The LORD is my shepherd; I shall lack nothing."
    assert scripture.passage("John 3:16", translation="webp")[0].text == (
        "For God so loved the world, that he gave his only born Son, that whoever believes in him "
        "should not perish, but have eternal life.")


def test_modern_and_legacy_are_not_interchangeable():
    modern = scripture.passage("Psalm 23:1", translation="webp")[0].text
    legacy = scripture.passage("Psalm 23:1")[0].text
    assert scripture.check_quote(modern, "Psalm 23:1", translation="webp").ok
    assert scripture.check_quote(legacy, "Psalm 23:1").ok
    assert not scripture.check_quote(legacy, "Psalm 23:1", translation="webp").ok
    assert not scripture.check_quote(modern, "Psalm 23:1").ok
    assert not scripture.check_quote(modern.replace("nothing", "anything"), "Psalm 23:1", translation="webp").ok


def test_missing_verse_and_unknown_edition_fail_closed():
    with pytest.raises(scripture.UnknownReference):
        scripture.passage("Acts 8:37", translation="webp")
    assert scripture.quote_problems("Anything", "Acts 8:37", translation="webp")
    assert scripture.prompt_block("Acts 8:37", translation="webp") == ""
    assert scripture.passage("Acts 8:37")
    with pytest.raises(ValueError):
        scripture.check_quote("text", "Psalm 23:1", translation="unknown")
    prompt = scripture.prompt_block("Psalm 23:1", translation="webp")
    assert scripture.WEBP_TRANSLATION in prompt
    assert "I shall lack nothing" in prompt


def test_language_audit_reads_linked_captions_and_reports_errors(tmp_path):
    from scripts.audit_prayer_language import audit

    for name in ("queue", "shorts-queue", "shorts-scripts"):
        (tmp_path / name).mkdir()
    (tmp_path / "queue" / "a.md").write_text("---\nchannel: prayer2\n---\nYou are here, O Lord.")
    (tmp_path / "queue" / "b.md").write_text("---\nchannel: prayer3\n---\nThou art my refuge.")
    (tmp_path / "queue" / "other.md").write_text("---\nchannel: news\n---\nThou art here.")
    (tmp_path / "shorts-queue" / "a.yml").write_text("channel: prayer2\nshort: short-a\n")
    (tmp_path / "shorts-scripts" / "short-a.json").write_text('{"captions": [[0, 3, "Thy love remains."]]}')
    result = audit(tmp_path)
    assert result["counts"] == {"longform": 2, "longform_flagged": 1, "shorts": 1, "shorts_flagged": 1}
    assert not result["errors"]
    (tmp_path / "shorts-scripts" / "short-a.json").unlink()
    assert audit(tmp_path)["errors"]


def test_language_audit_continues_after_invalid_channels(tmp_path):
    from scripts.audit_prayer_language import audit

    for name in ("queue", "shorts-queue", "shorts-scripts"):
        (tmp_path / name).mkdir()
    (tmp_path / "queue/legacy.md").write_text("---\nstatus: draft\nniche: finance and business\n---\nDraft")
    (tmp_path / "queue/a.md").write_text("---\nchannel: [prayer3]\n---\nHello")
    (tmp_path / "queue/b.md").write_text("---\nchannel: prayer3\n---\nThy peace")
    (tmp_path / "shorts-queue/a.yml").write_text("short: short-a")
    result = audit(tmp_path)
    assert [e["reason"] for e in result["errors"]] == ["missing or invalid channel"] * 2
    assert result["counts"]["longform_flagged"] == 1
