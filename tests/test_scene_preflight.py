"""A malformed script must not stall every production slot on its channel."""
from types import SimpleNamespace

import pytest

from pipeline import originality, run, supply
from pipeline.script_doc import MIN_LONGFORM_WORDS, parse_script


def job(path, queries, second=2):
    path.write_text(f'''---
id: "{path.name[:4]}"
channel: prayer4
format: longform
status: approved
asset_queries: {queries}
---
## Scene 1 — The Watch
{'night ' * MIN_LONGFORM_WORDS}
## Scene {second} — Loosening of Heavy Burdens
Stay near us tonight.
''')
    return path


@pytest.mark.parametrize('queries, second, reason', [
    ('[moon, stars]', 1, 'repeated scene 1'),
    ('[moon]', 2, 'asset_queries for scene 2'),
    ('[moon, null]', 2, 'asset_queries for scene 2'),
    ('[moon, " "]', 2, 'asset_queries for scene 2'),
    ('moon', 2, 'must be a list'),
])
def test_bad_first_job_never_blocks_next_or_counts_as_supply(tmp_path, monkeypatch, capsys,
                                                            queries, second, reason):
    broken = job(tmp_path / '1049-broken.md', queries, second)
    ready = job(tmp_path / '1050-ready.md', '[moon, stars]')
    monkeypatch.setattr(run, 'CONFIG', SimpleNamespace(channel_id='prayer4'))
    monkeypatch.setattr(run, 'QUEUE_DIR', tmp_path)
    monkeypatch.setattr(run, 'PUBLISHED_DIR', tmp_path / 'published')
    assert run.select_jobs(False, None, True) == [ready]
    assert reason in capsys.readouterr().out
    assert supply.publishable_longform(tmp_path, 'prayer4') == [ready]
    with pytest.raises(originality.OriginalityError, match=reason):
        originality.enforce(parse_script(broken))


def test_no_plan_and_spare_queries_still_work(tmp_path):
    for queries in ('[]', '[moon, stars, sky]'):
        assert not originality.scene_problem(parse_script(job(tmp_path / '1050-ready.md', queries)))
