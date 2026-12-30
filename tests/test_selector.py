"""Tests der Raumwahl ohne externe Pakete."""
import math
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from genesis import agent, report, selector
from genesis.model import Net
from genesis.session import live, load_latest


class SelectorTests(unittest.TestCase):
    def setUp(self):
        self.obs = [selector.inputs(h, agent.BLOCK) for h in
                    ([1, 0, 0, 0], [13, 12, 9, 6], [10, 8, 12, 11])]

    def test_derivative_of_actual_mixed_probability(self):
        net = selector.new(27)
        # Zunächst einen nichttrivialen Stand erzeugen, damit auch die erste
        # Schicht einen von null verschiedenen Gradienten erhält.
        selector.reinforce(net, self.obs, 1, 0.4)
        updated = Net(**net.state())
        reward = -0.375
        selector.reinforce(updated, self.obs, 2, reward)

        def objective():
            return reward * math.log(selector.distribution(net, self.obs)[2])

        for old, new in zip([net.out, *net.hidden], [updated.out, *updated.hidden], strict=True):
            for i, initial in enumerate(old):
                old[i] = initial + 1e-6
                hi = objective()
                old[i] = initial - 1e-6
                lo = objective()
                old[i] = initial
                self.assertAlmostEqual((new[i]-initial)/selector.RATE, (hi-lo)/2e-6, places=7)

    def test_same_network_for_all_rooms(self):
        net = selector.new(6)
        selector.reinforce(net, self.obs, 1, 1)
        p = selector.distribution(net, self.obs)
        self.assertAlmostEqual(sum(p), 1.0)
        self.assertGreaterEqual(min(p), selector.EXPLORE/3)
        self.assertGreater(p[1], 1/3)
        reverse = selector.distribution(net, self.obs[::-1])
        for a, b in zip(p, reversed(reverse), strict=True):
            self.assertAlmostEqual(a, b)

    def test_no_feedback_no_update(self):
        net = selector.new(9)
        state = net.state()
        selector.reinforce(net, self.obs, 0, 0)
        self.assertEqual(net.state(), state)

    def test_warmup_and_frozen_pair(self):
        a = agent.Agent.new(20261229, "learned")
        b = agent.Agent.new(20261229, "frozen")
        init = a.chooser.state()
        for _ in range(12):
            self.assertEqual(a.step(), b.step())
        self.assertEqual(a.counts, [4, 4, 4])
        self.assertEqual(a.chooser.state(), init)
        self.assertEqual(a.probabilities(), [1/3]*3)
        self.assertEqual(a.nets, b.nets)
        self.assertEqual(a.choose(), b.choose())
        for _ in range(28):
            context = a.observations()
            event = a.step()
            control = b.step()
            self.assertAlmostEqual(event["reward"], event["probe_after"] - event["probe_before"])
            self.assertEqual(event["probs_after"], selector.distribution(a.chooser, context))
            self.assertEqual(control["probs_after"], [1/3]*3)
        self.assertEqual(b.chooser.state(), init)
        self.assertNotEqual(a.chooser.state(), init)
        self.assertNotEqual(a.counts, b.counts)

    def test_resume_matches_uninterrupted_training(self):
        with TemporaryDirectory() as t:
            path = Path(t)
            first = live(path, 19, 17, policy="learned")
            second = live(path, 19, 23, policy="learned")
            self.assertEqual(second["trace"][0]["room"], first["next_room"])
            self.assertEqual(second["trace"][0]["probs"], first["next_probs"])
            full = agent.Agent.new(19, "learned")
            self.assertEqual(first["trace"] + second["trace"], [full.step() for _ in range(40)])
            self.assertEqual(full.state(), load_latest(path, 19, "learned").state())
            with self.assertRaises(ValueError):
                load_latest(path, 19, "progress")
            with self.assertRaises(ValueError):
                load_latest(path, 19, "frozen")

    def test_invalid_selector(self):
        for mode in ("nan", "short", "missing"):
            state = agent.Agent.new(169, "learned").state()
            if mode == "nan":
                state["chooser"]["out"][1] = float("nan")
            elif mode == "short":
                state["chooser"]["hidden"][0].pop()
            else:
                del state["chooser"]
            with self.assertRaises(ValueError):
                agent.Agent.restore(state)

    def test_test_data_do_not_modify_learning_or_choices(self):
        a = agent.Agent.new(7, "learned")
        for _ in range(21):
            a.step()
        copy = agent.Agent.restore(a.state())
        agent.evaluate(a, "independent")
        agent.evaluate(a, "independent", -1)
        self.assertEqual(a.state(), copy.state())
        self.assertEqual(a.step(), copy.step())

    def test_paired_choices_before_rewards(self):
        summary, rows = agent.compare(830, 2, 12)
        self.assertEqual(len(rows), 2*len(agent.POLICIES))
        self.assertEqual(summary["choice_changes"]["mean"], 0)
        for key in ("progress", "error", "random", "frozen"):
            self.assertEqual(summary["learned_vs_"+key]["mean"], 0)

    def test_reports_use_live_trace(self):
        with TemporaryDirectory() as t:
            path = Path(t)
            data = live(path, 42, 3, policy="learned")
            report.session_report(path/"short.html", data)
            self.assertIn("Orientierung", (path/"short.html").read_text(encoding="utf-8"))
            data = live(path, 42, 18, True, policy="learned")
            report.session_report(path/"long.html", data)
            html = (path/"long.html").read_text(encoding="utf-8")
            self.assertIn("57 / 57", html)
            self.assertIn("9 freien Wahlen", html)
            self.assertNotIn("<script", html)
            self.assertNotIn("https:", html)
            self.assertEqual(data["direction"], -1)


if __name__ == "__main__":
    unittest.main()
