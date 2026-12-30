"""G8 · Welt, Frageauswahl, Modellwechsel und Auswertung getrennt prüfen."""
import unittest
from itertools import permutations
from genesis.rule_probe import Investigator,alternatives,METHODS
from genesis.rule_core import space,opens
from genesis.probe_study import (examples,compare_one,run,truth,trials,summarize,
                                 REPETITIONS,LIMIT)


class ProbeTests(unittest.TestCase):
    def test_no_duplicate_tables_or_missing_disjunctions(self):
        for n,num in [(2,15),(3,157),(4,1885)]:
            lib=alternatives(n)
            self.assertEqual(len(set(lib.keys)),num)
            simple={tuple(opens(x,s) for s in space(n).switches) for x in space(n).rules}
            union={tuple(a or b for a,b in zip(u,v)) for u in simple for v in simple}
            realized={tuple(truth(space(n).switches,i).values()) for i in lib.keys}
            self.assertEqual(union,realized)
            for i,terms in zip(lib.keys,lib.formulas):
                self.assertEqual(list(truth(space(n).switches,i).values()),
                    [any(opens(t,s) for t in terms) for s in space(n).switches])

    def test_two_worlds_same_start_different_revisions(self):
        data=examples()
        self.assertEqual(data["demo"][:3],data["control"][:3])
        self.assertEqual(data["demo"][2]["rule"],["10"])
        self.assertEqual(data["demo"][2]["status"],"tentative")
        self.assertEqual(data["demo"][-1]["state"],"01")
        self.assertEqual(data["demo"][-1]["rule"],["01","10"])
        self.assertEqual(data["control"][-1]["rule"],["10"])
        self.assertEqual(data["parity"],"conflict")

    def test_no_hindsight(self):
        m=Investigator(2)
        for state,v in [("00",False),("10",True),("11",False)]:
            m.see(state,v)
        self.assertEqual(m.old.count,1)
        self.assertFalse(m.expanded)
        self.assertEqual(m.count,2)
        self.assertIsNone(m.ask("stop"))
        self.assertEqual(m.ask("random"),"01")
        self.assertEqual(m.ask(),"01")
        self.assertEqual(len(m.records),3)
        self.assertEqual(m.dissent("01"),1)
        self.assertFalse(m.predict("01"))
        m.see("01",True)
        self.assertTrue(m.expanded)
        self.assertTrue(m.predict("01"))
        self.assertIsNone(m.ask())

    def test_split_is_not_an_oracle(self):
        # Gewonnen wird nicht auf jeder Tür. Wähle dieselbe Frage bei gleicher Evidenz.
        m=Investigator(4)
        for s in ("1110","0001","1001","0000","0101","0011"):
            m.see(s,s=="0001")
        self.assertEqual(m.rule,("0001",))
        self.assertGreater(m.count,1)
        q=m.ask()
        self.assertEqual(m.dissent(q),max(m.dissent(k) for k in m.order if k not in m.records))
        self.assertLess(m.dissent(q),m.count)
        self.assertFalse(m.expanded)
        m.see(q,not m.predict(q))
        self.assertTrue(m.expanded)
        self.assertGreater(m.count,1)
        follow=m.ask()
        self.assertEqual(min(m.counts(follow)),max(min(m.counts(s)) for s in m.order))
        self.assertNotIn(follow,m.records)

    def test_exhaustive_two_by_two(self):
        for permutation in permutations(space(2).switches):
            for mask in alternatives(2).keys:
                sample=compare_one(2,mask,permutation,0)
                for row in sample:
                    if row["method"]!="stop":
                        self.assertEqual(row["errors"],0)
                    self.assertLessEqual(row["checks"],LIMIT)
                    self.assertLessEqual(row["total"],4)

    def test_no_duplicate_or_unpaid_queries(self):
        for k in alternatives(3).keys:
            oracle=truth(space(3).switches,k)
            for method in METHODS:
                reads=[]
                def door(s):
                    self.assertNotIn(s,reads)
                    reads.append(s)
                    return oracle[s]
                agent,cost=run(3,list(oracle),door,method)
                self.assertEqual(len(reads),cost['fit']+cost['checks']+cost['revision'])
                self.assertEqual(agent.records,{s:oracle[s] for s in reads})
                if agent.status=="confirmed":
                    self.assertEqual([agent.predict(q) for q in oracle],list(oracle.values()))

    def test_contradiction_outside_the_language(self):
        m=Investigator(3)
        for s in m.order:
            m.see(s,s.count('1')%2==1)
        self.assertEqual(m.status,"conflict")
        self.assertIsNone(m.rule)
        self.assertIsNone(m.ask())

    def test_reject_invalid_uses(self):
        for n in (False,0,1,5,6,40):
            with self.assertRaises(ValueError):
                alternatives(n)
        with self.assertRaises(ValueError):
            Investigator(2,["00","01","11","11"])
        m=Investigator(2)
        with self.assertRaises(ValueError):
            m.ask("magic")
        with self.assertRaises(ValueError):
            m.see("00",1)
        self.assertFalse(m.records)
        m.see("00",True)
        with self.assertRaises(ValueError):
            m.see("00",False)
        self.assertEqual(m.records,{"00":True})

    def test_outcome_accounting(self):
        rows=list(trials(2))
        self.assertEqual(len(rows),15*REPETITIONS*len(METHODS))
        case=summarize(rows,sizes=(2,))["2"]
        wrong=case["groups"]["wrong"]
        self.assertEqual(wrong["stop"]["caught"],0)
        self.assertEqual(wrong["challenge"]["missed"],0)
        self.assertEqual(wrong["challenge"]["caught"],wrong["random"]["caught"])
        self.assertEqual(sum(wrong["paired"].values()),wrong["stop"]["runs"])
        for bad in (rows[:-1],rows+[rows[0]],rows[1:]+[rows[-1]]):
            with self.assertRaises(ValueError):
                summarize(bad,sizes=(2,))
