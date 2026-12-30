"""Tests der Fragefolge im HTML-Bericht; keine Kenntnis der künftigen Antworten."""
import unittest
from collections import Counter

from genesis.probe_study import examples
from genesis.probe_lab import frames, live
from genesis.rule_core import space


class PresentationTests(unittest.TestCase):
    def test_only_the_world_answer_is_different(self):
        starts=("00","10","11")
        events=[]
        for door in (lambda s:s=="10",lambda s:s[0]!=s[1]):
            actual=[]
            sequence=frames(2,lambda s:actual.append(s) or door(s),space(2).switches,starts)
            self.assertEqual(actual,["00","10","11","01"])
            self.assertEqual(sequence["at"],[3])
            self.assertEqual(sequence["choices"][0],[{"x":"01","against":1,"chosen":True}])
            events.append(sequence["events"])
        self.assertEqual(events[0][:3],events[1][:3])
        self.assertNotEqual(events[0][-1]["actual"],events[1][-1]["actual"])

    def test_four_switch_ranking_and_open_question(self):
        story=live(4,70,4080980)
        self.assertEqual(story["first"],6)
        self.assertEqual(len(story["choices"][0]),10)
        # Gegenstimmen nochmals unabhängig aus den Öffnungsmengen herleiten.
        switches=space(4).switches
        simple={frozenset(s for s in switches if all(i=="*" or i==v for i,v in zip(r,s)))
                for r in space(4).rules}
        prior=story["events"][:6]
        viable={a|b for a in simple for b in simple
                if all((e["x"] in a or e["x"] in b)==e["actual"] for e in prior)}
        self.assertEqual(len(viable),23)
        for x in story["choices"][0]:
            self.assertEqual(x["against"],sum(x["x"] in r for r in viable))
        self.assertEqual(Counter(x["against"] for x in story["choices"][0]),{4:4,3:6})
        self.assertEqual([x["x"] for x in story["events"][-2:]],["0110","0010"])
        self.assertEqual(story["events"][-2]["models"],4)
        self.assertIsNone(story["events"][-2]["rule"])
        self.assertEqual(story["events"][-1]["flag"],"confirmed")
        self.assertEqual(story["events"][-1]["models"],1)

    def test_unsupported_world_says_so(self):
        self.assertEqual(examples()["parity"],"conflict")
        for value in (0,-1,65536):
            with self.assertRaises(ValueError):
                live(4,value,42)

    def test_uncertainty_is_not_success_after_budget(self):
        # Pausen müssen bei echten Restalternativen auch als solche erkennbar sein.
        unresolved = 0
        for k in (3,6,9,15,20,24,33,48,57,65,66,70,80,96,129,130):
            try:
                trial=live(4,k,51)
            except ValueError:
                continue
            end=trial["events"][-1]
            if end["models"]>1:
                unresolved+=1
                self.assertEqual(end["flag"],"tentative")
                self.assertEqual(len(trial["at"]),2)
        self.assertGreater(unresolved,0)
