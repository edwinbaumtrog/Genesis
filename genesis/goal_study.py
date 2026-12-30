"""G9 · Gleiche Tür, gleiche Vorgeschichte, unterschiedlicher Auftrag."""
import csv
import hashlib
import json
from pathlib import Path
from random import Random
from tempfile import mkdtemp

from .rule_core import space
from .probe_study import truth, verify as verify_g8, LIMIT, SIZES
from .goal_core import GOALS, Planner, moves, pursue

EXPERIMENTS=("guess",)+GOALS


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def design(source):
    base=Path(__file__).parent
    files=[base/f for f in ("goal_core.py","goal_study.py")]+[base.parent/"VERSUCH-G9.md"]
    raw=[source/"plan.json",source/"messungen.csv",source/"befund.json"]
    return dict(g8=source.name,inputs={p.name:sha(p) for p in raw},
                files={p.name:sha(p) for p in files},methods=list(EXPERIMENTS))


def starting_points(source):
    verify_g8(source)
    with (source/"messungen.csv").open("r",encoding="utf-8",newline="") as stream:
        for record in csv.DictReader(stream):
            if (record["method"]!="challenge" or record["outcome"]!="tentative"
                    or int(record["checks"])!=LIMIT or record["alert"]):
                continue
            history=[]
            for item in record["history"].split(";"):
                x, result=item.split(":")
                if result not in ("1","0"):
                    raise ValueError("Keine Ja/Nein-Antwort")
                history.append((x,result=="1"))
            yield int(record["n"]),int(record["table"]),int(record["seed"]),tuple(history)


def priority(n,seed):
    order=list(space(n).switches)
    Random(seed).shuffle(order)
    return order


def solve(n,start,history,order,goal,answer,trace=None):
    agent=Planner(n,start,history,order)
    if goal=="guess":
        return agent.first_guess(), agent.mind.count
    result=pursue(agent,goal,answer,trace)
    if result.kind!="act":
        raise RuntimeError("Handlungsziel ungelöst. Keine Freigabe erfinden.")
    return result.end,result.left


def score(n,key,seed,history,start,world,order):
    """Erst die Pläne abgeben, dann mit der verborgenen Welt auswerten."""
    estimates={}
    for task in EXPERIMENTS:
        trace=[]
        end,left=solve(n,start,history,order,task,world.__getitem__,trace)
        if end is None:
            raise ValueError("Startpunkt ohne einfache Regel")
        estimates[task]=(end,left,trace)
    # Keine der folgenden Informationen wird zum weiteren Lernen benutzt.
    lower_bound=min(sum(x!=y for x,y in zip(start,s)) for s,v in world.items() if v)
    mind=Planner(n,start,history,order)
    if mind.mind.status!="tentative" or mind.mind.predict(start) is None:
        raise AssertionError("Kein offener Fall aus G8")
    initial=mind.decide("short")
    row=dict(n=n,table=key,seed=seed,start=start,known=len(history),rules=mind.mind.count,
             history=";".join(s+":"+str(int(v)) for s,v in history),minimum=lower_bound,
             single=";".join(initial.one_enough),first=initial.question or "")
    paths={}
    for task,(end,left,trace) in estimates.items():
        questions=[q["x"] for q in trace]
        if len(set(questions))!=len(trace) or set(questions)&set(mind.mind.records):
            raise AssertionError("Doppelter Versuch")
        paths[task]=questions
        changes=len(moves(start,end))
        success=world[end]
        optimal=success and changes==lower_bound
        if task!="guess" and not success:
            raise AssertionError("Falsche Öffnungszusage")
        if task in ("short","explain") and not optimal:
            raise AssertionError("Unnötige Schaltbewegung im gesicherten kürzesten Plan")
        if task=="explain" and left!=1:
            raise AssertionError("Vollregel nicht eindeutig")
        for field,val in (("end",end),("moves",changes),("asks",len(trace)),("left",left),
                          ("success",int(success)),("best",int(optimal)),
                          ("cost",len(trace)+changes),("order",";".join(questions))):
            row[task+"_"+field]=val
    for goal in GOALS[:2]:
        if paths[goal]!=paths["explain"][:len(paths[goal])]:
            raise AssertionError("Keine gemeinsame Abfragereihenfolge")
    if len(paths["pass"])>len(paths["short"]):
        raise AssertionError("Öffnen schwieriger als kürzestes Öffnen")
    return row


