"""G0: messbare Interferenz in genau 64 Gewichten."""
from random import Random
from .model import Net
from .checks import cold_predictions, credit, estimate

TIMES = (0, 8, 32, 64, 128)
DIM = 64


def example(rng):
    key = [rng.choice((-0.125, 0.125)) for _ in range(DIM)]
    return key, rng.choice((-1, 1))


def doors():
    model = Net.linear(4)
    first, second = [0.5] * 4, [0.5, 0.5, 0.5, -0.5]
    trace = []
    for event in (None, (first, 1), (second, -1)):
        if event:
            model.learn(*event)
        trace.append({"weights": model.out[:], "first": model.score(first),
                      "second": model.score(second)})
    return trace


def orthogonal():
    # 64 Walsh-Richtungen: jede neue Eingabe steht senkrecht zu allen früheren.
    model = Net.linear(DIM)
    first = [0.125] * DIM
    model.learn(first, 1)
    for i in range(1, DIM):
        x = [(-1) ** ((i & j).bit_count()) / 8 for j in range(DIM)]
        model.learn(x, -1)
    return cold_predictions([(model.state(), [first])])[0][0]


def run(seed, trials):
    raw = []
    for start in range(0, trials, 100):
        requests, index = [], []
        for i in range(start, min(start + 100, trials)):
            rng = Random(f"memory:{seed}:{i}")
            x0, y0 = example(rng)
            models = [Net.linear(DIM) for _ in range(3)]
            models[0].learn(x0, y0)    # C
            # C- überspringt dieses Update.
            models[2].learn(x0, -y0)   # identischer Start, gegensätzliche Erfahrung
            fixed = Net.linear(DIM)
            table = {tuple(x0): y0}
            for k in range(max(TIMES) + 1):
                if k:
                    x, y = example(rng)
                    table[tuple(x)] = y
                    for net in models:
                        net.learn(x, y)
                if k in TIMES:
                    # Weder Ziel noch Reihenfolge der Erfahrungen an den Prüfling geben.
                    query = [x0]
                    for net in [*models, fixed]:
                        requests.append((net.state(), query))
                    index.append((i, k, y0, table[tuple(x0)], models[0].score(x0)))
        results = iter(cold_predictions(requests))
        for i, k, y0, lookup, live in index:
            learned, skip, reverse, frozen = [next(results)[0] for _ in range(4)]
            if live != learned:
                raise RuntimeError("Ausgabe hat sich beim Neustart verändert")
            raw.append(dict(stream=i, k=k, C=learned*y0, skip=skip*y0,
                            delta=(learned-skip)*y0, reverse=reverse*y0,
                            A=frozen*y0, B_on=lookup*y0, B_off=frozen*y0,
                            accuracy=credit(learned, y0), loss=0.5*(learned-y0)**2))
    curve = []
    for k in TIMES:
        rows = [r for r in raw if r["k"] == k]
        metrics = {name: estimate([row[name] for row in rows])
                   for name in rows[0] if name not in ("stream", "k")}
        curve.append(dict(k=k, theory=(63/64)**k, **metrics))
    return {"curve": curve, "orthogonal": orthogonal(), "doors": doors()}, raw
