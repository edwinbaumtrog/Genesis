"""G11 · Gegenproben zu Erinnerung, Feedback, Persistenz und Auswertung."""
import json
from pathlib import Path
from random import Random
from tempfile import TemporaryDirectory
from unittest import TestCase

from genesis.question_learning import Learner, SEEDS, groups, episode, train, act, PHASE
from genesis.recall import (Memory, prepare, reverse, continue_world, exam, interact,
                            METHODS, WORLDS, POINTS, LIMIT, SAVE_AT, ALL)
from genesis.recall_study import read, write, A_FILE, B_FILE, RUN_FILE, SUMMARY


class RecallTests(TestCase):
    def test_paid_query_and_no_oracle(self):
        agent=Memory("archive",Learner([-.20,.15]))
        agent.remember()
        agent.live.weights[0]=-.01
        before=agent.state()
        for table in (1,3):
            self.assertEqual(interact(agent,(0,table,0,1,False)),(1,False))
            self.assertEqual(agent.state(),before)
        self.assertAlmostEqual(interact(agent,(0,3,0,1,True))[0],.30)
        self.assertEqual(agent.saved,(-.20,.15))

    def test_detector_then_restore_once(self):
        a=Memory("archive",Learner([.68,-.22]))
        a.remember()
        a.live=Learner([-.29,.68])
        a.feedback(0,True)
        self.assertFalse(a.used)
        self.assertGreater(a.evidence,0)
        a.feedback(0,True)
        self.assertTrue(a.used)
        self.assertEqual(a.live.weights,[.68,-.22])
        old=a.saved
        a.feedback(0,False)
        self.assertNotEqual(a.live.weights,list(old))
        self.assertEqual(a.saved,old)
        with self.assertRaises(ValueError):
            a.remember()

    def test_matched_reset_and_flip(self):
        states=[]
        for mode in ("archive","reset","flip"):
            a=Memory(mode,Learner([.5,-.1]))
            a.remember()
            a.live=Learner([-.25,.30])
            a.evidence=LIMIT-.01
            a.feedback(0,True)
            self.assertTrue(a.used)
            states.append(a.live.weights)
        self.assertEqual(states[0],[.5,-.1])
        self.assertEqual(states[1],[0.,0.])
        self.assertAlmostEqual(states[2][0],.3)
        self.assertAlmostEqual(states[2][1],-.2025)

    def test_timing_and_g10(self):
        seed=SEEDS[0]
        record=prepare(seed)
        old=Learner([0.,0.])
        rng=Random(seed)
        for t in range(SAVE_AT):
            interact(old,episode(rng,groups()[0],False))
        self.assertEqual(record["models"]["archive"]["saved"],tuple(old.weights))
        with TemporaryDirectory() as tmp:
            directory=Path(tmp)
            write(directory,A_FILE,[record])
            loaded=read(directory,A_FILE)[0]
            self.assertEqual(reverse(loaded),reverse(record))
            b=reverse(loaded)
            write(directory,B_FILE,[b])
            self.assertEqual(read(directory,B_FILE)[0]["models"]["plain"]["values"],
                             train(seed)["weights"][-1]["values"])

    def test_return_is_not_a_free_hint(self):
        b=json.loads(json.dumps(reverse(prepare(SEEDS[1]))))
        original=json.dumps(b,sort_keys=True)
        branches=[continue_world(b,w)["methods"] for w in WORLDS]
        self.assertEqual(json.dumps(b,sort_keys=True),original)
        for mode in ALL:
            for field in ("values","asks"):
                self.assertEqual(len({tuple(m[mode]["curve"][0][field]) for m in branches}),1)
            for m in branches:
                self.assertEqual([x["step"] for x in m[mode]["curve"]],list(POINTS))
                self.assertTrue(0<=m[mode]["probes"]<=PHASE)
        for m in branches:
            self.assertEqual(len({m[k]["trigger"] for k in ("archive","reset","flip")}),1)

    def test_snapshot_is_not_live(self):
        item=Memory("archive",Learner([.22,-.1]))
        item.remember()
        raw=json.loads(json.dumps(item.state()))
        a,b=[Memory.load("archive",raw) for _ in range(2)]
        a.feedback(0,False)
        self.assertNotEqual(a.live.weights,b.live.weights)
        self.assertEqual(item.live.weights,b.live.weights)
        self.assertEqual(raw["values"],[.22,-.1])
        self.assertEqual(exam(a.live.weights,[.4,.1])["asks"],exam(a.live.weights,[.1,.4])["asks"])
        with self.assertRaises(ValueError):
            Memory.load("plain",raw)

    def test_stored_reference_and_integrity(self):
        # Nur Fachdateien, keine Abhängigkeit von Laufzeit oder Zahl der verfügbaren CPUs.
        from genesis.recall_study import study
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            report,loads=study(folder,1)
            self.assertTrue(all(len(p)==1 for p in loads.values()))
            self.assertEqual(report["n"],32)
            self.assertEqual(study(folder,1,checking=True)[0],report)
            from genesis.recall_report import page
            html=page(folder)
            self.assertNotIn("/*MODEL*/",html)
            self.assertNotIn("https://",html)
            self.assertIn("Genesis 0.10",html)
            (folder/A_FILE).write_text("[]","utf-8")
            with self.assertRaisesRegex(ValueError,A_FILE):
                study(folder,1,checking=True)

    def test_archived_g10_is_the_same_control(self):
        project=Path(__file__).resolve().parents[1]
        old=next((project/"runs").glob("g10-fragen-*/gewichte.json"))
        records=json.loads(old.read_text("utf8"))
        self.assertEqual(list(SEEDS),[r["seed"] for r in records])
        for r in records:
            a=prepare(r["seed"])
            b=reverse(a)
            self.assertEqual(a["models"]["plain"]["values"],r["weights"][2]["values"])
            self.assertEqual(b["models"]["plain"]["values"],r["weights"][-1]["values"])

    def test_new_detector_does_not_get_a_hint(self):
        # Bevor der Agent eine kostenpflichtige Information erhält, muss sein
        # Zustand in allen Zweigen gleich sein. Der Zeitwechsel ist kein Signal.
        original=json.loads(json.dumps(reverse(prepare(SEEDS[1]))))
        for k in ("plain","archive","reset","flip"):
            initial=original["models"][k]["values"]
            for w in WORLDS:
                self.assertEqual(continue_world(original,w)["methods"][k]["curve"][0]["values"],initial)

    def test_one_seed_cannot_consume_another_seed(self):
        cohort=[prepare(s) for s in SEEDS[:2]]
        old=json.dumps(cohort[-1])
        reverse(cohort[0])
        self.assertEqual(old,json.dumps(cohort[-1]))
