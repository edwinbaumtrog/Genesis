"""G8 · Vergleich. Nur die Auswertung hat Zugriff auf die Zieltabellen."""
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import platform
from random import Random
from tempfile import mkdtemp

from .rule_core import opens,space
from .rule_probe import Investigator, METHODS, alternatives

SEED, REPETITIONS, LIMIT = 80700, 4, 2
SIZES = (2,3,4)


def design():
    folder = Path(__file__).parent
    core = [folder/p for p in ("rule_core.py","rule_probe.py","probe_study.py")]
    core.append(folder.parent/"VERSUCH-G8.md")
    return dict(seed=SEED, repeats=REPETITIONS, cap=LIMIT, sizes=list(SIZES),
        python=platform.python_version(), methods=list(METHODS),
        sources={p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in core})


def truth(states,mask):
    return {s:bool(mask & (1 << i)) for i,s in enumerate(states)}


def run(n, order, answer, method, trace=None):
    """Die Funktion answer wird genau einmal je tatsächlicher Frage aufgerufen."""
    mind=Investigator(n,order)
    asked=Counter()
    first=None
    alert=None
    while mind.status not in ("conflict","confirmed"):
        stage="revision" if mind.expanded else "check" if mind.rule else "fit"
        if stage=="check" and asked[stage]>=LIMIT:
            break
        state=mind.ask(method)
        if state is None:
            break
        before=mind.predict(state)
        row=dict(phase=stage,state=state,prediction=before,
                 alternatives=mind.count, simple=mind.old.count)
        if stage=="check":
            row["opposed"]=mind.dissent(state)
        outcome=answer(state)
        mind.see(state,outcome)
        asked[stage]+=1
        if mind.rule and first is None and not mind.expanded:
            first=mind.rule[0]
        if mind.expanded and not alert:
            alert=stage
        if trace is not None:
            trace.append(dict(**row,result=outcome,left=mind.count,base=mind.old.count,
                              rule=mind.rule,status=mind.status))
    return mind,dict(first=first,alert=alert,fit=asked["fit"],checks=asked["check"],
                     revision=asked["revision"],total=len(mind.records))


def compare_one(n, target, order, code):
    states=space(n).switches
    env=truth(states,target)
    rows=[]
    for method in METHODS:
        mind,event=run(n,order,env.__getitem__,method)
        if not mind.rule or mind.status=="conflict":
            raise AssertionError("Welt in der Klasse wurde nicht gelöst")
        # Erst nach dem Ende: Hier wird nichts mehr an den Lerner zurückgemeldet.
        mistakes=sum(mind.predict(s)!=env[s] for s in states)
        if mistakes and mind.status!="tentative":
            raise AssertionError("Fehler in bestätigter Lösung")
        if event["first"] is None:
            group="early"
        elif any(opens(event["first"],s)!=env[s] for s in states):
            group="wrong"
        else:
            group="correct"
        if group=="correct" and mistakes:
            raise AssertionError("Korrekte Erstregel verschlechtert")
        rows.append(dict(n=n,table=target,seed=code,method=method,group=group,**event,
                         outcome=mind.status,solution="|".join(mind.rule),errors=mistakes,
                         history=";".join(s+":"+str(int(v)) for s,v in mind.records.items())))
    if len({(r["first"], r["fit"], r["group"]) for r in rows})!=1:
        raise AssertionError("Nicht derselbe Ausgangspunkt")
    return rows


def trials(n):
    for key in alternatives(n).keys:
        for i in range(REPETITIONS):
            code=SEED+n*1000000+key*REPETITIONS+i
            order=list(space(n).switches)
            Random(code).shuffle(order)
            yield from compare_one(n,key,order,code)


def describe(rows):
    if not rows:
        raise ValueError("Keine Messzeilen")
    def mean(k):
        return sum(r[k] for r in rows)/len(rows)
    return dict(runs=len(rows),first=sum(r["checks"]==1 and r["alert"]=="check" for r in rows),
               caught=sum(r["alert"]=="check" for r in rows),
               repaired=sum(r["alert"]=="check" and r["errors"]==0 for r in rows),
               confirmed=sum(r["outcome"]=="confirmed" for r in rows),
               missed=sum(r["errors"]>0 for r in rows), fit=mean("fit"), checks=mean("checks"),
               extra=mean("revision"),all=mean("total"))


