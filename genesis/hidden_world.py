"""G3-Umwelt. Weder die Raum-ID noch der Wechselzeitpunkt gehen an das Türnetz."""
from random import Random

from .agent import BLOCK, episode

CHANGE_RATE = 0.05


def lamps(key, count=BLOCK):
    """Überall derselbe Sensorgenerator. Er kennt nicht einmal den aktuellen Raum."""
    rng = Random(f"lights:{key}")
    return tuple(tuple(episode(rng, 0)[0]) for _ in range(count))


def world(xs, rooms, key):
    """Nur die Simulation kennt die richtige Seite. Zufallsziele verbrauchen keine Sensordaten."""
    noise = Random(f"coins:{key}")
    tasks = []
    for sensors, room in zip(xs, rooms, strict=True):
        a, b = sensors[:2]
        coin = noise.choice((-1, 1))
        answer = (a, a*b, coin)[room]
        tasks.append((sensors, answer))
    return tasks


def training(seed, block, hazard=CHANGE_RATE):
    """Blockbesuche sind exogen: keine Wahl, deren Aktion bereits die Lösung verrät."""
    if not 0 <= hazard <= 1:
        raise ValueError("Ungültige Wechselrate")
    key = f"practice:g3:{seed}:{block}"
    rng = Random(f"route:{key}")
    room = rng.randrange(3)
    path = [room]
    for _ in range(BLOCK-1):
        if rng.random() < hazard:
            room = (room + rng.choice((1, 2))) % 3
        path.append(room)
    return world(lamps(key), path, key)
