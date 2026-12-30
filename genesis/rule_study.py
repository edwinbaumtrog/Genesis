"""G7 · Lernkosten und Gedächtniseingriff. Bericht ausschließlich aus Messzeilen."""
import csv
import hashlib
import json
from pathlib import Path
import platform
from random import Random
from statistics import mean, median
from tempfile import mkdtemp

from .rule_core import POLICIES, Learner, space
from .rule_tasks import Door, check_plans, damage_trial, learn, unusual

SIZES = (2, 4, 6)
REPEATS = 4
SEED = 770200


def signature():
    base = Path(__file__).parent
    core = [base / f"rule_{x}.py" for x in ("core", "tasks", "study")]
    core.append(base.parent / "VERSUCH-G7.md")
    return {f.name: hashlib.sha256(f.read_bytes()).hexdigest() for f in core}


def conditions():
    return dict(seed=SEED, n=list(SIZES), repeats=REPEATS, python=platform.python_version(),
                policies=list(POLICIES), sources=signature())


def rows_for(n):
    domain = space(n)
    for i, secret in enumerate(domain.rules):
        door = Door(secret)
        for rep in range(REPEATS):
            # Gleiche zufällige Rangfolge für die drei Varianten dieses Paars.
            seed = SEED + n*100000 + i*REPEATS + rep
            order = list(domain.switches)
            Random(seed).shuffle(order)
            keys = dict(n=n, world=secret, conditions=n-secret.count("*"), seed=seed)
            for policy in POLICIES:
                mind = Learner(n)
                asked = learn(mind, door, order, policy)
                if mind.solution != secret or asked != len(mind.evidence):
                    raise AssertionError("Fehler in der eindeutigen Identifikation")
                exams = check_plans(mind.solution, door, mind.evidence)
                if exams["errors"]:
                    raise AssertionError("Ungesehene Belegung falsch")
                questions = ";".join(mind.evidence)
                exhibit = dict(**keys, policy=policy, asked=asked, sequence=questions, **exams)
                # Zum Eingriff geht nur eine kompakte Zeichenkette, keine alten Daten.
                damage = damage_trial(mind.solution, door, seed) if policy == "split" else None
                yield exhibit, (dict(**keys, **damage) if damage else None)


def paired(values):
    return dict(mean=mean(values), fewer=sum(v > 0 for v in values),
                equal=values.count(0), more=sum(v < 0 for v in values))


def summary(rows, damaged, sizes=SIZES):
    figures = {}
    for n in sizes:
        cases = [r for r in rows if r["n"] == n]
        faults = [r for r in damaged if r["n"] == n]
        index = {(r["seed"], r["policy"]):r for r in cases}
        seeds = list(range(SEED+n*100000, SEED+n*100000+REPEATS*3**n))
        expected = {(seed, mode) for seed in seeds for mode in POLICIES}
        if set(index) != expected or len(cases) != len(expected):
            raise ValueError("Unvollständige oder doppelte Vergleichsläufe")
        fault_keys = {s for s in seeds if index[s,"split"]["conditions"]}
        if {r["seed"] for r in faults} != fault_keys or len(faults) != len(fault_keys):
            raise ValueError("Unvollständige oder doppelte Eingriffe")
        group = dict(rules=3**n, pairs=len(seeds), modes={}, by_size={})
        for mode in POLICIES:
            selected = [index[s, mode] for s in seeds]
            costs = sorted(r["asked"] for r in selected)
            group["modes"][mode] = dict(mean=mean(costs), median=median(costs),
                p90=costs[(9*len(costs)-1)//10], maximum=max(costs),
                early=sum(a <= n+2 for a in costs)/len(costs),
                unseen=sum(r["unseen"] for r in selected),
                errors=sum(r["errors"] for r in selected),
                starts=sum(r["starts"] for r in selected))
        for mode in ("random", "useful"):
            group[mode+"_minus_split"] = paired([index[s,mode]["asked"]-index[s,"split"]["asked"]
                                                 for s in seeds])
        for k in range(n+1):
            group["by_size"][str(k)] = {
                mode:mean(r["asked"] for r in cases if r["policy"] == mode and r["conditions"] == k)
                for mode in POLICIES}
        group["repair"] = dict(cases=len(faults), false_before=sum(r["intact"] for r in faults),
            false_after=sum(r["wrong"] for r in faults), promised=sum(r["promises"] for r in faults),
            probes=mean(r["probes"] for r in faults),
            retain=mean(r["retain_extra"] for r in faults), reset=mean(r["reset_extra"] for r in faults),
            retain_total=mean(r["retain_total"] for r in faults),
            reset_total=mean(r["reset_total"] for r in faults),
            benefit=paired([r["reset_extra"]-r["retain_extra"] for r in faults]))
        figures[str(n)] = group
    return dict(study=figures, outside=unusual())


def write_table(file, rows):
    with file.open("x", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=list(rows[0]))
        writer.writeheader()
        writer.writerows(rows)


def read_table(file):
    # Führende Nullen in Schalterstellungen sind Information, keine numerischen Werte.
    strings = {"world", "policy", "sequence", "damaged", "observations",
               "reset_questions", "retain_questions"}
    with file.open(encoding="utf-8", newline="") as data:
        return [{k:v if k in strings else int(v) for k,v in row.items()} for row in csv.DictReader(data)]


def audit(folder: Path, replay=False):
    meta = json.loads((folder/"design.json").read_text(encoding="utf-8"))
    current = conditions()
    if any(current[k] != meta[k] for k in current if k != "python"):
        raise ValueError("Code oder Plan des Versuchs weicht ab")
    for name in ("lernen.csv", "reparatur.csv"):
        if hashlib.sha256((folder/name).read_bytes()).hexdigest() != meta["tables"][name]:
            raise ValueError("Messdaten verändert: "+name)
    rows = read_table(folder/"lernen.csv")
    damaged = read_table(folder/"reparatur.csv")
    result = summary(rows, damaged)
    if result != json.loads((folder/"ergebnisse.json").read_text(encoding="utf-8")):
        raise ValueError("Messreihen und Auswertung widersprechen sich")
    if replay:
        repeated = [item for n in SIZES for item in rows_for(n)]
        if rows != [a for a, _ in repeated] or damaged != [b for _, b in repeated if b]:
            raise ValueError("Neuberechnung stimmt nicht mit den Rohdaten überein")
    return result


def study(root: Path):
    root.mkdir(exist_ok=True, parents=True)
    folder = Path(mkdtemp(prefix="g7-regeln-", dir=root))
    info = conditions()
    rows, damaged = [], []
    for n in SIZES:
        print(f"{n} Schalter, {3**n} Regeln", flush=True)
        for sample, loss in rows_for(n):
            rows.append(sample)
            if loss is not None:
                damaged.append(loss)
    if info != conditions():
        raise ValueError("Quellen während des Versuchs geändert")
    write_table(folder/"lernen.csv", rows)
    write_table(folder/"reparatur.csv", damaged)
    info["tables"] = {name:hashlib.sha256((folder/name).read_bytes()).hexdigest()
                      for name in ("lernen.csv", "reparatur.csv")}
    for file, data in (("design.json",info), ("ergebnisse.json",summary(rows,damaged))):
        with (folder/file).open("x", encoding="utf-8") as out:
            json.dump(data, out, ensure_ascii=False, indent=2, allow_nan=False)
    audit(folder)
    return folder
