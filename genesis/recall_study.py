"""Genesis 0.10 · Lokal lernen, speichern, neu laden und frühere Türwelt prüfen."""
import argparse
import json
from collections import Counter
import os
from pathlib import Path
import platform
from tempfile import mkdtemp
from time import perf_counter

from .cpu_pool import ordered, workers
from .goal_study import sha
from .question_learning import SEEDS, PHASE, PRICE, RATE, EXPLORE
from .question_study import write, read
from .recall import (SAVE_AT, PENALTY, LIMIT, METHODS, WORLDS, POINTS, WINDOW,
                     prepare, reverse, continue_world, summarize)

A_FILE="stand-0600.json"
B_FILE="stand-1200.json"
RUN_FILE="zweige.json"
SUMMARY="ergebnis.json"


def design():
    base=Path(__file__).parent
    files=[base/n for n in ("rule_core.py","rule_probe.py","cpu_pool.py","question_learning.py",
          "question_study.py","goal_study.py","recall.py","recall_study.py")]
    files.append(base.parent/"VERSUCH-G11.md")
    return dict(seeds=list(SEEDS),phase=PHASE,save=SAVE_AT,threshold=LIMIT,penalty=PENALTY,
                price=PRICE,rate=RATE,explore=EXPLORE,steps=list(POINTS),window=WINDOW,
                branches=list(WORLDS),files={p.name:sha(p) for p in files})


def batch(items):
    result=[]
    for action,value in items:
        if action=="A":
            result.append(prepare(value))
        elif action=="B":
            result.append(reverse(value))
        elif action=="test":
            state,world=value
            result.append(continue_world(state,world))
        else:
            raise ValueError("Unbekannter Schritt")
    return os.getpid(),result


def study(folder,count,checking=False):
    """Jeder Abschnitt startet aus JSON. Zwischen Prüfwelten fließen keine Daten."""
    count=workers(count)
    plan=design()
    loads=Counter()
    def stage(name,payload):
        if checking:
            # JSON gibt Tupel (Archiv, RNG) als Listen zurück. Beide Seiten gleich kodieren.
            if read(folder,name)!=json.loads(json.dumps(payload,allow_nan=False)):
                raise ValueError("Abweichende Reproduktion: "+name)
        else:
            write(folder,name,payload)
        return read(folder,name)

    def simulate(action,inputs):
        rows=[]
        for pid,block in ordered(batch,((action,event) for event in inputs),count,size=2):
            loads[(action,pid)]+=len(block)
            rows.extend(block)
        return rows

    stage("plan.json",plan)
    first=stage(A_FILE,simulate("A",SEEDS))
    second=stage(B_FILE,simulate("B",first))
    tests=stage(RUN_FILE,simulate("test",((s,w) for s in second for w in WORLDS)))
    results=summarize(first,second,tests)
    if design()!=plan:
        raise ValueError("Messgrundlage geändert")
    stage(SUMMARY,results)
    # Die drei Pools leben nacheinander. Prozess-IDs niemals über Phasen addieren.
    return results,{k:sorted(n for (phase,_),n in loads.items() if phase==k)
                    for k in ("A","B","test")}


def run(root,count):
    count=workers(count)
    root.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix="g11-rueckkehr-",dir=root))
    start=perf_counter()
    results,loads=study(folder,count)
    write(folder,"prozesse.json",dict(workers=count,active=max(map(len,loads.values())),
          tasks=sum(map(sum,loads.values())),loads=loads,seconds=perf_counter()-start,
          python=platform.python_version()))
    return folder,results


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root",type=Path,default=Path("runs"))
    parser.add_argument("--workers",default="auto",help="auto oder Prozesszahl, 1 für seriell")
    parser.add_argument("--verify",type=Path,help="Messung wiederholen, keine Dateien ändern")
    parser.add_argument("--report",type=Path,help="Neue Offline-Ansicht schreiben")
    args=parser.parse_args()
    try:
        count=workers(args.workers)
        if args.verify:
            folder=args.verify
            result,loads=study(folder,count,checking=True)
            print(f"Identische Lernstände, Abrufe und Kosten (max. {max(map(len,loads.values()))} Prozesse je Phase).")
        else:
            folder,result=run(args.root,count)
            print(folder.resolve(),flush=True)
            cpu=read(folder,"prozesse.json")
            print(f"{cpu['active']} aktive Rechenprozesse, {cpu['seconds']:.2f} s")
        print(f"Vorzeitige Abrufe: {result['early_triggers']}/{result['n']}.")
        for world,tag in zip(WORLDS,("Rückkehr","Unverändert","Neue Regel"),strict=True):
            info=result["worlds"][world]
            print(f"{tag}: {info['by100']}/{result['n']} Abrufe in den ersten 100 Episoden")
            for key,method in info["methods"].items():
                print(f"  {key:8s} | Kosten 100: {method['early']:.4f} | 600: {method['total']:.4f}")
        if args.report:
            from .recall_report import page
            body=page(folder)
            with args.report.open("x",encoding="utf-8",newline="") as stream:
                stream.write(body)
            print(args.report.resolve())
    except (ValueError,OSError) as exc:
        parser.error(str(exc))


if __name__=="__main__":
    main()
