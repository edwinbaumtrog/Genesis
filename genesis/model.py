"""Quadratischer Verlust, ein Online-Update, keine versteckten Optimiererzustände."""
import math
from dataclasses import dataclass, asdict
from random import Random

from .inference import dot, features


@dataclass
class Net:
    hidden: list[list[float]]
    out: list[float]

    @classmethod
    def linear(cls, width):
        return cls([], [0.0] * width)

    @classmethod
    def mlp(cls, inputs, units, rng: Random):
        def row(n):
            return [rng.uniform(-1, 1) / math.sqrt(n) for _ in range(n)]
        return cls([row(inputs) for _ in range(units)], row(units))

    def state(self):
        return asdict(self)

    def score(self, x):
        return dot(self.out, features(self.hidden, x))

    def learn(self, x, target, rate=1.0, *, head_only=False):
        """Genau ein SGD-Schritt; Rückgabe ist die Ausgabe VOR dem Lernen."""
        h = features(self.hidden, x)
        prediction = dot(self.out, h)
        error_step = rate * (target - prediction)
        self.ascend([(x, h, error_step)], head_only=head_only)
        return prediction

    def ascend(self, steps, *, head_only=False):
        """Summiere mehrere Gradienten desselben Netzes am selben Gewichtsstand.

        Jedes Tupel enthält Eingabe, Aktivierungen und den mit der Lernrate
        multiplizierten Anstieg bezüglich der Ausgabe. Kein Update je Teilgradient.
        """
        output = self.out[:]
        hidden = [row[:] for row in self.hidden]
        for x, h, error_step in steps:
            if self.hidden and not head_only:
                for i, row in enumerate(hidden):
                    delta = error_step * self.out[i] * (1.0 - h[i] ** 2)
                    hidden[i] = [w + delta * v for w, v in zip(row, x, strict=True)]
            output = [w + error_step * v for w, v in zip(output, h, strict=True)]
        if self.hidden and not head_only:
            self.hidden = hidden
        self.out = output
