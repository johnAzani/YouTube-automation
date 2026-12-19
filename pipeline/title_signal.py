"""Conservative editorial hint for new Shorts only; no retitling or upload changes."""
import json
import math
from datetime import datetime, timedelta, timezone
from pathlib import Path

ANALYTICS = Path(__file__).resolve().parents[1] / 'content' / 'analytics'
MIN_SHORTS = 10


def preference(groups):
    """Require a 20% view lead without losing retention or subscriber conversion."""
    if not isinstance(groups, dict):
        return None
    question, prayer = (groups.get(k) for k in ('Question first', 'Prayer first'))
    for row in (question, prayer):
        if not isinstance(row, dict) or type(row.get('count')) is not int or row['count'] < MIN_SHORTS:
            return None
        for metric in ('median_views', 'median_percent', 'gained_per_1000'):
            value = row.get(metric)
            if type(value) not in (int, float) or not 0 <= value < math.inf:
                return None
        if not row['median_views'] or not row['median_percent']:
            return None
    for style, a, b in [('question', question, prayer), ('statement', prayer, question)]:
        if (a['median_views'] >= 1.2 * b['median_views']
                and a['median_percent'] >= b['median_percent']
                and a['gained_per_1000'] >= b['gained_per_1000']):
            return style
    return None


def poster_hint(channel, *, now=None):
    """Never put report text into a prompt. Missing or stale evidence stays neutral."""
    try:
        report = json.loads((ANALYTICS / f'{channel}.json').read_text(encoding='utf-8'))
        if not isinstance(report, dict) or report.get('channel') != channel:
            return ''
        stamp = datetime.fromisoformat(report['generated_at'].replace('Z', '+00:00'))
        age = (now or datetime.now(timezone.utc)) - stamp
        if not timedelta(0) <= age <= timedelta(days=7):
            return ''
    except (OSError, ValueError, KeyError, TypeError, AttributeError):
        return ''
    style = preference(report.get('short_title_groups'))
    if not style:
        return ''
    form = 'a natural question ending in ?' if style == 'question' else 'a short statement, not a question'
    return (f'- For the fourth poster line, try {form} when it fits the prayer. '
            'Name a specific need in 2–5 words. Never promise an outcome or repeat a recent hook.\n')
