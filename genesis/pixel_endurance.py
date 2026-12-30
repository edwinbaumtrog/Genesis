"""G6b: explorativer Dauertest nach G6. Kein Vergleich mit dem Menschen.

Neue Seeds 681200 bis 681211. 10 Phasen à 2400 Schritte, abwechselnd gerade
und rotierend, kein Zurücksetzen des Netzes. Vorher festgelegte Hauptmessung:
Treffer in der jeweils vorherigen und aktuellen Regel direkt am Ende der 10.
Phase. Gleiche Updatezahl, dieselben Beobachtungen. Keine neue Physik nach
Phase 2, daher ausdrücklich kein Nachweis unbegrenzt anhaltender Plastizität.
"""
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from tempfile import mkdtemp
import argparse
import hashlib
import json

from .checks import estimate
from .session import write_json
from .pixel_study import origin,read_rows
from .pixel_life import Life
from .pixel_net import Predictor
from .pixel_exam import scores
from .pixel_world import PERIOD,sector

SEED, TRIALS, COUNT = 681200,12,10
VARIANTS = ("repeat","replay")


def runner(seed):
    results=[]
    for mode in VARIANTS:
        life=Life(seed,mode)
        for phase in range(1,COUNT+1):
            for _ in range(PERIOD):
                life.step(False)
            weights=Predictor.restore(life.net.weights(),weights_only=True)
            result=scores(weights)
            old,new=(result["blue"],result["amber"]) if sector(life.tick-1)==-1 else (result["amber"],result["blue"])
            results.append(dict(seed=seed,mode=mode,step=life.tick,active=new,other=old,
                                balanced=result["balanced"]))
    return results


def compute(rows):
    index={(r["seed"],r["mode"],r["step"]):r for r in rows}
    jobs=range(SEED, SEED+TRIALS)
    steps=range(PERIOD,PERIOD*COUNT+1,PERIOD)
    if set(index)!={(s,m,t) for s in jobs for m in VARIANTS for t in steps} or len(rows)!=len(index):
        raise ValueError("Keine vollständigen Messreihen")
    curve={}
    for step in steps:
        stats={}
        for metric in ("active","other","balanced"):
            a,b=[[index[s,mode,step][metric] for s in jobs] for mode in VARIANTS]
            stats[metric]=dict(repeat=estimate(a),replay=estimate(b),
                               delta=estimate([y-x for x,y in zip(a,b,strict=True)]))
        curve[str(step)]=stats
    return curve


def manifest():
    return dict(seed=SEED,trials=TRIALS,phases=COUNT,length=PERIOD,source=origin(),
                extension=hashlib.sha256(Path(__file__).read_bytes()).hexdigest())


def check(folder):
    if manifest()!=json.loads((folder/"design.json").read_text(encoding="utf-8")):
        raise ValueError("G6b: anderer Quellstand")
    results=compute(read_rows(folder/"daten.csv"))
    if results!=json.loads((folder/"resultate.json").read_text(encoding="utf-8")):
        raise ValueError("Zusammenfassung G6b inkonsistent")
    return results


def main():
    from .__main__ import save_rows
    cmd=argparse.ArgumentParser(description=__doc__)
    cmd.add_argument("--root",type=Path,default=Path("runs"))
    cmd.add_argument("--workers",type=int,default=1,choices=range(1,5))
    args=cmd.parse_args()
    args.root.mkdir(parents=True,exist_ok=True)
    folder=Path(mkdtemp(prefix="g6b-dauer-",dir=args.root))
    write_json(folder/"design.json",manifest())
    print(folder,flush=True)
    rows=[]
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        for i,batch in enumerate(pool.map(runner,range(SEED,SEED+TRIALS)),1):
            rows.extend(batch)
            print(f"G6b · Paar {i}/{TRIALS}",flush=True)
    save_rows(folder/"daten.csv",rows)
    write_json(folder/"resultate.json",compute(rows))
    results=check(folder)
    for k,v in results.items():
        print(k,*(f"{v[b][mode]['mean']:.2%}" for mode in VARIANTS for b in ("active","other")))


if __name__=="__main__":
    main()
