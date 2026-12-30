"""Lokale Übungswahl: drei Türnetze und optional ein lernendes viertes Netz."""
import json
import math
from dataclasses import dataclass, asdict
from random import Random
from statistics import mean

from .checks import act, feedback, credit, estimate
from .model import Net
from . import selector

ROOMS = ("Routine", "Kombination", "Zufall")
POLICIES = ("progress", "error", "random", "learned", "frozen")
NEURAL = ("learned", "frozen")
BLOCK = 20
RATE = 0.055
INPUTS, UNITS = 5, 8
VERSION = 1


def episode(rng, room, direction=1):
    """Simulierte Tür; die Lösung wird vor der Entscheidung festgelegt."""
    a, b = rng.choice((-1, 1)), rng.choice((-1, 1))
    x = [a, b, rng.uniform(-0.45, 0.45), rng.uniform(-0.45, 0.45), 1.0]
    if room == 0:
        correct = a
    elif room == 1:
        correct = direction * a * b
    elif room == 2:
        correct = rng.choice((-1, 1))
    else:
        raise ValueError("Unbekannter Raum")
    return x, correct


def practice(net, room, rng, steps, direction=1):
    """Die Lernregel sieht nur die eigene Aktion und das Erfolgssignal."""
    mistakes = 0
    for _ in range(steps):
        x, correct = episode(rng, room, direction)
        decision = act(net.score(x))
        success = decision == correct
        mistakes += int(not success)
        net.learn(x, feedback(decision, success), RATE)
    return mistakes


def priority(errors, policy):
    if policy == "random":
        return 0.0
    if policy == "error":
        return mean(errors[-2:])
    if policy == "progress":
        # Wie viel weniger Fehler mache ich als zwei Übungsblöcke zuvor?
        return max(0.0, mean(errors[-4:-2]) - mean(errors[-2:]))
    raise ValueError("Unbekannte Auswahlregel")


def measure(net, questions):
    """Trainingssignal der Raumwahl. Keine Änderung der Türnetze."""
    return sum(credit(net.score(x), y) for x, y in questions) / len(questions)


class ChoiceLoop:
    """Gemeinsame Raumwahl für die Spezialisten und das geteilte Türnetz."""

    @property
    def blocks(self):
        return sum(self.counts)

    def observations(self):
        return [selector.inputs(h, BLOCK) for h in self.history]

    def probabilities(self):
        """Tatsächliche Wahlchancen einschließlich Losentscheid und Erkundung."""
        if min(self.counts) < 4:
            n = min(self.counts)
            return [1 / self.counts.count(n) if k == n else 0.0 for k in self.counts]
        if self.chooser is not None:
            return selector.distribution(self.chooser, self.observations())
        scores = [priority(h, self.policy) for h in self.history]
        top = max(scores)
        return [0.15 / 3 + (0.85 / scores.count(top) if s == top else 0.0) for s in scores]

    def choose(self):
        rng = Random(f"choice:{self.seed}:{self.blocks}")
        # Jeder Raum wird gleich oft ausprobiert, bis zwei Messfenster vorliegen.
        if min(self.counts) < 4:
            smallest = min(self.counts)
            return rng.choice([i for i, n in enumerate(self.counts) if n == smallest])
        if self.chooser is not None:
            return selector.sample(self.probabilities(), rng)
        if rng.random() < 0.15:           # Auch vergessene Aufgaben wieder besuchen.
            return rng.randrange(3)
        scores = [priority(h, self.policy) for h in self.history]
        return rng.choice([i for i, value in enumerate(scores) if value == max(scores)])

    def step(self, direction=1, *, compare=False):
        warm = min(self.counts) < 4
        chances = self.probabilities()
        context = self.observations() if self.chooser is not None and not warm else None
        room = self.choose()
        event = {"room": room, "probs": chances, "phase": "warm" if warm else self.policy}
        # Neue Messaufgaben vorm und nach dem Block. Derselbe Besuch in jeder
        # Strategie hat dieselben Proben. Keine davon stammt aus evaluate().
        probes = None
        if not warm and (self.chooser is not None or compare):
            probe_rng = Random(f"probe:{self.seed}:{room}:{self.counts[room]}")
            probes = [episode(probe_rng, room, direction) for _ in range(selector.PROBES)]
            before = self.probe_doors(room, probes)
        # Getrennte Datenströme: jeder n-te Besuch desselben Raums ist vergleichbar.
        rng = Random(f"train:{self.seed}:{room}:{self.counts[room]}")
        errors = self.train_doors(room, rng, direction)
        if probes is not None:
            after = self.probe_doors(room, probes)
            reward = after - before
            event.update(probe_before=before, probe_after=after, reward=reward)
            if context is not None:
                event["history"] = [h[:] for h in self.history]
                # Die eingefrorene Kontrolle nutzt denselben Zufallsstrom und dieselben Messungen.
                if self.policy == "learned" and reward:
                    selector.reinforce(self.chooser, context, room, reward)
                event["probs_after"] = self.probabilities()  # dieselbe Historie
        self.counts[room] += 1
        self.history[room] = (self.history[room] + [errors])[-4:]
        return dict(event, block=self.blocks, errors=errors, visits=self.counts[:])


