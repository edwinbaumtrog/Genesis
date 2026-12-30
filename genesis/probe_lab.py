"""G8 · Offline-Gegenprobe. Neue Messungen, Wiederholung oder einzelner Lernlauf."""
from argparse import ArgumentParser
import json
from pathlib import Path
from random import Random

from .rule_core import space,opens
from .rule_probe import Investigator,alternatives
from .probe_study import design,data,verify,run,truth,LIMIT


def frames(n, answer, order, initial):
    """Erst denken und die Begründung protokollieren, dann genau eine Antwort lesen."""
    mind=Investigator(n,order)
    log=[]
    ratings=[]
    starts=[]
    def record(state,step):
        before=mind.predict(state)
        result=answer(state)
        mind.see(state,result)
        log.append(dict(x=state,actual=result,prediction=before,stage=step,
                        models=mind.count,primary=mind.old.count,rule=mind.rule,flag=mind.status))
    if initial:
        for state in initial:
            record(state,"given")
    else:
        while mind.status=="search" and not mind.expanded:
            record(mind.ask(),"fit")
    first=len(log)
    while mind.status=="tentative" and len(starts)<LIMIT:
        selected=mind.ask()
        ratings.append([dict(x=s,against=mind.dissent(s),chosen=s==selected)
                        for s in mind.order if s not in mind.records])
        starts.append(len(log))
        record(selected,"check")
    while mind.expanded and mind.status=="search":
        record(mind.ask(),"fix")
    return dict(n=n,events=log,first=first,choices=ratings,at=starts)


def live(n,key,seed):
    if key not in alternatives(n).keys:
        raise ValueError("Keine zulässige Tabellennummer")
    switches=space(n).switches
    order=list(switches)
    Random(seed).shuffle(order)
    simulated=truth(switches,key)
    view=frames(n,simulated.__getitem__,order,[])
    for mode in ("stop","random","challenge"):
        mind,score=run(n,order,simulated.__getitem__,mode)
        if mode=="challenge" and list(mind.records)!=[item["x"] for item in view["events"]]:
            raise AssertionError("Andere Frage im Protokoll als in Python")
    return view


def report(folder):
    result=verify(folder)
    first=("00","10","11")
    demo=frames(2,lambda s:s[0]!=s[1],space(2).switches,first)
    normal=frames(2,lambda s:s=="10",space(2).switches,first)
    advanced=live(4,70,4080980)
    if [q["x"] for q in advanced["events"]]!=["1110","0001","1001","0000","0101","0011","0110","0010"]:
        raise ValueError("Abweichende Prioritäten. Python 3.13.1 verwenden.")
    data_set=dict(demos=[demo,normal,advanced],figures=result["figures"])
    encoded=json.dumps(data_set,ensure_ascii=True,allow_nan=False,separators=(",",":"))
    template=Path(__file__).with_name("probe_lab.html").read_text(encoding="utf-8")
    if template.count("/*MODEL*/")!=1:
        raise ValueError("Vorlage unvollständig")
    return template.replace("/*MODEL*/",encoded.replace("<","\\u003c"))


def cli():
    p=ArgumentParser(description=__doc__)
    sub=p.add_subparsers(dest="action",required=True)
    sample=sub.add_parser("learn",help="Eine lokale Tür von vorne untersuchen")
    sample.add_argument("--switches",type=int,choices=(2,3,4),default=4)
    sample.add_argument("--seed",type=int,default=4080980)
    sample.add_argument("--table",type=int,help="Tür als Zahl, z. B. 70 bei 4 Schaltern")
    main=sub.add_parser("compare",help="Alle Regeln neu messen")
    main.add_argument("--root",type=Path, default=Path("runs"))
    for name in ("verify","report"):
        act=sub.add_parser(name)
        act.add_argument("folder",type=Path)
        if name=="report":
            act.add_argument("--out",type=Path,required=True)
    args=p.parse_args()
    if args.action=="learn":
        n=args.switches
        key=args.table if args.table is not None else Random(args.seed).choice(alternatives(n).keys)
        if key not in alternatives(n).keys:
            p.error("Diese Tür liegt außerhalb der Versuchsklasse.")
        session=live(n,key,args.seed)
        for i,event in enumerate(session["events"],1):
            title=dict(fit="Lernen",check="Gegenprobe",fix="Regel korrigieren")[event["stage"]]
            pred=event["prediction"]
            name=lambda b: "offen" if b else "zu"
            tip="Tipp: "+name(pred) if pred is not None else "noch kein Tipp"
            print(f"{i:2}  {title:18} {event['x']}  {tip:16}  Ist: {name(event['actual']):5} "
                  f"| {event['models']} Möglichkeiten")
        end=session["events"][-1]
        print("Regel:"," ODER ".join(end["rule"] or ["keine"]))
        print(dict(confirmed="Eindeutig im erweiterten Modell",tentative="Nur vorläufig",
                   conflict="Widerspruch",search="Noch nicht gelöst")[end["flag"]])
        return
    if args.action=="verify":
        verify(args.folder,replay=True)
        print("Messungen, Beispiele und Bericht stimmen mit der Neuberechnung überein.")
        return
    directory=data(args.root) if args.action=="compare" else args.folder
    out=directory/"labor.html" if args.action=="compare" else args.out
    html=report(directory)
    with out.open("x",encoding="utf-8",newline="\n") as f:
        f.write(html)
    print(out.resolve())


if __name__=="__main__":
    cli()
