"""G6: Physik, Sensorgrenzen, Gradienten, Gedächtnis, Wiederaufnahme und UI-Parität."""
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
from math import log
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from genesis import pixel_net as nn, pixel_world as w, pixel_exam, pixel_session
from genesis.pixel_life import Life, LIMIT, MODES
from genesis.pixel_study import summarize, read_rows
from genesis.pixel_report import session_html


class PixelTests(unittest.TestCase):
    def test_torus_all_translations(self):
        for p in range(w.SIZE):
            image = [0]*w.SIZE
            image[p] = 1
            q = nn.forecast(image,[1/25]*25)
            self.assertAlmostEqual(sum(q),1)
            for i,delta in enumerate(w.DELTAS):
                target = w.shifted(p,delta)
                self.assertEqual(nn.displacement(p,target),i)
                self.assertEqual(q[target],1/25)

    def test_actions_and_colours(self):
        env = w.World(0,0,2)
        self.assertEqual(nn.lit(env.advance(2,1)),0)
        self.assertEqual(nn.lit(env.advance(0,-1)),9)
        self.assertEqual(nn.lit(env.advance(0,-1)),17)
        self.assertEqual(w.sector(w.PERIOD),-1)
        self.assertEqual(w.sector(2*w.PERIOD),1)

    def test_balanced_and_disjoint_action_test(self):
        for c in (-1,1):
            pairs = [(old,new) for _,_,old,new,_ in w.scenarios(c)]
            self.assertEqual(len(pairs),100)
            self.assertEqual(sum(a==b and a!=0 for a,b in pairs),16)
            self.assertEqual(len(set(pairs)),25)
        for t in range(500):
            for past in range(1,5):
                self.assertNotEqual(w.explore(42,t,past),past)

    def test_no_access_to_future_in_forward_pass(self):
        with patch.object(w.World,"advance",side_effect=AssertionError("Zukunft gelesen")):
            x,y = [w.World(i,0,4).view(1) for i in (0,1)]
            self.assertEqual(nn.sensors(x,y,0,2,blind=True),nn.sensors(x,y,4,0,blind=True))
            self.assertNotEqual(nn.sensors(x,y,0,2),nn.sensors(x,y,4,0))
            net = nn.Predictor(13)
            _,p=net.predict(nn.sensors(x,y,0,2))
            self.assertAlmostEqual(sum(p),1)
            self.assertEqual(net.updates,0)

    def test_order_and_first_effect(self):
        agent = Life(9)
        agent.step()
        events = []
        old_forward, old_move, old_update = agent.net.predict, agent.world.advance, agent.net.correct
        def submit(fn, tag):
            def call(*args):
                events.append(tag)
                return fn(*args)
            return call
        with patch.object(agent.net,"predict",side_effect=submit(old_forward,"guess")), \
             patch.object(agent.world,"advance",side_effect=submit(old_move,"seen")), \
             patch.object(agent.net,"correct",side_effect=submit(old_update,"learn")):
            agent.step()
        self.assertEqual(events, ["guess","seen","learn"])

    def test_loss_gradient_on_both_weight_matrices(self):
        net = nn.Predictor(16)
        p,q,past,action,goal = next(w.scenarios(-1))
        x = nn.sensors(p,q,past,action)
        target = nn.displacement(nn.lit(q),nn.lit(goal))
        clone = nn.Predictor.restore(net.state())
        clone.correct(x,target,clone.predict(x))
        def objective():
            return -log(net.predict(x)[1][target])
        for old,new in ((net.hidden,clone.hidden),(net.head,clone.head)):
            for a,b in zip(old,new,strict=True):
                for i,value in enumerate(a):
                    a[i]=value+1e-6
                    upper=objective()
                    a[i]=value-1e-6
                    lower=objective()
                    a[i]=value
                    self.assertAlmostEqual((upper-lower)/2e-6,(value-b[i])/nn.RATE,places=7)

    def test_growth_preserves_predictions(self):
        agent=Life(7)
        for _ in range(48):
            agent.step()
        net=agent.net
        points=[nn.sensors(p,q,a,b) for c in (-1,1) for p,q,a,b,_ in w.scenarios(c)]
        before=[net.predict(x)[1] for x in points]
        self.assertEqual(net.count,1017)
        net.expand()
        self.assertEqual(net.count,1513)
        for x,probs in zip(points,before,strict=True):
            for p,q in zip(net.predict(x)[1],probs,strict=True):
                self.assertAlmostEqual(p,q,places=13)
        with self.assertRaises(ValueError):
            net.expand()

    def test_equal_budgets_and_same_start_at_switch(self):
        a,b = [Life(103,mode) for mode in ("repeat","replay")]
        for _ in range(w.PERIOD):
            a.step(False)
            b.step(False)
        self.assertEqual(a.net.state(),b.net.state())
        for _ in range(24):
            a.step()
            b.step()
        self.assertEqual(a.world,b.world)
        self.assertEqual(a.net.updates,b.net.updates)
        self.assertNotEqual(a.net.weights(),b.net.weights())
        self.assertEqual(len(b.archive),LIMIT)
        self.assertEqual(len(b.recent),20)
        for ev in b.recent:
            if ev["rehearsal"] is not None:
                self.assertLess(ev["rehearsal"],ev["step"])

    def test_resume_across_rule_boundary_and_growth(self):
        agent=Life(85,"both")
        for _ in range(w.PERIOD):
            agent.step()
        clone=Life.restore(json.loads(json.dumps(agent.state())))
        for _ in range(25):
            self.assertEqual(clone.step(),agent.step())
        self.assertEqual(agent.state(),clone.state())
        self.assertEqual(agent.net.count,1513)
        self.assertEqual(agent.net.updates,agent.tick+agent.tick//4)

    def test_weights_without_recall_are_enough_to_run_the_test(self):
        t = Life(23,"blind")
        for _ in range(100):
            t.step()
        before=deepcopy(t.state())
        result=pixel_session.check_net(t)
        self.assertEqual(t.state(),before)
        self.assertIn("seen_blue",result)
        html=session_html(t,result)
        for word in ("/*TRAINED*/","/*NET*/",'"archive":','"dh":','"do":','src='):
            self.assertNotIn(word,html)
        self.assertIn("pixelPredict",html)

    def test_disk_roundtrip_and_tamper_detection(self):
        with TemporaryDirectory() as name,redirect_stdout(StringIO()):
            root=Path(name)
            folder=pixel_session.run(root,811,"replay",144)
            original=next(folder.glob("stand-*.json"))
            before=original.read_bytes()
            pixel_session.run(root,811,"replay",28)
            self.assertEqual(original.read_bytes(),before)
            t=pixel_session.latest(folder,811,"replay")
            whole=Life(811)
            for _ in range(172):
                whole.step()
            self.assertEqual(whole.state(),t.state())
            t.step()
            rolling=pixel_session.store_progress(folder,t,rolling=True)
            self.assertEqual(pixel_session.latest(folder,811,"replay").state(),t.state())
            changed=json.loads(rolling.read_bytes())
            changed["snapshot"]["hits"]+=1
            rolling.write_text(json.dumps(changed))
            with self.assertRaises(ValueError):
                pixel_session.latest(folder,811,"replay")

    def test_report_needs_paired_rows(self):
        with self.assertRaises(ValueError):
            summarize([],42,2)

    @unittest.skipUnless(shutil.which("node"),"Node für den optionalen Laborvergleich")
    def test_javascript_matches_every_test_image(self):
        js=(Path(nn.__file__).parent/"pixel_lab.js").read_text(encoding="utf-8")
        script=js+"""
const cases=JSON.parse(require('node:fs').readFileSync(0,'utf-8'));
const out=cases.map(({model,items})=>items.map(args=>pixelPredict(model,...args)));
console.log(JSON.stringify(out));
"""
        jobs, paths=[],[]
        for mode in ("replay","blind","wide"):
            t=Life(77,mode)
            for _ in range(50):
                t.step()
            if mode=="wide":
                t.net.expand()
            examples,reference=[],[]
            for c in (1,-1):
                for p,q,past,motor,_ in w.scenarios(c):
                    examples.append([nn.lit(p),nn.lit(q),c,past,motor,mode=="blind"])
                    probs=t.net.predict(nn.sensors(p,q,past,motor,blind=mode=="blind"))[1]
                    reference.append((nn.forecast(q,probs),probs))
            jobs.append(dict(model=t.net.weights(),items=examples))
            paths.append(reference)
        r=subprocess.run([shutil.which("node"),"-e",script],input=json.dumps(jobs),
                         check=True,timeout=20,capture_output=True,encoding="utf-8")
        for results,examples in zip(json.loads(r.stdout),paths,strict=True):
            for actual,(forecast,probs) in zip(results,examples,strict=True):
                self.assertEqual(actual["index"],forecast.index(max(forecast)))
                self.assertAlmostEqual(actual["score"],max(probs),places=11)
                for x,y in zip(actual["prob"],probs,strict=True):
                    self.assertAlmostEqual(x,y,places=11)


if __name__=="__main__":
    unittest.main()
