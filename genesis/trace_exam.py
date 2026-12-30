"""G5 · Wie weit trägt eine einzelne unterscheidende Rückmeldung?

Nach G3 festgelegt, deshalb explorativ. Einmal B = -1, dann nur B = +1,
danach genau eine Prüfung mit B = -1. Beide Räume sehen immer dasselbe Bild.
Keine Gewichtsanpassung in der Messung. 96 Paare je Start. Hauptgröße: Anteil
korrekter Antworten nach 18 Zwischentüren gegenüber dem leeren Zustand (50 %).
Kontrollen: identische, untrainierte Initialisierung und falsche erste Rückmeldung.
"""
import argparse
from concurrent.futures import ProcessPoolExecutor
from itertools import repeat
from pathlib import Path
from tempfile import mkdtemp

from .checks import act, estimate
from .hidden_exam import learn, VISITS, PAIRS
from .hidden_world import lamps, world
from .observer import EMPTY, Observer, Trainer
from .session import write_json

GAPS = (0, 1, 2, 4, 8, 12, 18)


def sequence(seed, pair, gap):
    """Erste und letzte Lampe A unabhängig ausbalancieren, Störwerte beibehalten."""
    if gap not in GAPS:
        raise ValueError("Unbekannter Abstand")
    xs = lamps(f"trace:{seed}:{pair}")
    first = ((-1, 1)[(pair//2)%2], -1, *xs[0][2:])
    last = ((-1, 1)[pair%2], -1, *xs[-1][2:])
    middle = [(x[0], 1, *x[2:]) for x in xs[1:gap+1]]
    return [first, *middle, last]


def read(net, tasks, reverse=False):
    """Rückmeldung nur auf bereits gewählte Türen. Kein Update nach der Testtür."""
    state = EMPTY
    for i, (x, goal) in enumerate(tasks[:-1]):
        choice = act(net.decide(x, state)[0])
        ok = choice == goal
        if not i and reverse:
            ok = not ok
        state = net.observe(x, state, choice, ok)
    x, goal = tasks[-1]
    return int(act(net.decide(x, state)[0]) == goal)


def measure(net, seed, pairs=PAIRS):
    if pairs < 4 or pairs % 4:
        raise ValueError("Positives Vielfaches von vier erforderlich")
    scores = {}
    for gap in GAPS:
        hits = flipped = reset = 0
        for i in range(pairs):
            xs = sequence(seed, i, gap)
            for room in range(2):
                tasks = world(xs, repeat(room, len(xs)), "trace")
                hits += read(net, tasks)
                flipped += read(net, tasks, reverse=True)
                x, goal = tasks[-1]
                reset += int(act(net.decide(x, EMPTY)[0]) == goal)
        if reset != pairs or hits+flipped != 2*pairs:
            raise RuntimeError("Die Symmetrie des Paartests ist verletzt")
        scores[gap] = (hits/(2*pairs), flipped/(2*pairs), reset/(2*pairs))
    return scores


def one(seed):
    t = Trainer(seed, "gated")
    blank = Observer.new(seed, "gated")
    learn(t, VISITS)
    trained = measure(t.net, seed)
    control = measure(blank, seed)
    return [dict(seed=seed, gap=k, correct=v, inverted=rev, reset=zero,
                 untrained=control[k][0]) for k, (v, rev, zero) in trained.items()]


def summarise(rows):
    results = {}
    for k in GAPS:
        values = [r for r in rows if r["gap"] == k]
        results[str(k)] = {m:estimate([r[m] for r in values])
                           for m in ("correct","reset","inverted","untrained")}
    return results


def main():
    from .__main__ import save_rows, settings
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--workers", type=int, choices=range(1,5), default=1)
    p.add_argument("--root", type=Path, default=Path("runs"))
    args = p.parse_args()
    args.root.mkdir(parents=True, exist_ok=True)
    target = Path(mkdtemp(prefix="ein-hinweis-", dir=args.root))
    seed, count = 915000, 24
    plan = dict(settings(seed), trials=count, workers=args.workers, visits=VISITS,
                pairs=PAIRS, gaps=GAPS, mode="gated", status="explorativ nach G3")
    write_json(target/"design.json", plan)
    print("G5: 24 Netze neu aufbauen, jeweils eingefroren prüfen.", flush=True)
    rows = []
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i, part in enumerate(pool.map(one, range(seed, seed+count)), 1):
            rows.extend(part)
            print(f"{i}/{count}", flush=True)
    save_rows(target/"erinnerung.csv", rows)
    results = summarise(rows)
    write_json(target/"ergebnisse.json", results)
    print("Zwischentüren, trainiert, falsche Rückmeldung, gelöscht, untrainiert:")
    for k, stats in results.items():
        print(k, *(f"{stats[m]['mean']:.2%}" for m in ("correct","inverted","reset","untrained")))
    print(target.resolve())


if __name__ == "__main__":
    main()
