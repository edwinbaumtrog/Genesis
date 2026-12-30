"""Eine wählbare Handlung je Raum: kontextabhängiger Bandit mit REINFORCE.

Der Selektor kennt weder Raumnamen noch Türen oder Testantworten. Eine einzige
Funktion bewertet alle Räume anhand der vier letzten Fehlerquoten pro Raum.
"""
from math import exp
from random import Random

from .inference import dot, features
from .model import Net

UNITS = 8
INPUTS = 5             # vier Fehlerquoten und ein konstanter Bias
RATE = 1.0
EXPLORE = 0.15
PROBES = 32


def new(seed):
    net = Net.mlp(INPUTS, UNITS, Random(f"selector:{seed}"))
    net.out = [0.0] * UNITS   # vor der ersten Rückmeldung ist jeder Raum gleich wahrscheinlich
    return net


def inputs(history, block_size):
    # Keine Raum-ID und kein von außen berechneter Fortschrittswert.
    if len(history) != 4:
        raise ValueError("Vier Beobachtungen pro Raum erforderlich")
    return [2.0 * errors / block_size - 1.0 for errors in history] + [1.0]


def softmax(logits):
    peak = max(logits)
    numerators = [exp(score - peak) for score in logits]
    total = sum(numerators)
    return [v / total for v in numerators]


def distribution(net, observations):
    """Erst gewichten, dann 15 % Gleichverteilung beimischen."""
    scores = [net.score(x) for x in observations]
    p = softmax(scores)
    return [(1 - EXPLORE) * value + EXPLORE / len(p) for value in p]


def sample(probabilities, rng):
    threshold = rng.random()
    for i, p in enumerate(probabilities):
        threshold -= p
        if threshold < 0:
            return i
    return len(probabilities) - 1  # Rundungsrest


def reinforce(net, observations, chosen, reward):
    """Gradientenaufstieg auf reward * log(Pr(tatsächlich gewählter Raum)).

    Die Explorationsmischung gehört zur Wahrscheinlichkeit. Deshalb benötigt
    der Gradient den Vorfaktor unten. Alle Ableitungen gehören zum selben
    Stand VOR dem Update. Nur der ausgewählte Raum liefert die Belohnung.
    """
    hidden = [features(net.hidden, x) for x in observations]
    p = softmax([dot(net.out, h) for h in hidden])
    selected = (1 - EXPLORE) * p[chosen] + EXPLORE / len(p)
    factor = (1 - EXPLORE) * p[chosen] / selected
    steps = []
    for i, (x, h) in enumerate(zip(observations, hidden, strict=True)):
        gradient = factor * (float(i == chosen) - p[i])
        steps.append((x, h, RATE * reward * gradient))
    net.ascend(steps)