def generate(source):
    for n,key,seed,history in starting_points(source):
        states=space(n).switches
        order=priority(n,seed)
        world=truth(states,key)
        if any(world[x]!=v for x,v in history):
            raise ValueError("Ungültiges früheres Erlebnis")
        for s in states:
            yield score(n,key,seed,history,s,world,order)


def describe(items):
    if not items:
        return dict(total=0)
    count=len(items)
    def avg(field):
        return sum(r[field] for r in items)/count
    stats={}
    for key in EXPERIMENTS:
        stats[key]=dict(mean=avg(key+"_asks"),moves=avg(key+"_moves"),cost=avg(key+"_cost"),
            failed=sum(1-r[key+"_success"] for r in items),
            detours=sum(r[key+"_success"]-r[key+"_best"] for r in items),
            shortest=sum(r[key+"_best"] for r in items),
            uncertain=sum(r[key+"_left"]>1 for r in items),
            max_questions=max(r[key+"_asks"] for r in items))
    extra=[r for r in items if r["short_asks"]]
    return dict(total=count, cases=len({r["seed"] for r in items}), worlds=len({r["table"] for r in items}),
        previous=avg("known"),zero=count-len(extra),one=sum(r["short_asks"]==1 for r in extra),
        several=sum(r["short_asks"]>1 for r in extra),
        difference=sum(not r["pass_asks"] and r["short_asks"]>0 for r in items),
        no_single=sum(not r["single"] for r in extra),can_single=sum(bool(r["single"]) for r in extra),
        overlooked=sum(bool(r["single"]) and r["first"] not in r["single"].split(";") for r in extra),
        gain=sum(r["short_asks"]<r["explain_asks"] for r in items),
        greater_cost=sum(r["short_cost"]>r["pass_cost"] for r in items),
        saved=sum(r["explain_asks"]-r["short_asks"] for r in items),strategies=stats)


def summarize(rows):
    if len(rows)!=len({(r["n"],r["seed"],r["start"]) for r in rows}):
        raise ValueError("Doppelte Starts")
    return {str(n):describe([r for r in rows if r["n"]==n]) for n in SIZES}


def encode(obj):
    return json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False)+"\n"


def study(source,root):
    root.mkdir(exist_ok=True,parents=True)
    folder=Path(mkdtemp(prefix="g9-ziel-",dir=root))
    info=design(source)
    (folder/"plan.json").write_text(encode(info),encoding="utf8")
    print(folder.resolve(),flush=True)
    rows=list(generate(source))
    if info!=design(source):
        raise RuntimeError("Messgrundlage geändert")
    with (folder/"planung.csv").open("x",encoding="utf8",newline="") as f:
        writer=csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    stats=dict(summary=summarize(rows),csv=sha(folder/"planung.csv"))
    (folder/"bericht.json").write_text(encode(stats),encoding="utf8")
    return folder


def verify(folder,replay=False):
    meta=json.loads((folder/"plan.json").read_text("utf8"))
    src=folder.parent/meta["g8"]
    if not src.is_dir() or src.resolve().parent!=folder.parent.resolve() or meta!=design(src):
        raise ValueError("Quellen/Projektstand passen nicht zum Versuch")
    stats=json.loads((folder/"bericht.json").read_text("utf8"))
    file=folder/"planung.csv"
    if stats["csv"]!=sha(file):
        raise ValueError("Veränderte Tabelle")
    strings=("start","history","single","first")
    def parse(k,v):
        return v if k in strings or k.endswith(("_order","_end")) else int(v)
    with file.open("r",encoding="utf8",newline="") as f:
        rows=[{k:parse(k,v) for k,v in row.items()} for row in csv.DictReader(f)]
    if summarize(rows)!=stats["summary"]:
        raise ValueError("Rohdaten und Auswertung weichen ab")
    if replay and (verify_g8(src,replay=True) is None or rows!=list(generate(src))):
        raise ValueError("Abweichende Reproduktion")
    return stats["summary"]
