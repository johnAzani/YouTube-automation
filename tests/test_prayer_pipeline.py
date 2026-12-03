import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch, MagicMock
from types import SimpleNamespace

from pipeline.prayer_pipeline import produce, _narrate
from pipeline.script_doc import ScriptDoc, Scene


class RetryEconomyTests(unittest.TestCase):
    """A release that fails at minute 89 must not repay for speech or alignment.

    On 2 November 0017 was rendered three times and published none of them: each
    attempt re-synthesised 888 words of Charon narration and re-ran the alignment
    model before starting the encode it would never finish.
    """

    def setUp(self):
        lookup = patch('pipeline.prayer_pipeline.already_published', return_value=None)
        lookup.start()
        self.addCleanup(lookup.stop)

    def _produce(self, root, model):
        (root / 'test' / 'thumbnails').mkdir(parents=True, exist_ok=True)
        doc = ScriptDoc(root/'job.md', {'id': 'test', 'slug': 'test', 'title': 'Test',
                                         'status': 'approved', 'format': 'longform',
                                         'niche': 'prayer', 'voice': 'Charon',
                                         'thumb_text': 'BE STILL'},
                        [Scene(1, 'One', 'hello ' * 900)])
        asset = root/'image.jpg'; asset.write_bytes(b'a')
        output = root/'out.mp4'; output.write_bytes(b'b')
        thumbnail = root/'thumb.jpg'; thumbnail.write_bytes(b'c')
        up = SimpleNamespace(video_id='abc', watch_url='https://youtu.be/abc',
                             privacy_status='public')
        words = [('hello', i * .4, i * .4 + .3) for i in range(900)]
        with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), \
             patch('pipeline.prayer_pipeline.enforce'), \
             patch('pipeline.run._require_production_prerequisites'), \
             patch('pipeline.prayer_pipeline.get_gemini_api_key', return_value='fake'), \
             patch('pipeline.prayer_pipeline.importlib.util.find_spec', return_value=True), \
             patch('pipeline.prayer_pipeline.OUTPUT_DIR', root), \
             patch('pipeline.prayer_pipeline.synthesize_gemini_audio',
                   side_effect=lambda *a, **k: (root / 'test' / 'narration.mp3').write_bytes(b'x')) as tts, \
             patch('pipeline.prayer_pipeline._probe_duration', return_value=301), \
             patch('pipeline.prayer_pipeline.align', return_value=words) as align, \
             patch('pipeline.assets.fetch_scene_assets',
                   return_value=[SimpleNamespace(path=asset)]) as fetch, \
             patch('pipeline.prayer_pipeline.render', return_value=output) as renderer, \
             patch('pipeline.thumbnail_ctr.generate_ctr_pack',
                   return_value=[SimpleNamespace(path=thumbnail, as_dict=lambda: {})]), \
             patch('pipeline.thumbnail_studio.mobile_preview'), \
             patch('pipeline.metadata.write_metadata_pack', return_value={'description': 'prayer'}), \
             patch('pipeline.upload.upload', return_value=up), \
             patch('pipeline.run._mark_job_uploaded'), \
             patch('pipeline.run._open_release_ticket'):
            produce(root/'job.md', False, model)
        return tts, align, fetch, renderer

    def test_a_second_attempt_reuses_speech_and_alignment(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root / 'model'; model.mkdir()
            (model/'model.bin').write_bytes(b'local')
            tts1, align1, fetch1, render1 = self._produce(root, model)
            tts2, align2, fetch2, render2 = self._produce(root, model)
            self.assertTrue(tts1.called and align1.called)
            self.assertFalse(tts2.called, "speech must not be paid for twice")
            self.assertFalse(align2.called, "alignment must not be recomputed")
            # the render still happens; that is the part that was never finished
            self.assertTrue(render2.called)

    def test_tampered_audio_is_resynthesized_and_realigned(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root / 'model'; model.mkdir()
            (model/'model.bin').write_bytes(b'local')
            self._produce(root, model)
            (root / 'test' / 'narration.mp3').write_bytes(b'tampered')
            tts, align, _, _ = self._produce(root, model)
            self.assertTrue(tts.called)
            self.assertTrue(align.called, 'a new take must not reuse old word timings')

    def test_the_renderer_is_handed_a_progress_callback(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root / 'model'; model.mkdir()
            (model/'model.bin').write_bytes(b'local')
            _, _, _, renderer = self._produce(root, model)
            self.assertTrue(callable(renderer.call_args.kwargs.get("progress")))

    def test_only_one_asset_is_fetched_per_scene(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root / 'model'; model.mkdir()
            (model/'model.bin').write_bytes(b'local')
            _, _, fetch, _ = self._produce(root, model)
            self.assertEqual(fetch.call_args.kwargs.get("count"), 1,
                             "count=2 downloaded a second clip that was thrown away")

    def test_an_edited_script_speaks_again(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root / 'model'; model.mkdir()
            (model/'model.bin').write_bytes(b'local')
            self._produce(root, model)
            # change the script text: the fingerprint must no longer match
            doc_words = 'different ' * 900
            tts, align, _, _ = self._produce_with_text(root, model, doc_words)
            self.assertTrue(tts.called)
            self.assertTrue(align.called)

    def _produce_with_text(self, root, model, narration):
        (root / 'test' / 'thumbnails').mkdir(parents=True, exist_ok=True)
        doc = ScriptDoc(root/'job.md', {'id': 'test', 'slug': 'test', 'title': 'Test',
                                         'status': 'approved', 'format': 'longform',
                                         'niche': 'prayer', 'voice': 'Charon'},
                        [Scene(1, 'One', narration)])
        asset = root/'image.jpg'; asset.write_bytes(b'a')
        output = root/'out.mp4'; output.write_bytes(b'b')
        thumbnail = root/'thumb.jpg'; thumbnail.write_bytes(b'c')
        up = SimpleNamespace(video_id='abc', watch_url='https://youtu.be/abc',
                             privacy_status='public')
        words = [(w, i * .4, i * .4 + .3) for i, w in enumerate(narration.split())]
        with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), \
             patch('pipeline.prayer_pipeline.enforce'), \
             patch('pipeline.run._require_production_prerequisites'), \
             patch('pipeline.prayer_pipeline.get_gemini_api_key', return_value='fake'), \
             patch('pipeline.prayer_pipeline.importlib.util.find_spec', return_value=True), \
             patch('pipeline.prayer_pipeline.OUTPUT_DIR', root), \
             patch('pipeline.prayer_pipeline.synthesize_gemini_audio',
                   side_effect=lambda *a, **k: (root / 'test' / 'narration.mp3').write_bytes(b'x')) as tts, \
             patch('pipeline.prayer_pipeline._probe_duration', return_value=301), \
             patch('pipeline.prayer_pipeline.align', return_value=words) as align, \
             patch('pipeline.assets.fetch_scene_assets',
                   return_value=[SimpleNamespace(path=asset)]), \
             patch('pipeline.prayer_pipeline.render', return_value=output), \
             patch('pipeline.thumbnail_ctr.generate_ctr_pack',
                   return_value=[SimpleNamespace(path=thumbnail, as_dict=lambda: {})]), \
             patch('pipeline.thumbnail_studio.mobile_preview'), \
             patch('pipeline.metadata.write_metadata_pack', return_value={'description': 'prayer'}), \
             patch('pipeline.upload.upload', return_value=up), \
             patch('pipeline.run._mark_job_uploaded'), \
             patch('pipeline.run._open_release_ticket'):
            produce(root/'job.md', False, model)
        return tts, align, None, None


class PrayerPipelineTests(unittest.TestCase):
    def setUp(self):
        lookup = patch('pipeline.prayer_pipeline.already_published', return_value=None)
        lookup.start()
        self.addCleanup(lookup.stop)

    def test_full_path_uses_approved_renderer_and_marks_confirmed_upload(self):
        from pipeline.thumbnail_ctr import generate_ctr_pack as real_ctr_pack
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root / 'model'; model.mkdir(); (model/'model.bin').write_bytes(b'local')
            doc = ScriptDoc(root/'job.md', {'id': 'test', 'slug': 'test', 'title': 'Test', 'status': 'approved', 'format': 'longform', 'niche': 'prayer', 'voice': 'Charon'}, [Scene(1, 'One', 'hello ' * 900)])
            asset = root/'image.jpg'; asset.write_bytes(b'a')
            output = root/'out.mp4'; output.write_bytes(b'b')
            thumbnail = root/'thumb.jpg'; thumbnail.write_bytes(b'c')
            upload = SimpleNamespace(video_id='abc', watch_url='https://youtu.be/abc', privacy_status='public')
            words = [('hello', i * .4, i * .4 + .3) for i in range(900)]
            with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), patch('pipeline.prayer_pipeline.enforce'), \
                 patch('pipeline.run._require_production_prerequisites'), patch('pipeline.prayer_pipeline.get_gemini_api_key', return_value='fake'), \
                 patch('pipeline.prayer_pipeline.importlib.util.find_spec', return_value=True), patch('pipeline.prayer_pipeline.OUTPUT_DIR', root), \
                 patch('pipeline.prayer_pipeline.synthesize_gemini_audio', side_effect=lambda text, audio, **kw: audio.write_bytes(b'charon')) as tts, patch('pipeline.prayer_pipeline._probe_duration', return_value=301), \
                 patch('pipeline.prayer_pipeline.align', return_value=words), patch('pipeline.assets.fetch_scene_assets', return_value=[SimpleNamespace(path=asset)]), \
                 patch('pipeline.prayer_pipeline.render', return_value=output) as renderer, patch('pipeline.thumbnail.generate_thumbnail_variants', side_effect=AssertionError('produce must not use the retired card generator')), \
                 patch('pipeline.thumbnail_ctr.generate_ctr_pack', wraps=real_ctr_pack) as pack, \
                 patch('pipeline.metadata.write_metadata_pack', return_value={'description':'prayer'}), patch('pipeline.upload.upload', return_value=upload), \
                 patch('pipeline.upload.inspect_existing_longform', return_value={'video_id':'abc', 'privacy_status':'public', 'upload_status':'processed', 'published_at':'2026-11-01T12:00:00Z'}), \
                 patch('pipeline.run._mark_job_uploaded') as mark, patch('pipeline.run._open_release_ticket'):
                result = produce(root/'job.md', False, model)
                self.assertTrue(result['uploaded'])
                mark.assert_called_once()
                self.assertEqual(mark.call_args.args[3], 'not_requested')
                self.assertEqual(mark.call_args.kwargs['narration_engine'], 'gemini-3.8-flash-tts')
                self.assertEqual(mark.call_args.kwargs['narration_voice'], 'Charon')
                mark.reset_mock()
                upload.privacy_status = 'duplicate_prevented'
                duplicate = produce(root/'job.md', False, model)
                self.assertFalse(duplicate['uploaded'])
                self.assertIsNone(mark.call_args.kwargs['narration_engine'])
                self.assertIsNone(mark.call_args.kwargs['narration_voice'])
            self.assertTrue(result['uploaded'])
            self.assertEqual(tts.call_args.kwargs['voice'], 'Charon')
            self.assertEqual(tts.call_args.kwargs['model'], 'gemini-3.8-flash-tts')
            self.assertEqual(renderer.call_args.kwargs['timing_source'], 'measured')
            # The HUD's top line is the channel's own name, never a hardcoded one:
            # this doc has no `channel:`, so it is The Secret Place.
            self.assertEqual(renderer.call_args.kwargs['hud_kicker'], 'THE SECRET PLACE')
            # The live path must reach the CTR pack, which is the only renderer that
            # takes a channel and paints that channel's own grade. The AssertionError
            # mock above fails loudly if produce is ever re-wired to the retired card
            # generator, and `channel_id` here fails if the pack is ever called with
            # None (which would silently paint the night palette on all ten channels).
            self.assertTrue(pack.called, "produce never rendered a thumbnail pack")
            self.assertEqual(pack.call_args.kwargs['channel_id'], doc.channel)
            self.assertIsNotNone(pack.call_args.kwargs['channel_id'])
            self.assertIsNone(pack.call_args.kwargs['hero_override'])
            # Which of the three concepts goes live is decided by
            # pipeline/thumbnail_campaign.py, not always the first one: uploading
            # `hook` every time left the other two untested forever. The decision
            # itself has two sources — the rotation, until a concept has enough
            # measured impressions to compare, and then the measured winner — so
            # the assertion follows `concept_decision`, which is what the live
            # path actually calls. Asserting against `concept_for` alone would
            # have failed as soon as a concept cleared the impression floor.
            from pipeline.thumbnail_campaign import concept_decision
            expected = f"thumbnail_{concept_decision(doc.id)['concept']}.jpg"
            self.assertTrue(result['thumbnail'].endswith(expected),
                            f"thumbnail came from {result['thumbnail']}, expected {expected}")
            mark.assert_called_once()
            self.assertEqual(mark.call_args.args[3], 'not_requested')

    def test_short_script_fails_before_tts(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); model = root/'model'; model.mkdir(); (model/'model.bin').write_bytes(b'x')
            doc = ScriptDoc(root/'job.md', {'status':'approved','format':'longform','niche':'prayer','voice':'Charon'}, [Scene(1,'One','hello')])
            with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), patch('pipeline.prayer_pipeline.enforce'), \
                 patch('pipeline.run._require_production_prerequisites'), patch('pipeline.prayer_pipeline.get_gemini_api_key', return_value='fake'), \
                 patch('pipeline.prayer_pipeline.importlib.util.find_spec', return_value=True), patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as tts:
                with self.assertRaisesRegex(RuntimeError, 'expand it'):
                    produce(root/'job.md', False, model)
                tts.assert_not_called()

    def test_missing_alignment_never_calls_tts(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = ScriptDoc(root/'job.md', {'status':'approved','format':'longform','niche':'prayer','voice':'Charon'}, [Scene(1,'One','hello ' * 900)])
            with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), patch('pipeline.prayer_pipeline.enforce'), \
                 patch('pipeline.run._require_production_prerequisites'), patch('pipeline.prayer_pipeline.get_gemini_api_key', return_value='fake'), \
                 patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as tts:
                with self.assertRaisesRegex(RuntimeError, 'alignment model'):
                    produce(root/'job.md', False, root/'missing-model')
                tts.assert_not_called()

    def test_existing_published_record_fails_before_tts(self):
        """A published record for the same job file must stop the run before
        any synthesis: on 5 November 2026 job 0036 rendered 52 minutes and
        uploaded, then failed when the receipt move refused to overwrite a
        stale record resurrected by a monitor snapshot."""
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            doc = ScriptDoc(root/'job.md', {'id': 'test', 'status': 'approved', 'format': 'longform', 'niche': 'prayer', 'voice': 'Charon'}, [Scene(1, 'One', 'hello ' * 900)])
            published_dir = root / 'published'
            published_dir.mkdir()
            (published_dir / 'job.md').write_text('status: published')
            with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), \
                 patch('pipeline.prayer_pipeline.enforce'), \
                 patch('pipeline.run._require_production_prerequisites'), \
                 patch('pipeline.run.PUBLISHED_DIR', published_dir), \
                 patch('pipeline.prayer_pipeline.get_gemini_api_key', return_value='fake'), \
                 patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as tts:
                with self.assertRaisesRegex(RuntimeError, 'already exists'):
                    produce(root/'job.md', False, root/'model')
            tts.assert_not_called()

    def test_same_published_id_with_different_slug_fails_before_tts(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            path = root / '0098-new.md'
            doc = ScriptDoc(path, {'id':'0098', 'status':'approved', 'format':'longform',
                                   'niche':'prayer', 'voice':'Charon'}, [Scene(1, 'One', 'hello ' * 900)])
            published = root / 'published'; published.mkdir()
            (published / '0098-old.md').write_text('record')
            with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), \
                 patch('pipeline.prayer_pipeline.enforce'), \
                 patch('pipeline.run._require_production_prerequisites'), \
                 patch('pipeline.run.PUBLISHED_DIR', published), \
                 patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as tts:
                with self.assertRaisesRegex(RuntimeError, 'already exists'):
                    produce(path, False, root / 'model')
                tts.assert_not_called()

    def test_unavailable_precheck_leaves_queue_without_synthesizing(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp); path = root / '0098-test.md'
            path.write_text('queue must remain unchanged')
            doc = ScriptDoc(path, {'id':'0098', 'status':'approved', 'format':'longform',
                                   'niche':'prayer', 'voice':'Charon'}, [Scene(1, 'One', 'hello ' * 900)])
            with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), \
                 patch('pipeline.prayer_pipeline.enforce'), \
                 patch('pipeline.run._require_production_prerequisites'), \
                 patch('pipeline.run.PUBLISHED_DIR', root / 'published'), \
                 patch('pipeline.prayer_pipeline.already_published', side_effect=RuntimeError('lookup unavailable')), \
                 patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as tts:
                with self.assertRaisesRegex(RuntimeError, 'lookup unavailable'):
                    produce(path, False, root / 'model')
                tts.assert_not_called()
                self.assertEqual(path.read_text(), 'queue must remain unchanged')

    def test_wrong_voice_is_rejected_before_tts(self):
        doc = ScriptDoc(Path('job.md'), {'status':'approved','format':'longform','niche':'prayer','voice':'Other'}, [Scene(1,'One','hello')])
        with patch('pipeline.prayer_pipeline.parse_script', return_value=doc), \
             patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as tts:
            with self.assertRaisesRegex(RuntimeError, 'Charon'):
                produce(Path('job.md'), False, Path('model'))
            tts.assert_not_called()


