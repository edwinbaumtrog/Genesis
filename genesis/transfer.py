"""G1-Pilot: Transfer nach einer einzigen überprüften Handlung."""
from copy import deepcopy
from random import Random

from .checks import act, cold_predictions, credit, estimate, feedback
from .inference import features, dot
from .model import Net


def object_in(rng, sign, mode):
    # Sensor 0 liefert die relevante Richtung. Die drei übrigen sind Ablenkungen.
    # Getrennte Wertebereiche verhindern identische Trainings- und Prüfobjekte.
    ranges = {"base": (0.0, 0.4), "event": (0.4, 0.55), "test": (0.55, 1.0)}
    low, high = ranges[mode]
    return [sign] + [rng.choice((-1, 1)) * rng.uniform(low, high) for _ in range(3)]


def pretrained(rng):
    # Vorwissen: eine Grundregel. Die aktuelle Welt kann das Vorzeichen umkehren.
    net = Net.mlp(4, 6, rng)
    for _ in range(200):
        sign = rng.choice((-1, 1))
        net.learn(object_in(rng, sign, "base"), sign, 0.05)
    return net


def one_event(base, x, success, *, head_only):
    clone = deepcopy(base)
    chosen = act(clone.score(x))
    target = feedback(chosen, success)
    h = features(clone.hidden, x)
    # Normierter Schritt. Dieselbe Rate gilt auch bei Anpassung aller Schichten.
    clone.learn(x, target, 1.0 / max(dot(h, h), 1e-8), head_only=head_only)
    return clone


def run(seed, trials):
    raw = []
    for i in range(trials):
        rng = Random(f"transfer:{seed}:{i}")
        base = pretrained(rng)
        event = object_in(rng, rng.choice((-1, 1)), "event")
        probes = [object_in(rng, sign, "test") for _ in range(16) for sign in (-1, 1)]
        action = act(base.score(event))
        guesses = {}
        # Blinde Kontrolle: ein Update, aber ein fairer Münzwurf statt Rückmeldung.
        blind = one_event(base, event, rng.choice((True, False)), head_only=False)
        for orientation in (1, -1):
            success = action == orientation * event[0]
            guesses[orientation] = {
                "frozen": base,
                "adapter": one_event(base, event, success, head_only=True),
                "full": one_event(base, event, success, head_only=False),
                "blind": blind,
            }
        requests = [(net.state(), probes) for models in guesses.values()
                    for net in models.values()]
        answers = iter(cold_predictions(requests))
        for orientation, models in guesses.items():
            row = {}
            for name in models:
                scores = next(answers)
                row[name] = sum(credit(s, orientation * x[0])
                                for s, x in zip(scores, probes, strict=True)) / len(probes)
            # Die Tabelle kann nur exakte Treffer abrufen. Unbekannt: Ausgabe des Basismodells.
            if event in probes:
                raise RuntimeError("Das Startobjekt ist in den Test gelangt")
            table = {tuple(event): feedback(action, action == orientation * event[0])}
            row["lookup"] = sum(credit(table.get(tuple(x), base.score(x)), orientation*x[0])
                                for x in probes) / len(probes)
            # Obergrenze: Kennt die beiden zulässigen Regeln, nicht die aktuelle Wahl.
            inferred = feedback(action, action == orientation * event[0]) * event[0]
            row["oracle"] = sum(credit(inferred*x[0], orientation*x[0]) for x in probes) / len(probes)
            row["gain"] = row["full"] - row["frozen"]
            raw.append(dict(pair=i, orientation=orientation, **row))
    # Beide Zwillinge gehören zur selben unabhängigen Wiederholung.
    keys = [name for name in raw[0] if name not in ("pair", "orientation")]
    return {name: estimate([(a[name] + b[name]) / 2
                           for a, b in zip(raw[::2], raw[1::2], strict=True)])
            for name in keys}, raw
