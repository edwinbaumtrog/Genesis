"""Lokale Fragenauswahl über drei Türen. Pro Schritt genau eine Beobachtung."""
from dataclasses import dataclass
from fractions import Fraction
import hashlib
import json
from pathlib import Path
from random import Random

from .rule_core import Learner, Question, space
from .rule_tasks import Door
from .pixel_session import single_writer, atomic

TOPICS = (("Atelier", 2), ("Archiv", 4), ("Werkstatt", 6))
LIMIT = 64
FORMAT = "Genesis-G7-1"


@dataclass(frozen=True)
class Request:
    topic: str
    question: Question

    @property
    def score(self):
        # Bei gleichen Abfragekosten ist eine Trennung nahe 1/2 am ergiebigsten.
        q = self.question
        return Fraction(q.balance, q.yes + q.no)


def propose(minds):
    offers = []
    for name, mind in minds.items():
        q = mind.choose(mind.domain.switches)
        if q is not None:
            offers.append(Request(name, q))
    # Bei Gleichstand ist die bisher weniger untersuchte Tür dran, dann Listenfolge.
    choice = max(offers, key=lambda a: (a.score,-len(minds[a.topic].evidence)), default=None)
    return choice, offers


def simulated_sources(seed):
    """Nur diese lokale Funktion baut die Türen. Die Auswahl erhält keine Tür."""
    sources = {}
    for topic, n in TOPICS:
        key = Random(f"g7:door:{seed}:{n}").choice(space(n).rules)
        sources[topic] = Door(key)
    return sources


def describe(minds):
    choice, offers = propose(minds)
    topics = []
    for name, mind in minds.items():
        request = next((r for r in offers if r.topic == name),None)
        topics.append(dict(name=name, n=len(mind.domain.switches[0]), count=mind.count,
            tried=len(mind.evidence), rule=mind.solution, conflict=not mind.count,
            next=vars(request.question) if request else None))
    return dict(topics=topics, choice=choice.topic if choice else None)


class Notebook:
    def __init__(self):
        self.minds = {name:Learner(n) for name,n in TOPICS}
        self.events = []

    def record(self, request, answer):
        # Bei Fortsetzung auch die Reihenfolge der gespeicherten Fragen prüfen.
        selected, _ = propose(self.minds)
        if selected is None or selected != request:
            raise ValueError("Keine zulässige nächste Frage")
        agent = self.minds[request.topic]
        agent.see(request.question.state, answer)
        self.events.append(dict(topic=request.topic, state=request.question.state,
            yes=request.question.yes, no=request.question.no, result=answer, left=agent.count))

    def advance(self, sources, budget):
        if type(budget) is not int or not 1 <= budget <= LIMIT:
            raise ValueError("1 bis 64 lokale Versuche je Start")
        for _ in range(budget):
            request, _ = propose(self.minds)
            if request is None:
                break
            answer = sources[request.topic].test(request.question.state)
            self.record(request, answer)

    def state(self):
        return dict(events=self.events[:], **describe(self.minds))


def encode(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False, indent=2)


def envelope(seed, book):
    record = dict(format=FORMAT, seed=seed, notebook=book.state())
    return dict(**record, sha256=hashlib.sha256(encode(record).encode()).hexdigest())


def restore(file: Path, seed):
    data = json.loads(file.read_text(encoding="utf-8"))
    digest = data.pop("sha256")
    if (digest != hashlib.sha256(encode(data).encode()).hexdigest()
            or data["format"] != FORMAT or data["seed"] != seed):
        raise ValueError("Nicht passender oder beschädigter Lernstand")
    book = Notebook()
    for event in data["notebook"]["events"]:
        q = book.minds[event["topic"]].question(event["state"])
        book.record(Request(event["topic"], q), event["result"])
    if book.state() != data["notebook"]:
        raise ValueError("Widersprüchliche Lerngeschichte")
    return book


def run(root, seed, steps):
    from .rule_lab import journal
    if type(seed) is not int or not -(2**63) <= seed < 2**63:
        raise ValueError("Bitte einen 64-Bit-Startwert wählen")
    folder = root/f"fragen-{seed}"
    with single_writer(folder):
        path = folder/"stand.json"
        book = restore(path, seed) if path.is_file() else Notebook()
        start = len(book.events)
        book.advance(simulated_sources(seed), steps)
        if len(book.events) != start:
            atomic(path, encode(envelope(seed, book)))
        saved = restore(path, seed)
        if saved.state() != book.state():
            raise ValueError("Gespeicherter Stand weicht ab")
        atomic(folder/"labor.html", journal(saved.state(), seed))
        for event in book.events[start:]:
            outcome = "offen" if event['result'] else "zu"
            print(f"{event['topic']} · {event['state']} · {event['yes']} / {event['no']} "
                  f"-> {outcome} · {event['left']} Regeln übrig")
        print(len(book.events)-start,"neue Versuche. Insgesamt:",len(book.events))
        if not book.state()["choice"]:
            print("Keine unterscheidende Frage mehr übrig. Angehalten.")
        print((folder/"labor.html").resolve())
    return folder
