"""Nachgelagerte Messung: Lässt sich die Umweltregel aus acht Zahlen ablesen?

Der Prüfer kennt die Räume. Das Türnetz bekommt davon nichts zurück und
bleibt eingefroren. Die Methode erfordert keine zusätzliche Bibliothek.
"""
from concurrent.futures import ProcessPoolExecutor
from random import Random

from .agent import BLOCK
from .checks import estimate
from .hidden_exam import DOORS, PAIRS, learn, stream
from .hidden_world import lamps, world
from .observer import MEMORY, Observer, Trainer


def readings(net, seed, part, pairs):
    """Je Dreiergruppe dieselben Lampen, aber andere Konsequenzen."""
    for k in range(pairs):
        key = f"probe-g3:{part}:{seed}:{k}"
        xs = lamps(key)
        for room in range(3):
            events = list(stream(net, world(xs, [room]*BLOCK, key)))
            # Die Antwort AN Tür t hat die Rückmeldung von Tür t noch nicht gesehen.
            yield room, [events[t-1][3] for t in DOORS]


def centres(net, seed, pairs, shuffled=False):
    totals = [[[0.0]*MEMORY for _ in range(3)] for _ in DOORS]
    rng = Random(f"external:{seed}")
    labels = [0, 1, 2]
    for room, hs in readings(net, seed, "calibration", pairs):
        if shuffled and room == 0:
            rng.shuffle(labels)  # jede Klasse gleich häufig, Zuordnung pro Tripel neu
        for sums, h in zip(totals, hs, strict=True):
            for j, v in enumerate(h):
                sums[labels[room]][j] += v/pairs
    return totals


def decode(candidates, h):
    """Nur Abstand zum jeweiligen Mittelwert. Kein Lesen von Modellgewichten oder Lampen."""
    def distance(label):
        return sum((a-b)**2 for a, b in zip(candidates[label], h, strict=True))
    return min(range(3), key=distance)


def probe(model, seed, pairs=PAIRS):
    normal = centres(model, seed, pairs)
    shuffled = centres(model, seed, pairs, shuffled=True)
    stats = {kind + str(t): 0 for t in DOORS for kind in ("normal_", "shuffled_")}
    for label, sequence in readings(model, seed, "test", pairs):
        for i, t in enumerate(DOORS):
            for name, prototypes in (("normal_", normal), ("shuffled_", shuffled)):
                stats[name + str(t)] += int(decode(prototypes[i], sequence[i]) == label)
    return {k:v/(3*pairs) for k,v in stats.items()}


def one(job):
    seed, blocks, pairs = job
    trained = Trainer(seed)
    blank = Observer.new(seed, "gated")
    learn(trained, blocks)
    results = probe(trained.net, seed, pairs)
    initial = probe(blank, seed, pairs)
    for t in DOORS:
        results[f"initial_{t}"] = initial[f"normal_{t}"]
    results["difference"] = results["normal_20"] - results["initial_20"]
    return dict(seed=seed, **results)


def run(seed, trials, blocks, workers=1, pairs=PAIRS):
    if not 2 <= trials <= 100 or not 1 <= workers <= 4:
        raise ValueError("Unzulässige Zahl von Starts oder Prozessen")
    jobs = [(seed+i, blocks, pairs) for i in range(trials)]
    if workers == 1:
        rows = list(map(one, jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            rows = list(pool.map(one, jobs))
    return {k:estimate([r[k] for r in rows]) for k in rows[0] if k != "seed"}, rows
