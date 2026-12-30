"""Kontrollierte Prüfungen ausschließlich mit eingefrorenen Gewichten."""
from .pixel_world import scenarios, shifted, DELTAS
from .pixel_net import best, displacement, lit, sensors


def exam(net, colour, blind=False, key="exam"):
    known, held = [],[]
    repeat = inertia = 0
    for first,second,old,act,target in scenarios(colour,key):
        x = sensors(first,second,old,act,blind=blind)
        guess = best(net.predict(x)[1])
        actual = lit(target)
        current = lit(second)
        prior = displacement(lit(first), current)
        repeat += int(actual == current)
        inertia += int(actual == shifted(current, DELTAS[prior]))
        group = held if act==old and act!=0 else known
        group.append(int(actual == shifted(current,DELTAS[guess])))
    assert len(held)==16 and len(known)==84
    return dict(known=sum(known)/84, transfer=sum(held)/16,
                total=(sum(known)+sum(held))/100, copy=repeat/100, inertia=inertia/100)


def scores(net, *, blind=False):
    a,b = [exam(net,v,blind) for v in (1,-1)]
    return dict(blue=a["total"], amber=b["total"], balanced=(a["total"]+b["total"])/2,
                repeat_blue=a["transfer"], repeat_amber=b["transfer"],
                seen_blue=a["known"], seen_amber=b["known"])
