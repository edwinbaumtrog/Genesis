"""G3 · Integration, Steuerung des Gedächtnisses und Offline-Rechnung."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from genesis import hidden_demo, hidden_exam, hidden_session, hidden_probe
from genesis.checks import act
from genesis.hidden_world import training
from genesis.observer import MODES, EMPTY, Observer, Trainer


class LaboratoryTests(unittest.TestCase):
    def test_isolated_run_and_continue(self):
        with tempfile.TemporaryDirectory() as name, redirect_stdout(io.StringIO()):
            root = Path(name)
            folder = hidden_session.run(root, {"seed":72}, 12, "gated")
            first = next(folder.glob("stand-*.json"))
            saved = first.read_bytes()
            demo = (folder/"labor.html").read_text(encoding="utf-8")
            self.assertNotIn("/*MODEL*/", demo)
            self.assertNotIn("/*ENGINE*/", demo)
            self.assertNotIn("src=", demo)
            self.assertIn('"visits":12', demo)
            self.assertNotIn('"first":', demo)
            self.assertNotIn('"second":', demo)
            self.assertTrue((folder/"bericht.html").is_file())
            hidden_session.run(root, {"seed":72}, 6, "gated")
            self.assertEqual(first.read_bytes(), saved)
            self.assertEqual(len(list(folder.glob("stand-*.json"))), 2)
            independent = Trainer(72)
            hidden_exam.learn(independent, 18)
            self.assertEqual(hidden_session.latest(folder, 72, "gated").state(),
                             independent.state())
            for seed, mode in ((73, "gated"), (72, "raw")):
                with self.assertRaises(ValueError):
                    hidden_session.latest(folder, seed, mode)

    def test_probe_does_not_change_weights_and_starts_at_chance(self):
        t = Trainer(3)
        hidden_exam.learn(t, 12)
        before = t.state()
        report = hidden_probe.probe(t.net, t.seed, pairs=12)
        self.assertEqual(report["normal_1"], 1/3)
        self.assertEqual(report["shuffled_1"], 1/3)
        self.assertEqual(before, t.state())

    def test_no_current_feedback_even_when_fake(self):
        model = Observer.new(91, "gated")
        tasks = training(6, 9)
        normal = list(hidden_exam.stream(model, tasks))
        changed = list(hidden_exam.stream(model, tasks, fake=True))
        self.assertEqual(normal[0], changed[0])
        self.assertNotEqual(normal[1][3], changed[1][3])
        self.assertEqual(normal[0][3], EMPTY)

    def test_export_is_weights_only(self):
        for mode in MODES:
            t = Trainer(18, mode)
            hidden_exam.learn(t, 6)
            data = hidden_demo.payload(t.net, t.seed, 6)
            self.assertEqual(set(data), {"weights","seed","visits","mode","width","memory"})
            data["weights"][0][0] += 1
            self.assertNotEqual(data["weights"], t.net.weights)
        with self.assertRaises(ValueError):
            hidden_demo.payload(t.net, True, 6)

    @unittest.skipUnless(shutil.which("node"), "Optionaler Vergleich mit JavaScript erfordert Node")
    def test_same_scores_choices_and_all_memory_values_in_javascript(self):
        # Die Browserrechnung hat weder Zugriff auf das Python-Netz noch auf die Simulatorregeln.
        source = (Path(hidden_demo.__file__).parent/"door_lab.js").read_text(encoding="utf-8")
        code = source + """
const jobs = JSON.parse(require("node:fs").readFileSync(0,"utf8"));
const paths = jobs.map(item=>{
  const ai=doorEngine(item.model);
  let h=ai.empty();
  return item.events.map(([x,ok])=>{
    const d=ai.decide(x,h);
    h=ai.observe(x,h,d.choice,ok);
    return [d.choice,d.score,...h];
  });
});
console.log(JSON.stringify(paths));
"""
        jobs, expected = [], []
        for mode in MODES:
            t = Trainer(405, mode)
            hidden_exam.learn(t, 24)
            events, path = [], []
            h = EMPTY
            for x, target in training(5, 0):
                score, _ = t.net.decide(x, h)
                action = act(score)
                ok = action == target
                h = t.net.observe(x, h, action, ok)
                events.append((x, ok))
                path.append((action, score, *h))
            jobs.append(dict(model=hidden_demo.payload(t.net, t.seed, 24), events=events))
            expected.append(path)
        result = subprocess.run([shutil.which("node"), "-e", code],
                                input=json.dumps(jobs), check=True, timeout=20,
                                encoding="utf-8", capture_output=True)
        for actual, ref in zip(json.loads(result.stdout), expected, strict=True):
            for a, b in zip(actual, ref, strict=True):
                for left, right in zip(a, b, strict=True):
                    self.assertAlmostEqual(left, right, places=10)
