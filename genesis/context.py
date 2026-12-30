"""G2: Kann EIN Türnetz die frühere Eintrittsaktion bis zur letzten Tür nutzen?"""
from dataclasses import dataclass
from math import isfinite
from random import Random

from . import selector
from .agent import BLOCK, ROOMS, ChoiceLoop, episode
from .checks import act, estimate
from .model import Net
from .recurrent import DoorRNN, EMPTY, SILENCE, signal

FORMAT = "genesis-context-1"
DEFAULT_BLOCKS = 500
TEST_SIZE = 128
POSITIONS = (1, 5, 10, BLOCK)


def states(model, entrance):
    """Der Puls erfolgt genau einmal. Der Zwischenzustand beginnt bei jedem Besuch bei null."""
    h = model.advance(EMPTY, entrance)
    yield h
    for _ in range(BLOCK-1):
        h = model.advance(h)
        yield h


@dataclass
class SharedAgent(ChoiceLoop):
    seed: int
    door: DoorRNN
    chooser: Net
    counts: list[int]
    history: list[list[int]]
    policy = "learned"
    # Optionales Vergleichsnetz nur im Labor, ohne Einfluss auf die gewählten Räume.
    control: DoorRNN | None = None

    @classmethod
    def new(cls, seed):
        return cls(seed, DoorRNN.new(seed), selector.new(seed), [0]*3, [[], [], []])

    def train_doors(self, room, rng, direction):
        # Nur die Simulation kennt die Raumregel. Die eigene Aktion wird einmal kopiert.
        tasks = [episode(rng, room, direction) for _ in range(BLOCK)]
        if self.control is not None:
            self.control.visit(SILENCE, tasks)
        return self.door.visit(signal(room), tasks)

    def probe_doors(self, room, tasks):
        # Rückmeldung der Raumwahl. Gleiche Positionen vor/nach der Übung.
        memory = list(states(self.door, signal(room)))
        return sum(act(self.door.score(x, memory[i % BLOCK])) == y
                   for i, (x, y) in enumerate(tasks)) / len(tasks)

    def state(self):
        if self.control is not None:
            raise ValueError("Gepaarte Laborläufe sind keine Live-Instanzen")
        return dict(version=FORMAT, seed=self.seed, counts=self.counts[:],
                    history=[h[:] for h in self.history], chooser=self.chooser.state(),
                    door=self.door.state())

    @classmethod
    def restore(cls, state):
        if state.get("version") != FORMAT or type(state["seed"]) is not int:
            raise ValueError("Kein G2-Lernstand")
        counts, history = state["counts"], state["history"]
        if len(counts) != 3 or len(history) != 3:
            raise ValueError("Drei Räume erwartet")
        for n, h in zip(counts, history, strict=True):
            if (type(n) is not int or n < 0 or len(h) != min(4, n)
                    or any(type(v) is not int or not 0 <= v <= BLOCK for v in h)):
                raise ValueError("Ungültige Besuchshistorie")
        chooser = Net(**state["chooser"])
        if (len(chooser.hidden) != selector.UNITS or len(chooser.out) != selector.UNITS
                or any(len(r) != selector.INPUTS for r in chooser.hidden)
                or not all(isfinite(v) for r in [*chooser.hidden, chooser.out] for v in r)):
            raise ValueError("Ungültige Raumwahl")
        return cls(state["seed"], DoorRNN.restore(state["door"]), chooser, counts, history)


def balanced(seed, size=TEST_SIZE):
    """Vier gleich häufige Vorzeichenpaare. Je Paar dieselben Störwerte in beiden Räumen."""
    rng = Random(f"context-test:{seed}")
    for _ in range(size // 4):
        for a in (-1, 1):
            for b in (-1, 1):
                yield [a, b, rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), 1.0]


def paired_score(net, h0, h1, samples):
    """Treffer auf beiden Regeln; bei B=-1 zusätzlich beide widersprüchlichen Ziele prüfen."""
    first = second = both = conflicts = 0
    for x in samples:
        a, b = x[:2]
        ok0 = act(net.score(x, h0)) == a
        ok1 = act(net.score(x, h1)) == a*b
        first += ok0
        second += ok1
        if b == -1:
            conflicts += 1
            both += int(ok0 and ok1)
    n = len(samples)
    return dict(routine=first/n, combination=second/n, accuracy=(first+second)/(2*n),
                conflict=both/conflicts)


def exam(net, seed):
    """Nur Inferenz. Die Trainingsdaten, Raumzähler und Auswahlhistorie sind nicht zugänglich."""
    xs = list(balanced(seed))
    paths = [list(states(net, signal(r))) for r in range(3)]
    result = {}
    for k in POSITIONS:
        result[str(k)] = paired_score(net, paths[0][k-1], paths[1][k-1], xs)
    # Eingriff 1: Vor der letzten Entscheidung nur h auf null setzen.
    result["reset"] = paired_score(net, EMPTY, EMPTY, xs)
    # Eingriff 2: Aktion beim Eintritt vertauschen, Welt und Sensoren unverändert lassen.
    result["swap"] = paired_score(net, paths[1][-1], paths[0][-1], xs)
    rng = Random(f"context-noise:{seed}")
    result["noise"] = sum(act(net.score(x, paths[2][-1])) == y
                          for x, y in (episode(rng, 2) for _ in xs)) / len(xs)
    x = [1, -1, 0.23, -0.17, 1.0]
    result["example"] = dict(x=x, states=[path[-1] for path in paths[:2]],
                             scores=[net.score(x, path[-1]) for path in paths[:2]],
                             reset_score=net.score(x, EMPTY))
    return result


def trial(seed, blocks):
    """Gleiche Gewichte, Aufgaben und Reihenfolge für die Kontrolle ohne Eintrittssignal."""
    learner = SharedAgent.new(seed)
    blind = DoorRNN.new(seed)
    learner.control = blind
    for _ in range(blocks):
        learner.step()
    values = exam(learner.door, seed)
    last = values[str(BLOCK)]
    # Auch in der Prüfung darf die Kontrolle KEINEN Eintrittsimpuls bekommen.
    h = list(states(blind, SILENCE))[-1]
    muted = paired_score(blind, h, h, list(balanced(seed)))
    if muted["accuracy"] > 0.75 or muted["conflict"] != 0:
        raise RuntimeError("Verletzte Kontrolle: Raum bei gleichen Messwerten unterscheidbar")
    return dict(seed=seed, visits_0=learner.counts[0], visits_1=learner.counts[1],
                visits_2=learner.counts[2], **{f"door_{k}": values[str(k)]["accuracy"]
                                              for k in POSITIONS},
                routine=last["routine"], combination=last["combination"],
                conflict=last["conflict"], reset=values["reset"]["accuracy"],
                swapped=values["swap"]["accuracy"], blind=muted["accuracy"],
                noise=values["noise"], paired_delta=last["accuracy"]-values["reset"]["accuracy"])


def compare(seed, trials, blocks):
    if trials < 2 or blocks < 1:
        raise ValueError("Mindestens zwei Starts und ein Block erforderlich")
    rows = [trial(seed+i, blocks) for i in range(trials)]
    return {k: estimate([row[k] for row in rows]) for k in rows[0] if k != "seed"}, rows
