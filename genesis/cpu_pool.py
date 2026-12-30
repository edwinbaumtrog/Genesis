"""CPU-Versuche: unabhängige Aufgaben bündeln, Ergebnisse in Eingabereihenfolge liefern."""
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from itertools import islice
from multiprocessing import get_context
import os


def available():
    # Seit Python 3.13 kann die Zahl für diesen Prozess kleiner als im System sein.
    return getattr(os, "process_cpu_count", os.cpu_count)() or 1


def workers(value="auto"):
    # Auf dem Desktop nicht automatisch alle logischen Prozessoren belegen.
    limit=min(16,available())
    if value=="auto":
        return max(1,min(8,limit-1))
    if type(value) is str and value.isdecimal():
        value=int(value)
    if type(value) is not int or not 1<=value<=limit:
        raise ValueError(f"--workers: auto oder 1 bis {limit} Prozesse")
    return value


def chunks(tasks,size):
    it=iter(tasks)
    while batch:=tuple(islice(it,size)):
        yield batch


def ordered(function,tasks,count,size=12):
    """Feste Reihenfolge, begrenzte Warteschlange. Kein Pool im seriellen Modus."""
    count=workers(count)
    if not 1<=size<=256:
        raise ValueError("Blockgröße außerhalb 1 bis 256")
    batches=chunks(tasks,size)
    if count==1:
        for batch in batches:
            yield function(batch)
        return
    # 'spawn' funktioniert auch auf Windows. Keine offenen Dateien vererben.
    pool=ProcessPoolExecutor(max_workers=count,mp_context=get_context("spawn"))
    queue=deque()
    try:
        # Maximal zwei Blöcke je Prozess vorbereiten, nicht den ganzen Versuch.
        for batch in islice(batches,2*count):
            queue.append(pool.submit(function,batch))
        while queue:
            answer=queue.popleft().result()
            batch=next(batches,None)
            if batch:
                queue.append(pool.submit(function,batch))
            yield answer
    finally:
        pool.shutdown(wait=True,cancel_futures=True)
