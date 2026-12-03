"""Exercise the actual growth workflow step against a moving local origin."""
import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]


def git(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


def step():
    doc = yaml.safe_load((ROOT / '.github/workflows/growth-autopilot.yml').read_text())
    return next(s['run'] for s in doc['jobs']['growth']['steps']
                if s.get('name', '').startswith('Commit the new queued titles'))


STUB = '''from pathlib import Path
import sys
q = Path('content/queue/0001-prayer.md')
p = Path('content/published/0001-prayer.md')
if p.exists() or not q.exists() or q.read_text() != 'old title':
    sys.exit(0)
q.write_text('new title')
f = Path('content/factcheck/0001-prayer.md')
f.parent.mkdir(parents=True, exist_ok=True)
f.write_text('new worksheet')
print(q)
print(f)
'''


@pytest.fixture
def rig(tmp_path):
    seed = tmp_path / 'seed'
    seed.mkdir()
    git(seed, 'init', '-q', '-b', 'main')
    git(seed, 'config', 'user.name', 'Test')
    git(seed, 'config', 'user.email', 'test@example.com')
    for rel, text in {'scripts/retitle_queue.py': STUB,
                      'content/queue/0001-prayer.md': 'old title',
                      'content/factcheck/0001-prayer.md': 'old worksheet',
                      'content/queue/0002-other.md': 'unchanged'}.items():
        path = seed / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text)
    git(seed, 'add', '.')
    git(seed, 'commit', '-qm', 'initial')
    origin = tmp_path / 'origin.git'
    git(tmp_path, 'clone', '-q', '--bare', str(seed), str(origin))
    git(seed, 'remote', 'add', 'origin', str(origin))
    work = tmp_path / 'runner'
    git(tmp_path, 'clone', '-q', str(origin), str(work))
    git(work, 'config', 'user.name', 'Test')
    git(work, 'config', 'user.email', 'test@example.com')
    ledger = tmp_path / 'ledger.json'
    ledger.write_text(json.dumps([{'file': 'content/queue/0001-prayer.md'}]))
    script = step().replace('/tmp/queue-titles.json', str(ledger)).replace('${{ matrix.channel }}', 'test')
    def run():
        return subprocess.run(['bash', '-e', '-c', script], cwd=work, text=True,
                              capture_output=True, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=60)
    def publish_update():
        git(seed, 'add', '-A')
        git(seed, 'commit', '-qm', 'concurrent change')
        git(seed, 'push', '-q', 'origin', 'main')
    return seed, work, origin, run, publish_update


def test_new_published_receipt_blocks_stale_queue_recreation(rig):
    seed, work, origin, run, publish = rig
    (seed / 'content/queue/0001-prayer.md').unlink()
    receipt = seed / 'content/published/0001-prayer.md'
    receipt.parent.mkdir(parents=True)
    receipt.write_text('published')
    publish()
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert 'no queued script needed' in result.stdout
    assert git(origin, 'show', 'main:content/published/0001-prayer.md') == 'published'
    assert subprocess.run(['git', 'cat-file', '-e', 'main:content/queue/0001-prayer.md'], cwd=origin).returncode != 0


def test_changed_queue_title_is_not_overwritten_by_stale_proposal(rig):
    seed, work, origin, run, publish = rig
    (seed / 'content/queue/0001-prayer.md').write_text('another title')
    publish()
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(origin, 'show', 'main:content/queue/0001-prayer.md') == 'another title'


def test_current_eligible_script_and_worksheet_are_committed_together(rig):
    seed, work, origin, run, publish = rig
    (seed / 'content/queue/0002-other.md').write_text('upstream change')
    publish()
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(origin, 'show', 'main:content/queue/0001-prayer.md') == 'new title'
    assert git(origin, 'show', 'main:content/factcheck/0001-prayer.md') == 'new worksheet'
    assert git(origin, 'show', 'main:content/queue/0002-other.md') == 'upstream change'


def test_push_race_rechecks_receipt_on_the_next_attempt(rig):
    seed, work, origin, run, publish = rig
    hook = work / '.git/hooks/pre-push'
    marker = seed.parent / 'race-done'
    hook.write_text(
        '#!/bin/sh\n'
        f'[ -e "{marker}" ] && exit 0\n'
        f'touch "{marker}"\n'
        'unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\n'
        f'cd "{seed}" || exit 1\n'
        'rm content/queue/0001-prayer.md\n'
        'mkdir -p content/published\n'
        'printf published > content/published/0001-prayer.md\n'
        'git add -A && git commit -qm published && git push -q origin main\n'
    )
    hook.chmod(0o755)
    # Avoid sleeping in a retry; nothing in the algorithm depends on elapsed time.
    bin_dir = seed.parent / 'bin'
    bin_dir.mkdir()
    (bin_dir / 'sleep').write_text('#!/bin/sh\nexit 0\n')
    (bin_dir / 'sleep').chmod(0o755)
    old_path = os.environ.get('PATH', '')
    os.environ['PATH'] = str(bin_dir) + os.pathsep + old_path
    try:
        result = run()
    finally:
        os.environ['PATH'] = old_path
    assert result.returncode == 0, result.stdout + result.stderr
    assert marker.exists()
    assert git(origin, 'show', 'main:content/published/0001-prayer.md') == 'published'
    assert subprocess.run(['git', 'cat-file', '-e', 'main:content/queue/0001-prayer.md'], cwd=origin).returncode != 0
    assert git(origin, 'show', 'main:content/factcheck/0001-prayer.md') == 'old worksheet'
