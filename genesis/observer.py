"""G3 · Ein Türnetz, das die Folgen seiner eigenen Aktionen verarbeitet.

Das Modell bekommt nie Raum, Raumauswahl, Nummer des Besuchs oder korrekte Tür
als Argument. Ein Update folgt erst nach dem gesamten Besuch.
"""
from math import exp, isfinite, sqrt, tanh
from operator import mul
from random import Random

from .checks import act, feedback
from .inference import dot
from .recurrent import residual

MEMORY = 8
WIDTH = 12
SENSORS = 5
N_INPUTS = SENSORS + MEMORY
CELL_INPUTS = N_INPUTS + 2
EMPTY = (0.0,) * MEMORY
SHAPE = (CELL_INPUTS,) * MEMORY + (N_INPUTS,) * WIDTH + (WIDTH,)
RATE = 0.025
BATCH = 6
MODES = ('raw', 'signed', 'gated')
BETA1, BETA2 = 0.9, 0.999


def zeros():
    return [[0.0]*size for size in SHAPE]


def matrix(data):
    if (len(data) != len(SHAPE)
            or any(len(row) != size for row, size in zip(data, SHAPE, strict=True))
            or not all(type(v) in (float, int) and isfinite(v) and abs(v) <= 1e12 for row in data for v in row)):
        raise ValueError("Ungültige Matrix des G3-Netzes")
    return [row[:] for row in data]


def probability(score):
    """Geschätzte Chance für die Tür +1, nicht für einen bestimmten Raum."""
    z = exp(-abs(score))
    return 1/(1+z) if score >= 0 else z/(1+z)


def activate(rows, x):
    return tuple(tanh(sum(map(mul, row, x))) for row in rows)


class Observer:
    """Drei Gewichtsgruppen: Gedächtniszelle, verborgene Schicht, Ausgabe."""
    def __init__(self, weights, mode="raw"):
        if mode not in MODES:
            raise ValueError("Unbekannter Rückmeldekanal")
        self.mode = mode
        self.weights = matrix(weights)
        self.cell = self.weights[:MEMORY]
        self.head = self.weights[MEMORY:-1]
        self.out = self.weights[-1]

    @classmethod
    def new(cls, seed, mode="raw"):
        rng = Random(f"observer:{seed}")
        weights = []
        for i, size in enumerate(SHAPE):
            scale = sqrt(3/size)
            row = [rng.uniform(-scale, scale) for _ in range(size)]
            if i < MEMORY:
                for j in range(MEMORY):
                    row[j] = 0.85 * (i == j) + 0.25 * row[j]
            weights.append(row)
        return cls(weights, mode)

    def decide(self, sensors, previous):
        """Erst wählen: hier sind weder Erfolg noch Ziel zugänglich."""
        if len(sensors) != SENSORS or len(previous) != MEMORY:
            raise ValueError("Ungültige Beobachtungsgröße")
        x = (*sensors, *previous)
        hidden = activate(self.head, x)
        return dot(self.out, hidden), hidden

    def transition(self, sensors, previous, choice, success):
        """Erst nach der Entscheidung: eigene Aktion und Erfolg bzw. Misserfolg."""
        if type(choice) is not int or choice not in (-1, 1) or type(success) is not bool:
            raise ValueError("Aktion und boolesches Erfolgssignal erwartet")
        reward = 1.0 if success else -1.0
        # Drei Eingabevarianten aus genau derselben Erfahrung, niemals aus der Raum-ID.
        if self.mode == "raw":
            return (*sensors, *previous, choice, reward)
        side = choice * reward
        if self.mode == "signed":
            return (*sensors, *previous, side, 1.0)
        return (*(v*side for v in sensors), *previous, choice, reward)

    def observe(self, sensors, previous, choice, success):
        return activate(self.cell, self.transition(sensors, previous, choice, success))

    def gradient(self, tasks):
        """Mittlerer negativer Verlustgradient, Gewichte bis Blockende unverändert.

        Der Simulator beurteilt die Aktion. In den rekurrenten Pfad gelangen
        ausschließlich vorherige Beobachtung, eigene Aktion und Erfolg.
        """
        state, tape, hits = EMPTY, [], 0
        for sensors, correct in tasks:
            score, h = self.decide(sensors, state)
            choice = act(score)
            success = choice == correct
            hits += int(success)
            target = feedback(choice, success)
            z = self.transition(sensors, state, choice, success)
            new = activate(self.cell, z)
            tape.append((z, (*sensors, *state), h, new, residual(score, target)))
            state = new
        if not tape:
            raise ValueError("Leere Folge")
        grad = zeros()
        future = EMPTY
        for z, x, h, state, error in reversed(tape):
            # Die Rückmeldung an der letzten Tür beeinflusst keine weitere Wahl.
            # Der Fehler an der letzten Tür beeinflusst aber frühere Zustände.
            memory_grad = [0.0] * MEMORY
            for i, (row, value, later) in enumerate(zip(self.cell, state, future, strict=True)):
                delta = (1 - value*value) * later
                if delta:
                    dr = grad[i]
                    for j, v in enumerate(z):
                        dr[j] += delta * v
                    for j in range(MEMORY):
                        memory_grad[j] += delta * row[SENSORS+j]
            for i, (row, value, out) in enumerate(zip(self.head, h, self.out, strict=True)):
                grad[-1][i] += value * error
                delta = (1 - value*value) * out * error
                dr = grad[MEMORY+i]
                for j in range(N_INPUTS):
                    dr[j] += delta * x[j]
                for j in range(MEMORY):
                    memory_grad[j] += delta * row[SENSORS+j]
            future = memory_grad
        return hits, [[g / len(tape) for g in row] for row in grad]


