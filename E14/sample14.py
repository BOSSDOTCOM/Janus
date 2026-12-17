from lib import *
# Apply the exact inherited selection and earlier overlap procedure.
s=(home/'sample.py').read_text()
exec(s[:s.index('for arm,month')])
for arm in ['train','dev','test','rep']:
 for r in data(arm+'.json')['records_selected']:
    ids.add(r['game']);seen.update(keys(chess.Board(r['fen'])));families.add(tuple(r['moves'][:6]))
for arm,month,n in [('pilot','2023-11',60),('main','2024-11',500),('second','2025-09',180)]:
 exec(s[s.index(' pool,meta')+1:].replace('\n ','\n').replace('2097152','4194304').replace('write(arm','save(arm'))
