"""G3/G4 · Keine Lösung vor der Wahl, keine Raumdaten und echte Gegenproben."""
import json
import math
import unittest
from random import Random
from unittest.mock import patch

from genesis.checks import act
from genesis.observer import (Observer, Trainer, EMPTY, BATCH, MODES, MEMORY,
                              WIDTH, probability, matrix)
from genesis.hidden_world import lamps, training, world
from genesis.hidden_exam import (stream, stable, learn, report_card, forecast, summary)
from genesis.hidden_lab import transfer, PHASES


class HiddenTests(unittest.TestCase):
    def test_numeric_gradient_through_history_all_modes(self):
        for mode in MODES:
            net = Observer.new(71, mode)
            tasks = training(12, 0)[:5]
            before = matrix(net.weights)
            _, grad = net.gradient(tasks)
            self.assertEqual(net.weights, before)

            def objective():
                path = list(stream(net, tasks))
                return -sum(math.log1p(math.exp(-y*t[4])) for t, (_, y)
                            in zip(path, tasks, strict=True)) / len(tasks)

            for i, row in enumerate(net.weights):
                for j, v in enumerate(row):
                    row[j] = v+1e-6
                    hi = objective()
                    row[j] = v-1e-6
                    lo = objective()
                    row[j] = v
                    self.assertAlmostEqual((hi-lo)/2e-6, grad[i][j], places=7,
                                           msg=f"{mode}, Zeile {i}, Spalte {j}")

    def test_first_choice_cannot_use_current_outcome(self):
        model = Observer.new(33, "gated")
        x = lamps("copy", 1)[0]
        roll = [next(stream(model, [(x, y)])) for y in (-1, 1)]
        self.assertEqual(roll[0][:2], roll[1][:2])
        self.assertEqual(roll[0][3:], roll[1][3:])
        self.assertNotEqual(roll[0][2], roll[1][2])
        _, g = model.gradient([(x, -1)])
        self.assertTrue(all(v == 0 for row in g[:MEMORY] for v in row))

    def test_no_room_id_or_reset_on_switch(self):
        model = Observer.new(53, "gated")
        xs = lamps("example")
        a = world(xs, [0]*20, "pair")
        b = world(xs, [0]*8+[1]*12, "pair")
        with patch.object(model, "decide", wraps=model.decide) as logged:
            choices = list(stream(model, b))
        self.assertEqual(len(logged.call_args_list), 20)
        for i, call in enumerate(logged.call_args_list):
            self.assertEqual(len(call.args), 2)
            self.assertFalse(call.kwargs)
            self.assertEqual(call.args[0], xs[i])
            self.assertEqual(len(call.args[1]), MEMORY)
        self.assertEqual(choices[:8], list(stream(model, a))[:8])
        self.assertEqual(choices[8][3:], list(stream(model, a))[8][3:])
        self.assertNotEqual(choices[8][3], EMPTY)
        self.assertEqual(next(stream(model, b))[3], EMPTY)

    def test_no_information_when_the_rules_agree(self):
        net = Observer.new(7, "gated")
        xs = [(1, 1, .2, -.15, 1)]*19 + [(1, -1, .2, -.15, 1)]
        a, b = [list(stream(net, world(xs, [r]*20, "same"))) for r in (0, 1)]
        self.assertEqual(a[:19], b[:19])
        self.assertEqual(a[-1][1], b[-1][1])
        self.assertNotEqual(a[-1][2], b[-1][2])

    def test_transition_uses_past_action_and_reward_only(self):
        x = (1, -1, .2, .3, 1)
        raw, signed, gated = [Observer.new(8, m) for m in MODES]
        self.assertEqual(raw.weights, signed.weights)
        self.assertEqual(raw.weights, gated.weights)
        self.assertEqual(raw.transition(x, EMPTY, 1, False), (*x, *EMPTY, 1, -1))
        self.assertEqual(signed.transition(x, EMPTY, 1, False)[-2:], (-1, 1.0))
        self.assertEqual(gated.transition(x, EMPTY, 1, False)[:5], tuple(-v for v in x))
        for model in (raw, signed, gated):
            with self.assertRaises(ValueError):
                model.observe(x, EMPTY, 0, False)
            with self.assertRaises(ValueError):
                model.observe(x, EMPTY, 1, 1)
            with self.assertRaises(ValueError):
                model.decide(x, [0, 0])

    def test_matched_lamps_and_both_sensor_only_limits(self):
        for r in (0, 1, 2):
            xs = lamps("hold")
            self.assertEqual([x for x, _ in world(xs, [r]*20, "hold")], list(xs))
        for mode in MODES:
            net = Observer.new(4, mode)
            net.cell[:] = [[0.0]*len(row) for row in net.cell]
            res = stable(net, 11, 48)
            self.assertEqual(res["conflict"], 0)
            self.assertLessEqual(res["door_20"], .75)
            self.assertEqual(res["door_20"], res["reset"])
            self.assertEqual(res["door_20"], res["swap"])

    def test_restore_split_is_exact_and_evaluation_frozen(self):
        t = Trainer(10)
        learn(t, 120)
        snap = t.state()
        report_card(t.net, 990, 12)
        self.assertEqual(snap, t.state())
        clone = Trainer.restore(json.loads(json.dumps(snap, allow_nan=False)))
        learn(clone, 60)
        single = Trainer(10)
        learn(single, 180)
        self.assertEqual(single.state(), clone.state())
        self.assertEqual(snap, t.state())

    def test_bad_snapshot_and_arguments(self):
        t = Trainer(1)
        for k in ("first", "second", "weights"):
            snap = t.state()
            snap[k][0][2] = float("nan")
            with self.assertRaises(ValueError):
                Trainer.restore(snap)
        snap = t.state()
        snap["second"][0][4] = -1
        with self.assertRaises(ValueError):
            Trainer.restore(snap)
        with self.assertRaises(ValueError):
            learn(t, BATCH-1)
        with self.assertRaises(ValueError):
            t.train([])
        with self.assertRaises(ValueError):
            stable(t.net, 9, 7)
        with self.assertRaises(ValueError):
            summary([])
        self.assertEqual(probability(10000), 1.0)
        self.assertEqual(probability(-10000), 0.0)

    def test_exam_has_only_feedback_not_room_cue(self):
        net = Observer.new(48, "gated")
        clean = list(stream(net, training(78, 4)))
        altered = list(stream(net, training(78, 4), fake=True))
        self.assertEqual(clean[0], altered[0])
        self.assertNotEqual(clean[1][3], altered[1][3])
        self.assertNotEqual(training(78, 4), training(78, 3))
        self.assertEqual(training(78, 4), training(78, 4))
        self.assertEqual(set(x for _, x in training(78, 4)), {-1, 1})

    def test_train_changes_both_head_and_cell_not_inputs(self):
        t = Trainer(194)
        old = t.state()
        traces = learn(t, 120)
        self.assertNotEqual(t.net.cell, old["weights"][:MEMORY])
        self.assertNotEqual(t.net.head, old["weights"][MEMORY:-1])
        self.assertEqual(sum(r["decisions"] for r in traces), 120*20)
        self.assertEqual(len(t.net.head), WIDTH)

    def test_paired_transfer_keeps_original(self):
        agent = Trainer(91)
        learn(agent, 24)
        snap = agent.state()
        data = transfer(agent, 12)
        self.assertEqual(snap, agent.state())
        self.assertEqual(len(data), 2*len(PHASES))
        self.assertEqual(data[0]["old"], data[1]["old"])
        self.assertEqual(data[0]["new"], data[1]["new"])
        self.assertNotEqual(data[-1]["old_total"], data[-2]["old_total"])
