"""Genesis 0.6 · Kleine Gegenproben und Reproduktion im isolierten Ordner."""
from contextlib import redirect_stdout
import io
import json
from pathlib import Path
import tempfile
import unittest

from genesis.rule_core import Learner, flip, opens, plan, space
from genesis.rule_tasks import (Door, erase, repair, check_memory, damage_trial, unusual,
                                learn, check_plans)
from genesis.rule_explorer import (Notebook, Request, propose, simulated_sources, envelope,
                                   encode, restore, run)
from genesis.rule_lab import demo_graph, journey
from genesis.rule_study import rows_for, summary


class DiscoveryTests(unittest.TestCase):
    def test_exact_fork(self):
        mind = Learner(2)
        self.assertEqual(mind.count,9)
        mind.see("00",False)
        mind.see("10",True)
        self.assertEqual(set(mind.names()),{"1*","10"})
        self.assertEqual(mind.question("01").balance,0)
        self.assertEqual(mind.choose(["01","11"]).state,"11")
        self.assertEqual(mind.choose(["01","11"],"random").state,"01")
        mind.see("11",False)
        self.assertEqual(mind.solution,"10")
        self.assertIsNone(mind.choose(["01"]))

    def test_all_rules_and_modes(self):
        for n in (2,3,4):
            for rule in space(n).rules:
                for method in ("random","useful","split"):
                    agent = Learner(n)
                    door = Door(rule)
                    cost = learn(agent,door,space(n).switches,method)
                    self.assertEqual(agent.solution,rule)
                    self.assertLessEqual(cost,2**n)
                    validation = check_plans(agent.solution,door,agent.evidence)
                    self.assertEqual(validation["errors"],0)
                    self.assertEqual(validation["unseen"],2**n-cost)

    def test_balanced_question_is_a_real_split(self):
        for rule in space(3).rules:
            mind=Learner(3)
            order=mind.domain.switches
            while mind.count>1:
                result=mind.choose(order)
                # Unabhängig von der Bitmaske alle verbliebenen Regeln auswerten.
                counts = [sum(Door(r).test(s) for r in mind.names()) for s in order]
                best = max(min(c,mind.count-c) for c in counts)
                self.assertEqual(result.balance,best)
                self.assertGreater(best,0)
                old=mind.count
                mind.see(result.state,Door(rule).test(result.state))
                self.assertLess(mind.count,old)

    def test_unknown_predictions_do_not_leak_the_rule(self):
        mind=Learner(2)
        report=[]
        first=learn(mind,Door("10"),("00","10","01","11"),budget=2,log=report)
        self.assertEqual(first,2)
        self.assertIsNone(mind.solution)
        self.assertEqual([x["state"] for x in report],["00","10"])
        self.assertEqual(mind.count,2)

    def test_shortest_plan_and_irrelevant_switch(self):
        self.assertEqual(plan("10*","011"),[0,1])
        self.assertEqual(plan("10*","101"),[])
        self.assertEqual(flip("011",0),"111")
        self.assertTrue(opens("10*","100"))
        self.assertTrue(opens("10*","101"))
        self.assertFalse(opens("10*","111"))

    def test_model_limit(self):
        trace=unusual()
        self.assertEqual([x["left"] for x in trace],[5,2,1,0])
        self.assertEqual(trace[2]["rule"],"10")
        self.assertIs(trace[-1]["prediction"],False)
        self.assertIs(trace[-1]["result"],True)

    def test_bad_evidence_does_not_make_fake_certainty(self):
        m=Learner(2)
        for setting, bit in (("20",True),("1",False),("00",1),("000",None)):
            with self.assertRaises(ValueError):
                m.see(setting,bit)
        self.assertEqual(m.count,9)
        m.see("11",False)
        m.see("11",True)
        self.assertEqual(m.count,0)
        self.assertIsNone(m.solution)
        self.assertIsNone(m.choose(m.domain.switches))

    def test_live_and_html_correspond(self):
        data=demo_graph()
        self.assertEqual(len(data["graph"]),81)
        self.assertEqual(data["graph"]["01--"]["chosen"],"11")
        self.assertEqual(data["graph"]["0101"]["names"],[])
        for record, point in data["graph"].items():
            matching=[r for r in space(2).rules if all(
                v=="-" or Door(r).test(x)==(v=="1") for x,v in zip(data["order"],record))]
            self.assertEqual(matching,point["names"])


