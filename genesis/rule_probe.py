"""G8 · Gegenprobe. Außenwelt und verborgene Lösung sind keine Eingaben."""
from dataclasses import dataclass
from functools import lru_cache

from .rule_core import Learner, opens, space

METHODS = ("stop", "random", "challenge")


@dataclass(frozen=True)
class Alternatives:
    keys: tuple[int, ...]
    formulas: tuple[tuple[str, ...], ...]
    yes: dict[str, int]


@lru_cache(maxsize=3)
def alternatives(n):
    if type(n) is not int or n not in (2, 3, 4):
        raise ValueError("G8 verwendet zwei bis vier Schalter")
    domain = space(n)
    # Eine Wahrheitstabelle ist hier eine Zahl. Bit i: öffnet bei Stellung i.
    # Einfachere Erklärungen zuerst. Mehrere Schreibweisen zählen nicht mehrfach.
    simple = {sum(1 << i for i,s in enumerate(domain.switches) if opens(rule,s)):rule
              for rule in domain.rules}
    formulas = {bits:(name,) for bits,name in simple.items()}
    for a, first in simple.items():
        for b, second in simple.items():
            if a < b:
                formulas.setdefault(a | b,(first,second))
    keys = tuple(sorted(formulas))
    yes = {s:sum(1 << i for i,bits in enumerate(keys) if bits & (1 << j))
           for j,s in enumerate(domain.switches)}
    return Alternatives(keys,tuple(formulas[k] for k in keys),yes)


class Investigator:
    """Nur see liefert Rückmeldung. Korrektur immer aus denselben Erfahrungen."""
    def __init__(self,n,order=None):
        self.lib = alternatives(n)
        self.old = Learner(n)
        self.order = tuple(self.old.domain.switches if order is None else order)
        if sorted(self.order) != sorted(self.old.domain.switches):
            raise ValueError("Jede Stellung muss genau einmal vorkommen")
        self.records = {}
        self.candidates = (1 << len(self.lib.keys)) - 1
        self.expanded = False

    @property
    def count(self):
        return self.candidates.bit_count()

    @property
    def rule(self):
        if not self.expanded:
            return (self.old.solution,) if self.old.solution else None
        return self.lib.formulas[self.candidates.bit_length()-1] if self.count == 1 else None

    @property
    def status(self):
        if not self.count:
            return "conflict"
        if self.count == 1:
            return "confirmed"
        return "tentative" if self.rule is not None else "search"

    def predict(self,state):
        rule = self.rule
        return any(opens(term,state) for term in rule) if rule else None

    def see(self,state,result):
        if state not in self.lib.yes or type(result) is not bool:
            raise ValueError("Stellung und Ja/Nein-Antwort erwartet")
        if state in self.records:
            raise ValueError("Doppelte Stellung")
        self.old.see(state,result)
        self.records[state] = result
        match = self.lib.yes[state]
        self.candidates &= match if result else ~match
        if not self.old.count and not self.expanded:
            # Ändere das Modell erst nach Widerlegung, nicht bei bloßer Unsicherheit.
            self.expanded = True
            self.candidates = (1 << len(self.lib.keys))-1
            for past, outcome in self.records.items():
                mask = self.lib.yes[past]
                self.candidates &= mask if outcome else ~mask

    def counts(self,s):
        yes = (self.candidates & self.lib.yes[s]).bit_count()
        return yes, self.count-yes

    def dissent(self,s):
        prediction = self.predict(s)
        if prediction is None:
            raise ValueError("Keine eindeutige Arbeitsregel")
        yes,no = self.counts(s)
        return no if prediction else yes

    def ask(self,method="challenge"):
        if method not in METHODS:
            raise ValueError("Keine bekannte Teststrategie")
        if self.status in ("confirmed","conflict"):
            return None
        if not self.expanded and self.old.count > 1:
            return self.old.choose(self.order).state
        probing = not self.expanded
        if probing and method == "stop":
            return None
        best, value = None, 0
        for s in self.order:
            if s in self.records:
                continue
            score = self.dissent(s) if probing else min(self.counts(s))
            if score > value:
                best,value = s,score
                if probing and method == "random":
                    break
        if best is None:
            raise AssertionError("Verschiedene Tabellen sind unterscheidbar")
        return best
