"""Zustand einer lokalen, zeitlich begrenzten Sitzung. Kein automatischer Hintergrundprozess."""
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from random import Random

from .agent import Agent, episode, evaluate
from .checks import cold_predictions


def write_json(path: Path, data):
    text = json.dumps(data, ensure_ascii=False, allow_nan=False, indent=2)
    with path.open("x", encoding="utf-8") as f:
        f.write(text + "\n")


def save_snapshot(folder: Path, agent: Agent):
    folder.mkdir(parents=True, exist_ok=True)
    name = folder / f"stand-{agent.blocks:012d}.json"
    if name.exists():
        raise FileExistsError(name)
    # Erst vollständig schreiben, dann unter dem endgültigen Namen sichtbar machen.
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder,
                            suffix=".tmp", delete=False) as f:
        tmp = Path(f.name)
        json.dump(agent.state(), f, allow_nan=False, separators=(",", ":"))
        f.flush()
        os.fsync(f.fileno())
    try:
        # Ein zweiter paralleler Schreiber darf keinen Stand überschreiben.
        if os.name == "nt":
            os.rename(tmp, name)  # Unter Windows schlägt rename bei existierendem Ziel fehl.
        else:
            os.link(tmp, name)
    finally:
        tmp.unlink(missing_ok=True)
    return name


def load_latest(folder: Path, seed, policy="progress"):
    candidates = sorted(folder.glob("stand-????????????.json"))
    if not candidates:
        return Agent.new(seed, policy)
    snap = candidates[-1]
    agent = Agent.restore(json.loads(snap.read_text(encoding="utf-8")))
    if snap.name != f"stand-{agent.blocks:012d}.json" or agent.seed != seed or agent.policy != policy:
        raise ValueError("Stand und Seed passen nicht. Anderes Verzeichnis wählen.")
    return agent


def live(folder, seed, blocks, flip=False, *, policy="progress"):
    agent = load_latest(folder, seed, policy)
    start = agent.blocks
    # Der Versuchsleiter bewahrt die Weltregel außerhalb des Lernstands auf.
    direction = 1
    if start:
        last = folder / f"lauf-{start:012d}.json"
        direction = json.loads(last.read_text(encoding="utf-8"))["direction"]
        if direction not in (-1, 1):
            raise ValueError("Unbekannte Umweltregel")
    elif flip:
        raise ValueError("Erst einen normalen Lernlauf starten, dann --flip benutzen.")
    if flip:
        direction = -direction
    before = evaluate(agent, f"live:{start}", direction)
    trace = []
    for _ in range(blocks):
        trace.append(agent.step(direction))
    checkpoint = save_snapshot(folder, agent)
    clone = load_latest(folder, seed, policy)
    if clone.state() != agent.state():
        raise RuntimeError("Lernstand weicht nach dem Laden ab.")
    probes = []
    for i, net in enumerate(clone.nets):
        rng = Random(f"resume:{seed}:{i}")
        probes.append((net.state(), [episode(rng, i)[0] for _ in range(16)]))
    answers = cold_predictions(probes)
    for i, (_, xs) in enumerate(probes):
        if answers[i] != [agent.nets[i].score(x) for x in xs]:
            raise RuntimeError("Neustart-Kontrolle fehlgeschlagen.")
    if clone.chooser is not None:
        # Separater Prozess erhält auch hier nur Gewichte und Testeingaben.
        inputs = [[a, b, -a, -b, 1.0] for a in (-1.0, 0.0, 1.0) for b in (-1.0, 0.0, 1.0)]
        scores = cold_predictions([(clone.chooser.state(), inputs)])[0]
        if scores != [agent.chooser.score(x) for x in inputs] or clone.choose() != agent.choose():
            raise RuntimeError("Neustart der Raumwahl fehlgeschlagen.")
    result = dict(start=start, end=clone.blocks, seed=seed, before=before,
                  policy=policy, next_probs=clone.probabilities(), next_room=clone.choose(),
                  direction=direction, flipped=flip,
                  after=evaluate(clone, f"live:{start}", direction), trace=trace, counts=clone.counts,
                  checkpoint=checkpoint.name)
    write_json(folder / f"lauf-{clone.blocks:012d}.json", result)
    return result
