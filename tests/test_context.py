"""G2: Lernregel, zeitliche Eingänge, Gegenproben und unabhängige Lernstände."""
from contextlib import redirect_stdout
import io
import json
from math import log1p, exp
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from genesis import context, context_session, recurrent
from genesis.agent import Agent, BLOCK, episode
from genesis.__main__ import settings, save_rows
from genesis.context import SharedAgent, exam, states
from genesis.recurrent import DoorRNN, EMPTY, SILENCE, signal
from genesis.session import load_latest, save_snapshot


class DoorTests(unittest.TestCase):
    def test_only_one_pulse_and_no_correct_answers_sent_to_cell(self):
        net = DoorRNN.new(9)
        rng = Random(6)
        questions = [episode(rng, 1) for _ in range(BLOCK)]
        with patch.object(net, "advance", wraps=net.advance) as logged:
            net.visit(signal(1), questions)
        self.assertEqual(len(logged.call_args_list), BLOCK)
        self.assertEqual(logged.call_args_list[0].args, (EMPTY, signal(1)))
        for call in logged.call_args_list[1:]:
            self.assertEqual(call.args[1], SILENCE)
        self.assertEqual(list(states(net, SILENCE)), [EMPTY]*BLOCK)
        self.assertEqual(len(net.head.hidden[0]), 5+recurrent.SIZE)

    def test_time_gradient_numerically(self):
        # Die Rückmeldung der letzten Tür muss auch die Eintrittsgewichte erreichen.
        net = DoorRNN.new(57)
        pulse = signal(1)
        rng = Random(81)
        tasks = [episode(rng, 1) for _ in range(5)]
        trained = DoorRNN.restore(net.state())
        trained.visit(pulse, tasks)

        def objective():
            total = 0.0
            for (x, y), h in zip(tasks, states(net, pulse)):
                total -= log1p(exp(-y * net.score(x, h)))
            return total / len(tasks)

        def verify(rows, changes, rate):
            for row, updated in zip(rows, changes, strict=True):
                for i, original in enumerate(row):
                    row[i] = original + 1e-6
                    right = objective()
                    row[i] = original - 1e-6
                    left = objective()
                    row[i] = original
                    self.assertAlmostEqual((updated[i]-original)/rate, (right-left)/2e-6, places=7)
        verify(net.cell, trained.cell, recurrent.CELL_RATE)
        verify([net.head.out, *net.head.hidden], [trained.head.out, *trained.head.hidden],
               recurrent.HEAD_RATE)

    def test_gradient_stability_and_validation(self):
        self.assertEqual(recurrent.residual(10000, 1), 0)
        self.assertEqual(recurrent.residual(-10000, 1), 1)
        with self.assertRaises(ValueError):
            signal(3)
        with self.assertRaises(ValueError):
            DoorRNN.new(4).visit(signal(1), [])

    def test_exam_has_no_weight_updates_and_identical_inputs(self):
        model = DoorRNN.new(52)
        saved = model.state()
        result = exam(model, 1)
        self.assertEqual(saved, model.state())
        self.assertEqual(result, exam(model, 1))
        self.assertEqual(result["reset"]["conflict"], 0)
        self.assertLessEqual(result["reset"]["accuracy"], .75)
        wrong_entry = list(states(model, signal(1)))[-1]
        xs = list(context.balanced(1))
        expected = sum(model.score(x, wrong_entry) > 0 if x[0] == 1
                       else model.score(x, wrong_entry) <= 0 for x in xs) / len(xs)
        self.assertEqual(result["swap"]["routine"], expected)
        for x in xs:
            self.assertEqual(len(x), 5)
            self.assertEqual(x[-1], 1)
            self.assertTrue(all(-.45 <= v <= .45 for v in x[2:4]))

    def test_last_visit_not_carried_across_rooms(self):
        model = DoorRNN.new(22)
        xs = list(states(model, signal(0)))
        self.assertEqual(len(xs), BLOCK)
        list(states(model, signal(1)))
        self.assertEqual(xs, list(states(model, signal(0))))
        self.assertNotEqual(xs[-1], list(states(model, signal(1)))[-1])

    def test_learned_context_effect_on_independent_seed(self):
        agent = SharedAgent.new(97)
        for _ in range(500):
            agent.step()
        data = exam(agent.door, 211)
        self.assertGreater(data[str(BLOCK)]["accuracy"], .84)
        self.assertGreater(data[str(BLOCK)]["conflict"], .5)
        self.assertGreater(data[str(BLOCK)]["accuracy"], data["swap"]["accuracy"])


