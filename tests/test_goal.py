"""G9 · Regeln für Handlungen prüfen, nicht nur Wiedererkennung einer Tür."""
from itertools import product
from pathlib import Path
import tempfile
import unittest

from genesis.rule_probe import alternatives
from genesis.rule_core import space,opens
from genesis.goal_core import GOALS,Planner,moves,shortest_masks,pursue
from genesis.goal_followup import TaskPlanner
from genesis.goal_study import truth,priority,describe


class Decisions(unittest.TestCase):
    def test_same_memory_different_needs(self):
        for policy in (Planner,TaskPlanner):
            a=policy(2,"00",[("10",True)])
            self.assertEqual(a.mind.count,8)
            decision=a.decide("pass")
            self.assertEqual((decision.kind,decision.end,decision.switches),("act","10","A"))
            self.assertEqual(a.decide("short").question,"00")
            self.assertEqual(a.decide("short").one_enough,("00",))
            self.assertEqual(a.mind.records,{"10":True})
            self.assertEqual(a.decide("explain").kind,"ask")
            self.assertEqual(len(a.mind.records),1)

    def test_both_answers_make_a_shortest_plan(self):
        for reply in (False,True):
            m=TaskPlanner(2,"00",[("10",True)])
            m.observe("00",reply)
            result=m.decide()
            self.assertEqual(result.end,"00" if reply else "10")
            self.assertEqual(result.switches,"" if reply else "A")
            self.assertEqual(result.left,4)
            self.assertEqual(m.decide("explain").kind,"ask")

    def test_no_access_to_hidden_answer(self):
        def do_not_call(_):
            self.fail("Kein Versuch erlaubt")
        m=Planner(2,"00",[("10",True)])
        self.assertEqual(pursue(m,"pass",do_not_call).end,"10")
        self.assertEqual(m.mind.records,{"10":True})

    def test_consensus_over_plans_keeps_all_ties(self):
        for n in (2,3,4):
            states=space(n).switches
            for start in states:
                masks=shortest_masks(n,start)
                for i,key in enumerate(alternatives(n).keys):
                    legal=[s for j,s in enumerate(states) if key&(1<<j)]
                    distances={s:sum(1 for a,b in zip(start,s) if a!=b) for s in legal}
                    goals={s for s in legal if distances[s]==min(distances.values())}
                    actual={s for s in states if masks[s] & (1<<i)}
                    self.assertEqual(actual,goals)

    def test_all_single_step_claims_on_all_binary_histories(self):
        for cases in product((False,True,None),repeat=4):
            states=space(2).switches
            known=[(s,r) for s,r in zip(states,cases) if r is not None]
            m=TaskPlanner(2,"00",known)
            d=m.decide("short")
            if d.kind!="ask":
                continue
            guaranteed=[]
            for question in states:
                if question in m.mind.records or not min(m.mind.counts(question)):
                    continue
                ends=[Planner(2,"00",known+[(question,reply)]).decide("short").kind
                      for reply in (True,False)]
                if ends==["act","act"]:
                    guaranteed.append(question)
            self.assertEqual(set(d.one_enough),set(guaranteed))
            if guaranteed:
                self.assertIn(d.question,guaranteed)

    def test_impossible_information_and_bad_input(self):
        unresolved=Planner(2,"00")
        self.assertEqual(unresolved.decide("pass").kind,"ask")
        for s in space(2).switches:
            unresolved.observe(s,False)
        for goal in GOALS:
            self.assertEqual(unresolved.decide(goal).kind,"conflict")
        with self.assertRaises(ValueError):
            Planner(2,"10").decide("safety")
        with self.assertRaises(ValueError):
            TaskPlanner(2,"22")
        with self.assertRaises(ValueError):
            Planner(2,"00",[("01",True),("01",True)])
        with self.assertRaises(ValueError):
            Planner(2,"11",[("00",None)])

    def test_actual_case_same_rule_same_observations(self):
        history=tuple((s,r=="1") for s,r in (x.split(":") for x in
            "0011:1;1011:0;0010:0;0001:1;0101:0;1100:0;0111:0".split(";")))
        world=truth(space(4).switches,10)
        before=priority(4,4080740)
        costs=[]
        for how,goal in ((Planner,"pass"),(Planner,"short"),(TaskPlanner,"short"),(Planner,"explain")):
            m=how(4,"0000",history,before)
            calls=[]
            result=pursue(m,goal,lambda s:calls.append(s) or world[s])
            self.assertEqual(result.end,"0001")
            self.assertEqual(result.switches,"D")
            self.assertTrue(world[result.end])
            self.assertEqual(len(calls),len(set(calls)))
            self.assertFalse(set(calls)&set(dict(history)))
            costs.append(len(calls))
            if how is TaskPlanner:
                self.assertEqual(calls,["0000"])
        self.assertEqual(costs,[0,6,1,9])

    def test_model_limit(self):
        # Mit unveränderten Beobachtungen kommt bei einer defekten Tür ein anderer Befund.
        h=[("10",True)]
        m=Planner(2,"00",h)
        promised=m.decide("pass").end
        outside={x:False for x in space(2).switches}
        self.assertFalse(outside[promised])
        m.observe("00",False)
        m.observe("11",False)
        m.observe("01",True)
        self.assertEqual(m.decide().kind,"act")
        self.assertEqual(m.decide().end,"01")

    def test_question_bounds_and_certificate(self):
        for key in alternatives(3).keys:
            oracle=truth(space(3).switches,key)
            for start in space(3).switches:
                counts=[]
                for variant in (Planner,TaskPlanner):
                    p=variant(3,start)
                    audit=[]
                    d=pursue(p,"short",oracle.__getitem__,audit)
                    self.assertEqual(d.kind,"act")
                    self.assertTrue(oracle[d.end])
                    self.assertEqual(len(d.switches),min(len(moves(start,s)) for s in oracle if oracle[s]))
                    self.assertEqual(len(audit),len(set(t["x"] for t in audit)))
                    self.assertLessEqual(len(audit),len(oracle))
                    counts.append(len(audit))
                self.assertLessEqual(counts[1],counts[0])
