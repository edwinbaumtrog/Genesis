"""G5 · Reizkontrolle, Paarsymmetrie und vollständige Auswertung."""
import tempfile
import unittest
from pathlib import Path

from genesis.audit04 import rows_for
from genesis.hidden_world import world
from genesis.observer import Observer, Trainer
from genesis.trace_exam import GAPS, sequence, measure
from genesis.hidden_exam import learn, stream


class TraceTests(unittest.TestCase):
    def test_only_first_and_last_targets_differ(self):
        for gap in GAPS:
            seen = set()
            for pair in range(4):
                xs = sequence(88, pair, gap)
                self.assertEqual(len(xs), gap+2)
                seen.add((xs[0][0], xs[-1][0]))
                tasks = [world(xs,[room]*len(xs),"pair") for room in range(2)]
                self.assertEqual(tasks[0][1:-1], tasks[1][1:-1])
                for i in (0,-1):
                    self.assertEqual(tasks[0][i][0], tasks[1][i][0])
                    self.assertEqual(tasks[0][i][1], -tasks[1][i][1])
            self.assertEqual(len(seen), 4)

    def test_signal_from_first_door_can_be_swapped(self):
        net = Observer.new(150, "gated")
        xs = sequence(32, 0, 18)
        a,b = [world(xs,[room]*len(xs),"sym") for room in range(2)]
        a[0] = (xs[0], -a[0][1])
        self.assertEqual(list(stream(net,a))[-1][3],list(stream(net,b))[-1][3])

    def test_baselines_and_frozen_weights(self):
        trainer = Trainer(917)
        learn(trainer, 24)
        before = trainer.state()
        for hit, inverted, reset in measure(trainer.net, 3, 8).values():
            self.assertEqual(hit+inverted,1)
            self.assertEqual(reset,0.5)
        self.assertEqual(before,trainer.state())
        with self.assertRaises(ValueError):
            measure(trainer.net, 3, 5)
        with self.assertRaises(ValueError):
            sequence(1,1,19)

    def test_audit_rejects_missing_or_duplicate_measurements(self):
        with tempfile.TemporaryDirectory() as name:
            path = Path(name)/"trace.csv"
            for ids in ((1,), (1,1,2), (1,2,3)):
                path.write_text("seed,gap,correct\n"+"".join(f"{i},2,0.5\n" for i in ids))
                with self.assertRaises(ValueError):
                    rows_for(path, ("seed",), {(1,), (2,)})


if __name__ == "__main__":
    unittest.main()
