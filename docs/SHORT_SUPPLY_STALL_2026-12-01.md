# Why four channels had no Short to publish — 1 December 2026

## What was measured

`python -m scripts.automation_health --json` reported the Short queues:

| channel | ready | what the health check said |
| --- | --- | --- |
| The Secret Place | 2 | renderable now |
| The Morning Altar | 2 | renderable now |
| The Midday Watch | 1 | renderable now |
| **The Midnight Watch** | **0** | 0 manifest(s) with no scene spec yet |
| The Family Altar | 1 | renderable now |
| The Healing Balm | 2 | renderable now |
| **The Provision Table** | **0** | 0 manifest(s) with no scene spec yet |
| **The Covenant Shield** | **0** | 0 manifest(s) with no scene spec yet |
| The Praise Garden | 1 | renderable now |
| **The Guided Path** | **0** | 0 manifest(s) with no scene spec yet |

Four channels had no manifest at all.

## What it was not

- **Not supply.** `python -m pipeline.evergreen_shorts` offered those four channels
  **16, 20, 19 and 20** unused roadmap passages respectively. Every one of the
  102 fresh candidates across the ten channels had a passage to make a Short from.
- **Not a missing key.** The Gemini Brain workflow ran on 1 December at 05:56 UTC
  and its matrix included all ten channels: `brain-replenish (prayer4)`,
  `(prayer7)`, `(prayer8)` and `(prayer10)` all reported **success**. The keys
  were present; the brain ran; it produced nothing for these four.
- **Not the corpus.** The corpus was only consulted when a channel's roadmap and
  evergreen lists were both empty. For these four the roadmap *was* empty —
  every row written — so the corpus was correctly offered, and the corpus
  passages are long ones (`Genesis 45:5-11`, `Matthew 10:28-31`, `Psalm 59:1-4`).

## What it was

`pipeline/passage_short.py` writes a Short spec without a model, from the
passage's own text, so the queue can still be filled when Gemini cannot be
reached. Two defects in that generator made it unable to write almost anything.

**The passage was read out twice.** The verse line was one of the `middle`
caption lines *and* was inserted again as the verse scene:

```python
middle = captions[1:-1]          # includes spoken[1], the verse
...
scenes.insert(1, {"a": spoken[1], ...})   # the verse again
```

**The whole passage was pasted into a fixed frame.** The frame is about 95
words and the validator accepts 90–165, so a passage had to be under about 70
words to fit. `Isaiah 51:12-16` is 167 words on its own.

Together: a 70-word passage produced a 227-word narration, `validate_spec`
refused it, and every candidate failed. Measured across the ten channels:

| | before | after |
| --- | --- | --- |
| fresh candidates | 102 | 102 |
| authorable | **0** | **148** (every channel's whole pool) |
| narration words | 86–429 | 99–165 |

**And the pass gave up too early.** `pipeline/gemini_brain.py` stops a pass
after two failures in a row. That is right when the service is down — the
requests are better kept for the long-form — but wrong when the failure is a
fact about the *passage*: the next candidate may fit, and it was never tried.

## What was changed

1. **`pipeline/passage_short.py`** — the verse is spoken once (the middle lines
   now start after the verse line), the closing line is a scene instead of being
   dropped, and the quotation is *chosen* rather than pasted: the whole passage
   when it fits, otherwise the longest run of whole verses that fits, otherwise
   for a verse too long to stand alone, the longest run of whole clauses in it.
   The words are never changed — `pipeline.scripture_text.check_quote` accepts
   a verse quoted in part this way, and the tests hold the narration to it.
2. **`pipeline/gemini_brain.py`** — `_is_passage_defect` tells a passage that
   will not fit apart from a service that is failing. A passage defect does not
   count towards the two-failure stop; a service failure still does.
3. **`tests/test_passage_supply.py`** — the rule is now the true one: the corpus
   is offered only when a channel's own roadmap is exhausted. Six channels still
   draw on the roadmap and see no corpus; four whose roadmap is spent draw on
   the corpus.
4. **`tests/test_passage_short.py`** — six new tests, each of which fails
   against the old code: the passage read twice, the narration over the
   ceiling, the dropped closing line, the passage defect counted as a service
   failure, and every channel able to author from the passages it has left.

## Not proven

- **That any of these Shorts will be watched.** This fixes the supply of Shorts
  to author. Whether they are watched is the next growth report's answer.
- **That the fix holds on the model's path.** The change to the generator
  affects the no-model path. The model's own specs were already inside the
  word band; the tests above cover the generator.

## Only the owner can do

Nothing here. The four channels' roadmaps are exhausted, so they will draw on
the corpus until their roadmaps are extended. Extending a roadmap is a reading
task, like the corpus refill of 1 December — it can be done, and it should be
done the same way: by reading, not by a keyword search.
