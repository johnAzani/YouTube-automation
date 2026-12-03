"""Exercise the published-title workflow step against a moving local origin."""
import json
import os
import subprocess
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
STUB = '''from pathlib import Path
import sys
p = Path('content/published/0001-prayer.md')
other = Path('content/published/0002-prayer.md')
if not p.exists() or p.read_text() != 'old title' or (other.exists() and other.read_text() == 'conflict'):
    sys.exit(0)
p.write_text('new title')
print(p)
'''


def git(cwd, *args):
    return subprocess.run(['git', *args], cwd=cwd, text=True, capture_output=True, check=True).stdout.strip()


def step():
    doc = yaml.safe_load((ROOT / '.github/workflows/growth-autopilot.yml').read_text())
    return next(s['run'] for s in doc['jobs']['growth']['steps']
                if s.get('name', '').startswith('Commit the new titles ('))


@pytest.fixture
def rig(tmp_path):
    seed = tmp_path / 'seed'; seed.mkdir()
    git(seed, 'init', '-q', '-b', 'main')
    git(seed, 'config', 'user.name', 'Test'); git(seed, 'config', 'user.email', 'test@example.com')
    for name, text in {'scripts/retitle_unwatched.py': STUB,
                       'content/published/0001-prayer.md': 'old title',
                       'content/published/0002-prayer.md': 'unrelated'}.items():
        path = seed / name; path.parent.mkdir(parents=True, exist_ok=True); path.write_text(text)
    git(seed, 'add', '.'); git(seed, 'commit', '-qm', 'initial')
    origin = tmp_path / 'origin.git'
    git(tmp_path, 'clone', '-q', '--bare', str(seed), str(origin))
    git(seed, 'remote', 'add', 'origin', str(origin))
    work = tmp_path / 'runner'; git(tmp_path, 'clone', '-q', str(origin), str(work))
    git(work, 'config', 'user.name', 'Test'); git(work, 'config', 'user.email', 'test@example.com')
    ledger = tmp_path / 'ledger.json'; ledger.write_text(json.dumps([{'file': 'content/published/0001-prayer.md'}]))
    script = step().replace('/tmp/retitles.json', str(ledger)).replace('${{ matrix.channel }}', 'test')
    def run():
        return subprocess.run(['bash', '-e', '-c', script], cwd=work, text=True,
                              capture_output=True, env={**os.environ, 'GIT_TERMINAL_PROMPT': '0'}, timeout=60)
    def publish():
        git(seed, 'add', '-A'); git(seed, 'commit', '-qm', 'upstream'); git(seed, 'push', '-q', 'origin', 'main')
    return seed, work, origin, run, publish


def test_fresh_conflicting_title_is_seen_instead_of_stale_history(rig):
    seed, _, origin, run, publish = rig
    (seed / 'content/published/0002-prayer.md').write_text('conflict'); publish()
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(origin, 'show', 'main:content/published/0001-prayer.md') == 'old title'


def test_deleted_receipt_is_not_recreated(rig):
    seed, _, origin, run, publish = rig
    (seed / 'content/published/0001-prayer.md').unlink(); publish()
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert subprocess.run(['git', 'cat-file', '-e', 'main:content/published/0001-prayer.md'], cwd=origin).returncode != 0


def test_current_eligible_receipt_can_be_committed(rig):
    seed, _, origin, run, publish = rig
    (seed / 'content/published/0002-prayer.md').write_text('upstream'); publish()
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert git(origin, 'show', 'main:content/published/0001-prayer.md') == 'new title'
    assert git(origin, 'show', 'main:content/published/0002-prayer.md') == 'upstream'


def test_push_race_rechecks_new_conflict(rig, monkeypatch):
    seed, work, origin, run, _ = rig
    marker = seed.parent / 'race-done'
    hook = work / '.git/hooks/pre-push'
    hook.write_text('#!/bin/sh\n'
                    f'[ -e "{marker}" ] && exit 0\n'
                    f'touch "{marker}"\n'
                    'unset GIT_DIR GIT_WORK_TREE GIT_INDEX_FILE\n'
                    f'cd "{seed}" || exit 1\n'
                    'printf conflict > content/published/0002-prayer.md\n'
                    'git add -A && git commit -qm conflict && git push -q origin main\n')
    hook.chmod(0o755)
    bindir = seed.parent / 'bin'; bindir.mkdir()
    (bindir / 'sleep').write_text('#!/bin/sh\nexit 0\n'); (bindir / 'sleep').chmod(0o755)
    monkeypatch.setenv('PATH', str(bindir) + os.pathsep + os.environ['PATH'])
    result = run()
    assert result.returncode == 0, result.stdout + result.stderr
    assert marker.exists()
    assert git(origin, 'show', 'main:content/published/0001-prayer.md') == 'old title'
    assert git(origin, 'show', 'main:content/published/0002-prayer.md') == 'conflict'