@dataclass
class Agent(ChoiceLoop):
    seed: int
    policy: str
    nets: list[Net]
    counts: list[int]
    history: list[list[int]]
    version: int = VERSION
    chooser: Net | None = None

    @classmethod
    def new(cls, seed, policy="progress"):
        if policy not in POLICIES:
            raise ValueError("Unbekannte Strategie")
        init = Random(f"init:{seed}")
        nets = [Net.mlp(INPUTS, UNITS, init) for _ in ROOMS]
        # Definiertes Vorwissen in einem Raum, für alle Strategien gleich.
        practice(nets[0], 0, Random(f"warm:{seed}"), 80)
        controller = selector.new(seed) if policy in NEURAL else None
        return cls(seed, policy, nets, [0]*3, [[], [], []], chooser=controller)

    def probe_doors(self, room, tasks):
        return measure(self.nets[room], tasks)

    def train_doors(self, room, rng, direction):
        return practice(self.nets[room], room, rng, BLOCK, direction)

    def state(self):
        snapshot = asdict(self)
        if self.chooser is None:
            del snapshot["chooser"]  # Altes Format für alle drei Vergleichsstrategien
        return snapshot

    @classmethod
    def restore(cls, state):
        if state["version"] != VERSION or state["policy"] not in POLICIES:
            raise ValueError("Unbekannte Version oder Strategie")
        extra = state.get("chooser")
        if (state["policy"] in NEURAL) != (extra is not None):
            raise ValueError("Raumwahl und gespeichertes Netz passen nicht zusammen")
        controller = Net(**extra) if extra is not None else None
        if controller is not None and (len(controller.out) != selector.UNITS
                or len(controller.hidden) != selector.UNITS
                or any(len(row) != selector.INPUTS for row in controller.hidden)
                or not all(math.isfinite(a) for row in [*controller.hidden, controller.out] for a in row)):
            raise ValueError("Ungültiges Entscheidungsnetz")
        agent = cls(**{**state, "nets": [Net(**n) for n in state["nets"]], "chooser": controller})
        if len(agent.nets) != 3 or len(agent.counts) != 3 or len(agent.history) != 3:
            raise ValueError("Raumanzahl passt nicht")
        for model, count, history in zip(agent.nets, agent.counts, agent.history, strict=True):
            if (not isinstance(count, int) or count < 0 or len(history) != min(4, count)
                    or not all(isinstance(e, int) and 0 <= e <= BLOCK for e in history)
                    or len(model.hidden) != UNITS or len(model.out) != UNITS
                    or any(len(row) != INPUTS for row in model.hidden)
                    or not all(math.isfinite(a) for row in [*model.hidden, model.out] for a in row)):
                raise ValueError("Unplausibler Lernstand")
        return agent


def evaluate(agent, phase, direction=1):
    """Getrennte Prüfdaten. Keine Rückgabe der Prüfergebnisse an choose() oder learn()."""
    scores = []
    for room, net in enumerate(agent.nets):
        rng = Random(f"holdout:{phase}:{agent.seed}:{room}")
        hits = 0
        for _ in range(128):
            x, y = episode(rng, room, direction)
            hits += credit(net.score(x), y)
        scores.append(hits / 128)
    return scores


def compare(seed, trials, blocks):
    if trials < 2 or blocks < 12:
        raise ValueError("Für einen Vergleich mindestens zwei Starts und zwölf Blöcke verwenden.")
    rows = []
    for i in range(trials):
        actions = {}
        for policy in POLICIES:
            agent = Agent.new(seed+i, policy)
            before = evaluate(agent, "pilot")
            trace = [agent.step(compare=True) for _ in range(blocks)]
            actions[policy] = [e["room"] for e in trace]
            # Gewichte werden für die Testläufe aus JSON rekonstruiert.
            copy = Agent.restore(json.loads(json.dumps(agent.state(), allow_nan=False)))
            after = evaluate(copy, "pilot")
            rows.append(dict(seed=seed+i, policy=policy, initial=before[1],
                             final=after[1], easy=after[0], noise=after[2],
                             easy_blocks=copy.counts[0], learn_blocks=copy.counts[1],
                             noise_blocks=copy.counts[2],
                             changes=sum(e["probs"] != e.get("probs_after", e["probs"]) for e in trace),
                             choices="".join(map(str, actions[policy]))))
    summary = {}
    groups = {p: [r for r in rows if r["policy"] == p] for p in POLICIES}
    for name, group in groups.items():
        summary[name] = {key: estimate([row[key] for row in group])
                         for key in group[0] if key not in ("seed", "policy", "choices")}
    summary["choice_changes"] = estimate([
        sum(a != b for a, b in zip(left["choices"], right["choices"], strict=True))
        for left, right in zip(groups["learned"], groups["frozen"], strict=True)])
    for primary, prefix in (("progress", "vs_"), ("learned", "learned_vs_")):
        for p in POLICIES:
            if p != primary:
                summary[prefix + p] = estimate([a["final"] - b["final"]
                                                for a, b in zip(groups[primary], groups[p], strict=True)])
    return summary, rows
