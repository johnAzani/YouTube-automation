"""Approved-style long-form production path — the only one on main.

`pipeline.run.process()` routes every job here; the older montage renderer in
`run._disabled_legacy_process` is never called. Thumbnails on this path come from
`thumbnail_ctr.generate_ctr_pack` (per-channel grade, three concepts), never from
the retired card generator in `pipeline/thumbnail.py`.
"""
from __future__ import annotations
import importlib.util
import json
from pathlib import Path

from .config import CONFIG, OUTPUT_DIR
from .script_doc import MIN_LONGFORM_WORDS, MIN_NARRATION_SECONDS, parse_script
from .originality import enforce
from .progress import Heartbeat, emit, stage
from .gemini_client import Deadline, stage_budget_seconds
from .gemini_tts import DEFAULT_MODEL, get_gemini_api_key, synthesize_gemini_audio
from .prayer_alignment import align
from .prayer_visuals import brand_hud, render
from .tts import _probe_duration


def _resolve_longform_backdrop(
    doc,
    assets: list[Path],
    out_dir: Path,
    *,
    asset_fp_map: dict[Path, list[str]] | None = None,
    recent_labels: list[str] | None = None,
    recent_ids: list[str] | None = None,
    recent_visuals: set[str] | None = None,
) -> tuple[Path | None, str | None, str]:
    """Select a non-repeating 16:9 thumbnail backdrop for a long-form prayer video.

    Preference order (every step avoids recent thumbnails on the same channel):
    1. Fresh bright still or `.mp4` frame from THIS video's own scenes.
    2. Fresh dedicated stock photo (`fetch_thumbnail_backdrop`, when API keys are set).
    3. Unseen cleared 16:9 sanctuary plate for this channel's daypart grade.
    4. Least-recently-used scene asset (with `doc_key`-offset `.mp4` frame) or LRU plate.
    """
    from .assets import asset_fingerprints, fetch_thumbnail_backdrop
    from .thumbnail_ctr import (
        _exclude_recency_map,
        _preferred_backdrop_id,
        curated_backdrop_for,
        normalize_backdrop_key,
        pick_backdrop_choice,
        recent_longform_backdrops,
    )

    doc_key = str(doc.id or doc.slug or "").strip()
    ch = str(doc.channel or CONFIG.channel_id or "secret-place").strip() or "secret-place"
    if recent_labels is None or recent_ids is None:
        recent_labels, recent_ids = recent_longform_backdrops(ch, limit=12)
    exclude_order = [*recent_labels, *recent_ids]
    ranks = _exclude_recency_map(exclude_order)

    choice = pick_backdrop_choice(
        assets,
        exclude=exclude_order,
        doc_key=f"{ch}:{doc_key}",
        fingerprints_by_path=asset_fp_map,
    )
    if choice is not None and choice.is_fresh:
        return (choice.path, choice.label, choice.backdrop_id)

    queries: list[str] = []
    meta_queries = doc.meta.get("asset_queries") if isinstance(getattr(doc, "meta", None), dict) else None
    if isinstance(meta_queries, list):
        queries.extend(str(q) for q in meta_queries if q)
    for scene in getattr(doc, "scenes", ()) or ():
        q = getattr(scene, "asset_query", "") or getattr(scene, "heading", "")
        if q:
            queries.append(str(q))
    stock_exclude = set(recent_visuals or ())
    stock_exclude.update(x for x in recent_ids if str(x).startswith(("url:", "sha256:")))
    if asset_fp_map:
        for fps in asset_fp_map.values():
            stock_exclude.update(fps)

    fresh_photo = fetch_thumbnail_backdrop(
        queries,
        out_dir / "assets",
        target_width=1280,
        target_height=720,
        exclude_sources=stock_exclude,
        selection_seed=f"{ch}:{doc_key}:thumb",
    )
    if fresh_photo is not None:
        fps = asset_fingerprints(fresh_photo)
        return (
            fresh_photo.path,
            f"photo:{fresh_photo.path.name}",
            _preferred_backdrop_id(fresh_photo.path, fps),
        )

    plate = curated_backdrop_for(doc_key, channel_id=ch, exclude=exclude_order)
    if plate is not None and choice is not None:
        plate_key = normalize_backdrop_key(plate.name)
        if plate_key not in ranks:
            return (plate, f"plate:{plate.name}", f"plate:{plate.name}")
        choice_hits = [
            ranks[k]
            for k in (
                normalize_backdrop_key(choice.source_path.name),
                normalize_backdrop_key(choice.label),
                normalize_backdrop_key(choice.backdrop_id),
            )
            if k and k in ranks
        ]
        choice_rank = min(choice_hits) if choice_hits else len(exclude_order) + 1
        plate_rank = ranks[plate_key]
        if choice_rank > plate_rank:
            return (choice.path, choice.label, choice.backdrop_id)
        return (plate, f"plate:{plate.name}", f"plate:{plate.name}")
    if plate is not None:
        return (plate, f"plate:{plate.name}", f"plate:{plate.name}")
    if choice is not None:
        return (choice.path, choice.label, choice.backdrop_id)
    return (None, None, "")


