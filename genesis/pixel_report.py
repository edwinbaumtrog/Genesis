"""Selbständiges Labor: aus den tatsächlichen Gewichten, ohne externen Server."""
from pathlib import Path
import json
from .pixel_exam import scores
from .pixel_life import Life
from .pixel_study import audit, read_rows
from .pixel_world import PERIOD
from .pixel_net import Predictor

LABELS = dict(repeat="Nur neue Beispiele", replay="Mit Wiederholung",
              wide="Breiteres Netz", both="Breiter + Wiederholung",
              blind="Ohne Motorbefehle")


def render(data):
    src = Path(__file__).parent
    template = (src/"pixel_lab.html").read_text(encoding="utf-8")
    engine = (src/"pixel_lab.js").read_text(encoding="utf-8")
    if template.count("/*TRAINED*/")!=1 or template.count("/*NET*/")!=1:
        raise ValueError("Unvollständige Vorlage")
    raw = json.dumps(data,ensure_ascii=True,separators=(",",":"),allow_nan=False)
    return template.replace("/*TRAINED*/",raw.replace("<","\\u003c")).replace("/*NET*/",engine)


def model(life,name):
    return dict(name=name,weights=life.net.weights(),mode=life.mode,tick=life.tick,
                score=scores(life.net,blind=life.mode=="blind"),count=life.net.count)


def session_html(life,result):
    now = model(life,"Mein Lernstand")
    if now["score"] != result:
        raise RuntimeError("Messung nicht reproduzierbar")
    return render(dict(seed=life.seed,models=[now],recent=life.recent,
                       hits=life.hits,updates=life.net.updates,stored=len(life.archive),
                       mode=LABELS[life.mode],study=None,baseline=None))


def study_html(folder):
    """Prüfe die erste Initialisierung nochmals, statt einen besonders guten Lauf auszuwählen."""
    from .pixel_exam import exam
    config,stats = audit(folder)
    seed = config["seed"]
    rows = read_rows(folder/"test.csv")
    def verify(life):
        row = next(r for r in rows if r["seed"]==seed and r["mode"]==life.mode
                   and r["step"]==life.tick)
        net = Predictor.restore(life.net.weights(),weights_only=True)
        for k,v in scores(net,blind=life.mode=="blind").items():
            if row[k]!=v:
                raise RuntimeError("Das Beispiel passt nicht zu seinen Rohdaten")
    training = Life(seed)
    verify(training)
    demo = [model(training,"Vor Training")]
    for _ in range(PERIOD):
        training.step(False)
    verify(training)
    demo.append(model(training,"Nach Blau"))
    end = []
    for mode in ("repeat","replay","wide","both","blind"):
        if mode=="blind":
            run = Life(seed,mode)
        else:
            run = Life.restore(dict(training.state(),mode=mode))
        while run.tick<2*PERIOD:
            run.step()
        verify(run)
        if mode=="replay":
            end=run.recent
        demo.append(model(run,LABELS[mode]))
    base = exam(training.net,1)
    return render(dict(seed=seed,models=demo,recent=end,study=stats,trials=config["trials"],
                       baseline=dict(copy=base["copy"],inertia=base["inertia"])))


def export_lab(folder):
    from .pixel_session import atomic
    atomic(folder/"labor.html",study_html(folder))
    return folder/"labor.html"
