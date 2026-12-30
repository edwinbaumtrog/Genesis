"""Start: python -m genesis [live|lab]"""
import argparse
import csv
import hashlib
import platform
from pathlib import Path
from tempfile import mkdtemp

from . import agent, memory, report, selector, transfer, __version__
from .session import live, write_json

SEED = 20261229


def settings(seed):
    package = Path(__file__).parent
    files = sorted([*package.glob("*.py"), package / "style.css"])
    return {"version": __version__, "seed": seed, "python": platform.python_version(),
            "system": platform.system(), "block_size": agent.BLOCK, "rate": agent.RATE,
            "policies": agent.POLICIES, "selector_rate": selector.RATE,
            "selector_units": selector.UNITS, "selector_explore": selector.EXPLORE,
            "selector_probes": selector.PROBES, "orientation": 12,
            "source_sha256": {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in files}}


def save_rows(path, rows):
    with path.open("x", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


def lab(root, seed, *, streams=1000, pairs=80, seeds=80, blocks=40, choices_only=False):
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(mkdtemp(prefix="wahl-" if choices_only else "pilot-", dir=root))
    if choices_only:
        config = dict(settings(seed), seeds=seeds, blocks=blocks)
        write_json(folder / "config.json", config)
        print(f"Raumwahl: {seeds} Starts pro Strategie ...", flush=True)
        pilot, rows = agent.compare(seed, seeds, blocks)
        save_rows(folder / "auswahl.csv", rows)
        write_json(folder / "messwerte.json", pilot)
        report.comparison_report(folder / "bericht.html", config, pilot)
        for p in agent.POLICIES:
            print(report.TITLES[p], round(pilot[p]["final"]["mean"], 4))
        return folder
    config = dict(settings(seed), streams=streams, pairs=pairs, seeds=seeds, blocks=blocks)
    write_json(folder / "config.json", config)
    print(f"G0: {streams} Datenströme, fünf Prüfzeitpunkte ...", flush=True)
    g0, rows = memory.run(seed, streams)
    save_rows(folder / "gedaechtnis.csv", rows)
    print(f"G1: {pairs} Zwillingspaare, je ein Update ...", flush=True)
    g1, rows = transfer.run(seed, pairs)
    save_rows(folder / "transfer.csv", rows)
    print(f"Übungswahl: {seeds} Starts pro Strategie ...", flush=True)
    pilot, rows = agent.compare(seed, seeds, blocks)
    save_rows(folder / "auswahl.csv", rows)
    write_json(folder / "messwerte.json", {"memory": g0, "transfer": g1, "selection": pilot})
    report.lab_report(folder / "bericht.html", config, g0, g1, pilot)
    print("G0, Effekt bei 64:", round(g0["curve"][3]["delta"]["mean"], 4))
    print("G1, nur Ausgabe:", round(g1["adapter"]["mean"], 4))
    print("G1, alle Gewichte:", round(g1["full"]["mean"], 4))
    for p in agent.POLICIES:
        print(report.TITLES[p], round(pilot[p]["final"]["mean"], 4))
    return folder


def main():
    parser = argparse.ArgumentParser(description="Genesis · lokales Lernlabor")
    parser.add_argument("mode", choices=("live", "lab", "compare", "context", "blind", "world", "doors"), nargs="?", default="live")
    parser.add_argument("--steps", type=int, help="world: weitere Schritte (4800); doors: lokale Fragen (5, höchstens 64)")
    parser.add_argument("--variant",choices=("repeat","replay","both","wide","blind"),help="Nur world: Lernvariante")
    parser.add_argument("--continuous",action="store_true",help="Nur world: lokal weiterlernen bis Strg+C")
    parser.add_argument("--policy", choices=agent.POLICIES, help="Strategie für live (Standard: progress)")
    parser.add_argument("--trials", type=int, help="Gepaarte Starts; bei context und blind Vergleich statt Fortsetzung")
    parser.add_argument("--seed", type=int, default=SEED, help="Startwert des Versuchs")
    parser.add_argument("--root", type=Path, default=Path("runs"), help="Ordner für Ergebnisse")
    parser.add_argument("--flip", action="store_true", help="Regel in Raum 2 einmal umkehren (live)")
    parser.add_argument("--blocks", type=int, help="Übungsblöcke pro Aufruf (Standard: 40, context 500, blind 4800)")
    parser.add_argument("--channel", choices=("raw", "signed", "gated"), help="G3: Erfahrungskanal")
    parser.add_argument("--workers", type=int, help="G3-Labor: 1 bis 4 lokale Prozesse")
    args = parser.parse_args()
    if args.mode == "doors":
        from .rule_explorer import run
        if args.flip or args.channel or args.policy or args.variant or args.continuous or any(
                v is not None for v in (args.trials, args.blocks, args.workers)):
            parser.error("doors erlaubt nur --seed, --steps und --root.")
        steps = 5 if args.steps is None else args.steps
        if not 1 <= steps <= 64 or not -(2**63) <= args.seed < 2**63:
            parser.error("1 bis 64 Fragen, Startwert als 64-Bit-Ganzzahl.")
        run(args.root, args.seed, steps)
        return
    if args.mode=="world":
        from .pixel_session import run
        from .pixel_study import study
        from .pixel_report import export_lab
        if args.flip or args.channel or args.policy or args.blocks is not None:
            parser.error("world verwendet --steps und --variant statt der alten Optionen.")
        if args.trials is not None:
            if args.continuous or args.variant or args.steps is not None:
                parser.error("Vergleich hat feste Phasen. Kein Dauerbetrieb, --steps oder --variant.")
            if not 2<=args.trials<=100 or args.workers is not None and not 1<=args.workers<=4:
                parser.error("2 bis 100 Starts, 1 bis 4 Prozesse")
            directory = study(args.root,args.seed,args.trials,args.workers or 1)
            print("Vergleich:",export_lab(directory).resolve())
        else:
            if args.workers is not None or (args.continuous and args.steps is not None):
                parser.error("Kein --workers im Einzelversuch; entweder --steps oder --continuous.")
            if args.steps is not None and not 1<=args.steps<=100000:
                parser.error("--steps muss 1 bis 100000 sein.")
            run(args.root,args.seed,args.variant or "replay",
                args.steps if args.steps is not None else 4800,args.continuous)
        return
    if args.steps is not None or args.variant or args.continuous:
        parser.error("--steps, --variant und --continuous sind nur für world.")
    if args.mode == "blind":
        from . import hidden_exam, hidden_session, observer
        blocks = hidden_exam.VISITS if args.blocks is None else args.blocks
        if args.flip or args.policy:
            parser.error("Keine Raumwahl oder Umschaltung als Eingang im verdeckten Test.")
        if not observer.BATCH <= blocks <= 60000 or blocks % observer.BATCH:
            parser.error(f"blind erwartet 6 bis 60000 Besuche, durch {observer.BATCH} teilbar.")
        if args.trials is not None:
            workers = 1 if args.workers is None else args.workers
            if args.channel is not None or not 1 <= workers <= 4 or not 2 <= args.trials <= 100:
                parser.error("G3: Alle drei Varianten, 2–100 Starts und 1–4 Prozesse.")
            folder = hidden_session.lab(args.root, settings(args.seed), blocks, args.trials, workers, save_rows)
        else:
            if args.workers is not None:
                parser.error("--workers setzt --trials voraus.")
            folder = hidden_session.run(args.root, settings(args.seed), blocks, args.channel or "gated")
        print("Bericht:", (folder / "bericht.html").resolve())
        return
    if args.channel is not None or args.workers is not None:
        parser.error("--channel und --workers gelten nur für blind.")
    blocks = 40 if args.blocks is None else args.blocks
    if args.mode == "context":
        from . import context, context_session
        blocks = args.blocks if args.blocks is not None else context.DEFAULT_BLOCKS
        if args.flip or args.policy:
            parser.error("context verwendet die lernende Raumwahl ohne Regelwechsel.")
        if not 1 <= blocks <= 1000:
            parser.error("1 bis 1000 Blöcke erlaubt.")
        if args.trials is None:
            folder = context_session.run(args.root, settings(args.seed), blocks)
        else:
            if not 2 <= args.trials <= 1000:
                parser.error("2 bis 1000 gepaarte Starts erlaubt.")
            folder = context_session.lab(args.root, settings(args.seed), blocks, args.trials, save_rows)
        print("Bericht:", (folder / "bericht.html").resolve())
        return
    if not 1 <= blocks <= 1000 or (args.mode != "live" and blocks < 12):
        parser.error("1 bis 1000 Blöcke erlaubt, im Labor mindestens 12.")
    if args.mode != "live":
        if args.flip or args.policy:
            parser.error("--flip und --policy sind nur für live gedacht.")
        trials = args.trials if args.trials is not None else 80
        if not 2 <= trials <= 1000:
            parser.error("2 bis 1000 gepaarte Starts erlaubt.")
        folder = lab(args.root, args.seed, blocks=blocks, seeds=trials, choices_only=args.mode == "compare")
    else:
        if args.trials is not None:
            parser.error("--trials gilt nur für lab und compare.")
        policy = args.policy or "progress"
        prefix = "live" if policy == "progress" else "live-" + policy
        folder = args.root / f"{prefix}-{args.seed}"
        if args.flip and not any(folder.glob("stand-????????????.json")):
            parser.error("Erst einen normalen Lauf dieser Strategie starten, dann --flip benutzen.")
        data = live(folder, args.seed, blocks, args.flip, policy=policy)
        report.session_report(folder / "bericht.html", data)
        print(f"Blöcke {data['start']+1} bis {data['end']} · Lernstand {data['checkpoint']}")
        for room, a, b in zip(agent.ROOMS, data["before"], data["after"], strict=True):
            print(f"{room:14} {a:6.1%} -> {b:6.1%}")
        print("Neustart-Kontrolle: 48 von 48 Werten unverändert.")
        if policy in agent.NEURAL:
            print("Raumwahl: 9 von 9 Werten nach dem Neustart identisch.")
            print("Nächste Wahl:", agent.ROOMS[data["next_room"]], "· Chancen:",
                  " / ".join(report.pct(v) for v in data["next_probs"]))
    print("Bericht:", (folder / "bericht.html").resolve())


if __name__ == "__main__":
    main()
