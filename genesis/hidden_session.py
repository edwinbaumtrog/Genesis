"""G3-Start, kontrolliertes Fortsetzen, Vergleichslabor und Offline-Demo."""
import hashlib
import json
from pathlib import Path
from tempfile import mkdtemp

from . import hidden_exam, hidden_lab, hidden_probe, hidden_reports, observer
from .session import write_json, save_snapshot


def configuration(info, blocks):
    package = Path(__file__).parent
    core = ("observer.py", "hidden_world.py", "hidden_exam.py", "hidden_lab.py",
            "agent.py", "checks.py", "recurrent.py", "inference.py")
    hashes = {f:hashlib.sha256((package/f).read_bytes()).hexdigest() for f in core}
    plan = package.parent / "VERSUCH-G3-G4.md"
    if plan.is_file():
        hashes[plan.name] = hashlib.sha256(plan.read_bytes()).hexdigest()
    return dict(schema="genesis-g3-lab-1", seed=info["seed"], blocks=blocks,
                pairs=hidden_exam.PAIRS, pre_run=hashes)


def verify_design(folder):
    config = json.loads((folder/"design.json").read_text(encoding="utf-8"))
    current = configuration(config, config["blocks"])
    if config["schema"] != current["schema"] or config["pre_run"] != current["pre_run"]:
        raise ValueError("Methodik wurde seit dem Vergleich geändert. Nicht vermischen.")
    return config


def lab(root, info, blocks, trials, workers, save_rows):
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(mkdtemp(prefix="ohne-hinweis-labor-", dir=root))
    info = dict(configuration(info, blocks), trials=trials, workers=workers)
    write_json(folder/"design.json", info)
    print(f"G3/G4 · {trials} gepaarte Starts, je {blocks} Besuche und Variante.", flush=True)
    results, rows, impact = hidden_lab.laboratory(info["seed"], trials, blocks, info["pairs"], workers)
    save_rows(folder/"tuerwahl.csv", rows)
    save_rows(folder/"regelwechsel.csv", impact)
    write_json(folder/"ergebnisse.json", results)
    print("Zustand separat auslesen: erneutes, identisches Training ...", flush=True)
    diagnostics, raw = hidden_probe.run(info["seed"], trials, blocks, workers, info["pairs"])
    save_rows(folder/"zustand.csv", raw)
    write_json(folder/"auslese.json", diagnostics)
    render_lab(folder)
    return folder


def render_lab(folder):
    config = verify_design(folder)
    results, probes = [json.loads((folder/name).read_text(encoding="utf-8"))
                       for name in ("ergebnisse.json", "auslese.json")]
    hidden_reports.comparison(folder/"bericht.html", config, results, probes)


def latest(folder, seed, mode):
    candidates = sorted(folder.glob("stand-????????????.json"))
    if not candidates:
        return observer.Trainer(seed, mode)
    file = candidates[-1]
    trainer = observer.Trainer.restore(json.loads(file.read_text(encoding="utf-8")))
    if (file.name != f"stand-{trainer.blocks:012d}.json" or trainer.seed != seed
            or trainer.net.mode != mode):
        raise ValueError("Stand und Kennung passen nicht zusammen. Anderen Ordner wählen.")
    return trainer


def run(root, info, blocks, mode):
    from .hidden_demo import export
    seed = info["seed"]
    suffix = "" if mode == "gated" else f"-{mode}"
    folder = root / f"blind{suffix}-{seed}"
    t = latest(folder, seed, mode)
    start = t.blocks*observer.BATCH
    before = hidden_exam.stable(t.net, seed)
    print(f"G3 · {mode} · Besuche {start+1} bis {start+blocks}.", flush=True)
    curve = hidden_exam.learn(t, blocks)
    results = hidden_exam.report_card(t.net, seed)
    checkpoint = save_snapshot(folder, t)
    loaded = latest(folder, seed, mode)
    if loaded.state() != t.state() or hidden_exam.report_card(loaded.net, seed) != results:
        raise RuntimeError("Fehler beim Neuladen des G3-Netzes")
    # Nur die Gewichte und die Eingabekonvention gehen an den letzten Prüfer.
    clean = observer.Observer(loaded.net.weights, mode)
    if hidden_exam.stable(clean, seed) != {k:results[k] for k in before}:
        raise RuntimeError("Die reine Gewichtsprüfung unterscheidet sich")
    # Der Quellenstand der Sitzung umfasst auch die beiden Vorlagen des Offline-Labors.
    package = Path(__file__).parent
    sources = dict(info.get("source_sha256", {}))
    for filename in ("door_lab.html", "door_lab.js"):
        sources[filename] = hashlib.sha256((package/filename).read_bytes()).hexdigest()
    data = dict(start=start, end=start+blocks, mode=mode, seed=seed, steps=t.blocks,
                checkpoint=checkpoint.name, before=before, after=results, curve=curve,
                sources=sources,
                config=configuration(info, blocks))
    write_json(folder/f"lauf-{t.blocks:012d}.json", data)
    hidden_reports.session(folder/"bericht.html", data)
    export(folder/"labor.html", clean, seed, data["end"])
    print(f"Tür 20: {results['door_20']:.2%}, Zustand gelöscht: {results['reset']:.2%}.")
    print("Neuladen inklusive Adam und separater Gewichtsprüfung bestanden.")
    print("Ausprobieren:", (folder/"labor.html").resolve())
    return folder
