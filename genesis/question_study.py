"""Genesis 0.9 · Viele unabhängige Lerngeschichten, ein gemeinsames Protokoll."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
from tempfile import mkdtemp
from time import perf_counter

from .cpu_pool import ordered, workers
from .goal_study import sha
from .question_learning import SEEDS, PHASE, PRICE, RATE, EXPLORE, train, summarize


def calculate(batch):
    return os.getpid(),[train(seed) for seed in batch]


def experiment(count):
    loads=Counter()
    records=[]
    for pid,block in ordered(calculate,SEEDS,count,size=1):
        loads[pid]+=len(block)
        records.extend(block)
    return records,loads


def design():
    base=Path(__file__).parent
    sources=[base/n for n in ("rule_core.py","rule_probe.py","cpu_pool.py",
                              "question_learning.py","question_study.py")]
    sources.append(base.parent/"VERSUCH-G10.md")
    return dict(seeds=list(SEEDS),phase=PHASE,price=PRICE,rate=RATE,explore=EXPLORE,
                files={p.name:sha(p) for p in sources})


def write(folder,name,obj):
    with (folder/name).open("x",encoding="utf-8",newline="") as f:
        json.dump(obj,f,ensure_ascii=False,allow_nan=False,indent=2)
        f.write("\n")


def read(folder,name):
    return json.loads((folder/name).read_text("utf-8"))


def run(root,count):
    count=workers(count)
    root.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix="g10-fragen-",dir=root))
    before=design()
    write(folder,"plan.json",before)
    start=perf_counter()
    records,loads=experiment(count)
    write(folder,"gewichte.json",records)
    # Prüfung aus der gespeicherten Kopie, nicht durch Fortsetzen der Lerner.
    results=summarize(read(folder,"gewichte.json"))
    if before!=design():
        raise ValueError("Projektstand während der Messung verändert")
    write(folder,"ergebnis.json",results)
    write(folder,"prozesse.json",dict(workers=count,active=len(loads),per_worker=sorted(loads.values()),
          seconds=perf_counter()-start,python=platform.python_version()))
    return folder


def verify(folder,count=1):
    if read(folder,"plan.json")!=design():
        raise ValueError("Projektstand oder Plan abweichend")
    records,loads=experiment(count)
    if read(folder,"gewichte.json")!=records:
        raise ValueError("Abweichende Gewichte oder Erfahrungen")
    if read(folder,"ergebnis.json")!=summarize(records):
        raise ValueError("Abweichende Testwerte")
    return len(loads)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("runs"))
    parser.add_argument("--workers",default="auto",help="auto oder Prozesszahl, 1 für seriell")
    parser.add_argument("--verify",type=Path,help="Gespeicherten G10-Lauf erneut berechnen")
    args=parser.parse_args()
    try:
        count=workers(args.workers)
        if args.verify:
            active=verify(args.verify,count)
            print(f"Identische Lernverläufe und Kosten ({active} aktive Rechenprozesse).")
            return
        folder=run(args.root,count)
        cpu=read(folder,"prozesse.json")
        print(folder.resolve(),flush=True)
        print(f"{cpu['active']} aktive Rechenprozesse, {cpu['seconds']:.2f} s")
        summary=read(folder,"ergebnis.json")
        for r in summary["curve"]:
            phase="nach Tausch" if r["swapped"] else "vor Tausch"
            print(f"{r['step']:4d} | {phase:11s} | Fragen Blau/Orange: {r['blue']:2d}/{r['orange']:2d} "
                  f"| Kosten: {r['learned']:.3f} | immer: {r['always']:.3f} | nie: {r['never']:.3f}")
    except (OSError,ValueError) as err:
        parser.error(str(err))


if __name__=="__main__":
    main()
