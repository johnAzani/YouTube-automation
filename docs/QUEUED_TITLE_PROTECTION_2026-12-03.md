# Queued title protection — 3 December 2026

## Reading before the change

`python -m scripts.channel_protection` reported 26 warnings in this checkout.
Two The Secret Place queue titles (0133 and 0134) would be refused by the
existing variety gate because too many recent long-prayer titles start with
“When”. The Covenant Shield's queued 0634 was also reported as a title that
would publish, but it has an existing published receipt for that job. The
long-form selector blocks that collision. It is a stale queue copy, not a
second ready video; the warning was inaccurate.

The queue-title repair path did not make the same published-receipt check. It
could propose a new title for the stale copy, or stamp a title after a receipt
arrived between proposal and application. This was not evidence of a duplicate
upload; the selector's guard remains in place.

## Change and measurement

The repair path now skips a queue item when any matching published filename or
four-digit job ID exists, even if the receipt is unreadable. It checks again
before applying a saved proposal. This is an additional local check, not an
atomic guarantee against a publication racing the final file write. A stale
queue copy is not deleted and no YouTube video is altered.

The two genuine queued titles were rewritten through the existing title and
variety gates, keeping the Scripture references and regenerating their
hash-bound fact-check worksheets. Narration, descriptions, thumbnails and
publishing schedules were not changed. YouTube's own [performance
FAQ](https://support.google.com/youtube/answer/141805?hl=en) says titles
should accurately represent content, and cautions that changing a title does
not itself guarantee more views. The two scripts were read to keep the new
wording aligned with their content. The [spam policy](https://support.google.com/youtube/answer/2801973?hl=en)
prohibits misleading metadata; it does not prescribe this project's numerical
variety thresholds.

Afterward the same report showed 24 warnings. One warning disappeared because
the two queued titles were changed; the other disappeared because 0634 was
correctly identified as already blocked, not because an existing video was
made more original. The remaining 24 warnings still need attention, including
repeated Short title frames and cross-channel passage overlap. The count is a
local diagnostic, not a YouTube policy verdict.

## What to measure

The two titles have not yet been seen to publish. Once they do, compare their
long-form impressions, click-through rate, views and watch time in the channel's
own YouTube Analytics with comparable releases; two videos alone cannot prove a
causal improvement. Analytics may lag. No estimate of revenue or claim of
additional views is made here. Tests cover the published-copy and
receipt-arriving-before-application cases, the title gate and fact-check hash.
