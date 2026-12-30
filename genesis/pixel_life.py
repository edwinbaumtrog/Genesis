"""G6 · Erst sehen und vorhersagen, dann beobachten und lernen."""
from random import Random

from .pixel_net import WIDTH, GROW, Predictor, best, displacement, lit, sensors
from .pixel_world import (SIDE, SIZE, DELTAS, NAMES, PERIOD, PASSAGE, World, arrival,
                          explore, sector, shifted)

LIMIT = 128
INTERVAL = 4
MODES = ("repeat","replay","wide","both","blind")
VERSION = "genesis-stream-1"
HISTORY = 20


def encode(previous,current,past,action,blind=False):
    return sensors(previous,current,past,action,blind=blind)


class Life:
    def __init__(self, seed, mode="replay"):
        if mode not in MODES or type(seed) is not int:
            raise ValueError("Unbekannter Modus oder Seed")
        self.seed, self.mode = seed, mode
        self.tick = self.hits = self.extra = 0
        self.net = Predictor(seed)
        self.world = World.new(seed)
        self.previous = self.current = self.world.view(1)
        self.last = 0
        self.archive = []
        self.recent = []

    def step(self, trace=True):
        t = self.tick
        colour = sector(t)
        if t % PASSAGE == 0:
            self.world,self.previous,self.current = arrival(self.seed,t,self.world.camera)
            self.last = 0
        # Identischer Startzustand in allen Zweigen. Keine heimliche Kopie der Zukunft.
        if t == PERIOD:
            if self.mode in ("wide","both"):
                self.net.expand()
            else:
                self.net.reset_optimizer()
        action = explore(self.seed,t,self.last)
        x = encode(self.previous,self.current,self.last,action,self.mode=="blind")
        prediction = self.net.predict(x)
        guess = best(prediction[1])

        # ERST JETZT macht der Simulator den Schritt und liefert das echte Bild.
        future = self.world.advance(action,colour)
        p, q = lit(self.current), lit(future)
        goal = displacement(p,q)
        error = self.net.correct(x,goal,prediction)
        self.hits += int(guess==goal)
        event = (x,goal)
        source = None
        if (t+1) % INTERVAL == 0:
            used = event
            source = t+1
            if (t < PERIOD or self.mode in ("replay","both","blind")) and self.archive:
                rng = Random(f"g6:review:{self.seed}:{t}")
                source, used = rng.choice(self.archive)
            features, target = used
            self.net.correct(features,target,self.net.predict(features))
            self.extra += 1
        # Reservoir-Sampling: nie auf die Zukunft zugreifen, maximal 128 Einträge.
        slot = t if t < LIMIT else Random(f"g6:keep:{self.seed}:{t}").randrange(t+1)
        if slot < LIMIT:
            record = (t+1,event)
            if slot == len(self.archive):
                self.archive.append(record)
            else:
                self.archive[slot] = record
        if trace:
            self.recent.append(dict(step=t+1, previous=lit(self.previous), current=p,
                past=self.last, action=action, colour=colour, guess=shifted(p,DELTAS[guess]),
                actual=q, loss=error, rehearsal=source))
            self.recent = self.recent[-HISTORY:]
        self.tick += 1
        self.previous,self.current,self.last = self.current,future,action
        return guess==goal, error

    def state(self):
        return dict(schema=VERSION, seed=self.seed, mode=self.mode, tick=self.tick,
                    hits=self.hits, extra=self.extra, net=self.net.state(),
                    world=vars(self.world).copy(), last=self.last, previous=self.previous,
                    current=self.current, archive=self.archive[:],
                    recent=[r.copy() for r in self.recent])

    @classmethod
    def restore(cls, state):
        if state["schema"]!=VERSION:
            raise ValueError("Unbekanntes Speicherformat")
        run = cls(state["seed"],state["mode"])
        run.net = Predictor.restore(state["net"])
        t = run.tick = state["tick"]
        run.hits,run.extra,run.last = (state[k] for k in ("hits","extra","last"))
        run.world = World(**state["world"])
        run.previous = tuple(state["previous"])
        run.current = tuple(state["current"])
        w = run.world
        width = WIDTH + (GROW if run.mode in ("wide","both") and t>PERIOD else 0)
        if (any(type(v) is not int for v in (t,run.hits,run.extra,run.last,w.point,w.camera,w.heading))
                or not 0<=run.hits<=t or not 0<=w.point<SIZE or not 0<=w.camera<SIZE
                or not 1<=w.heading<=4 or not 0<=run.last<=4 or run.extra!=t//INTERVAL
                or run.net.width!=width or run.net.updates!=t+run.extra
                or run.current!=w.view(sector(max(0,t-1)))):
            raise ValueError("Welt und Lernstand passen nicht zusammen")
        encode(run.previous,run.current,run.last,0)
        seen = set()
        for when,(s,y) in state["archive"]:
            x = tuple(tuple(a) for a in s)
            if (type(when) is not int or not 1<=when<=t or when in seen
                    or type(y) is not int or y not in range(25)
                    or len(x) != (3 if run.mode=="blind" else 5)
                    or any(type(i) is not int or i not in range(37) or v not in (-1,1) for i,v in x)):
                raise ValueError("Fehlerhafte Episode")
            seen.add(when)
            run.archive.append((when,(x,y)))
        if len(seen)!=min(t,LIMIT):
            raise ValueError("Unvollständige Erinnerung")
        run.recent = state["recent"]
        if not isinstance(run.recent,list) or len(run.recent)>HISTORY:
            raise ValueError("Zu viele Schritte im Protokoll")
        return run
