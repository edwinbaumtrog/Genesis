"""Nur der Prüfer kennt die richtigen Antworten, nicht das frisch geladene Netz."""
import json
import math
import statistics
import subprocess
import sys
from pathlib import Path


def cold_predictions(requests):
    """Übertrage nur Gewichte und Testeingaben in einen neuen Python-Prozess."""
    data = "".join(json.dumps(row, allow_nan=False, separators=(",", ":")) + "\n"
                   for row in requests)
    worker = Path(__file__).with_name("inference.py").resolve()
    run = subprocess.run(
        [sys.executable, "-I", "-S", "-B", str(worker)],
        input=data, capture_output=True, encoding="utf-8", timeout=120, check=True,
    )
    result = [json.loads(line) for line in run.stdout.splitlines()]
    if len(result) != len(requests):
        raise RuntimeError("Unvollständige Prüfung")
    for (_, probes), answers in zip(requests, result, strict=True):
        if len(probes) != len(answers) or not all(map(math.isfinite, answers)):
            raise ValueError("Ungültige Antworten im Kaltstart")
    return result


def estimate(samples):
    """Approx. 95%-Intervall des Mittels über unabhängige Läufe, keine Einzel-Frames."""
    mean = statistics.mean(samples)
    half = 1.96 * statistics.stdev(samples) / math.sqrt(len(samples))
    return {"mean": mean, "lo": mean - half, "hi": mean + half}


def credit(s, label):
    return 0.5 if s == 0 else float(s * label > 0)


def act(s):
    return 1 if s > 0 else -1


def feedback(action, success):
    """Nur bei genau zwei deterministischen Alternativen eindeutig."""
    return action if success else -action
