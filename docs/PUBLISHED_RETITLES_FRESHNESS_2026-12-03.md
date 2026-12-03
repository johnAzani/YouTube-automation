# Published-title recheck — 3 December 2026

## The gap

The daily growth job chooses a new title for an older, nearly unwatched
long-form and records a proposal. Its commit step refreshed only the target
receipt after fetching main, while other titles and the Python code in the
runner could still be stale. More importantly, applying the proposal checked
only whether the receipt's old title still matched; it did not recheck the
video ID, channel, receipt eligibility or the title-variety rules. A later
metadata-sync job can push a stamped title to YouTube. This was a risk found by
reading the code, not evidence that a wrong title reached YouTube.

## What changed

Each proposal now carries its channel alongside the video ID. On application,
the receipt is read again and must still have that identity, be an eligible
published faith long-form, have a verifiable reference, and pass the existing
title rules and variety gate. Recovered, deleted or fixed-title receipts are
refused. The history is read again for each proposal, so one newly stamped
proposal cannot make a second one too similar. A proposal with missing
identity is refused rather than guessed.

The commit step now rechecks inside a temporary snapshot of the fetched Git
index, including current receipt history and code, and stages only returned
published Markdown paths. A failed push fetches and rechecks another snapshot.
This is the same approach used for queued-title repairs. It does not call
YouTube or change a title by itself; the separate metadata sync remains the
only path that can update a live video.

## Evidence and limits

Unit tests cover identity and eligibility changes, invalid and newly conflicting
titles, and two competing proposals. Four temporary-Git rehearsals exercise the
actual workflow step for current history, deleted receipts, successful writes
and a push race. The rehearsals use a stand-in repair script; real repair tests
run separately. The protection report reads 24 warnings in this checkout; this
change does not itself rewrite titles or resolve those warnings. No change to
publishing volume, schedule, voice or Scripture checks was made.

A view count is taken at selection, not re-fetched during application; a video
can gain views after selection. The check cannot prove that a title remains
accurate to the whole video or prevent an external YouTube edit after the Git
check. YouTube's [title guidance](https://support.google.com/youtube/answer/12340300?hl=en)
says titles should accurately represent the video and recommends measuring
impressions and click-through rate. Any future effect should be read in the
channel's own long-form impressions, views and watch time, with sample sizes;
this safety fix itself makes no claim of additional views or revenue. No live
YouTube metadata update was exercised.
