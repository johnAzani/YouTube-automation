# Current metrics for title decisions — 3 December 2026

## Why

The retitler is meant to leave a video alone once its audience exceeds two
views. It read a rolling 30-day metrics CSV and picked each video's most recent
*nonempty* view count. If today's API response omitted a video or its count,
the selector could therefore mistake an older low count for current evidence.
The public-video snapshot only requests the latest 50 upload IDs; older videos
may not be returned. This is a code-path finding, not proof that a live video
was retitled incorrectly.

YouTube's [video resource documentation](https://developers.google.com/youtube/v3/docs/videos)
describes `statistics.viewCount` as the number of views. It does not make an
omitted or old count evidence of zero. The [title guidance](https://support.google.com/youtube/answer/12340300)
recommends titles that accurately represent the video and measuring performance.

## Change

The metrics step now writes an optional, temporary, channel-specific batch of
only the public rows fetched in that run. The growth workflow passes that batch
to the retitler; it never falls back to the rolling CSV. A failed snapshot
removes a previous batch, an empty one selects nothing, and channel, batch
timestamp and row consistency are checked. The selector accepts only the
current UTC day's nonnegative integer count; unknown or conflicting duplicate
counts select nothing. No new API call is made, and the rolling CSV and other
feedback consumers retain their existing behavior. The batch is written under
`/tmp`, not committed or added to the artifact upload.

The 50-ID limit means an omitted older video is **not** retitled by this path,
even if it truly still has few views. A snapshot can still become outdated
between selection and a later metadata sync; this change is not an atomic
YouTube-side view-count check. Titles, publication schedule, voice, and
existing duplicate and Scripture safeguards were not changed.

## Verification and observation

Unit tests cover stale, missing, malformed and conflicting counts; channel and
timestamp mismatches; empty and failed snapshots; public/private filtering;
and the workflow's handoff. Existing published-retitle and feedback tests pass.
The repository's channel-protection report currently shows 24 warnings; no
video title was changed here. The committed Analytics report shows aggregate
counted watch time, but cannot tell whether any individual future retitle will
improve performance. After a future retitle, compare that video's own
long-form impressions, views and watch time with the prior period, noting
sample size and other changes; no improvement or revenue is claimed.
