"""A two-slot chime loop. Tuple position fixes edit identity; see Transfer.md."""
EDITS = ('advance', 'mute', 'unmute', 'select_low', 'select_high',
         'cue', 'splice', 'erase', 'invert', 'sample', 'flash', 'collapse')

def build(g):
    a, u, b, v, head, mute, preset, lamp = g.x
    both, either, inv = g.AND, g.OR, g.NOT
    def mux(c, yes, no):
        return either(both(c, yes), both(inv(c), no))
    live = mux(head, v, u)
    pitch = mux(head, b, a)
    queued = mux(head, u, v)
    playing = both(live, inv(mute))
    low = both(playing, inv(pitch))
    high = both(playing, pitch)
    def program_next(tone):
        return {0:mux(head, tone, a), 1:either(head, u),
                2:mux(head, b, tone), 3:either(inv(head), v)}
    splice = program_next(pitch)
    splice.update({1:head, 3:inv(head)})
    edits = [
        (1, {4:inv(head)}),
        (1, {5:1}),
        (1, {5:0}),
        (1, {6:0}),
        (1, {6:1}),
        (inv(queued), program_next(preset)),
        (live, splice),
        (live, {1:both(head, u), 3:both(inv(head), v)}),
        (live, {0:g.XOR(a, inv(head)), 2:g.XOR(b, head)}),
        (playing, {6:pitch}),
        (1, {7:inv(lamp)}),
        (both(both(u,v), inv(g.XOR(a,b))), {1:inv(head), 3:head}),
    ]
    assert len(edits) == len(EDITS)
    return {'T':[low, high]}, edits
