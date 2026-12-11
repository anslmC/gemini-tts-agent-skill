"""Cache tests for tts.synthesize (stdlib unittest, no network, no API key)."""

from __future__ import annotations

import sys
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import tts  # noqa: E402


class FakeClient:
    """Counts generate_content calls; returns distinct bytes per call."""

    def __init__(self) -> None:
        self.calls = 0

        def generate_content(model=None, contents=None, config=None):
            self.calls += 1
            payload = f"AUDIO-CALL-{self.calls}".encode()
            part = SimpleNamespace(
                inline_data=SimpleNamespace(data=payload, mime_type="audio/wav")
            )
            return SimpleNamespace(
                candidates=[SimpleNamespace(content=SimpleNamespace(parts=[part]))]
            )

        self.models = SimpleNamespace(generate_content=generate_content)


class CacheTests(unittest.TestCase):
    def setUp(self) -> None:
        self._tmp = tempfile.TemporaryDirectory()
        self.root = Path(self._tmp.name)
        self.out_dir = self.root / "out"
        self.cache_dir = self.root / "cache"
        self.client = FakeClient()

    def tearDown(self) -> None:
        self._tmp.cleanup()

    def synth(self, name="a.wav", **overrides):
        kwargs = dict(
            text="Hello world",
            speaker="Kore",
            style="cheerful and friendly",
            output_name=name,
            output_dir=self.out_dir,
            cache_dir=self.cache_dir,
            client=self.client,
        )
        kwargs.update(overrides)
        return tts.synthesize(**kwargs)

    def test_rerun_same_text_and_voice_hits_cache_without_api_call(self):
        first = self.synth("a.wav")
        second = self.synth("b.wav")  # different filename, same line+voice
        self.assertEqual(first["cache"], "miss")
        self.assertEqual(second["cache"], "hit")
        self.assertEqual(self.client.calls, 1)
        self.assertEqual(
            (self.out_dir / "b.wav").read_bytes(), (self.out_dir / "a.wav").read_bytes()
        )
        self.assertEqual(Path(second["cache_path"]).name, Path(first["cache_path"]).name)

    def test_cache_key_changes_with_voice_text_style_expression_and_model(self):
        self.synth("base.wav")
        variants = [
            dict(synth_kwargs=dict(speaker="Puck")),
            dict(synth_kwargs=dict(text="Hello world!")),
            dict(synth_kwargs=dict(style="calm")),
            dict(synth_kwargs=dict(style=None)),
            dict(synth_kwargs=dict(expression="<chuckle>")),
            dict(synth_kwargs=dict(model="some-other-model")),
        ]
        for i, variant in enumerate(variants):
            with self.subTest(variant=variant):
                before = self.client.calls
                result = self.synth(f"v{i}.wav", **variant["synth_kwargs"])
                self.assertEqual(result["cache"], "miss")
                self.assertEqual(self.client.calls, before + 1)

    def test_speaker_case_is_normalized_in_cache_key(self):
        self.synth("a.wav", speaker="Kore")
        result = self.synth("b.wav", speaker="kore")
        self.assertEqual(result["cache"], "hit")
        self.assertEqual(self.client.calls, 1)

    def test_no_cache_bypasses_lookup_and_store(self):
        self.synth("a.wav", use_cache=False)
        second = self.synth("b.wav", use_cache=False)
        self.assertEqual(second["cache"], "disabled")
        self.assertEqual(self.client.calls, 2)
        self.assertFalse(self.cache_dir.exists() and any(self.cache_dir.iterdir()))

    def test_empty_cache_entry_is_treated_as_miss(self):
        self.synth("a.wav")
        cache_files = list(self.cache_dir.glob("*.wav"))
        self.assertEqual(len(cache_files), 1)
        cache_files[0].write_bytes(b"")  # corrupt/partial entry
        result = self.synth("b.wav")
        self.assertEqual(result["cache"], "miss")
        self.assertEqual(self.client.calls, 2)

    def test_existing_output_file_still_refused_before_cache(self):
        self.synth("a.wav")
        with self.assertRaises(tts.TTSValidationError):
            self.synth("a.wav")  # same target name: never-overwrite unchanged
        self.assertEqual(self.client.calls, 1)

    def test_cli_parser_accepts_cache_flags(self):
        parser = tts._build_parser()
        args = parser.parse_args(
            ["--text", "hi", "--speaker", "Kore", "--no-cache", "--cache-dir", "x"]
        )
        self.assertTrue(args.no_cache)
        self.assertEqual(args.cache_dir, "x")
        defaults = parser.parse_args(["--text", "hi", "--speaker", "Kore"])
        self.assertFalse(defaults.no_cache)
        self.assertIsNone(defaults.cache_dir)


if __name__ == "__main__":
    unittest.main()
