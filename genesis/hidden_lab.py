"""G3/G4 · Vergleich eingefrorener Netze und getrennte Zweige für den Regelwechsel."""
from concurrent.futures import ProcessPoolExecutor
from random import Random

from .checks import estimate
from .hidden_exam import learn, report_card, stable, summary, PAIRS
from .hidden_world import training
from .observer import BATCH, MODES, Trainer

PHASES = (0, 10, 50, 100, 200)


def shifted(seed, i):
    """Andere Welt: die richtigen Seiten sind umgekehrt. Kein Eingangsbit dafür."""
    return [(x, -label) for x, label in training(f"inverted:{seed}", i)]


def retention(model, seed, pairs):
    """In beiden Welten dieselben Testlampen, nie dieselben wie im Training."""
    a = stable(model, f"transfer:{seed}", pairs)
    b = stable(model, f"transfer:{seed}", pairs, direction=-1)
    return dict(old=a["door_20"], new=b["door_20"], old_total=a["all_doors"],
                new_total=b["all_doors"], balanced=(a["door_20"]+b["door_20"])/2)


def transfer(base, pairs=PAIRS):
    """Neues Training auf zwei Klonen; das Ausgangsnetz selbst bleibt unverändert."""
    if BATCH != 6 or base.blocks < 1:
        raise ValueError("G4 erfordert gelernte Gewichte und Gruppen der Größe 6")
    seed = base.seed
    twin = {k: Trainer.restore(base.state()) for k in ("repeat", "replay")}
    rows = []
    rng = Random(f"replay:{seed}")
    for step in range(PHASES[-1]+1):
        if step in PHASES:
            for name, copy in twin.items():
                scores = retention(copy.net, seed, pairs)
                rows.append(dict(seed=seed, branch=name, steps=step, **scores))
        if step == PHASES[-1]:
            break
        # Identisches Budget und dieselben vier neuen Besuche. Nur die beiden
        # Wiederholungen stammen entweder aus der Gegenwart oder aus der alten Welt.
        current = [shifted(seed, step*4+i) for i in range(4)]
        extra = [training(seed, rng.randrange(base.blocks*BATCH)) for _ in range(2)]
        twin["repeat"].train(current + current[:2])
        twin["replay"].train(current + extra)
    return rows


def transfer_stats(rows):
    results = {}
    for step in PHASES:
        left, right = [[r for r in rows if r["steps"] == step and r["branch"] == mode]
                       for mode in ("repeat", "replay")]
        if len(left) < 2 or [r["seed"] for r in left] != [r["seed"] for r in right]:
            raise ValueError("Ungepaarte Übertragungsdaten")
        estimates = {}
        for key in ("old", "new", "old_total", "new_total", "balanced"):
            for name, part in (("repeat", left), ("replay", right)):
                estimates[name+"_"+key] = estimate([r[key] for r in part])
            estimates["gain_"+key] = estimate([b[key]-a[key] for a, b in zip(left, right, strict=True)])
        results[str(step)] = estimates
    return results


def paired(args):
    seed, blocks, pairs = args
    rows, extra = [], []
    for mode in MODES:
        trainer = Trainer(seed, mode)
        learn(trainer, blocks)
        result = report_card(trainer.net, seed, pairs)
        rows.append(dict(seed=seed, mode=mode, **result))
        if mode == "gated":
            extra = transfer(trainer, pairs)
    return rows, extra


def laboratory(seed, trials, blocks, pairs=PAIRS, workers=1):
    if not 2 <= trials <= 100 or not 1 <= workers <= 4:
        raise ValueError("2 bis 100 Starts und 1 bis 4 Prozesse erlaubt")
    jobs = [(seed+i, blocks, pairs) for i in range(trials)]
    rows, extra = [], []

    def collect(results):
        for i, (main, other) in enumerate(results, 1):
            rows.extend(main)
            extra.extend(other)
            print(f"Start {i} von {trials} geprüft", flush=True)

    if workers == 1:
        collect(map(paired, jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            collect(pool.map(paired, jobs))
    return dict(blind=summary(rows), transfer=transfer_stats(extra)), rows, extra
