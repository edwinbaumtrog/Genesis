"""G6-Sitzung: Training nur nach lokalem Start; sichere Schnappschüsse, keine Server."""
from contextlib import contextmanager
import hashlib
import json
import os
from pathlib import Path
import signal
import sys
from tempfile import NamedTemporaryFile
import time

from .pixel_exam import scores
from .pixel_life import Life
from .pixel_net import Predictor
from .pixel_study import origin
from .session import save_snapshot


def atomic(path, content):
    with NamedTemporaryFile(mode="w", encoding="utf-8", dir=path.parent,
                            suffix=".tmp", delete=False) as handle:
        temp = Path(handle.name)
        handle.write(content)
        handle.flush()
        os.fsync(handle.fileno())
    try:
        os.replace(temp,path)
    finally:
        temp.unlink(missing_ok=True)


@contextmanager
def single_writer(folder):
    """Pro Lernstand nur ein Trainer. Das Betriebssystem gibt die Sperre bei Absturz frei."""
    folder.mkdir(parents=True,exist_ok=True)
    with (folder/"welt.lock").open("a+b") as lock:
        lock.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(lock.fileno(),msvcrt.LK_NBLCK,1)
        else:
            import fcntl
            fcntl.flock(lock.fileno(),fcntl.LOCK_EX | fcntl.LOCK_NB)
        try:
            yield
        finally:
            lock.seek(0)
            if os.name=="nt":
                msvcrt.locking(lock.fileno(),msvcrt.LK_UNLCK,1)
            else:
                fcntl.flock(lock.fileno(),fcntl.LOCK_UN)


def stable_json(data):
    return json.dumps(data,separators=(",",":"),ensure_ascii=True,allow_nan=False,sort_keys=True)


class Snapshot:
    def __init__(self,life):
        self.blocks = life.tick
        self.life = life

    def state(self):
        state = self.life.state()
        meta = dict(snapshot=state, sources=origin(), python=sys.version.split()[0])
        return dict(**meta, checksum=hashlib.sha256(stable_json(meta).encode()).hexdigest())


def unpack(file, seed, mode):
    data = json.loads(file.read_text(encoding="utf-8"))
    digest = data.pop("checksum")
    if hashlib.sha256(stable_json(data).encode()).hexdigest()!=digest:
        raise ValueError(f"Unvollständiger Stand: {file.name}")
    if data["sources"] != origin():
        raise ValueError("Methodik geändert: bitte eigenen --root wählen.")
    life = Life.restore(data["snapshot"])
    if (life.seed,life.mode)!=(seed,mode) or (file.name!="aktuell.json" and
            file.name!=f"stand-{life.tick:012d}.json"):
        raise ValueError("Kennung des Lernstands stimmt nicht.")
    return life


def latest(folder, seed, mode):
    candidates = sorted(folder.glob("stand-????????????.json"))
    saved = unpack(candidates[-1],seed,mode) if candidates else Life(seed,mode)
    rolling = folder/"aktuell.json"
    if rolling.is_file():
        temp = unpack(rolling,seed,mode)
        if temp.tick>saved.tick:
            return temp
    return saved


def check_net(life):
    """Zum Test reichen die Gewichte, ohne Adam, Aktionslog, Welt oder Replay."""
    before = scores(life.net,blind=life.mode=="blind")
    net = Predictor.restore(life.net.weights(),weights_only=True)
    if scores(net,blind=life.mode=="blind")!=before:
        raise RuntimeError("Gewichtsprüfung fehlgeschlagen")
    return before


def store_progress(folder,life,rolling=False):
    from .pixel_report import session_html
    snap = Snapshot(life)
    if rolling:
        file = folder/"aktuell.json"
        atomic(file,stable_json(snap.state()))
    else:
        file = save_snapshot(folder,snap)
    loaded = unpack(file,life.seed,life.mode)
    if stable_json(loaded.state()) != stable_json(life.state()):
        raise RuntimeError("Zustand nicht reproduzierbar")
    result = check_net(loaded)
    atomic(folder/"gewichte.json",stable_json(loaded.net.weights()))
    atomic(folder/"labor.html", session_html(loaded,result))
    return file


def progress(life):
    print(f"Schritt {life.tick:>8} | Gewichte {life.net.count} | Updates {life.net.updates} | "
          f"Treffer vor Lernen seit Beginn {life.hits/max(1,life.tick):.1%}",flush=True)


def run(root, seed, mode, steps=600, continuous=False):
    if not continuous and (type(steps) is not int or not 1<=steps<=100000):
        raise ValueError("1 bis 100.000 Schritte pro Aufruf")
    folder=root/f"welt-{mode}-{seed}"
    stopped=False
    def request_stop(*_):
        nonlocal stopped
        stopped=True

    with single_writer(folder):
        life = latest(folder,seed,mode)
        start = life.tick
        print("Genesis 0.5 | Kamera |",mode,"| Fortsetzung ab Schritt",start+1,flush=True)
        if continuous:
            print("Lokal, ca. 12 Schritte/s. Beenden mit Strg+C. Sicherung alle 240 Schritte.",flush=True)
        prior = signal.signal(signal.SIGINT,request_stop)
        try:
            while not stopped and (continuous or life.tick<start+steps):
                life.step()
                if continuous:
                    if life.tick%24==0:
                        progress(life)
                    if life.tick%240==0:
                        store_progress(folder,life,rolling=True)
                    time.sleep(1/12)
                elif life.tick%600==0:
                    progress(life)
            if life.tick>start:
                store_progress(folder,life,rolling=continuous)
        finally:
            signal.signal(signal.SIGINT,prior)
        print(f"Marke {life.tick}, Labor: {(folder/'labor.html').resolve()}")
    return folder