def summarize(rows, sizes=SIZES):
    result={}
    for n in sizes:
        cases=[r for r in rows if r["n"]==n]
        index={(r["seed"],r["method"]):r for r in cases}
        keys=[SEED+n*1000000+bits*REPETITIONS+i for bits in alternatives(n).keys
              for i in range(REPETITIONS)]
        expected={(seed,mode) for seed in keys for mode in METHODS}
        if set(index)!=expected or len(index)!=len(cases):
            raise ValueError("Doppelte oder fehlende Vergleichsläufe")
        groups={}
        for category in ("correct","wrong","early"):
            subset=[key for key in keys if index[key,"stop"]["group"]==category]
            if not subset:
                continue
            stats={m:describe([index[key,m] for key in subset]) for m in METHODS}
            if category=="wrong":
                pairs=Counter()
                for key in subset:
                    a,b=[index[key,v]["alert"]=="check" for v in ("challenge","random")]
                    pairs["both" if a and b else "active" if a else "random" if b else "neither"]+=1
                stats["paired"]={k:pairs[k] for k in ("active","random","both","neither")}
            groups[category]=stats
        result[str(n)]=dict(worlds=len(alternatives(n).keys),pairs=len(keys),groups=groups)
    return result


def episode(n, states, answer):
    """Die Eingangsbilder sind fest. Die Probe und alle Reparaturfragen wählt Genesis."""
    mind=Investigator(n)
    trace=[]
    def record(state,phase):
        pred=mind.predict(state)
        votes=[dict(state=s,against=mind.dissent(s)) for s in mind.order
               if s not in mind.records] if phase=="check" else []
        bit=answer(state)
        mind.see(state,bit)
        trace.append(dict(phase=phase,state=state,actual=bit,prediction=pred,rank=votes,
                          basic=mind.old.count,left=mind.count,
                          rule=list(mind.rule) if mind.rule else None,status=mind.status))
    for s in states:
        record(s,"given")
    for _ in range(LIMIT):
        if mind.expanded or mind.status!="tentative":
            break
        record(mind.ask(),"check")
    while mind.expanded and mind.status=="search":
        record(mind.ask(),"revision")
    return trace


def examples():
    # Für diese Fälle sind es immer dieselben ersten drei Beobachtungen aus G7c.
    first=("00","10","11")
    demo=episode(2,first,lambda s:s[0]!=s[1])
    control=episode(2,first,lambda s:s=="10")
    parity=Investigator(3)
    for s in space(3).switches:
        parity.see(s,s.count("1")%2==1)
    if parity.status!="conflict":
        raise AssertionError("Außerhalb der vorgegebenen Klasse")
    return dict(demo=demo,control=control,parity=parity.status)


def write_json(path,value):
    with path.open("x", encoding="utf-8") as file:
        json.dump(value,file,indent=2,ensure_ascii=False,allow_nan=False)


def data(root):
    root.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix="g8-probe-",dir=root))
    info=design()
    write_json(folder/"plan.json",info)
    rows=[]
    for n in SIZES:
        print(n,"Schalter",flush=True)
        rows.extend(trials(n))
    if design()!=info:
        raise ValueError("Quellen während des Versuchs geändert")
    with (folder/"messungen.csv").open("x",newline="",encoding="utf-8") as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    write_json(folder/"befund.json",dict(figures=summarize(rows),cases=examples()))
    return folder


def verify(folder, replay=False):
    meta=json.loads((folder/"plan.json").read_text(encoding="utf-8"))
    if meta!=design():
        raise ValueError("Anderer Programmstand oder andere Python-Version")
    nums={"n","table","seed","fit","checks","revision","total","errors"}
    with (folder/"messungen.csv").open(encoding="utf-8",newline="") as f:
        rows=[{k:int(v) if k in nums else v or None for k,v in row.items()} for row in csv.DictReader(f)]
    result=dict(figures=summarize(rows),cases=examples())
    if result!=json.loads((folder/"befund.json").read_text(encoding="utf-8")):
        raise ValueError("Abweichende Auswertung")
    if replay and rows!=[r for n in SIZES for r in trials(n)]:
        raise ValueError("Abweichende Einzelversuche")
    return result
