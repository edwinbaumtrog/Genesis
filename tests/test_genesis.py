"""Regressionstests ohne externe Testbibliothek."""
import json
import unittest
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory

from genesis import agent, memory, transfer
from genesis.checks import cold_predictions, feedback
from genesis.model import Net
from genesis.session import load_latest, live, save_snapshot


class LearningTests(unittest.TestCase):
    def test_two_doors(self):
        before, first, second = memory.doors()
        self.assertEqual(before["first"], 0)
        self.assertEqual(first["weights"], [.5] * 4)
        self.assertEqual(first["second"], .5)
        self.assertEqual(second["first"], .25)
        self.assertEqual(second["second"], -1)

    def test_gradients_by_finite_differences(self):
        model = Net.mlp(3, 4, Random(12))
        x = [0.25, -0.75, 1]
        updated = Net(**model.state())
        updated.learn(x, -1, 0.02)

        def loss():
            return 0.5 * (model.score(x) + 1)**2

        for old, new in zip([model.out, *model.hidden], [updated.out, *updated.hidden], strict=True):
            for i, original in enumerate(old):
                old[i] = original + 1e-6
                high = loss()
                old[i] = original - 1e-6
                low = loss()
                old[i] = original
                self.assertAlmostEqual((original-new[i])/0.02, (high-low)/2e-6, places=7)

    def test_correct_feedback_both_actions(self):
        for chosen in (-1, 1):
            self.assertEqual(feedback(chosen, True), chosen)
            self.assertEqual(feedback(chosen, False), -chosen)

    def test_orthogonality(self):
        self.assertEqual(memory.orthogonal(), 1.0)

    def test_parameter_swap_cold(self):
        left = Net.linear(2)
        right = Net.linear(2)
        x = [1, 0]
        left.learn(x, -1)
        right.learn(x, 1)
        left.out, right.out = right.out, left.out
        predictions = cold_predictions([(n.state(), [x]) for n in (left, right)])
        self.assertEqual(predictions, [[1.0], [-1.0]])

    def test_g0_controls(self):
        out, rows = memory.run(20261229, 100)
        self.assertEqual(len(rows), 500)
        self.assertEqual(out["curve"][0]["delta"]["mean"], 1.0)
        for point in out["curve"]:
            self.assertAlmostEqual(point["delta"]["mean"], point["theory"], delta=0.075)
            self.assertEqual(point["B_off"]["mean"], 0)
            self.assertEqual(point["A"]["mean"], 0)
        for row in rows:
            self.assertAlmostEqual(row["C"] + row["reverse"], 2 * row["skip"], places=11)

    def test_transfer_controls(self):
        result, _ = transfer.run(321, 4)
        for name in ("frozen", "lookup", "blind"):
            self.assertEqual(result[name]["mean"], 0.5)
        self.assertEqual(result["oracle"]["mean"], 1.0)

    def test_output_only(self):
        base = transfer.pretrained(Random(39))
        state = base.state()
        update = transfer.one_event(base, [1, .2, .3, -.4], False, head_only=True)
        self.assertEqual(update.hidden, base.hidden)
        self.assertNotEqual(update.out, base.out)
        self.assertEqual(state, base.state())


class LifeTests(unittest.TestCase):
    def test_progress_not_error(self):
        self.assertEqual(agent.priority([10, 10, 10, 10], "progress"), 0)
        self.assertEqual(agent.priority([9, 7, 3, 1], "progress"), 6)
        self.assertEqual(agent.priority([9, 7, 3, 1], "error"), 2)

    def test_balanced_orientation_and_no_exam_updates(self):
        learner = agent.Agent.new(16)
        for _ in range(12):
            learner.step()
        self.assertEqual(learner.counts, [4, 4, 4])
        state = learner.state()
        a = agent.evaluate(learner, "independent")
        b = agent.evaluate(learner, "independent", -1)
        self.assertEqual(state, learner.state())
        self.assertEqual(a[1] + b[1], 1.0)
        self.assertEqual(a[0], b[0])
        self.assertEqual(a[2], b[2])

    def test_resume_matches_continuous(self):
        with TemporaryDirectory() as t:
            path = Path(t)
            live(path, 19, 17)
            live(path, 19, 13)
            whole = agent.Agent.new(19)
            for _ in range(30):
                whole.step()
            self.assertEqual(whole.state(), load_latest(path, 19).state())
            self.assertEqual(len(list(path.glob("stand-*.json"))), 2)
            with self.assertRaises(FileExistsError):
                save_snapshot(path, whole)

    def test_flip_without_state_reset(self):
        with TemporaryDirectory() as t:
            path = Path(t)
            live(path, 21, 20)
            second = live(path, 21, 8, True)
            self.assertEqual(second["direction"], -1)
            third = live(path, 21, 3)
            self.assertEqual(third["direction"], -1)
            self.assertEqual(third["end"], 31)

    def test_invalid_checkpoint_rejected(self):
        state = agent.Agent.new(8).state()
        state["nets"][0]["out"][0] = float("nan")
        with self.assertRaises(ValueError):
            agent.Agent.restore(state)

    def test_identical_experience_budgets(self):
        _, rows = agent.compare(15, 2, 20)
        for row in rows:
            self.assertEqual(sum(row[k] for k in ("easy_blocks","learn_blocks","noise_blocks")), 20)

    def test_same_seed_same_trajectory(self):
        a = agent.Agent.new(12)
        b = agent.Agent.restore(json.loads(json.dumps(a.state())))
        for _ in range(25):
            self.assertEqual(a.step(), b.step())
        self.assertEqual(a.state(), b.state())


if __name__ == "__main__":
    unittest.main()
