"""Offline-Bericht aus den Lernständen. Kein Nachtrainieren in der Ansicht."""
import json
from pathlib import Path
from .recall_study import A_FILE, B_FILE, RUN_FILE, SUMMARY, design, read
from .recall import WORLDS, summarize


def page(folder):
    if read(folder,"plan.json")!=design():
        raise ValueError("Versuch passt nicht zum Programmstand.")
    a,b,trials=[read(folder,p) for p in (A_FILE,B_FILE,RUN_FILE)]
    result=summarize(a,b,trials)
    if result!=read(folder,SUMMARY):
        raise ValueError("Auswertung und Einzelversuche weichen ab.")
    paths=[]
    for i,record in enumerate(b):
        saved=record["models"]["archive"]
        paths.append(dict(seed=record["seed"],saved=saved["saved"],live=saved["values"],
                 early=saved["used"],cases={}))
        for j,key in enumerate(WORLDS):
            paired=trials[i*len(WORLDS)+j]["methods"]
            paths[-1]["cases"][key]=dict(archive=paired["archive"]["curve"],
                    plain=paired["plain"]["curve"],at=paired["archive"]["trigger"])
    data=dict(summary=result,paths=paths)
    payload=json.dumps(data,ensure_ascii=True,allow_nan=False,separators=(",",":")).replace("<","\\u003c")
    html=Path(__file__).with_suffix(".html").read_text("utf-8")
    if html.count("/*MODEL*/")!=1:
        raise ValueError("Unvollständige Vorlage")
    return html.replace("/*MODEL*/",payload)
