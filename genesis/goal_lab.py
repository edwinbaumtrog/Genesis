"""Genesis 0.8 · Aufgaben im Terminal spielen oder Messungen offline nachvollziehen."""
import argparse
import csv
from dataclasses import asdict
import json
from pathlib import Path

from .goal_core import GOALS, Planner
from .goal_followup import TaskPlanner, check
from .goal_study import priority, space, truth, verify


def observations(code):
    if not code:
        return []
    history=[]
    for item in code.split(";"):
        s, reply=item.split(":")
        if reply not in ("0","1"):
            raise ValueError("Antwort muss 0 oder 1 sein")
        history.append((s,reply=="1"))
    return history


def story(start, history, table, order=None):
    """Erst entscheidet der Planer. Nur die simulierte Tür kennt die Antworten."""
    n=len(start)
    world=truth(space(n).switches,table)
    if any(world[x]!=r for x,r in history):
        raise ValueError("Beispiel widerspricht dem Vorwissen")
    routes={}
    for key in (*GOALS,"balanced"):
        cls=TaskPlanner if key=="short" else Planner
        goal="short" if key=="balanced" else key
        learner=cls(n,start,history,order)
        route=[]
        while True:
            d=learner.decide(goal)
            frame=asdict(d)
            route.append(frame)
            if d.kind=="act":
                if not world[d.end]:
                    raise ValueError("Geplante Stellung öffnet nicht")
                break
            if d.kind!="ask":
                raise ValueError("Beispiel nicht lösbar")
            result=world[d.question]
            frame["result"]=result
            learner.observe(d.question,result)
        routes[key]=route
    return dict(start=start,history=history,routes=routes)


def example(folder):
    # Bewusst gewählter Anschauungsfall; nicht der mittlere Verlauf.
    with (folder/"planung.csv").open("r",encoding="utf-8",newline="") as stream:
        r=next(r for r in csv.DictReader(stream)
               if (r["n"],r["seed"],r["table"],r["start"])==("4","4080740","10","0000"))
    item=story(r["start"], observations(r["history"]),int(r["table"]),priority(4,int(r["seed"])))
    with (folder/"nachtest.csv").open("r",encoding="utf-8",newline="") as stream:
        follow=next(row for row in csv.DictReader(stream)
                    if all(row[k]==r[k] for k in ("n","seed","table","start")))
    for mode,ref,col in (("pass",r,"pass_order"),("short",follow,"order"),
                         ("balanced",r,"short_order"),("explain",r,"explain_order")):
        route=item["routes"][mode]
        if ";".join(x["question"] for x in route[:-1])!=ref[col]:
            raise ValueError("Abweichende Fragenfolge")
        if route[-1]["end"]!=ref["end" if mode=="short" else col.replace("order","end")]:
            raise ValueError("Abweichender Plan")
    return item


def report(folder):
    main=verify(folder)["4"]
    extra=check(folder)["4"]
    # Beide Türen zeigen zu Beginn exakt dieselbe Beobachtung.
    sample=[story("00",[("10",True)],table) for table in (5,4)]
    results=main["strategies"]
    data=dict(stories=[*sample,example(folder)],total=main["total"],cases=main["cases"],
              uncertain=extra["uncertain"],better=extra["improved"],
              values=[[results["pass"]["mean"],results["pass"]["moves"]],
                      [results["short"]["mean"],results["short"]["moves"]],
                      [extra["mean"],results["short"]["moves"]],
                      [results["explain"]["mean"],results["explain"]["moves"]]])
    payload=json.dumps(data,ensure_ascii=True,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    template=Path(__file__).with_suffix(".html").read_text("utf-8")
    if template.count("/*MODEL*/")!=1:
        raise ValueError("Fehler in der Vorlage")
    return template.replace("/*MODEL*/",payload)


def play(start,known,goal):
    learner=TaskPlanner(len(start),start,observations(known))
    while True:
        d=learner.decide(goal)
        if d.kind=="conflict":
            print("Keine passende Türregel. Eingaben oder Annahmen überprüfen.")
            return
        if d.kind=="act":
            print(f"Ziel {d.end} · umlegen: {d.switches or 'nichts'} · passende Regeln: {d.left}")
            return
        answer=input(f"{d.left} Regeln möglich. Öffnet {d.question}? [1/0, q = Ende] ").strip()
        if answer=="q":
            return
        if answer not in ("1","0"):
            raise ValueError("Erwartet: 1, 0 oder q")
        learner.observe(d.question,answer=="1")


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    commands=parser.add_subparsers(dest="action",required=True)
    play_cmd=commands.add_parser("play")
    play_cmd.add_argument("--start",default="00")
    play_cmd.add_argument("--known",default="10:1")
    play_cmd.add_argument("--goal",choices=GOALS,default="short")
    run=commands.add_parser("compare")
    run.add_argument("--root",type=Path,default=Path("runs"))
    run.add_argument("--workers",default="auto",help="auto oder Zahl der CPU-Prozesse, 1 = seriell")
    run.add_argument("--reference",type=Path,help="Die fünf Ergebnisdateien mit einem alten G9-Lauf vergleichen")
    for name in ("verify","report"):
        cmd=commands.add_parser(name)
        cmd.add_argument("folder",type=Path)
        if name=="report":
            cmd.add_argument("--out",required=True,type=Path)
    args=parser.parse_args()
    try:
        if args.action=="play":
            play(args.start,args.known,args.goal)
        elif args.action=="compare":
            sources=list(args.root.glob("g8-probe-*"))
            if len(sources)!=1:
                parser.error("Genau ein G8-Lauf im Versuchsordner erforderlich.")
            from .goal_parallel import run as parallel_run, verify_match
            from .cpu_pool import workers
            count=workers(args.workers)
            print(f"G9 + G9b · {count} lokale Rechenprozesse",flush=True)
            def progress(total):
                if total%7680<192:
                    print(f"{total:,} Aufgaben berechnet".replace(",","."),flush=True)
            folder,elapsed,active=parallel_run(sources[0],count,progress)
            print(f"{active} aktive Rechenprozesse · {elapsed:.2f} Sekunden · {folder.resolve()}")
            if args.reference:
                verify_match(folder,args.reference)
                print("Alle fünf Ergebnisdateien stimmen bytegenau überein.")
            print(check(folder))
        elif args.action=="verify":
            print(check(args.folder,full=True))
        else:
            html=report(args.folder)
            with args.out.open("x",encoding="utf-8",newline="") as f:
                f.write(html)
            print(args.out.resolve())
    except (ValueError,OSError,EOFError) as err:
        parser.error(str(err))


if __name__=="__main__":
    main()
