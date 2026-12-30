"""G9: Was weiß ich über eine konkrete Handlung? Keine Welt oder versteckte Lösung."""
from dataclasses import dataclass
from functools import lru_cache

from .rule_core import space, opens
from .rule_probe import Investigator, alternatives

GOALS = ("pass", "short", "explain")


def moves(start, end):
    return "".join("ABCD"[i] for i,(a,b) in enumerate(zip(start,end,strict=True)) if a!=b)


def nearest(settings, start):
    """Alle Kandidaten nach Zahl der umgelegten Schalter, dann nach Stellung."""
    return sorted(settings,key=lambda s:(len(moves(start,s)),s))


@lru_cache(maxsize=28)
def shortest_masks(n, start):
    """Bit i stimmt, wenn diese Zielstellung für Regel i optimal ist. Gleichstände behalten."""
    lib = alternatives(n)
    domain=space(n).switches
    if start not in domain:
        raise ValueError("Keine solche Startstellung")
    prior = 0
    best = {}
    for distance in range(n+1):
        layer = 0
        for state in domain:
            if len(moves(start,state))==distance:
                best[state]=lib.yes[state] & ~prior
                layer |= lib.yes[state]
        prior |= layer
    return best


@dataclass(frozen=True)
class Decision:
    kind: str
    left: int
    end: str | None=None
    switches: str | None=None
    question: str | None=None
    yes: int=0
    no: int=0
    one_enough: tuple[str,...]=()


class Planner:
    """Ein Planer pro Aufgabe. Nur 'observe' liefert neue Antworten."""
    def __init__(self,n,start,history=(),priority=None):
        self.mind=Investigator(n,priority)
        self.n=n
        if start not in self.mind.lib.yes:
            raise ValueError("Keine solche Ausgangslage")
        self.start=start
        self.targets=nearest(self.mind.old.domain.switches,start)
        for setting,opened in history:
            self.observe(setting,opened)

    def observe(self,state,result):
        self.mind.see(state,result)

    def first_guess(self):
        # Vergleich: die einfache Erstregel ganz ohne weitere Prüfung anwenden.
        if self.mind.rule is None:
            return None
        return next((x for x in self.targets if self.mind.predict(x)),None)

    def shared(self,goal,pool):
        if goal not in GOALS:
            raise ValueError("Unbekanntes Ziel")
        if not pool or (goal=="explain" and pool.bit_count()>1):
            return None
        masks=self.mind.lib.yes if goal=="pass" else shortest_masks(self.n,self.start)
        for x in self.targets:
            if masks[x] & pool == pool:
                return x
        return None

    def decide(self,goal="short"):
        m=self.mind
        if goal not in GOALS:
            raise ValueError("Unbekanntes Ziel")
        if not m.count:
            return Decision("conflict",0)
        end=self.shared(goal,m.candidates)
        if end is not None:
            return Decision("act",m.count,end,moves(self.start,end))
        # Die Frage wird VOR der Antwort gewählt. Gleiche Politik wie für die Vollregel.
        score=0
        best=None
        final=[]
        for state in m.order:
            if state in m.records:
                continue
            yes=m.candidates & m.lib.yes[state]
            no=m.candidates ^ yes
            split=min(yes.bit_count(),no.bit_count())
            if not split:
                continue
            if split>score:
                best=state
                score=split
            if self.shared(goal,yes) is not None and self.shared(goal,no) is not None:
                final.append(state)
        if best is None:
            raise AssertionError("Verschiedene Regeln müssen unterscheidbar sein")
        a,b=m.counts(best)
        return Decision("ask",m.count,question=best,yes=a,no=b,one_enough=tuple(final))


def pursue(planner,goal,ask,trace=None):
    """Lernen bis die konkrete Aufgabe lösbar ist, höchstens eine Anfrage pro Stellung."""
    while True:
        action=planner.decide(goal)
        if action.kind!="ask":
            return action
        state=action.question
        response=ask(state)
        planner.observe(state,response)
        if trace is not None:
            trace.append(dict(x=state,actual=response,left=planner.mind.count,
                              yes=action.yes,no=action.no,one=list(action.one_enough)))
