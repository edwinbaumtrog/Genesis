"""G6: gepaarte Starts, identische Erlebnisse, Auslesen ohne weitere Gewichtsupdates."""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import csv
import hashlib
import json
import platform
from statistics import mean, stdev
from math import sqrt
from tempfile import mkdtemp

from .pixel_world import PERIOD
from .pixel_exam import scores
from .pixel_life import MODES, Life

SEED, STARTS = 551700, 12
STEPS = (0,600,1200,2400,3000,3600,4800)
CONTRASTS = (("replay","repeat"), ("wide","repeat"), ("both","replay"), ("both","wide"),
             ("replay","blind"))


def origin():
    core = Path(__file__).parent
    files=[core/name for name in ("pixel_net.py","pixel_world.py","pixel_life.py","pixel_exam.py",
                                  "pixel_study.py")] + [core.parent/"VERSUCH-G6.md"]
    return {p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in files}


def trial(seed):
    rows = []
    first = Life(seed)
    blind = Life(seed,"blind")
    def record(learner, modes):
        values = scores(learner.net,blind=learner.mode=="blind")
        for mode in modes:
            rows.append(dict(seed=seed, mode=mode, step=learner.tick,
                             parameters=learner.net.count, updates=learner.net.updates, **values))
    for learner in (first,blind):
        for stop in STEPS:
            if stop>PERIOD:
                break
            while learner.tick<stop:
                learner.step(False)
            record(learner, ("blind",) if learner is blind else MODES[:-1])
    # Die Verzweigung ist eine echte Kopie inklusive Umgebung und Optimierer.
    base = first.state()
    for mode in MODES:
        learner = blind if mode=="blind" else Life.restore(dict(base,mode=mode))
        for stop in STEPS:
            if stop<=PERIOD:
                continue
            while learner.tick<stop:
                learner.step(False)
            record(learner, (mode,))
    return rows


def estimate(xs):
    m = mean(xs)
    h = 1.96*stdev(xs)/sqrt(len(xs))
    return dict(mean=m, low=m-h, high=m+h)


def summarize(rows,seed,trials):
    ix = {(r["seed"],r["mode"],r["step"]):r for r in rows}
    keys = [(s,m,k) for s in range(seed,seed+trials) for m in MODES for k in STEPS]
    if set(ix)!=set(keys) or len(ix)!=len(rows) or trials<2:
        raise ValueError("Keine vollständigen Paare")
    fields = ("blue","amber","balanced","seen_blue","seen_amber","repeat_blue","repeat_amber")
    curve = {}
    seeds = range(seed,seed+trials)
    for mode in MODES:
        curve[mode] = {str(k):{field:estimate([ix[s,mode,k][field] for s in seeds])
                               for field in fields} for k in STEPS}
    contrasts = {}
    for a,b in CONTRASTS:
        contrasts[a+"_vs_"+b] = {field:estimate(
            [ix[s,a,STEPS[-1]][field]-ix[s,b,STEPS[-1]][field] for s in seeds])
            for field in fields}
    return dict(curve=curve, differences=contrasts)


def read_rows(file):
    with file.open("r",encoding="utf-8-sig",newline="") as f:
        return [{k:(v if k=="mode" else int(v) if k in ("seed","step","parameters","updates")
                   else float(v)) for k,v in row.items()} for row in csv.DictReader(f)]


def audit(folder):
    config = json.loads((folder/"design.json").read_text(encoding="utf-8"))
    if config["sources"] != origin():
        raise ValueError("Quellenstand oder Messplan abweichend")
    raw = read_rows(folder/"test.csv")
    rebuilt = summarize(raw,config["seed"],config["trials"])
    if rebuilt != json.loads((folder/"resultate.json").read_text(encoding="utf-8")):
        raise ValueError("CSV und Auswertung weichen voneinander ab")
    return config,rebuilt


def study(root,seed=SEED,trials=STARTS,workers=1):
    if not 2<=trials<=100 or not 1<=workers<=4:
        raise ValueError("2 bis 100 Starts, 1 bis 4 Prozesse")
    root.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix="g6-vergleich-",dir=root))
    info=dict(seed=seed,trials=trials,steps=STEPS,workers=workers,
              python=platform.python_version(),sources=origin())
    def write(name,obj):
        with (folder/name).open("x",encoding="utf-8") as f:
            json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=2)
    write("design.json",info)
    print("G6:",folder.resolve(),flush=True)
    rows=[]
    jobs=range(seed,seed+trials)
    def collect(batches):
        for i,batch in enumerate(batches,1):
            rows.extend(batch)
            print(f"Start {i} von {trials}",flush=True)
    if workers==1:
        collect(map(trial,jobs))
    else:
        with ProcessPoolExecutor(max_workers=workers) as pool:
            collect(pool.map(trial,jobs))
    with (folder/"test.csv").open("x",encoding="utf-8",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=rows[0])
        writer.writeheader()
        writer.writerows(rows)
    write("resultate.json",summarize(rows,seed,trials))
    audit(folder)
    return folder