def _refresh_live_thumbnail(doc, video_id: str, out_dir: Path, receipt_path: Path | None = None) -> str | None:
    """Put this script's own thumbnail on a video that is already live.

    A video published by a run that died before recording itself went out wearing
    whatever frame the pack rendered then — and because the pack ignored the
    script's `thumb_text`, that frame was the same fixed one on every release.
    Re-rendering here repairs the picture on the channel at the same time as the
    receipt. Failure is logged and swallowed: the receipt matters more.
    """
    try:
        import hashlib
        from .assets import asset_fingerprints, fetch_scene_assets
        from .thumbnail_ctr import (
            THUMBNAIL_REVISION,
            generate_ctr_pack,
            recent_longform_backdrops,
            recent_longform_visuals,
        )
        from .config import PUBLISHED_DIR as _PUBLISHED_DIR
        from .upload import set_video_thumbnail

        if receipt_path is None and getattr(doc, "path", None):
            candidate = _PUBLISHED_DIR / Path(doc.path).name
            if candidate.is_file():
                receipt_path = candidate
        doc_key = str(doc.id or doc.slug or "").strip()
        ch = str(doc.channel or CONFIG.channel_id or "secret-place").strip() or "secret-place"
        recent_labels, recent_ids = recent_longform_backdrops(ch, limit=12, exclude_path=receipt_path)
        recent_visuals = recent_longform_visuals(ch, limit=8, exclude_path=receipt_path)
        exclude_stock = set(recent_visuals) | {
            x for x in recent_ids if str(x).startswith(("url:", "sha256:"))
        }
        fetched_paths: list[Path] = []
        fp_map: dict[Path, list[str]] = {}
        scenes = list(getattr(doc, "scenes", ()) or ())
        if scenes:
            offset = int(hashlib.sha1(f"{ch}:{doc_key}".encode("utf-8")).hexdigest()[:6], 16) % len(scenes)
            ordered = scenes[offset:] + scenes[:offset]
            for scene in ordered[:3]:
                matches = fetch_scene_assets(
                    scene.asset_query or scene.heading,
                    scene.index,
                    out_dir / "assets",
                    count=1,
                    target_width=1280,
                    target_height=720,
                    allow_generated=False,
                    exclude_sources=sorted(exclude_stock),
                    selection_seed=f"{ch}:{doc_key}:refresh-{scene.index}",
                )
                if matches:
                    m = matches[0]
                    fps = asset_fingerprints(m)
                    fetched_paths.append(m.path)
                    fp_map[m.path] = sorted(fps)
                    if not (fps & exclude_stock):
                        break
                    exclude_stock.update(fps)

        backdrop, backdrop_label, backdrop_id = _resolve_longform_backdrop(
            doc,
            fetched_paths,
            out_dir,
            asset_fp_map=fp_map,
            recent_labels=recent_labels,
            recent_ids=recent_ids,
            recent_visuals=recent_visuals,
        )
        reports = generate_ctr_pack(out_dir / "thumbnails",
                                    hero_override=doc.meta.get("thumb_text"),
                                    doc_key=doc_key,
                                    backdrop=backdrop,
                                    channel_id=doc.channel,
                                    backdrop_label=backdrop_label,
                                    backdrop_id=backdrop_id)
        if not reports:
            return None
        status = set_video_thumbnail(video_id, reports[0].path)
        print(f"[prayer] refreshed the thumbnail on {video_id}: {status}")
        if str(status).strip().lower() == "ok" and receipt_path is not None and receipt_path.is_file():
            try:
                from scripts.sync_published_thumbnails import clear_frontmatter_field, stamp_frontmatter_field

                live_label = getattr(reports[0], "backdrop", None) or backdrop_label or ""
                live_id = getattr(reports[0], "backdrop_id", None) or backdrop_id or ""
                stamp_frontmatter_field(receipt_path, "thumbnail_revision", THUMBNAIL_REVISION)
                if live_label:
                    stamp_frontmatter_field(receipt_path, "thumbnail_backdrop", str(live_label))
                if live_id:
                    stamp_frontmatter_field(receipt_path, "thumbnail_backdrop_id", str(live_id))
                clear_frontmatter_field(receipt_path, "thumbnail_pending")
                clear_frontmatter_field(receipt_path, "thumbnail_error")
            except Exception as stamp_exc:  # noqa: BLE001
                print(f"[prayer] could not stamp refreshed thumbnail receipt: {stamp_exc!r}")
        return status
    except Exception as exc:  # noqa: BLE001 - a picture is never worth a failed run
        print(f"[prayer] could not refresh the thumbnail on {video_id}: {exc!r}")
        return None