class Trainer:
    """Adam. Der Optimierer ist vom ausführbaren Türnetz getrennt."""
    def __init__(self, seed, mode="gated"):
        self.seed = seed
        self.blocks = 0
        self.net = Observer.new(seed, mode)
        self.first = zeros()
        self.second = zeros()

    def train(self, visits):
        """Die Gewichte bleiben für alle Besuche des Minibatches gleich."""
        samples = [self.net.gradient(doors) for doors in visits]
        if not samples:
            raise ValueError("Leere Trainingsgruppe")
        hits = sum(h for h, _ in samples)
        grad = [[sum(col)/len(samples) for col in zip(*rows, strict=True)]
                for rows in zip(*(g for _, g in samples), strict=True)]
        self.blocks += 1
        scale = RATE * sqrt(1 - BETA2 ** self.blocks) / (1 - BETA1 ** self.blocks)
        for row, m, v, dr in zip(self.net.weights, self.first, self.second, grad, strict=True):
            for j, g in enumerate(dr):
                m[j] = BETA1*m[j] + (1 - BETA1)*g
                v[j] = BETA2*v[j] + (1 - BETA2)*g*g
                row[j] += scale * m[j] / (sqrt(v[j]) + 1e-8)
        return hits

    def state(self):
        return dict(version="genesis-blind-1", seed=self.seed, mode=self.net.mode,
                    blocks=self.blocks, weights=matrix(self.net.weights),
                    first=matrix(self.first), second=matrix(self.second))

    @classmethod
    def restore(cls, snap):
        fields = {"version","seed","mode","blocks","weights","first","second"}
        if (set(snap) != fields or snap["version"] != "genesis-blind-1"
                or type(snap["seed"]) is not int or type(snap["blocks"]) is not int
                or snap["blocks"] < 0):
            raise ValueError("Kein G3-Lernstand")
        obj = cls(snap["seed"], snap["mode"])
        obj.blocks = snap["blocks"]
        obj.net = Observer(snap["weights"], snap["mode"])
        obj.first = matrix(snap["first"])
        obj.second = matrix(snap["second"])
        if any(v < 0 for row in obj.second for v in row):
            raise ValueError("Negative zweite Momente")
        return obj
