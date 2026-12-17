from common import *
pin(4)
with Client() as c,teacher() as e:
 for i,t in enumerate(data('train.json')['records_selected']):
    if (home/f'labels/{i}.json').exists():continue
    b=board(t['moves'])
    baseline=query(c,t['moves'],'depth 3')
    h=label(e,b,6000)
    # One independent quiet challenger, plus both algorithms' decisions
    quiet=sorted(m.uci() for m in b.legal_moves if not b.is_capture(m))
    choices={h['pv'][0],baseline['move']}
    if quiet:choices.add(random.Random(1300+i).choice(quiet))
    write(f'labels/{i}.json',dict(baseline=baseline,free=h,choices={u:label(e,b,6000,u) for u in sorted(choices)}))
    if i%20==0:print(i,flush=True)
