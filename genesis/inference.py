"""Der Kaltstart-Prüfer: keine Umgebung, Labels, Trainingsdaten oder Lernfunktionen."""
import json
import math
import sys


def dot(a, b):
    return sum(u * v for u, v in zip(a, b, strict=True))


def features(hidden, x):
    if not hidden:                    # G0: direkte lineare Abbildung
        return x
    return [math.tanh(dot(row, x)) for row in hidden]


def predict(state, x):
    return dot(state["out"], features(state["hidden"], x))


if __name__ == "__main__":
    # Jede Zeile enthält einen neuen Gewichtsstand und seine Testeingaben.
    for line in sys.stdin:
        weights, questions = json.loads(line)
        if set(weights) != {"hidden", "out"}:
            raise ValueError("Nur Gewichte sind erlaubt.")
        answers = [predict(weights, x) for x in questions]
        print(json.dumps(answers, allow_nan=False))