class RecoveryTests(unittest.TestCase):
    def test_no_information_from_deletion(self):
        # Früher 10** oder 1*0*? Derselbe Rest und dieselbe Beobachtung.
        for rule,index in (("10**",1),("1*0*",2),("1**0",3)):
            self.assertEqual(erase(rule,index),"1***")
        m=Learner(4,"1***")
        self.assertEqual(m.count,27)
        self.assertEqual(m.evidence,{})
        self.assertEqual({r for r in m.names() if r.count("*")==2},
                         {"10**","11**","1*0*","1*1*","1**0","1**1"})

    def test_error_can_appear_late(self):
        checks=check_memory("1*",Door("10"),["00","01","10","11"])
        self.assertEqual(checks,[("10",True),("11",False)])
        self.assertEqual(repair(2,"1*",checks,Door("10"),space(2).switches),("10",1,0))

    def test_repair_after_deleting_every_possible_single_constraint(self):
        for target in space(3).rules:
            door=Door(target)
            domain=space(3).switches
            for i,v in enumerate(target):
                if v=="*":
                    continue
                broken=erase(target,i)
                checks=check_memory(broken,door,domain)
                self.assertFalse(checks[-1][1])
                for hint in (broken,None):
                    self.assertEqual(repair(3,hint,checks,door,domain)[0],target)
        self.assertIsNone(damage_trial("***",Door("***"),87))

    def test_event_pairing_and_missing_runs(self):
        all_rows=list(rows_for(2))
        tests=[row for row,_ in all_rows]
        faults=[f for _,f in all_rows if f]
        stat=summary(tests,faults,sizes=(2,))["study"]["2"]
        self.assertEqual((len(tests),len(faults)),(108,32))
        self.assertEqual(stat["pairs"],36)
        for subset,bad in ((tests[:-1],faults),(tests,faults[:-1]),(tests+[tests[0]],faults)):
            with self.assertRaises(ValueError):
                summary(subset,bad,sizes=(2,))


class AgendaTests(unittest.TestCase):
    def test_one_action_one_observation_and_no_infinite_loop(self):
        class Limit:
            calls=0
            def test(self,s):
                self.calls+=1
                return True
        b=Notebook()
        mocks={k:Limit() for k in b.minds}
        q,alternatives=propose(b.minds)
        self.assertEqual(len(alternatives),3)
        self.assertEqual(q.score,max(a.score for a in alternatives))
        b.advance(mocks,1)
        self.assertEqual(sum(m.calls for m in mocks.values()),1)
        for bad in (0,-1,65,True,2.4):
            with self.assertRaises(ValueError):
                b.advance(mocks,bad)
        b.advance(mocks,64)
        self.assertIsNone(propose(b.minds)[0])
        count=len(b.events)
        b.advance(mocks,3)
        self.assertEqual(len(b.events),count)
        self.assertEqual(count,sum(m.calls for m in mocks.values()))

    def test_history_never_reads_the_future(self):
        book=Notebook()
        rooms=simulated_sources(23)
        sample=journey(23)
        for step in range(len(sample["events"])):
            snapshot=book.state()
            del snapshot["events"]
            self.assertEqual(sample["frames"][step],snapshot)
            book.advance(rooms,1)
        self.assertEqual(sample["events"],book.events)
        self.assertEqual(book.state()["choice"],None)
        for name,mind in book.minds.items():
            self.assertEqual(mind.solution,rooms[name].secret)

    def test_restart_then_stop(self):
        with tempfile.TemporaryDirectory() as root, redirect_stdout(io.StringIO()):
            target=Path(root)
            directory=run(target,41,3)
            self.assertEqual(len(restore(directory/"stand.json",41).events),3)
            run(target,41,64)
            end=restore(directory/"stand.json",41)
            baseline=Notebook()
            baseline.advance(simulated_sources(41),64)
            baseline.advance(simulated_sources(41),64)
            self.assertEqual(end.state(),baseline.state())
            prior=(directory/"stand.json").read_bytes()
            run(target,41,5)
            self.assertEqual((directory/"stand.json").read_bytes(),prior)
            self.assertTrue((directory/"labor.html").is_file())

    def test_checksum_identity_and_invalid_order(self):
        b=Notebook()
        b.advance(simulated_sources(42),3)
        with tempfile.TemporaryDirectory() as tmp:
            file=Path(tmp)/"stand.json"
            data=envelope(42,b)
            file.write_text(encode(data),"utf-8")
            self.assertEqual(restore(file,42).state(),b.state())
            with self.assertRaises(ValueError):
                restore(file,43)
            data["notebook"]["events"][0]["result"]=not data["notebook"]["events"][0]["result"]
            file.write_text(encode(data),"utf-8")
            with self.assertRaises(ValueError):
                restore(file,42)
        with self.assertRaises(ValueError):
            b.record(Request("Atelier",Learner(2).question("00")),False)
