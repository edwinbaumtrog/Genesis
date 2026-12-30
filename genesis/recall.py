"""G11 · Die Tür antwortet. Sie verrät nicht, welche Welt gerade gilt."""
from dataclasses import dataclass
from random import Random
from statistics import mean

from .question_learning import (Learner, PHASE, PRICE, SEEDS, groups, episode, act,
                                train, heldout, EXPLORE, openings)

SAVE_AT=500
PENALTY=.05
LIMIT=1.5
METHODS=("plain","archive","reset","flip")
ALL=METHODS+("cold",)
WORLDS=("return","stay","new")
POINTS=(0,10,25,50,100,200,600)
WINDOW=50


@dataclass
class Memory:
    """Der Detektor bekommt nur bezahlte Antworten, niemals die Phasenbezeichnung."""
    mode: str
    live: Learner
    saved: tuple[float,float] | None=None
    evidence: float=0.
    used: bool=False

    def remember(self):
        if self.mode not in ("plain","cold"):
            if self.saved is not None:
                raise ValueError("Keine zweite Kopie zugelassen")
            self.saved=tuple(self.live.weights)

    def ask(self,signal,explore=False):
        return self.live.ask(signal,explore)

    def feedback(self,signal,was_open):
        if self.saved is not None and not self.used:
            gain=float(was_open)-PRICE
            now=(gain-self.live.weights[signal])**2
            old=(gain-self.saved[signal])**2
            self.evidence=max(0.,self.evidence+now-old-PENALTY)
        self.live.feedback(signal,was_open)
        if self.saved is None or self.used or self.evidence<LIMIT:
            return
        self.used=True
        if self.mode=="archive":
            self.live=Learner(list(self.saved))
        elif self.mode=="reset":
            self.live=Learner([0.,0.])
        elif self.mode=="flip":
            self.live=Learner(self.live.weights[::-1])
        else:
            raise ValueError("Kein bekanntes Verfahren")

    def state(self):
        return dict(values=self.live.weights.copy(),saved=self.saved,
                    evidence=self.evidence,used=self.used)

    @classmethod
    def load(cls,method,data):
        saved=data["saved"]
        if method not in METHODS or len(data["values"])!=2:
            raise ValueError("Fehler im Lernstand")
        if (method=="plain")!=(saved is None) or (saved is not None and len(saved)!=2):
            raise ValueError("Fehler im Archiv")
        return cls(method,Learner(data["values"].copy()),tuple(saved) if saved is not None else None,
                   data["evidence"],data["used"])


def interact(agent,scene):
    # Die Welt nennt den Erkundungsimpuls zuletzt, die Aktion erwartet ihn zuerst.
    signal,table,safe,start,explore=scene
    return act(agent,signal,explore,table,safe,start)


def prepare(seed):
    """Erster Abschnitt. Die Ablage geschieht 100 Erlebnisse vor dem Wechsel."""
    rng=Random(seed)
    models={k:Memory(k,Learner([0.,0.])) for k in METHODS}
    training,_=groups()
    for i in range(1,PHASE+1):
        scene=episode(rng,training,False)
        for agent in models.values():
            interact(agent,scene)
            if i==SAVE_AT:
                agent.remember()
    return dict(seed=seed,models={k:v.state() for k,v in models.items()},rng=rng.getstate())


def reverse(record):
    """Welt B, ab dem gespeicherten Stand. Der Zufallszustand gehört nur der Welt."""
    rng=Random()
    ver,stream,last=record["rng"]
    rng.setstate((ver,tuple(stream),last))
    models={k:Memory.load(k,record["models"][k]) for k in METHODS}
    training,_=groups()
    for _ in range(PHASE):
        scene=episode(rng,training,True)
        for agent in models.values():
            interact(agent,scene)
    reference=train(record["seed"])["weights"]
    if (reference[2]["values"]!=record["models"]["plain"]["values"] or
            reference[-1]["values"]!=models["plain"].live.weights):
        raise AssertionError("Die Kontrollgruppe weicht von 0.9 ab")
    return dict(seed=record["seed"],models={k:v.state() for k,v in models.items()})


def branch_episode(rng,training,world):
    # Die Welt kennt die Regel. Die Agenten erhalten nur das Signal und ggf. Feedback.
    channel=rng.randrange(2)
    category={"return":1-channel,"stay":channel,"new":1}[world]
    key=rng.choice(training[category])
    safe=rng.choice(openings(key))
    return channel,key,safe,safe^(1<<rng.randrange(4)),rng.random()<EXPLORE