class IntegrationTests(unittest.TestCase):
    def test_control_gets_identical_stream_without_pulse(self):
        a = SharedAgent.new(15)
        b = SharedAgent.new(15)
        a.control = DoorRNN.new(15)
        self.assertEqual(a.door.state(), a.control.state())
        with (patch.object(a.door, "visit", wraps=a.door.visit) as active,
              patch.object(a.control, "visit", wraps=a.control.visit) as blind):
            for _ in range(19):
                result = a.step()
                self.assertEqual(result, b.step())
                self.assertIs(active.call_args.args[1], blind.call_args.args[1])
                self.assertEqual(active.call_args.args[0], signal(result["room"]))
                self.assertEqual(blind.call_args.args[0], SILENCE)
        self.assertEqual(a.door.state(), b.door.state())
        self.assertEqual(a.chooser, b.chooser)
        self.assertNotEqual(a.door.state(), a.control.state())

    def test_blind_evaluation_never_receives_an_entrance(self):
        # Auch eine untrainierte Kontrolle muss bei identischen Sensoren identisch antworten.
        model = SharedAgent.new(31)
        control = DoorRNN.new(31)
        with (patch.object(SharedAgent, "new", return_value=model),
              patch.object(DoorRNN, "new", return_value=control),
              patch.object(control, "advance", wraps=control.advance) as calls):
            row = context.trial(31, 4)
        self.assertEqual(len(calls.call_args_list), 5*BLOCK)
        for args in calls.call_args_list:
            self.assertEqual(args.args[0], EMPTY)
            if len(args.args) > 1:
                self.assertEqual(args.args[1], SILENCE)
        self.assertLessEqual(row["blind"], .75)

    def test_persistent_weights_not_activations(self):
        with TemporaryDirectory() as tmp:
            folder = Path(tmp)
            model = SharedAgent.new(431)
            for _ in range(22):
                model.step()
            snap = save_snapshot(folder, model)
            saved = json.loads(snap.read_text(encoding="utf-8"))
            self.assertEqual(set(saved["door"]), {"cell", "head"})
            self.assertNotIn("nets", saved)
            copy = context_session.latest(folder, 431)
            self.assertEqual([model.step() for _ in range(9)], [copy.step() for _ in range(9)])
            self.assertEqual(copy.state(), model.state())
            with self.assertRaises(ValueError):
                context_session.latest(folder, 432)
            with self.assertRaises(ValueError):
                Agent.restore(saved)
            with self.assertRaises(ValueError):
                SharedAgent.restore(Agent.new(431, "learned").state())

    def test_bad_checkpoint(self):
        for kind in ("missing", "nan", "too_many", "wrong_counts"):
            state = SharedAgent.new(3).state()
            if kind == "missing":
                state["door"]["cell"][0].pop()
            elif kind == "nan":
                state["door"]["head"]["out"][3] = float("nan")
            elif kind == "too_many":
                state["chooser"]["out"].append(0)
            else:
                state["counts"][0] = 3
            with self.assertRaises(ValueError):
                SharedAgent.restore(state)

    def test_context_resume_and_lab_separate_from_v02(self):
        with TemporaryDirectory() as tmp, redirect_stdout(io.StringIO()):
            root = Path(tmp)
            folder = root/"live-learned-9"
            old = save_snapshot(folder, Agent.new(9, "learned"))
            old_bytes = old.read_bytes()
            info = settings(9)
            ctx = context_session.run(root, info, 15)
            first = (ctx/"bericht.html").read_text(encoding="utf-8")
            self.assertIn("h₄", first)
            self.assertNotIn("<script", first)
            restarted = context_session.run(root, info, 3)
            self.assertEqual(ctx, restarted)
            now = context_session.latest(ctx, 9)
            self.assertEqual(now.blocks, 18)
            lab = context_session.lab(root, info, 12, 2, save_rows)
            self.assertNotEqual(ctx, lab)
            self.assertIn("75 %", (lab/"bericht.html").read_text(encoding="utf-8"))
            self.assertEqual(context_session.latest(ctx, 9), now)
            self.assertEqual(old_bytes, old.read_bytes())
            self.assertEqual(load_latest(folder, 9, "learned").blocks, 0)
