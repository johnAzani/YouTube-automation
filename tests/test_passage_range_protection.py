"""A verse inside an existing passage is not fresh supply."""
import json

from pipeline import evergreen_shorts as ev
from pipeline import passage_supply as ps
from tools import check_verse_free as check


def test_check_verse_free_compares_ranges_in_both_directions(monkeypatch):
    monkeypatch.setattr(check, "prayed_anywhere", lambda: ps.expanded_reference('Psalm 9:1-3'))
    assert not check.free('Psalm 9:2')
    assert not check.free('Psalm 9:3-5')
    assert not check.free('Psalm 9')
    assert check.free('Psalm 9:4')
    assert not check.free('not a reference')
    assert not check.free('Psalm 999:1')


def test_real_range_regression():
    # Psalm 9:2 is inside roadmap 0715 and Psalm 127:3 is inside 0302.
    assert not check.free('Psalm 9:2')
    assert not check.free('Psalm 127:3')
    taken = ps.prayed_anywhere()
    assert ('psalm', 9, 2) in taken
    assert ('psalm', 127, 3) in taken
    assert 'Psalm 9:2' not in ps.available('prayer9', taken)


def test_expand_range_list_and_whole_chapter():
    assert ps.expanded_reference('Psalms 9:1-3, 5') == {
        ('psalm', 9, 1), ('psalm', 9, 2), ('psalm', 9, 3), ('psalm', 9, 5)}
    assert ps.expanded_reference('Psalm 9') == {('psalm', 9, None)}
    assert ps.expanded_reference('not a reference') == set()


def test_short_ranges_are_expanded_only_when_requested(tmp_path):
    specs = tmp_path / 'specs'
    queue = tmp_path / 'queue'
    published = tmp_path / 'published'
    for folder in (specs, queue, published):
        folder.mkdir()
    (specs / 'short-test.json').write_text(json.dumps({
        'channel': 'prayer9', 'scripture': 'Psalm 9:1-3'}))
    (queue / 'short.yml').write_text('channel: prayer9\nscripture: Psalm 10:2-4\n')
    (published / 'short-old.md').write_text('channel: prayer9\ntitle: Psalm 11:3-5\n')
    kwargs = dict(spec_dir=specs, queue_dir=queue, published_dir=published)
    old = ev.used_references('prayer9', **kwargs)
    full = ev.used_references('prayer9', expand_ranges=True, **kwargs)
    assert ('psalm', 9, 2) not in old
    for item in [('psalm', 9, 2), ('psalm', 10, 3), ('psalm', 11, 4)]:
        assert item in full


def test_longform_range_is_expanded(tmp_path):
    (tmp_path / '1234-test.md').write_text('---\nscripture: Psalm 9:1-3\n---\n')
    assert ('psalm', 9, 2) in ps._longform_parts(tmp_path)


def test_seasonal_and_evergreen_ranges_are_reserved(monkeypatch, tmp_path):
    from pipeline import channels, seasonal
    from scripts import continuous_research

    monkeypatch.setattr(channels, 'scheduled_channels', lambda: ['prayer9'])
    monkeypatch.setattr(ps, 'used_references', lambda *args, **kwargs: set())
    monkeypatch.setattr(continuous_research, 'roadmap_for_channel', lambda channel: [])
    monkeypatch.setattr(ps, 'CORPUS', {})
    monkeypatch.setattr(ev, 'EVERGREEN', {'prayer9': ('Psalm 9:1-3',)})
    monkeypatch.setattr(seasonal, 'PASSAGES', {'test': {'prayer9': ('Psalm 10:1-3',)}})
    monkeypatch.setattr(ps, 'QUEUE_DIR', tmp_path)
    monkeypatch.setattr(ps, 'PUBLISHED_DIR', tmp_path)
    taken = ps.prayed_anywhere()
    assert ('psalm', 9, 2) in taken
    assert ('psalm', 10, 2) in taken
