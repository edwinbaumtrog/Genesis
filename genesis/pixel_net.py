"""G6 · Aus vergangener Bewegung und zwei Motorbefehlen ein Bild voraussagen."""
from math import exp, isfinite, log, sqrt, tanh
from random import Random

from .pixel_world import DELTAS, INDEX, SIDE, SIZE, shifted

WIDTH = 16
GROW = 8
INPUTS = len(DELTAS) + 5 + 5 + 2
CLASSES = len(DELTAS)
RATE = 0.045
MOMENTUM = 0.65


def lit(image):
    if len(image) != SIZE or image.count(0) != SIZE-1:
        raise ValueError("Genau ein Lichtpunkt erwartet.")
    return image.index(1) if 1 in image else image.index(-1)


def displacement(p, q):
    """Für zwei Einzelpunkte: derselbe Offset wie beim Abgleich verschobener Bilder."""
    def delta(a,b):
        return (b-a+SIDE//2) % SIDE - SIDE//2
    return INDEX[delta(p%SIDE,q%SIDE),delta(p//SIDE,q//SIDE)]


def sensors(previous, current, previous_action, action, *, blind=False):
    """Dünn besetzter Vektor: nur Paare aus Index und Nichtnullwert speichern."""
    if previous_action not in range(5) or action not in range(5):
        raise ValueError("Ungültige Kameraaktion")
    i = lit(current)
    motion = displacement(lit(previous), i)
    # Position und physikalische Bewegungsrichtung kommen nicht als Eingabe vor.
    motor = () if blind else ((25+previous_action,1), (30+action,1))
    return ((motion,1), *motor, (35,current[i]), (36,1))


def forecast(current, probabilities):
    """Alle 25 Verschiebungen auf die 81 möglichen Bildpositionen abbilden."""
    image = [0.0]*SIZE
    p = lit(current)
    for d, chance in zip(DELTAS, probabilities, strict=True):
        image[shifted(p,d)] = chance
    return image


def best(chances):
    return max(range(CLASSES), key=chances.__getitem__)


def zeros(rows):
    return [[0.0]*len(row) for row in rows]


class Predictor:
    def __init__(self, seed, width=WIDTH):
        rng = Random(f"g6:weights:{seed}")
        self.width = width
        def row(n):
            return [rng.uniform(-sqrt(3/n),sqrt(3/n)) for _ in range(n)]
        self.hidden = [row(INPUTS) for _ in range(width)]
        self.head = [row(width)+[0.0] for _ in range(CLASSES)]
        self.dh, self.do = zeros(self.hidden), zeros(self.head)
        self.updates = 0

    @property
    def count(self):
        return INPUTS*self.width + CLASSES*(self.width+1)

    def predict(self, x):
        """Vorwärtsrechnung: weder nächstes Bild noch Welt als Argument."""
        h = [tanh(sum(row[j]*v for j,v in x)) for row in self.hidden]
        logits = [row[-1]+sum(w*a for w,a in zip(row,h)) for row in self.head]
        high = max(logits)
        e = [exp(v-high) for v in logits]
        total = sum(e)
        return h, [p/total for p in e]

    def correct(self, x, target, prediction):
        """SGD mit Momentum. Erst Rückfluss aus den alten Gewichten, dann Update."""
        h, probs = prediction
        diff = [-v for v in probs]
        diff[target] += 1
        grad = [0.0]*self.width
        for err, row, velocity in zip(diff,self.head,self.do,strict=True):
            for j, a in enumerate(h):
                grad[j] += err*row[j]
                velocity[j] = MOMENTUM*velocity[j]+RATE*err*a
                row[j] += velocity[j]
            velocity[-1] = MOMENTUM*velocity[-1]+RATE*err
            row[-1] += velocity[-1]
        for a, err, row, velocity in zip(h,grad,self.hidden,self.dh,strict=True):
            delta = RATE*err*(1-a*a)
            # Auch nicht aktive Eingänge haben eventuell noch ein Momentum.
            for j, old in enumerate(velocity):
                velocity[j] = MOMENTUM*old
            for j, value in x:
                velocity[j] += delta*value
            for j, v in enumerate(velocity):
                row[j] += v
        self.updates += 1
        return -log(max(probs[target],1e-300))

    def expand(self):
        """Einmal verbreitern, ohne die bereits berechnete Funktion zu ändern."""
        if self.width != WIDTH:
            raise ValueError("Nur eine Erweiterung von 16 auf 24 erlaubt.")
        # Nicht alle Kopien symmetrisch initialisieren: sonst blieben sie identisch.
        self.hidden += [self.hidden[i][:] for i in range(GROW)]
        for row in self.head:
            bias = row.pop()
            for i in range(GROW):
                v = row[i]
                row[i] = v*.75
                row.append(v*.25)
            row.append(bias)
        self.width += GROW
        # An der Verzweigung wird in allen Gruppen das Momentum gelöscht.
        self.reset_optimizer()

    def reset_optimizer(self):
        self.dh, self.do = zeros(self.hidden), zeros(self.head)

    def weights(self):
        return dict(width=self.width, hidden=[r[:] for r in self.hidden],
                    head=[r[:] for r in self.head])

    def state(self):
        return dict(self.weights(), updates=self.updates, dh=[r[:] for r in self.dh],
                    do=[r[:] for r in self.do])

    @classmethod
    def restore(cls, data, *, weights_only=False):
        width = data["width"]
        if width not in (WIDTH,WIDTH+GROW) or type(width) is not int:
            raise ValueError("Unzulässige Netzbreite")
        net = cls(0,width)
        def checked(key,n,k):
            m = data[key]
            if (not isinstance(m,list) or len(m)!=n or any(type(r) is not list or
                    len(r)!=k or any(type(v) not in (float,int) or not isfinite(v)
                    or abs(v)>1e8 for v in r) for r in m)):
                raise ValueError(f"Beschädigte Matrix: {key}")
            return [r[:] for r in m]
        net.hidden = checked("hidden",width,INPUTS)
        net.head = checked("head",CLASSES,width+1)
        if not weights_only:
            net.dh = checked("dh",width,INPUTS)
            net.do = checked("do",CLASSES,width+1)
            net.updates = data["updates"]
            if type(net.updates) is not int or net.updates < 0:
                raise ValueError("Ungültiger Trainingszähler")
        return net
