"""Separater Lernstand für das geteilte Türnetz. Kein Zugriff auf alte Live-Ordner."""
import json
from pathlib import Path
from tempfile import mkdtemp

from . import context, recurrent, context_report
from .session import write_json, save_snapshot


def latest(folder, seed):
    checkpoints = sorted(folder.glob("stand-????????????.json"))
    if not checkpoints:
        return context.SharedAgent.new(seed)
    snap = checkpoints[-1]
    model = context.SharedAgent.restore(json.loads(snap.read_text(encoding="utf-8")))
    if snap.name != f"stand-{model.blocks:012d}.json" or model.seed != seed:
        raise ValueError("Stand und Seed passen nicht zusammen.")
    return model


def config(settings, blocks):
    return dict({k: v for k, v in settings.items() if k not in ("policies", "rate")},
                policy="learned", blocks=blocks, format=context.FORMAT, context_size=recurrent.SIZE,
                context_head=recurrent.WIDTH, head_rate=recurrent.HEAD_RATE,
                recurrent_rate=recurrent.CELL_RATE, per_room=context.TEST_SIZE,
                positions=context.POSITIONS, orientation=12, routine_pretrain=0, baseline_train_pulse=False, baseline_test_pulse=False)


def run(root, settings, blocks):
    seed = settings["seed"]
    folder = root / f"kontext-{seed}"
    learner = latest(folder, seed)
    start = learner.blocks
    before = context.exam(learner.door, seed)
    trace = [learner.step() for _ in range(blocks)]
    after = context.exam(learner.door, seed)
    snap = save_snapshot(folder, learner)
    restored = latest(folder, seed)
    check = context.exam(restored.door, seed)
    # Der Zustand wird ausschließlich zwischen Besuchen gespeichert.
    if (restored.state() != learner.state() or restored.choose() != learner.choose()
            or check != after):
        raise RuntimeError("Ergebnisse nach Neustart abweichend")
    data = dict(start=start, end=restored.blocks, seed=seed, counts=restored.counts,
                checkpoint=snap.name, before=before, after=check, trace=trace,
                config=config(settings, blocks))
    write_json(folder / f"lauf-{restored.blocks:012d}.json", data)
    context_report.session(folder / "bericht.html", data)
    print(f"Gemeinsames Türnetz: Block {start+1} bis {restored.blocks}.")
    show(check[str(context.BLOCK)]["accuracy"], check["reset"]["accuracy"])
    print("Neuladen: Gewichte, Prüfergebnisse und nächste Wahl identisch.")
    return folder


def show(regular, reset):
    print(f"Tür {context.BLOCK}, Routine und Kombination: {regular:.2%} mit Zustand, "
          f"{reset:.2%} nach Löschen des Zustands.")


def lab(root, settings, blocks, trials, save_rows):
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(mkdtemp(prefix="kontext-test-", dir=root))
    info = dict(config(settings, blocks), trials=trials)
    write_json(folder / "config.json", info)
    print(f"G2: {trials} gepaarte Starts mit je {blocks} Besuchen ...", flush=True)
    summary, rows = context.compare(info["seed"], trials, blocks)
    save_rows(folder / "starts.csv", rows)
    write_json(folder / "messwerte.json", summary)
    context_report.comparison(folder / "bericht.html", info, summary, rows)
    show(summary[f"door_{context.BLOCK}"]["mean"], summary["reset"]["mean"])
    print("Ohne Eintrittssignal trainiert:", f"{summary['blind']['mean']:.2%}")
    return folder
