"""Ein einziges Türnetz. Von der Welt sieht es nur Sensoren und die eigene Eintrittsaktion."""
from dataclasses import dataclass
from math import exp, sqrt, tanh, isfinite
from random import Random

from .checks import act, feedback
from .inference import dot, features
from .model import Net

SIZE = 4           # vier kurzlebige Aktivierungen, keine Raum-Register
ACTIONS = 3
WIDTH = 16
HEAD_RATE = 0.9
CELL_RATE = 0.04
EMPTY = (0.0,) * SIZE
SILENCE = (0.0,) * ACTIONS


def signal(action):
    """Leitung von der Raumwahl. Nur zum Zeitpunkt der Aktion aktiv."""
    if action not in range(ACTIONS):
        raise ValueError("Unbekannte Eintrittsaktion")
    return tuple(float(i == action) for i in range(ACTIONS))


def residual(score, target):
    """Ableitung von log(sigmoid(target * score)), auch für große Beträge."""
    z = exp(-abs(score))
    return target * (z / (1 + z) if target * score > 0 else 1 / (1 + z))


@dataclass
class DoorRNN:
    cell: list[list[float]]
    head: Net

    @classmethod
    def new(cls, seed):
        rng = Random(f"door-rnn:{seed}")
        # Dieselbe Anfangsdynamik für alle Einheiten. Keine vorgegebene Raumregel.
        cell = [[1.1 * (i == j) for j in range(SIZE)] +
                [rng.uniform(-0.5, 0.5) for _ in range(ACTIONS)] for i in range(SIZE)]
        return cls(cell, Net.mlp(5 + SIZE, WIDTH, rng))

    def advance(self, previous, pulse=SILENCE):
        """h_t = tanh(U h_{t-1} + V a_t). Nach dem Eintritt ist a_t immer null."""
        combined = (*previous, *pulse)
        return tuple(tanh(dot(row, combined)) for row in self.cell)

    def score(self, sensors, hidden):
        return self.head.score([*sensors, *hidden])

    def visit(self, entrance, tasks):
        """20 Einzelentscheidungen, dann gemeinsames Update über die Besuchsfolge.

        Keine Raum-ID in der Schleife. Keine korrekten Lösungen im Vorwärtslauf.
        Das Trainingsziel wird erst aus Aktion und Erfolg rekonstruiert.
        """
        state, pulse = EMPTY, entrance
        tape = []
        mistakes = 0
        for sensors, correct in tasks:
            previous = state
            state = self.advance(previous, pulse)
            x = [*sensors, *state]
            hidden = features(self.head.hidden, x)
            score = dot(self.head.out, hidden)
            choice = act(score)
            success = choice == correct
            mistakes += int(not success)
            target = feedback(choice, success)
            tape.append((previous, pulse, x, hidden, residual(score, target)))
            pulse = SILENCE
        if not tape:
            raise ValueError("Leerer Übungsblock")
        self._backward(tape)
        return mistakes

    def _backward(self, tape):
        """Backpropagation durch die Zeit. Alle Ableitungen am alten Gewichtsstand."""
        grad = [[0.0] * (SIZE + ACTIONS) for _ in range(SIZE)]
        later = EMPTY
        steps = []
        for previous, pulse, x, hidden, error in reversed(tape):
            steps.append((x, hidden, error * HEAD_RATE / len(tape)))
            slopes = [error * w * (1 - h*h)
                      for w, h in zip(self.head.out, hidden, strict=True)]
            # Jedes h_t beeinflusst die aktuelle Tür UND alle folgenden.
            total = list(later)
            for row, slope in zip(self.head.hidden, slopes, strict=True):
                for i in range(SIZE):
                    total[i] += slope * row[5+i]
            delta = [v * (1 - h*h) for v, h in zip(total, x[5:], strict=True)]
            inputs = (*previous, *pulse)
            for i, d in enumerate(delta):
                for j, v in enumerate(inputs):
                    grad[i][j] += d * v / len(tape)
            later = [sum(row[j]*d for row, d in zip(self.cell, delta, strict=True))
                     for j in range(SIZE)]
        # Begrenze nur sehr große Gesamtschritte des rekurrenten Teils.
        norm = sqrt(sum(g*g for row in grad for g in row))
        self.cell = [[v + CELL_RATE * g / max(1.0, norm) for v, g in zip(row, dr, strict=True)]
                     for row, dr in zip(self.cell, grad, strict=True)]
        self.head.ascend(steps)

    def state(self):
        return {"cell": [r[:] for r in self.cell], "head": self.head.state()}

    @classmethod
    def restore(cls, state):
        head = Net(**state["head"])
        cell = state["cell"]
        if (len(cell) != SIZE or any(len(row) != SIZE+ACTIONS for row in cell)
                or len(head.out) != WIDTH or len(head.hidden) != WIDTH
                or any(len(row) != 5+SIZE for row in head.hidden)
                or not all(isfinite(x) for r in [*cell, *head.hidden, head.out] for x in r)):
            raise ValueError("Ungültiges gemeinsames Türnetz")
        return cls(cell, head)
