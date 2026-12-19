from types import SimpleNamespace

import pytest

from pipeline import short_release, shorts_supply
from scripts.gemini_brain import cmd_author_shorts


@pytest.mark.parametrize('ready, verdict, expected', [
    (0, None, 1), (0, 'no_source', 1), (1, 'authored', 1),
    (2, None, 0), (2, 'failed', 1), (2, 'authored', 0),
])
def test_authoring_checks_channel_after_replenishment(monkeypatch, ready, verdict, expected):
    events = []
    def replenish(min_ready):
        events.append('replenish')
        return [{'file': 'test', 'reason': 'test', 'verdict': verdict}] if verdict else []

    def count(channel_id):
        events.append(channel_id)
        return ready

    brain = SimpleNamespace(channel_id='prayer3', author_missing_shorts=list,
                            replenish_shorts_queue=replenish)
    monkeypatch.setattr(short_release, 'count_ready_shorts', count)
    assert cmd_author_shorts(brain) == expected
    assert events == ['replenish', 'prayer3']


def test_seasonal_readiness_matches_daily_reading(tmp_path, monkeypatch):
    queue = tmp_path / 'content' / 'shorts-queue'
    queue.mkdir(parents=True)
    windows = {'future': 'not_before: 2099-01-01', 'past': 'not_after: 2000-01-01',
               'current': 'not_before: 2000-01-01', 'ordinary': ''}
    for key, dates in windows.items():
        (queue / f'{key}.yml').write_text(f'channel: prayer3\nshort: {key}\nstatus: approved\n{dates}\n')
    monkeypatch.setattr(short_release, '_renderer_script_keys', lambda: set(windows))
    monkeypatch.setattr(short_release, 'resolve_edition', lambda *a, **kw: object())
    monkeypatch.setattr(shorts_supply, 'ROOT', tmp_path)
    monkeypatch.setattr(shorts_supply, '_renderable_keys', lambda: set(windows))
    assert short_release.count_ready_shorts(queue, 'prayer3') == 2
    assert shorts_supply._ready_count('prayer3') == 2
