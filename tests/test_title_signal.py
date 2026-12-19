import json
from datetime import datetime, timezone

import pytest

from pipeline import title_signal as signal
from pipeline.short_script import build_prompt


@pytest.fixture
def groups():
    return {label: dict(count=10, median_views=views, median_percent=60, gained_per_1000=2)
            for label, views in [('Question first', 120), ('Prayer first', 100)]}


@pytest.mark.parametrize('change', [dict(count=9), dict(median_views=119), dict(median_percent=59),
                                    dict(gained_per_1000=None), dict(gained_per_1000=1),
                                    dict(median_percent=float('nan'))])
def test_weak_or_conflicting_signals_stay_neutral(groups, change):
    groups['Question first'].update(change)
    assert signal.preference(groups) is None


def test_only_fresh_same_channel_aggregates_influence_new_nonseasonal_prompts(groups, tmp_path, monkeypatch):
    monkeypatch.setattr(signal, 'ANALYTICS', tmp_path)
    path = tmp_path / 'prayer3.json'
    now = datetime.now(timezone.utc)
    report = dict(channel='prayer3', generated_at=now.isoformat(), short_title_groups=groups)
    path.write_text(json.dumps(report))
    assert 'a natural question' in build_prompt('Psalm 23:1', channel_id='prayer3', avoid_openings=[])
    assert 'a natural question' not in build_prompt('Psalm 23:1', channel_id='prayer3', occasion='Christmas')
    groups['Prayer first']['median_views'] = 160
    path.write_text(json.dumps(report))
    assert 'a short statement' in signal.poster_hint('prayer3')
    for change in [dict(channel='prayer2'), dict(generated_at='2020-01-01T00:00:00Z')]:
        path.write_text(json.dumps({**report, **change}))
        assert not signal.poster_hint('prayer3')
    path.write_text('{')
    assert not signal.poster_hint('prayer3')
