"""G10 · Eine Frage hat einen Preis. Nur ein bezahlter Test gibt Feedback."""
from dataclasses import dataclass
from functools import lru_cache
import json
from random import Random
from statistics import mean

from .rule_probe import alternatives

PRICE=0.30
RATE=0.05
EXPLORE=0.10
PHASE=600
SEEDS=range(91000,91032)


@dataclass
class Learner:
    """Ein Wert je Signal. Der Lerner sieht weder Türregel noch Phase."""
    weights: list[float]

    def ask(self,signal,explore=False):
        return explore or self.weights[signal]>0

    def feedback(self,signal,was_open):
        # War sie offen, sparen wir einen Schaltvorgang. Der Test kostet immer.
        gain=float(was_open)-PRICE
        old=self.weights[signal]
        self.weights[signal]=old+RATE*(gain-old)


@lru_cache(maxsize=1)
def groups():
    keys=alternatives(4).keys
    training,exam=[],[]
    for i,sizes in enumerate(((2,3),(9,10))):
        tables=sorted(k for k in keys if k.bit_count() in sizes)
        Random(90091+i).shuffle(tables)
        cut=len(tables)//4
        training.append(tuple(tables[cut:]))
        exam.append(tuple(tables[:cut]))
    return tuple(training),tuple(exam)


@lru_cache(maxsize=1024)
def openings(table):
    return tuple(s for s in range(16) if table & (1<<s))


def world_index(signal,reversed_phase):
    # Nur die Simulation kennt den Wechsel. Blau=0, Orange=1.
    return signal if reversed_phase else 1-signal


def episode(rng,training,swapped):
    signal=rng.randrange(2)
    table=rng.choice(training[world_index(signal,swapped)])
    safe=rng.choice(openings(table))
    start=safe ^ (1<<rng.randrange(4))
    return signal,table,safe,start,rng.random()<EXPLORE


def act(learner,signal,explore,table,safe,start):
    """Erst festlegen, OB geprüft wird. Erst dann darf die Welt antworten."""
    ask=learner.ask(signal,explore)
    target=safe
    if ask:
        opened=bool(table & (1<<start))
        learner.feedback(signal,opened)
        if opened:
            target=start
    if not table & (1<<target) or (start ^ safe).bit_count()!=1:
        raise AssertionError("Tür zu oder ungültiger Fallback")
    return int(target!=start)+PRICE*ask,ask


def train(seed):
    """Zwei gepaarte Leben. Kein Prüffall ist eine Trainingsepisode."""
    rng=Random(seed)
    training,_=groups()
    local=Learner([0.,0.])
    blind=Learner([0.])
    snapshots=[]
    history=[]
    def snapshot(at):
        snapshots.append(dict(step=at,values=local.weights.copy(),blind=blind.weights.copy()))
    snapshot(0)
    for phase in (0,1):
        costs=[0.,0.]
        probes=[0,0]
        for i in range(1,PHASE+1):
            signal,table,safe,start,explore=episode(rng,training,phase)
            for index,(model,channel) in enumerate(((local,signal),(blind,0))):
                cost,asked=act(model,channel,explore,table,safe,start)
                costs[index]+=cost
                probes[index]+=int(asked)
            if i in (100,PHASE):
                snapshot(phase*PHASE+i)
        history.append(dict(cost=[x/PHASE for x in costs],asks=probes))
        # Nur die drei gelernten Zahlen überleben den Modellwechsel.
        packed=json.dumps([local.weights,blind.weights],allow_nan=False)
        local,blind=map(Learner,json.loads(packed))
    return dict(seed=seed,weights=snapshots,training=history)


def heldout():
    """Exakte Auswertung, nicht Training: Türe, offene Stellung und Bit gleichgewichtet."""
    _,exam=groups()
    result=[]
    for group in exam:
        per_door=[]
        for table in group:
            successes=sum(bool(table & (1<<(s ^ (1<<i)))) for s in openings(table) for i in range(4))
            per_door.append(successes/(4*len(openings(table))))
        result.append(mean(per_door))
    return result


def frozen(snapshot,swapped,probabilities):
    """Kein Feedback im Test. Nur die Auswertung hat die Testhäufigkeiten."""
    model=Learner(snapshot["values"])
    blind=Learner(snapshot["blind"])
    ask=[model.ask(0),model.ask(1)]
    def cost(choices):
        return mean(1+(PRICE-probabilities[world_index(i,swapped)])*choices[i] for i in (0,1))
    return dict(blue=ask[0],orange=ask[1],learned=cost(ask),blind=cost([blind.ask(0)]*2),
                always=cost([True,True]),never=cost([False,False]))


def summarize(records):
    if [r["seed"] for r in records]!=list(SEEDS):
        raise ValueError("Unvollständige oder ungeordnete Starts")
    train_set,test_set=groups()
    priors=heldout()
    curve=[]
    for slot,reverse in ((0,False),(1,False),(2,False),(2,True),(3,True),(4,True)):
        data=[frozen(r["weights"][slot],reverse,priors) for r in records]
        curve.append(dict(step=records[0]["weights"][slot]["step"],swapped=reverse,
            blue=sum(r["blue"] for r in data),orange=sum(r["orange"] for r in data),
            wins=sum(r["learned"]<min(r["always"],r["never"]) for r in data),
            **{k:mean(r[k] for r in data) for k in ("learned","blind","always","never")}))
    return dict(training_tables=list(map(len,train_set)),test_tables=list(map(len,test_set)),
        heldout_open=priors,curve=curve,seeds=len(records),
        training_cost=[[mean(r["training"][p]["cost"][i] for r in records) for i in (0,1)]
                       for p in (0,1)])
