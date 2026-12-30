"""G9/G10 · Erfolg, Reihenfolge und negative Kontrollen."""
from pathlib import Path
import tempfile
from unittest import TestCase,skipUnless
from unittest.mock import patch

from genesis import cpu_pool
from genesis.goal_parallel import evaluate_batch
from genesis.question_learning import Learner, act, frozen, groups, train
from genesis.question_study import experiment, verify, run


class PoolTests(TestCase):
    def test_limit(self):
        with patch.object(cpu_pool,"available",return_value=16):
            self.assertEqual(cpu_pool.workers("auto"),8)
            self.assertEqual(cpu_pool.workers("12"),12)
            for x in (False,0,17,"-1","1.5",4.1):
                with self.assertRaises(ValueError):
                    cpu_pool.workers(x)
        with patch.object(cpu_pool,"available",return_value=1):
            self.assertEqual(cpu_pool.workers(),1)
            with self.assertRaises(ValueError):
                cpu_pool.workers(2)

    def test_order_and_short_batch(self):
        with patch.object(cpu_pool,"ProcessPoolExecutor",side_effect=AssertionError):
            self.assertEqual(list(cpu_pool.ordered(sum,range(7),1,3)),[3,12,6])
            self.assertEqual(list(cpu_pool.ordered(sum,[],1)),[])
            with self.assertRaises(ValueError):
                list(cpu_pool.ordered(sum,range(5),1,0))

    @skipUnless(cpu_pool.available()>=2,"zweiter CPU-Prozess nicht verfügbar")
    def test_g9_reproduces_without_shared_memory(self):
        history=tuple((s,r=="1") for s,r in (x.split(":") for x in
            "0011:1;1011:0;0010:0;0001:1;0101:0;1100:0;0111:0".split(";")))
        tasks=[(4,10,k,history) for k in range(4080740,4080745)]
        def collect(cpu):
            return [(a,b) for _,a,b in cpu_pool.ordered(evaluate_batch,tasks,cpu,2)]
        one=collect(1)
        self.assertEqual(sum(len(rows) for rows,_ in one),80)
        self.assertEqual(collect(2),one)
        with self.assertRaises(ValueError):
            list(cpu_pool.ordered(evaluate_batch,[(4,10,1,(("0000",True),))],2))

    @skipUnless(cpu_pool.available()>=2,"zweiter CPU-Prozess nicht verfügbar")
    def test_g10_replay_across_process_counts(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory=run(Path(tmp),2)
            self.assertEqual(verify(directory,1),1)
            (directory/"gewichte.json").write_text("[]","utf-8")
            with self.assertRaises(ValueError):
                verify(directory,1)


class Experience(TestCase):
    def test_split_is_by_rule(self):
        trained,hidden=groups()
        self.assertTrue(all(trained) and all(hidden))
        self.assertTrue(set(trained[0]+trained[1]).isdisjoint(hidden[0]+hidden[1]))
        self.assertTrue(set(trained[0]+hidden[0]).isdisjoint(trained[1]+hidden[1]))

    def test_no_feedback_without_a_question(self):
        learner=Learner([0.,0.])
        for mask in (1,3):
            self.assertEqual(act(learner,0,False,mask,0,1),(1,False))
            self.assertEqual(learner.weights,[0.,0.])
        cost,asked=act(learner,0,True,3,0,1)
        self.assertTrue(asked)
        self.assertAlmostEqual(cost,0.3)
        self.assertAlmostEqual(learner.weights[0],.035)
        self.assertEqual(learner.weights[1],0.)
        cost,asked=act(learner,1,True,1,0,1)
        self.assertTrue(asked)
        self.assertAlmostEqual(cost,1.3)
        self.assertLess(learner.weights[1],0.)

    def test_exam_has_no_weight_update(self):
        before=train(91000)
        snap=before["weights"][2]
        decisions=frozen(snap,False,[.1,.8])
        other=frozen(snap,True,[.1,.8])
        self.assertEqual((decisions["blue"],decisions["orange"]),(other["blue"],other["orange"]))
        self.assertEqual(before,train(91000))

    def test_false_guarantee_is_not_a_success(self):
        with self.assertRaises(AssertionError):
            act(Learner([0.]),0,False,0,0,1)
