"""G9b · Die alternative Auswahl als eigener Zweig. G9 bleibt unverändert."""
import csv
from dataclasses import replace
import hashlib
import json
from pathlib import Path
from statistics import mean

from .goal_core import Planner, moves, pursue
from .goal_study import truth,space,priority,encode,verify,sha


class TaskPlanner(Planner):
    def decide(self,goal="short"):
        decision=super().decide(goal)
        if goal!="short" or not decision.one_enough or decision.question in decision.one_enough:
            return decision
        state=decision.one_enough[0]
        yes,no=self.mind.counts(state)
        return replace(decision,question=state,yes=yes,no=no)


def digest():
    base=Path(__file__).parent
    return {f.name:sha(f) for f in (Path(__file__),base.parent/"VERSUCH-G9b.md")}


def changes(rows):
    for row in rows:
        n=int(row["n"])
        table=int(row["table"])
        code=int(row["seed"])
        start=row["start"]
        history=tuple((s,r=="1") for s,r in (x.split(":") for x in row["history"].split(";")))
        world=truth(space(n).switches,table)
        planner=TaskPlanner(n,start,history,priority(n,code))
        trace=[]
        end=pursue(planner,"short",world.__getitem__,trace)
        if (end.kind!="act" or not world[end.end] or
            len(moves(start,end.end))!=int(row["minimum"])):
            raise AssertionError("Ungültiger Plan")
        before=int(row["short_asks"])
        if len(trace)>before:
            raise AssertionError("Unerwartete Zusatzfrage")
        if row["single"] and len(trace)!=1:
            raise AssertionError("Ein-Schritt-Chance übersehen")
        yield dict(n=n,table=table,seed=code,start=start,end=end.end,cost=len(trace),
                   older=before,left=end.left,saved=before-len(trace),
                   order=";".join(x["x"] for x in trace),first=trace[0]["x"] if trace else "")


def compute(folder,replay=False):
    base=verify(folder,replay=replay)
    with (folder/"planung.csv").open("r",encoding="utf-8",newline="") as f:
        rows=list(changes(csv.DictReader(f)))
    result={}
    for n in (3,4):
        subset=[r for r in rows if r["n"]==n]
        if len(subset)!=base[str(n)]["total"]:
            raise ValueError("Vergleich unvollständig")
        result[str(n)]=dict(total=len(subset),ask=sum(bool(r["cost"]) for r in subset),
            one=sum(r["cost"]==1 for r in subset),mean=mean(r["cost"] for r in subset),
            more=sum(r["cost"]>=2 for r in subset),
            saved=sum(r["saved"] for r in subset),improved=sum(r["saved"]>0 for r in subset),
            uncertain=sum(r["left"]>1 for r in subset),maximum=max(r["cost"] for r in subset))
    return rows,dict(sha=digest(),outcomes=result)


def compare(folder):
    rows,result=compute(folder)
    with (folder/"nachtest.csv").open("x",encoding="utf-8",newline="") as stream:
        writer=csv.DictWriter(stream,fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)
    result["file"]=sha(folder/"nachtest.csv")
    with (folder/"nachtest.json").open("x",encoding="utf-8") as f:
        f.write(encode(result))
    return result


def check(folder,full=False):
    details=json.loads((folder/"nachtest.json").read_text("utf-8"))
    if details["sha"]!=digest() or sha(folder/"nachtest.csv")!=details["file"]:
        raise ValueError("Nachtest wurde verändert")
    if full:
        rows,values=compute(folder,replay=True)
        if values["outcomes"]!=details["outcomes"]:
            raise ValueError("Abweichende Nachanalyse")
        with (folder/"nachtest.csv").open("r",encoding="utf8",newline="") as f:
            if list(csv.DictReader(f))!=[{k:str(v) for k,v in r.items()} for r in rows]:
                raise ValueError("Abweichende Fragenfolgen")
    return details["outcomes"]
