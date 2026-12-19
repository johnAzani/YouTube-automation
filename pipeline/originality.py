"""Originality gate — the demonetization insurance policy.

YouTube's "inauthentic content" policy (Jul 2025 rename, Jul 2026 clarification)
demonetizes generic/template/mass-produced video. Reviewers judge the channel's
overall pattern. This module refuses to build any job whose frontmatter does not
check substantive originality and source-note flags. Human rewriting is recorded
when present, but is not a publishing gate for this autonomous studio. These
checks cannot verify originality or factual accuracy on their own.
"""
from __future__ import annotations

from .script_doc import ScriptDoc

REQUIRED_FLAGS = (
    "original_thesis",
    "unique_structure",
    "no_ai_persona",
    "source_notes",
)

#: Phrases that would make the channel an AI persona posing as a professional.
#:
#: `\bmy firm\b` used to be in this list on its own, and on 3 November it rejected
#: a perfectly good approved prayer because it ends "You are my firm foundation".
#: The gate must catch the *claim of professional practice*, not the word "firm",
#: so each phrase now needs its professional context. A false positive here blocks
#: a publishable video forever (the queue cannot pass its own integrity tests),
#: which is worse than the phrasing it was guarding against.
FORBIDDEN_PERSONA_PATTERNS = (
    r"\bas a (?:doctor|physician|lawyer|attorney|financial advisor|financial planner)\b",
    r"\bi am a (?:doctor|physician|lawyer|attorney|financial advisor|certified)\b",
    r"\bmy (?:patients|clients)\b",
    r"\bmy firm(?:'s)?\s+(?:manages|advises|represents|handles|clients|staff|"
    r"partners|practice|portfolio|team)\b",
    r"\b(?:at|with) my firm\b",
)


class OriginalityError(RuntimeError):
    pass


def scene_problem(doc: ScriptDoc) -> str:
    """Reject concatenated scripts and incomplete visual plans before paying for speech.

    Job 1049 contained a second script starting at scene 1. A later scene 4
    fell back to searching for its heading rather than a licensed visual.
    Keep parsing permissive so historic receipts and drafts remain readable.
    """
    seen = set()
    for scene in doc.scenes:
        if scene.index in seen:
            return f"repeated scene {scene.index}; check for an appended script"
        seen.add(scene.index)
    # Scripts without a query plan may use headings. Once a plan is supplied,
    # never silently switch to headings halfway through a render.
    queries = doc.meta.get("asset_queries")
    if queries is None or queries == []:
        return ""
    if not isinstance(queries, list):
        return "asset_queries must be a list of visual searches"
    for i, scene in enumerate(doc.scenes):
        if i >= len(queries) or not isinstance(queries[i], str) or not queries[i].strip():
            return f"missing visual search in asset_queries for scene {scene.index}"
    return ""


def check(doc: ScriptDoc) -> list[str]:
    """Return a list of violations; empty list means the job may proceed."""
    problems: list[str] = []
    issue = scene_problem(doc)
    if issue:
        problems.append(issue)
    flags = doc.meta.get("originality")

    if not isinstance(flags, dict):
        problems.append("frontmatter is missing the 'originality' checklist block (PLAN.md §4.4)")
        return problems

    for flag in REQUIRED_FLAGS:
        if flags.get(flag) is not True:
            problems.append(f"originality.{flag} must be explicitly set to true")

    import re

    body = doc.full_narration.lower()
    for pattern in FORBIDDEN_PERSONA_PATTERNS:
        if re.search(pattern, body):
            problems.append(
                f"script matches a forbidden AI-persona/sensitive-advice pattern: {pattern!r} "
                "(YouTube demonetizes AI personas posing as experts on health/finance/legal topics)"
            )

    if doc.word_count < 60:
        problems.append(f"script is too thin ({doc.word_count} words) — add real substance")

    # Description must carry sources (checklist asserts it; we double-check text)
    if flags.get("source_notes") and not any(k in doc.description.lower() for k in ("http", "source", "reference", "bibliograph")):
        problems.append("originality.source_notes is true but description has no source links/text")

    return problems


def enforce(doc: ScriptDoc) -> None:
    problems = check(doc)
    if problems:
        bullet = "\n".join(f"  ✗ {p}" for p in problems)
        raise OriginalityError(
            f"Originality gate blocked job {doc.id} ({doc.slug}):\n{bullet}\n"
            "Fix the script and checklist in the markdown file, then re-run."
        )
