"""Mehrkern-Variante von G9 und G9b, bei unveränderten Messfunktionen."""
from collections import Counter
import csv
import os
from pathlib import Path
from statistics import mean
from tempfile import mkdtemp
from time import perf_counter

from .cpu_pool import ordered, workers
from .goal_study import (starting_points, score, space, truth, priority, design,
                         summarize, sha, encode)
from .goal_followup import changes, digest


def evaluate_batch(batch):
    """Eine Vorgeschichte gehört genau einem Prozess. Die Tür antwortet wie in G9."""
    result=[]
    for n,key,seed,history in batch:
        states=space(n).switches
        world=truth(states,key)
        if any(world[x]!=v for x,v in history):
            raise ValueError("Ungültiges früheres Erlebnis")
        order=priority(n,seed)
        for start in states:
            result.append(score(n,key,seed,history,start,world,order))
    # Wie G9b: Die neue Strategie beginnt mit denselben alten Beobachtungen.
    return os.getpid(),result,list(changes(result))


def followup(rows,base):
    """G9b zählt dieselben Startstellungen. Keine Zeitmessung in den Fachdaten."""
    result={}
    for n in (3,4):
        subset=[r for r in rows if r["n"]==n]
        if len(subset)!=base[str(n)]["total"] or not subset:
            raise ValueError("Vergleich unvollständig")
        result[str(n)]=dict(total=len(subset),ask=sum(bool(r["cost"]) for r in subset),
            one=sum(r["cost"]==1 for r in subset),mean=mean(r["cost"] for r in subset),
            more=sum(r["cost"]>=2 for r in subset),
            saved=sum(r["saved"] for r in subset),improved=sum(r["saved"]>0 for r in subset),
            uncertain=sum(r["left"]>1 for r in subset),maximum=max(r["cost"] for r in subset))
    return result


def write_csv(path,rows):
    with path.open("x",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    return sha(path)


def run(source,count="auto",progress=None):
    """Nur der Elternprozess schreibt, immer in ein neues Verzeichnis."""
    count=workers(count)
    started=perf_counter()
    before=design(source)
    revision=digest()
    tasks=list(starting_points(source))
    if not tasks:
        raise ValueError("Keine passenden Versuche")
    folder=Path(mkdtemp(prefix="g9-cpu-",dir=source.parent))
    def save(name,obj):
        with (folder/name).open("x",encoding="utf-8") as f:
            f.write(encode(obj))
    save("plan.json",before)
    rows,extra=[],[]
    processes=Counter()
    for pid,block,follow in ordered(evaluate_batch,tasks,count):
        processes[pid]+=len(block)
        rows.extend(block)
        extra.extend(follow)
        if progress:
            progress(len(rows))
    if before!=design(source) or revision!=digest():
        raise ValueError("Messgrundlage geändert")
    stats=summarize(rows)
    summary=followup(extra,stats)
    save("bericht.json",dict(summary=stats,csv=write_csv(folder/"planung.csv",rows)))
    save("nachtest.json",dict(sha=revision,outcomes=summary,file=write_csv(folder/"nachtest.csv",extra)))
    elapsed=perf_counter()-started
    save("prozesse.json",dict(workers=count,active=len(processes),rows=len(rows),
          by_process=sorted(processes.values()),seconds=elapsed))
    return folder,elapsed,len(processes)


def verify_match(folder,reference):
    """Die Protokolle müssen identisch sein, nicht nur der gerundete Mittelwert."""
    for name in ("plan.json","planung.csv","bericht.json","nachtest.csv","nachtest.json"):
        if sha(folder/name)!=sha(reference/name):
            raise ValueError("Abweichende Reproduktion: "+name)
    return True