class LockedNarrationTests(unittest.TestCase):
    def _doc(self):
        return SimpleNamespace(full_narration="word " * 900, word_count=900)

    def test_gemini_failure_never_substitutes_voice(self):
        with TemporaryDirectory() as tmp, \
             patch('pipeline.prayer_pipeline.synthesize_gemini_audio', side_effect=RuntimeError("no audio")), \
             patch('pipeline.tts.synthesize_edge') as edge:
            with self.assertRaisesRegex(RuntimeError, "no audio"):
                _narrate(self._doc(), Path(tmp) / "narration.mp3")
            edge.assert_not_called()

    def test_quota_failure_propagates(self):
        from pipeline.quota_handler import GeminiQuotaExceededError
        with TemporaryDirectory() as tmp, \
             patch('pipeline.prayer_pipeline.synthesize_gemini_audio', side_effect=GeminiQuotaExceededError("daily limit")):
            with self.assertRaises(GeminiQuotaExceededError):
                _narrate(self._doc(), Path(tmp) / "narration.mp3")

    def test_success_records_the_locked_model(self):
        from pipeline.gemini_tts import DEFAULT_MODEL
        with TemporaryDirectory() as tmp, \
             patch('pipeline.prayer_pipeline.synthesize_gemini_audio') as gemini:
            self.assertEqual(_narrate(self._doc(), Path(tmp) / "narration.mp3"), DEFAULT_MODEL)
            self.assertEqual(gemini.call_args.kwargs['voice'], 'Charon')
            self.assertEqual(gemini.call_args.kwargs['model'], DEFAULT_MODEL)