def already_published(doc) -> str | None:
    """The existing video id if this exact title is already on the channel.

    The bounded playlist scan happens *before* synthesis and rendering. If the
    channel cannot be checked, do not spend speech quota on a take that cannot be
    safely uploaded; the caller leaves the job in the queue.
    """
    if getattr(CONFIG, "allow_duplicate_uploads", False):
        return None
    try:
        from googleapiclient.discovery import build

        from .metadata import smart_truncate_title
        from .upload import _credentials, check_existing_channel_duplicate

        youtube = build("youtube", "v3", credentials=_credentials(), cache_discovery=False)
        safe_title = smart_truncate_title(doc.title, 95)
        found = check_existing_channel_duplicate(
            youtube, safe_title, doc.slug,
            additional_titles=(doc.title,) if safe_title != doc.title else (),
        )
        return str(found["id"]) if found else None
    except Exception as exc:
        raise RuntimeError("Cannot verify duplicate status before narration; leaving queue unchanged") from exc


def record_if_live(path: Path, doc=None) -> dict | None:
    """If this title is already on the channel, record it here and return the result.

    The receipt — the move to `content/published/` with the real video id — is the
    only thing that stops the next slot re-uploading the same video, so recovering a
    lost one is a *release-critical* job, not bookkeeping. It is also fast when the
    video is live and expensive when it is not: on 2 November this check decided to
    render, so a repair and a 45-minute render shared one 90-minute step and the
    step timed out twice. Callers that only want the repair pass `render=False`.
    """
    from .run import _mark_job_uploaded

    doc = doc or parse_script(path)
    existing = already_published(doc)
    if not existing:
        return None
    # A title match is not proof of ownership, privacy or publication time.
    # Keep the queue job intact unless YouTube confirms those facts.
    from .upload import inspect_existing_longform
    video = inspect_existing_longform(existing, doc.title)
    print(f"[prayer] {doc.id} matches an existing video {existing}; recording "
          f"verified remote facts instead of re-rendering")
    _mark_job_uploaded(path, doc, existing, recovered_video=video)
    job_dir = OUTPUT_DIR / doc.slug
    job_dir.mkdir(parents=True, exist_ok=True)
    _refresh_live_thumbnail(doc, existing, job_dir)
    result = {'id': doc.id, 'slug': doc.slug, 'video': None, 'thumbnail': None,
              'duration_seconds': None, 'tts_engine': 'none', 'dry_run': False,
              'video_id': existing, 'watch_url': f'https://youtu.be/{existing}',
              'privacy_status': 'already_published', 'youtube_privacy_status': video['privacy_status'],
              'uploaded': False}
    (job_dir / 'job_result.json').write_text(
        json.dumps(result, indent=2), encoding='utf-8')
    return result


