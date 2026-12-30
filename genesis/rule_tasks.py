"""Welt, Arbeitsgedächtnis und Tests. Nur die Welt kennt die geheime Regel."""
from dataclasses import dataclass
from random import Random

from .rule_core import ANY, Learner, flip, opens, plan, space


@dataclass(frozen=True)
class Door:
    secret: str

    def __post_init__(self):
        if self.secret not in space(len(self.secret)).rules:
            raise ValueError("Ungültige Welt")

    def test(self, state: str) -> bool:
        if state not in space(len(self.secret)).yes:
            raise ValueError("Keine solche Schalterstellung")
        # Die Welt prüft die tatsächliche Verriegelung unabhängig vom Netz.
        for i, trigger in enumerate(self.secret):
            if trigger in ("0", "1") and state[i] != trigger:
                return False
        return True


def learn(mind, door, order, policy="split", log=None, budget=None):
    """Erst eine Frage bestimmen, dann die Umwelt befragen. Nie den Test vorwegnehmen."""
    used = 0
    while mind.count > 1 and (budget is None or used < budget):
        q = mind.choose(order, policy)
        result = door.test(q.state)
        mind.see(q.state, result)
        used += 1
        if log is not None:
            log.append(dict(state=q.state, yes=q.yes, no=q.no, result=result, left=mind.count))
    return used


def check_plans(rule: str, door: Door, observed):
    """Eine isolierte Kopie ohne Zugriff auf frühere Versuche plant für jeden Start."""
    states = space(len(rule)).switches
    unseen = errors = moves = 0
    for start in states:
        if start not in observed:
            unseen += 1
            errors += int(opens(rule, start) != door.test(start))
        steps = plan(rule, start)
        final = start
        for index in steps:
            final = flip(final, index)
        if not door.test(final):
            raise AssertionError("Plan erreichte das Ziel nicht")
        moves += len(steps)
    # Jedes erreichbare Ziel ist eine Untergrenze für den nötigen Weg dorthin.
    # Vergleiche unabhängig mit dem Minimum über alle offenen Zustände.
    targets = [s for s in states if door.test(s)]
    for start in states:
        minimum = min(sum(x != y for x, y in zip(start, goal)) for goal in targets)
        if len(plan(rule, start)) != minimum:
            raise AssertionError("Plan ist nicht minimal")
    return dict(unseen=unseen, errors=errors, starts=len(states), moves=moves)


def erase(rule: str, index: int) -> str:
    if not 0 <= index < len(rule) or rule[index] == ANY:
        raise ValueError("Nur eine echte Bedingung lässt sich löschen")
    return rule[:index] + ANY + rule[index+1:]


def check_memory(belief, door, order):
    """Keine Kenntnis vom Eingriff. Nur eigene Öffnungszusagen auf die Probe stellen."""
    checks = []
    for state in order:
        if opens(belief, state):
            result = door.test(state)
            checks.append((state, result))
            if not result:
                break
    return checks


def repair(n, retained, checks, door, priorities, trace=None):
    # Keine alten Daten. Auch die Kontrollgruppe bekommt alle neuen Beobachtungen.
    fresh = Learner(n, retained)
    for state, result in checks:
        fresh.see(state, result)
    before = fresh.count
    cost = learn(fresh, door, priorities, log=trace)
    return fresh.solution, before, cost


def damage_trial(learned, door, seed):
    n = len(learned)
    states = space(n).switches
    fixed = [i for i, v in enumerate(learned) if v != ANY]
    if not fixed:
        return None
    which = Random(f"g7:loss:{seed}").choice(fixed)
    damaged = erase(learned, which)
    # Diese Diagnose hat keinen Rückkanal zum Lerner.
    wrong = sum(opens(damaged, s) and not door.test(s) for s in states)
    intact = sum(opens(learned, s) and not door.test(s) for s in states)
    probe_order = list(states)
    Random(f"g7:inspect:{seed}").shuffle(probe_order)
    checks = check_memory(damaged, door, probe_order)
    if not checks or checks[-1][1]:
        raise AssertionError("Kein fehlgeschlagener Öffnungsversuch")
    priorities = list(states)
    Random(f"g7:repair:{seed}").shuffle(priorities)
    result = dict(removed=which, damaged=damaged, wrong=wrong, intact=intact,
                  promises=sum(opens(damaged, s) for s in states), probes=len(checks),
                  observations=";".join(s+":"+str(int(v)) for s,v in checks))
    for label, remainder in (("retain", damaged), ("reset", None)):
        trace = []
        solution, count, extra = repair(n, remainder, checks, door, priorities, trace)
        if solution != learned:
            raise AssertionError("Reparatur nicht gelungen")
        result[label+"_before"] = count
        result[label+"_extra"] = extra
        result[label+"_total"] = len(checks) + extra
        result[label+"_questions"] = ";".join(q["state"] for q in trace)
    return result


def unusual():
    """Eine exklusive Oder-Tür lässt sich nicht durch eine einzige UND-Regel erklären."""
    mind = Learner(2)
    rows = []
    for state in ("00", "10", "11", "01"):
        before = mind.solution
        result = state[0] != state[1]
        mind.see(state, result)
        rows.append(dict(state=state, prediction=opens(before, state) if before else None,
                         result=result, left=mind.count, rule=mind.solution))
    return rows
