# Fresh-tree protection for queued title repairs — 3 December 2026

The queue-title commit step in `growth-autopilot.yml` said it reapplied a
proposal on a fresh copy of main. It fetched main and used `git reset --mixed`,
but then ran the repair in the old working tree. Git's [reset
manual](https://git-scm.com/docs/git-reset) says a mixed reset updates the
index and leaves the working directory unchanged. Consequently, a receipt or
title added to main during the run could be absent from the recheck. In the
worst case a stale queued file could be staged again after publication. This
is a local Git race, not evidence that a duplicate video was uploaded.

The step now exports the fetched index into a temporary snapshot on every
attempt and runs the repair there, with the snapshot's own code and imports.
Only returned queue and fact-check Markdown paths can be copied back and
staged. If main moves during the push, the next attempt constructs a new
snapshot and repeats the checks. It does not delete the runner's other files.

Four local Git rehearsals execute the actual workflow step against a temporary
bare origin: a newly published receipt and deleted queue file; an already
changed title; a successful repair with its worksheet; and a publication
racing the first push. All four passed. Tests use a small stand-in repair
script to isolate the workflow; the real repair and title-gate tests also
passed separately. They do not prove that a live YouTube operation is atomic,
and the workflow's retry limit remains three. No published video, title,
script, publishing schedule or volume was changed by this fix.