def _fingerprint(*parts) -> str:
    import hashlib

    digest = hashlib.sha256()
    for part in parts:
        digest.update(str(part).encode("utf-8"))
        digest.update(b"\x00")
    return digest.hexdigest()[:32]


def _cached_json(path: Path, key: str):
    """Return the cached payload when its fingerprint matches, else None."""
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return payload if payload.get("key") == key else None


def _write_json(path: Path, payload: dict) -> None:
    tmp = path.with_suffix(path.suffix + ".tmp")
    tmp.write_text(json.dumps(payload), encoding="utf-8")
    tmp.replace(path)


def _narrate(doc, audio: Path) -> str:
    """Use the locked Gemini Charon voice; never substitute another speaker."""
    synthesize_gemini_audio(doc.full_narration, audio, voice='Charon', model=DEFAULT_MODEL)
    return DEFAULT_MODEL


def _purge_corrupted_speech_artifacts(out_dir: Path) -> None:
    """Remove poisoned narration and cached TTS chunks after speech alignment rejects audio."""
    import shutil

    for name in ("narration.mp3", "narration.json", "words.json"):
        (out_dir / name).unlink(missing_ok=True)
    for chunk_dir in out_dir.glob("_gemini_chunks_*"):
        if chunk_dir.is_dir():
            shutil.rmtree(chunk_dir, ignore_errors=True)
        else:
            chunk_dir.unlink(missing_ok=True)


def _add_night_tail(doc, final: Path, assets, duration: float) -> dict | None:
    """Lengthen the bedtime channel's prayer for the night; ``None`` when it does not apply."""
    from . import night_tail

    channel_id = doc.explicit_channel or CONFIG.channel_id
    minutes = night_tail.configured_minutes(channel_id)
    if not minutes:
        return None
    try:
        from .channels import get_channel
        from .upload import _thumb_client

        allowed, why = night_tail.long_uploads_allowed(_thumb_client())
        if not allowed:
            print(f"::warning title=Night tail skipped ({channel_id})::{why}")
            return None
        with stage("night tail", f"{minutes} min in all"):
            info = night_tail.extend(final, assets, prayer_seconds=duration, total_minutes=minutes,
                                     channel_name=get_channel(channel_id).display_name)
    except Exception as exc:  # noqa: BLE001 - the prayer is published either way
        print(f"::warning title=Night tail skipped ({channel_id})::{str(exc)[:300]}")
        return None
    if info:
        print(f"[night-tail] {channel_id}: {duration / 60:.1f} min of prayer, then "
              f"{info['units']} x {info['unit_seconds'] / 60:.0f} min of rest = "
              f"{info['total_seconds'] / 3600:.2f} h, {info['megabytes']} MB, "
              f"built in {info['build_seconds']:.0f}s")
    return info


