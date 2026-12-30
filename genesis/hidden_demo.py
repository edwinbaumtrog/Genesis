"""Bette nur Modellgewichte in ein autonomes Offline-Experiment ein."""
import json
from pathlib import Path
from .observer import MEMORY, WIDTH, Observer


def payload(model, seed, visits):
    if type(seed) is not int or type(visits) is not int or visits < 0:
        raise ValueError("Keine zulässige Sitzungskennung")
    net = Observer(model.weights, model.mode)
    return dict(seed=seed, visits=visits, mode=net.mode, width=WIDTH, memory=MEMORY,
                weights=net.weights)


def export(path, model, seed, visits):
    package = Path(__file__).parent
    data = json.dumps(payload(model, seed, visits), ensure_ascii=True,
                      allow_nan=False, separators=(",", ":"))
    template = (package/"door_lab.html").read_text(encoding="utf-8")
    if template.count("/*MODEL*/") != 1 or template.count("/*ENGINE*/") != 1:
        raise ValueError("Unvollständige Laborvorlage")
    core = (package/"door_lab.js").read_text(encoding="utf-8")
    text = template.replace("/*MODEL*/", data).replace("/*ENGINE*/", core)
    path.write_text(text, encoding="utf-8")