def exam(values,target):
    """Reine Auslese, nie ein Update. Ziel ist nur dem Prüfer bekannt."""
    model=Learner(values)
    asks=[model.ask(0),model.ask(1)]
    costs=mean(1+(PRICE-p)*ask for p,ask in zip(target,asks,strict=True))
    return dict(values=values.copy(),asks=asks,cost=costs)


def continue_world(state,world):
    """Ab demselben B-Zustand, ohne Reset der bisherigen Evidenz."""
    seed=state["seed"]
    rng=Random(100000+seed)
    training,_=groups()
    low,high=heldout()
    target={"return":[high,low],"stay":[low,high],"new":[high,high]}[world]
    ideal=[p>PRICE for p in target]
    models={k:Memory.load(k,state["models"][k]) for k in METHODS}
    models["cold"]=Memory("cold",Learner([0.,0.]))
    row={k:dict(trigger=None,stable=None,correct_run=0,probes=0,curve=[]) for k in models}

    def measure(i):
        for k,m in models.items():
            r=row[k]
            choices=[m.ask(0),m.ask(1)]
            r["correct_run"]=r["correct_run"]+1 if choices==ideal else 0
            if r["correct_run"]==WINDOW and r["stable"] is None:
                r["stable"]=i+1-WINDOW
            if i in POINTS:
                r["curve"].append(dict(step=i,**exam(m.live.weights,target)))

    measure(0)
    # Ganzzahlige Zehntelpunkte vermeiden Rundungsfehler bei Kostengleichheit.
    totals=dict.fromkeys(ALL,0)
    for i in range(1,PHASE+1):
        scene=branch_episode(rng,training,world)
        for key,agent in models.items():
            r=row[key]
            already=agent.used
            cost,paid=interact(agent,scene)
            if agent.used and not already:
                r["trigger"]=i
            r["probes"]+=int(paid)
            totals[key]+=round(10*cost)
            if i==100:
                r["early"]=totals[key]/1000
        measure(i)
    for k in ALL:
        row[k]["total"]=totals[k]/(10*PHASE)
        del row[k]["correct_run"]
    if len({row[k]["trigger"] for k in ("archive","reset","flip")})!=1:
        raise AssertionError("Kontrollen verwenden abweichende Abrufzeitpunkte")
    return dict(seed=seed,world=world,methods=row)


def summarize(before,after,tests):
    if any([r["seed"] for r in rows]!=list(SEEDS) for rows in (before,after)):
        raise ValueError("Abweichende Starts")
    if [(r["seed"],r["world"]) for r in tests]!=[(s,w) for s in SEEDS for w in WORLDS]:
        raise ValueError("Nicht alle Zweige paarweise geprüft")
    a,b=heldout()
    def checks(pairs):
        return dict(useful=sum(x["asks"]==[True,False] for x in pairs),
                    mean=mean(x["cost"] for x in pairs))
    saved=checks([exam(r["models"]["archive"]["saved"],[b,a]) for r in after])
    plain=checks([exam(r["models"]["plain"]["values"],[b,a]) for r in after])
    early=sum(r["models"]["archive"]["used"] for r in after)
    result=dict(n=len(before),early_triggers=early,copy=saved,plain=plain,worlds={})
    for world in WORLDS:
        block=[r["methods"] for r in tests if r["world"]==world]
        summaries={}
        for key in ALL:
            subset=[r[key] for r in block]
            diffs=[round(r[key]["early"]-r["archive"]["early"],4) for r in block]
            summaries[key]=dict(early=mean(r["early"] for r in subset),
                total=mean(r["total"] for r in subset),saving=mean(diffs),
                wins=sum(d>0 for d in diffs),ties=diffs.count(0),
                losses=sum(d<0 for d in diffs),stable=sum(r["stable"] is not None for r in subset),
                mean_probes=mean(r["probes"] for r in subset),curve=[])
            for j,at in enumerate(POINTS):
                probes=[r["curve"][j] for r in subset]
                summaries[key]["curve"].append(dict(step=at,cost=mean(r["cost"] for r in probes),
                    blue=sum(r["asks"][0] for r in probes),orange=sum(r["asks"][1] for r in probes)))
        times=[r["archive"]["trigger"] for r in block]
        result["worlds"][world]=dict(methods=summaries,triggers=times,
            fired=sum(t is not None for t in times),by100=sum(t is not None and t<=100 for t in times))
    ref=result["worlds"]["return"]["methods"]
    result["advantage"]=all(ref[k]["saving"]>0 for k in ("plain","reset"))
    return result
