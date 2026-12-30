"""G6: Ein Pixel bewegt sich in einer kleinen periodischen Welt. Nur hier gibt es Physik."""
from dataclasses import dataclass
from random import Random

SIDE = 9
ACTIONS = ((0, 0), (0, -1), (1, 0), (0, 1), (-1, 0))
NAMES = ("Halt", "Nord", "Ost", "Süd", "West")
PERIOD = 2400
PASSAGE = 24
DELTAS = tuple((dx, dy) for dy in range(-2, 3) for dx in range(-2, 3))
INDEX = {p:i for i,p in enumerate(DELTAS)}
SIZE = SIDE * SIDE


def shifted(i, offset):
    """Der gegenüberliegende Rand schließt direkt an."""
    x, y = i%SIDE, i//SIDE
    dx, dy = offset
    return ((y+dy)%SIDE)*SIDE + (x+dx)%SIDE


def sector(tick):
    return 1 if (tick//PERIOD)%2 == 0 else -1


@dataclass
class World:
    point: int
    camera: int
    heading: int

    @classmethod
    def new(cls, seed):
        rng = Random(f"g6:origin:{seed}")
        return cls(rng.randrange(SIZE), rng.randrange(SIZE), rng.randrange(1,5))

    def view(self, colour):
        """Die Kamera rendert ein Bild, nicht die Koordinaten des Objekts."""
        offset = (-(self.camera % SIDE), -(self.camera // SIDE))
        pixels = [0]*SIZE
        pixels[shifted(self.point, offset)] = colour
        return tuple(pixels)

    def advance(self, action, colour):
        self.camera = shifted(self.camera, ACTIONS[action])
        if colour < 0:
            self.heading = self.heading%4 + 1
        self.point = shifted(self.point, ACTIONS[self.heading])
        return self.view(colour)


def explore(seed, tick, last):
    """Unabhängig von Modell und Welt. Gleiche Bewegung zweimal bleibt dem Test vorbehalten."""
    rng = Random(f"g6:walk:{seed}:{tick}")
    return rng.choice(tuple(a for a in range(5) if a != last or a == 0))


def arrival(seed, tick, camera):
    """Alle 24 Vorhersagen ein neues Objekt, ohne die Kamera zurückzusetzen."""
    rng = Random(f"g6:arrival:{seed}:{tick}")
    env = World(rng.randrange(SIZE), camera, rng.randrange(1,5))
    colour = sector(tick)
    previous = env.view(colour)
    current = env.advance(0,colour)  # Bewegung ohne Lernschritt zunächst sichtbar machen
    return env, previous, current


def scenarios(colour, seed="exam"):
    """100 gerichtete Fälle pro Welt. Wird nie vom Trainingsstrom aufgerufen."""
    rng = Random(f"g6:test:{seed}")
    for heading in range(1, 5):
        for past in range(5):
            for action in range(5):
                env = World(rng.randrange(SIZE), rng.randrange(SIZE), heading)
                first = env.view(colour)
                second = env.advance(past, colour)
                target = env.advance(action, colour)
                yield first, second, past, action, target
