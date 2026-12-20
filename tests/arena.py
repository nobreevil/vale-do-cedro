"""Place the training encounter near the trainer for isolated combat checks."""
from vale.game import Game, V, get_catalog


def arena(*args, **kwargs):
    g = Game(*args, **kwargs)
    g.route = [V(pt) for pt in get_catalog().maps["trilha_cedro"]["training_route"]]
    g.foe = g.route[-1].copy()
    g.initial_route = g.route.copy()
    g.ai = g.primary_ai(g.foe)
    return g
