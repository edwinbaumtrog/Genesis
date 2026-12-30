"""G3 · Tests bei eingefrorenen Gewichten, ohne Zugriff auf die Auswahl des Raums."""
from random import Random

from .agent import BLOCK
from .checks import act, estimate
from .hidden_world import lamps, world, training
from .observer import BATCH, EMPTY, MODES, Trainer, probability

VISITS = 4800
PAIRS = 96
DOORS = (1, 2, 3, 5, 10, BLOCK)
OFFSETS = (-2, -1, 0, 1, 2, 3, 4, 5)


def stream(model, tasks, *, fake=False):
    """Lese eine Folge. Die Antwort wird festgelegt, BEVOR der Erfolg bekannt ist."""
    state = EMPTY
    for sensors, correct in tasks:
        score = model.decide(sensors, state)[0]
        choice = act(score)
        success = choice == correct
        # Fiktives Erfolgssignal nur für eine getrennte Gegenprobe.
        next_state = model.observe(sensors, state, choice, not success if fake else success)
        yield sensors, choice, success, state, score
        state = next_state


def decision(model, x, state):
    return act(model.decide(x, state)[0])


def stable(model, seed, pairs=PAIRS, *, direction=1):
    """Paarweise identische Lampen, aber zwei getrennte Erfahrungsfolgen.
    Die letzte Tür ist stratifiziert. Die ersten 19 bleiben i.i.d.
    """
    if pairs < 4 or pairs % 4:
        raise ValueError("Für Lampenpaare ein positives Vielfaches von vier verwenden")
    if direction not in (-1, 1):
        raise ValueError("Unbekannte Welt")
    hits = [0]*BLOCK
    total = [0, 0]
    reset = swap = conflict = both = same_history = 0
    for i in range(pairs):
        key = f"g3:stable:{seed}:{i}"
        xs = list(lamps(key))
        a, b = (-1, 1)[(i//2) % 2], (-1, 1)[i % 2]
        xs[-1] = (a, b, *xs[-1][2:])
        paths = [[(x, direction*y) for x, y in world(xs, [r]*BLOCK, key)] for r in (0, 1)]
        left, right = [list(stream(model, tasks)) for tasks in paths]
        for j, (l, r) in enumerate(zip(left, right, strict=True)):
            hits[j] += int(l[2]) + int(r[2])
            # Vor dem ersten unterschiedlichen Erfolg sind beide Geschichten identisch.
            if l[3] == r[3] and l[1] != r[1]:
                raise RuntimeError("Verletzte Kontrolle: identischer Zustand, andere Wahl")
        x, y = xs[-1], (direction*a, direction*a*b)
        total[0] += left[-1][2]
        total[1] += right[-1][2]
        if b == -1:
            conflict += 1
            both += int(left[-1][2] and right[-1][2])
            same_history += int(left[-1][3] == right[-1][3])
        no_memory = decision(model, x, EMPTY)
        reset += int(no_memory == y[0]) + int(no_memory == y[1])
        swap += int(right[-1][1] == y[0]) + int(left[-1][1] == y[1])
    count = 2*pairs
    if reset/count > 0.75:
        raise RuntimeError("Sensor-Kontrolle fehlgeschlagen")
    return dict(**{f"door_{i+1}": v/count for i, v in enumerate(hits)},
                routine=total[0]/pairs, combination=total[1]/pairs, reset=reset/count,
                swap=swap/count, conflict=both/conflict, same=same_history/conflict,
                delta=(hits[-1]-reset)/count, all_doors=sum(hits)/(count*BLOCK))


def changes(model, seed, pairs=PAIRS):
    """Verdeckter Wechsel nach 5 bis 14 Türen. Kein Puls, keine Anpassung der Gewichte."""
    hits = {k: 0 for k in OFFSETS}
    informative = [0, 0, 0]
    n = [0, 0, 0]
    for i in range(pairs):
        key = f"g3:change:{seed}:{i}"
        xs = lamps(key)
        boundary = Random(f"where:{key}").randint(5, 14)
        for start in (0, 1):
            route = [start]*boundary + [1-start]*(BLOCK-boundary)
            trace = list(stream(model, world(xs, route, key)))
            for k in OFFSETS:
                hits[k] += int(trace[boundary+k][2])
            # Bei B=+1 stimmen beide Regeln überein. Das ist noch kein Hinweis.
            informative_trials = [ok for x, _, ok, _, _ in trace[boundary:] if x[1] == -1]
            for j, ok in enumerate(informative_trials[:3]):
                n[j] += 1
                informative[j] += int(ok)
    result = {f"change_{k}": hits[k]/(2*pairs) for k in OFFSETS}
    for i, (k, size) in enumerate(zip(informative, n, strict=True), 1):
        if not size:
            raise ValueError("Zu wenige widersprüchliche Paare für die Wechselprüfung")
        result[f"evidence_{i}"] = k/size
        result[f"pairs_{i}"] = size//2
    return result


def noise(model, seed, visits=PAIRS):
    """Eigener Test mit unvorhersagbarer korrekter Tür, keine künstliche Balance."""
    hits = 0
    for i in range(visits):
        key = f"g3:noise:{seed}:{i}"
        hits += sum(ok for _, _, ok, _, _ in stream(model, world(lamps(key), [2]*BLOCK, key)))
    return hits/(visits*BLOCK)


def forecast(model, seed, visits=PAIRS):
    """Erwarteter eigener Erfolg aus dem Betrag des Logits, vor jeglicher Rückmeldung."""
    def sample(part):
        events = []
        for i in range(visits):
            tasks = training(f"confidence:{part}:{seed}", i)
            for _, _, success, _, score in stream(model, tasks):
                events.append((probability(abs(score)), int(success)))
        return events
    base = sum(y for _, y in sample('reference')) / (visits*BLOCK)
    tests = sample('test')
    n = len(tests)
    ordered = sorted(tests, key=lambda pair: pair[0])
    q = n // 4
    bs = sum((p-y)**2 for p,y in tests)/n
    fixed = sum((base-y)**2 for _,y in tests)/n
    return dict(brier=bs, constant_brier=fixed, brier_gain=fixed-bs,
                hit_rate=sum(y for _,y in tests)/n, expected=sum(p for p,_ in tests)/n,
                least_sure=sum(y for _,y in ordered[:q])/q,
                most_sure=sum(y for _,y in ordered[-q:])/q)


def report_card(model, seed, pairs=PAIRS):
    return dict(stable(model, seed, pairs), **changes(model, seed, pairs),
                noise=noise(model, seed, pairs), **forecast(model, seed, pairs))


def learn(trainer, visits):
    """Ein Block ist ein Besuch mit 20 Entscheidungen; sechs Besuche pro Update."""
    if type(visits) is not int or visits < BATCH or visits % BATCH:
        raise ValueError(f"Ganze Gruppen zu {BATCH} Besuchen erwartet")
    curve = []
    hits = total = 0
    for i in range(visits//BATCH):
        first = trainer.blocks*BATCH
        group = [training(trainer.seed, first+j) for j in range(BATCH)]
        hits += trainer.train(group)
        total += BATCH*BLOCK
        if (i+1) % 20 == 0 or i+1 == visits//BATCH:
            curve.append(dict(visits=first+BATCH, correct=hits, decisions=total))
            hits = total = 0
    return curve


def single(seed, mode, visits, pairs=PAIRS):
    """Die Testwelt hat einen vom Training getrennten Zufallsstrom."""
    t = Trainer(seed, mode)
    learn(t, visits)
    return dict(seed=seed, mode=mode, **report_card(t.net, seed, pairs))


def summary(rows):
    by_mode = {name:[r for r in rows if r["mode"] == name] for name in MODES}
    ids = [[r["seed"] for r in group] for group in by_mode.values()]
    if (len(ids[0]) < 2 or len(set(ids[0])) != len(ids[0])
            or not all(i == ids[0] for i in ids)):
        raise ValueError("Alle Varianten benötigen dieselben, eindeutigen Startwerte")
    results = {m: {k: estimate([row[k] for row in group])
                   for k in group[0] if k not in ("seed", "mode")}
               for m, group in by_mode.items()}
    for other in ("signed", "raw"):
        results["gated_vs_" + other] = estimate(
            [x["door_20"] - y["door_20"]
             for x, y in zip(by_mode["gated"], by_mode[other], strict=True)])
    return results
