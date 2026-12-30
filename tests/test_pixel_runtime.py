"""Stopps, Resumption und fehlende Messwerte – nie am eigenen Lernstand testen."""
from contextlib import redirect_stdout
import io
from pathlib import Path
import signal
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from genesis import pixel_session
from genesis.pixel_endurance import compute
from genesis.pixel_life import Life


class RuntimeTests(unittest.TestCase):
    def test_controlled_stop_after_autosave_and_resume(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            seed = 913
            folder = root/f"welt-replay-{seed}"
            previous = signal.getsignal(signal.SIGINT)
            calls = 0

            def clock(_delay):
                nonlocal calls
                calls += 1
                if calls == 240:
                    self.assertEqual(pixel_session.latest(folder, seed, "replay").tick, 240)
                if calls == 251:
                    handler = signal.getsignal(signal.SIGINT)
                    self.assertIsNot(handler, previous)
                    handler(signal.SIGINT, None)
                if calls > 251:
                    self.fail("Stoppsignal ignoriert")

            with patch.object(pixel_session.time, "sleep", side_effect=clock):
                pixel_session.run(root, seed, "replay", continuous=True)
            self.assertIs(signal.getsignal(signal.SIGINT), previous)
            self.assertEqual(pixel_session.latest(folder, seed, "replay").tick, 251)
            pixel_session.run(root, seed, "replay", steps=41)
            restored = pixel_session.latest(folder, seed, "replay")
            reference = Life(seed)
            for _ in range(292):
                reference.step()
            self.assertEqual(pixel_session.stable_json(restored.state()),
                             pixel_session.stable_json(reference.state()))

    def test_missing_phases_must_not_look_like_valid_results(self):
        with self.assertRaises(ValueError):
            compute([])
