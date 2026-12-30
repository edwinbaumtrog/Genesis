"""G7 · Der Lerner sieht Schalter und Antworten. Er bekommt nie die Weltregel."""
from dataclasses import dataclass
from functools import lru_cache
from itertools import product

ANY = "*"
POLICIES = ("random", "useful", "split")


def opens(rule: str, switches: str) -> bool:
    """Eine 1 fordert AN, eine 0 AUS. Ein Stern hat keine Forderung."""
    return all(r == ANY or r == s for r, s in zip(rule, switches, strict=True))


def plan(rule: str, start: str) -> list[int]:
    """Nur abweichende, relevante Schalter umlegen. Jeder Index ist ein Schritt."""
    if not rule or any(r not in "01*" for r in rule) or any(b not in "01" for b in start):
        raise ValueError("Keine gültige Regel oder Schalterstellung")
    return [i for i, (r, s) in enumerate(zip(rule, start, strict=True))
            if r != ANY and r != s]


def flip(state: str, index: int) -> str:
    if not 0 <= index < len(state):
        raise IndexError(index)
    return state[:index] + ("0" if state[index] == "1" else "1") + state[index+1:]


@dataclass(frozen=True)
class Space:
    switches: tuple[str, ...]
    rules: tuple[str, ...]
    yes: dict[str, int]


@lru_cache(maxsize=5)
def space(n: int) -> Space:
    if type(n) is not int or not 2 <= n <= 6:
        raise ValueError("Zwei bis sechs Schalter")
    switches = tuple(map("".join, product("01", repeat=n)))
    rules = tuple(map("".join, product("*01", repeat=n)))
    # Ein Bit pro denkbarer Regel, kein Zugriff auf eine versteckte Tür.
    # Bit i ist 1, wenn Regel i für die jeweilige Stellung 'offen' vorhersagt.
    yes = {s: sum(1 << i for i, r in enumerate(rules) if opens(r, s)) for s in switches}
    return Space(switches, rules, yes)


@dataclass(frozen=True)
class Question:
    state: str
    yes: int
    no: int

    @property
    def balance(self):
        return min(self.yes, self.no)


class Learner:
    """Alle noch mit den Beobachtungen vereinbaren Erklärungen."""
    def __init__(self, n: int, retained: str | None = None):
        self.domain = space(n)
        self.evidence = {}
        self.possible = (1 << len(self.domain.rules)) - 1
        if retained is not None:
            if len(retained) != n or any(v not in "*01" for v in retained):
                raise ValueError("Beschädigter Regelrest")
            # Nur die noch vorhandenen Bedingungen festhalten, nicht die Sterne.
            self.possible = sum(1 << i for i, r in enumerate(self.domain.rules)
                                if opens(retained, r))

    @property
    def count(self):
        return self.possible.bit_count()

    @property
    def solution(self):
        if self.count != 1:
            return None
        return self.domain.rules[self.possible.bit_length()-1]

    def names(self):
        return [r for i, r in enumerate(self.domain.rules) if self.possible & (1 << i)]

    def question(self, state: str) -> Question:
        if state not in self.domain.yes:
            raise ValueError("Ungültige Schalterstellung")
        yes = (self.domain.yes[state] & self.possible).bit_count()
        return Question(state, yes, self.count - yes)

    def see(self, state: str, result: bool):
        if type(result) is not bool or state not in self.domain.yes:
            raise ValueError("Erwartet: Schalterstellung und eine Ja/Nein-Antwort")
        compatible = self.domain.yes[state]
        self.possible &= compatible if result else ~compatible
        self.evidence[state] = result

    def choose(self, order, policy: str = "split") -> Question | None:
        if policy not in POLICIES:
            raise ValueError("Unbekannte Auswahlstrategie")
        if self.count <= 1:
            return None
        best = None
        for state in order:
            if state in self.evidence:
                continue
            q = self.question(state)
            # Der erste Vergleich kennt nur das Protokoll, nicht die Uneinigkeit.
            if policy == "random":
                return q
            if not q.balance:
                continue
            if policy == "useful":
                return q
            if best is None or q.balance > best.balance:
                best = q
                if best.yes == best.no:
                    break
        if best is None:
            raise ValueError("Keine unterscheidende Frage im Angebot")
        return best