def produce(path: Path, dry_run: bool, model_dir: Path) -> dict:
    """Run the approved rendering pipeline with hard safety checks.

    Alignment weights must already be local. This path never uses placeholder,
    alternate-model or non-Charon speech, or a legacy subtitle renderer.
    """
    from .run import _existing_published_path, _mark_job_uploaded, _open_release_ticket, _require_production_prerequisites
    from .assets import fetch_scene_assets
    from .metadata import write_metadata_pack
    from .thumbnail_studio import mobile_preview
    from .thumbnail_ctr import generate_ctr_pack
    from .quota_handler import GeminiQuotaExceededError, QuotaExceededError, pause_longform_job_on_quota

    doc = parse_script(path)
    if doc.format != 'longform' or not any(term in str(doc.meta.get('niche', '')).lower() for term in ('faith', 'prayer', 'scripture', 'devotional')):
        raise RuntimeError('Only long-form prayer content is permitted')
    if doc.voice != 'Charon':
        raise RuntimeError('The permanent prayer voice is Charon')
    enforce(doc)
    _require_production_prerequisites(doc, dry_run, CONFIG.youtube_refresh_token,
                                      CONFIG.youtube_client_id, CONFIG.youtube_client_secret)
    if not dry_run:
        # A published record for this exact job file means the video was
        # already released (or a stale record is impersonating one). Rendering
        # anyway uploads a duplicate and only fails afterwards, when the
        # receipt move refuses to overwrite the record — on 5 November 2026
        # job 0036 rendered for 52 minutes and uploaded before discovering a
        # stale record that a monitor snapshot had resurrected after its
        # retirement was merged. Fail here instead: a deliberate replacement
        # must retire the record first, and a lost receipt is recovered by
        # record_if_live below (which only runs when no record exists).
        published_record = _existing_published_path(path)
        if published_record:
            raise RuntimeError(
                f'Published record {published_record} already exists for job '
                f'{doc.id}; refusing to render or upload a duplicate. If this '
                'is a deliberate replacement, retire the record first (the '
                'replacement run will write a fresh one).'
            )
        recorded = record_if_live(path, doc)
        if recorded:
            return recorded

    if not get_gemini_api_key():
        raise RuntimeError('Gemini API key missing; refusing voice substitution')
    if not (Path(model_dir) / 'model.bin').is_file() or importlib.util.find_spec('faster_whisper') is None:
        raise RuntimeError('Offline speech alignment model is not installed')
    if not doc.scenes:
        raise RuntimeError('No prayer scenes in script')
    # Avoid consuming quota for scripts too short to plausibly reach five minutes.
    if doc.word_count < MIN_LONGFORM_WORDS:
        raise RuntimeError(f'Prayer script has only {doc.word_count} words; expand it before full-length production')
    out = OUTPUT_DIR / doc.slug
    out.mkdir(parents=True, exist_ok=True)
    audio = out / 'narration.mp3'
    try:
        # Speech is the expensive, deterministic step: on a retry the same script
        # text must not be paid for again in minutes and free-tier quota. The
        # sidecar records which text produced this file, so an edited script still
        # re-synthesises and an unchanged one is reused.
        # The fingerprint prefix is the delivery recipe version. v1/v2/v3
        # audio must never be reused — the recipe (what else reached the
        # model, and how) is what made those takes defective.
        from .gemini_tts import DELIVERY_RECIPE

        import hashlib

        speech_key = _fingerprint(DELIVERY_RECIPE, DEFAULT_MODEL, "Charon", doc.full_narration)
        cached = _cached_json(out / 'narration.json', speech_key)
        cached_ok = (cached and cached.get('engine') == DEFAULT_MODEL and
                     cached.get('voice') == 'Charon' and audio.is_file() and
                     cached.get('audio_sha256') == hashlib.sha256(audio.read_bytes()).hexdigest())
        if cached_ok:
            emit(f"reusing narration from the previous attempt ({cached.get('duration', 0):.0f}s)")
            engine = DEFAULT_MODEL
        else:
            # Even unchanged text may be spoken at different timings on a new take.
            # Never reuse an alignment produced for the previous audio file.
            (out / 'words.json').unlink(missing_ok=True)
            (out / 'narration.json').unlink(missing_ok=True)
            with stage("speech synthesis", f"{doc.word_count} words, Charon"):
                engine = _narrate(doc, audio)
        if engine != DEFAULT_MODEL:
            raise RuntimeError(f'Refusing narration engine {engine!r}; Gemini Charon is required')
        duration = _probe_duration(audio)
        if duration is None or duration < MIN_NARRATION_SECONDS:
            speaker = "Charon" if engine == DEFAULT_MODEL else engine
            raise RuntimeError(
                f'Actual {speaker} narration is {duration or 0:.0f}s; the channel needs '
                f'{MIN_NARRATION_SECONDS}s ({MIN_NARRATION_SECONDS // 60} minutes). '
                f'{doc.word_count} words is too short at {speaker}\'s pace — lengthen the script, '
                f'the floor is {MIN_LONGFORM_WORDS} words.')
        _write_json(out / 'narration.json',
                    {'key': speech_key, 'duration': duration, 'engine': engine,
                     'voice': 'Charon', 'audio_sha256': hashlib.sha256(audio.read_bytes()).hexdigest()})

        align_key = _fingerprint("align-v1", speech_key, duration)
        cached_words = _cached_json(out / 'words.json', align_key)
        if cached_words and cached_words.get('words'):
            words = [tuple(w) for w in cached_words['words']]
            emit(f"reusing the previous word alignment ({len(words)} words)")
        else:
            try:
                from . import prayer_alignment
                prayer_alignment.last_report.clear()
                with stage("speech alignment", f"{duration:.0f}s of audio"):
                    words = align(audio, doc.full_narration, Path(model_dir))
                aligned = dict(prayer_alignment.last_report)
                if aligned.get('retimed_words'):
                    emit(f"the recogniser was unsure of {aligned['retimed_words']} word(s) in "
                         f"{aligned['retimed_stretches']} place(s); each took the time between "
                         f"the certain words on either side")
            except ValueError:
                # Never publish a take whose spoken words failed alignment. Remove
                # the cached chunks so a later retry cannot reuse poisoned audio.
                _purge_corrupted_speech_artifacts(out)
                raise
            _write_json(out / 'words.json', {'key': align_key, 'words': [list(w) for w in words]})
        boundaries = [0.0]
        count = 0
        for scene in doc.scenes[:-1]:
            count += len(scene.narration.split())
            if count <= 0 or count >= len(words):
                raise RuntimeError('Scene boundary does not match aligned speech')
            boundaries.append(words[count - 1][2])
        boundaries.append(duration)
        durations = [b - a for a, b in zip(boundaries, boundaries[1:])]
        if any(d <= 0 for d in durations):
            raise RuntimeError('Invalid scene duration')
        from .assets import asset_fingerprints
        from .thumbnail_ctr import recent_longform_backdrops, recent_longform_visuals

        doc_key = str(doc.id or doc.slug or "").strip()
        channel_id = str(doc.channel or CONFIG.channel_id or "secret-place").strip() or "secret-place"
        recent_labels, recent_ids = recent_longform_backdrops(channel_id, limit=12)
        recent_visuals = recent_longform_visuals(channel_id, limit=8)
        used_scene_fps: set[str] = set(recent_visuals) | {
            x for x in recent_ids if str(x).startswith(("url:", "sha256:"))
        }
        asset_fp_map: dict[Path, list[str]] = {}
        video_fingerprints: set[str] = set()
        assets = []
        # A budget for the whole asset stage, not just per provider call. Eight
        # scenes x (search + download + licence scan) is normally a few minutes;
        # if a provider is throttling us it can be an hour of quiet retries, which
        # is one of the two places the 90-minute release step went on 2 November.
        # Fail at a named scene instead of at the step's cap.
        asset_budget = Deadline(stage_budget_seconds(1200), "asset fetch")
        for scene in doc.scenes:
            asset_budget.check(f"scene {scene.index}/{len(doc.scenes)}")
            with stage("asset fetch", f"scene {scene.index}/{len(doc.scenes)}"):
                # count=1 on purpose: this path renders exactly matches[0], so asking
                # for CONFIG.clips_per_scene (2) doubled both the provider searches
                # and the downloads for a second clip that was thrown away.
                matches = fetch_scene_assets(
                    scene.asset_query or scene.heading,
                    scene.index,
                    out / 'assets',
                    count=1,
                    target_width=1280,
                    target_height=720,
                    allow_generated=False,
                    exclude_sources=sorted(used_scene_fps),
                    selection_seed=f"{channel_id}:{doc_key}:scene-{scene.index}",
                )
            if not matches:
                raise RuntimeError(f'No licensed asset for scene {scene.index}')
            picked_asset = matches[0]
            fps = asset_fingerprints(picked_asset)
            if fps:
                asset_fp_map[picked_asset.path] = sorted(fps)
                used_scene_fps.update(fps)
                video_fingerprints.update(fps)
            assets.append(picked_asset.path)
        with stage("encode", f"{duration / 60:.1f} min, {len(doc.scenes)} scenes"):
            heartbeat = Heartbeat("encode", int(duration * 24))
            final = render(audio, list(zip(assets, durations)), words, duration,
                           out / f'{doc.slug}.mp4', timing_source='measured',
                           progress=heartbeat.tick,
                           hud_kicker=brand_hud(doc.channel)[0])
        # The bedtime channel's prayer is followed by hours of quiet music, so one
        # listener through the night is hours of watch time (pipeline/night_tail.py).
        # The prayer file is never changed; a failure there publishes it as before.
        night = None if dry_run else _add_night_tail(doc, final, assets, duration)
        if night:
            final = Path(night['video'])
        # Thumbnails come from the CTR pack, never from the card generator: it enforces
        # mobile legibility, contrast, safe zones and visibility against YouTube's
        # dark-mode page, and writes a report so the run page shows the numbers.
        # See docs/THUMBNAIL_RESEARCH.md.
        with stage("thumbnail pack", "3 concepts"):
            backdrop_path, backdrop_label, backdrop_id = _resolve_longform_backdrop(
                doc,
                assets,
                out,
                asset_fp_map=asset_fp_map,
                recent_labels=recent_labels,
                recent_ids=recent_ids,
                recent_visuals=recent_visuals,
            )
            thumb_reports = generate_ctr_pack(out / "thumbnails",
                                              hero_override=doc.meta.get("thumb_text"),
                                              doc_key=doc.id or doc.slug,
                                              backdrop=backdrop_path,
                                              channel_id=doc.channel,
                                              backdrop_label=backdrop_label,
                                              backdrop_id=backdrop_id)
        for report in thumb_reports:
            mobile_preview(report.path, report.path.with_name(report.path.stem + "_mobile.png"))
        # The pack has always rendered three different concepts and uploaded the
        # first one every time, so the other two were never on screen and the
        # choice between them was never tested. This release takes its turn in a
        # rotation instead (pipeline/thumbnail_campaign.py); the receipt records
        # which concept went live so the click rate that follows can be read per
        # concept.
        from .thumbnail_campaign import concept_decision, rotation_report

        # The campaign measures a click rate per concept every day; before
        # 25 November 2026 nothing read it and every release just took its turn in
        # the rotation. `concept_decision` returns the measured winner once every
        # concept has cleared the impression floor, and the rotation's answer until
        # then, and says which of the two it did.
        decision = concept_decision(doc.id or doc.slug)
        concept = decision["concept"]
        # The pack's reports name their concept in ``variant``; a stand-in passed by a
        # test or a caller may not carry one, and is taken as the first concept.
        chosen = next((r for r in thumb_reports
                       if str(getattr(r, "variant", "")) == concept), thumb_reports[0])
        live_concept = str(getattr(chosen, "variant", "") or concept)
        live_backdrop = str(getattr(chosen, "backdrop", None) or backdrop_label or "").strip() or None
        live_backdrop_id = str(getattr(chosen, "backdrop_id", None) or backdrop_id or "").strip() or None
        print(f"[thumbnail] {doc.id or doc.slug}: concept '{live_concept}' goes live "
              f"({decision['source']}) backdrop={live_backdrop or 'procedural'} "
              f"{rotation_report(doc.id or doc.slug)['sequence']}")
        (out / "thumbnails" / "report.json").write_text(
            json.dumps([r.as_dict() for r in thumb_reports], indent=2), encoding="utf-8")
        thumbs = [chosen.path] + [r.path for r in thumb_reports if r is not chosen]
        pack = write_metadata_pack(doc, durations, out)
        if night:
            from .night_tail import describe as describe_night

            pack = describe_night(pack, prayer_seconds=duration,
                                  total_seconds=night['total_seconds'])
        from .captions import write_srt_file
        srt_path = write_srt_file(out / 'captions.en.srt', words, doc.full_narration, duration=duration)
        result = {'id': doc.id, 'slug': doc.slug, 'video': str(final), 'thumbnail': str(thumbs[0]),
                  'captions': str(srt_path) if srt_path else '',
                  'duration_seconds': duration, 'tts_engine': engine, 'dry_run': dry_run}
        if night:
            result.update(duration_seconds=night['total_seconds'], prayer_seconds=duration,
                          night_tail=night)
        if not dry_run:
            from .upload import upload
            with stage("upload", "YouTube"):
                up = upload(doc, final, thumbs[0], privacy=doc.meta.get('privacy'),
                            publish_at=doc.meta.get('publish_at'), description=pack.get('description'),
                            caption_path=srt_path, tags=pack.get('tags'))
            if not up.video_id:
                raise RuntimeError('YouTube returned no video ID; queue unchanged')
            # Persist the receipt before any nonessential notification.
            # A duplicate-prevented upload points to an existing video. The take
            # rendered here did not produce it, so do not invent its voice or claim
            # that this attempt applied a thumbnail.
            is_new_upload = up.privacy_status != 'duplicate_prevented'
            recovered_video = None
            if not is_new_upload:
                from .upload import inspect_existing_longform
                recovered_video = inspect_existing_longform(up.video_id, doc.title)
            extra: dict = {}
            if night and is_new_upload:
                extra.update({
                    'prayer_seconds': round(duration, 1),
                    'duration_seconds': round(night['total_seconds'], 1),
                })
            if is_new_upload and video_fingerprints:
                extra['longform_visual_fingerprints'] = sorted(video_fingerprints)
            _mark_job_uploaded(path, doc, up.video_id,
                               getattr(up, 'thumbnail_status', 'not_requested') if is_new_upload else 'not_requested',
                               # Which of the pack's three concepts went live, so the
                               # click rate that follows can be read per concept
                               # (pipeline/thumbnail_campaign.py).
                               thumbnail_concept=live_concept if is_new_upload else None,
                               thumbnail_backdrop=live_backdrop if is_new_upload else None,
                               thumbnail_backdrop_id=live_backdrop_id if is_new_upload else None,
                               # The real length of the file that was uploaded, so a
                               # receipt says what the video is and not what the
                               # script was planned at (pipeline/growth_score.py).
                               duration_seconds=(night['total_seconds'] if night else duration)
                               if is_new_upload else None,
                               narration_engine=engine if is_new_upload else None,
                               narration_voice='Charon' if is_new_upload else None,
                               recovered_video=recovered_video,
                               scheduled_for=(getattr(up, 'scheduled_for', '') or None) if is_new_upload else None,
                               pinned_comment=getattr(up, 'pinned_comment', None) if is_new_upload else None,
                               # Kept so a later metadata sync (a retitle) still says
                               # what follows the prayer, plus visual fingerprints for
                               # thumbnail and B-roll diversity on later videos.
                               extra_fields=(extra or None))
            result.update(video_id=up.video_id, watch_url=up.watch_url,
                          privacy_status=up.privacy_status, uploaded=up.privacy_status != 'duplicate_prevented')
            if is_new_upload and getattr(up, 'scheduled_for', ''):
                result['scheduled_for'] = up.scheduled_for
            if result['uploaded']:
                _open_release_ticket(doc, up.watch_url, up.privacy_status, up.video_id)
        (out / 'job_result.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        return result
    except (GeminiQuotaExceededError, QuotaExceededError) as exc:
        reset = getattr(exc, 'reset_utc', None)
        if not dry_run:
            pause_longform_job_on_quota(path, str(exc), reset)
        return {'job': doc.id, 'status': 'quota_paused', 'quota_reset_utc': reset.isoformat() if reset else None}
