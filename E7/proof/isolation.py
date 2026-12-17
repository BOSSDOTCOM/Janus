"""Audit the source inputs of the depth acquisition model, without any confirmation roots."""
from pathlib import Path
import csv, hashlib
base=Path('..')
for arm,name in [('train','training'),('dev','development')]:
    ids={line.split('|')[1] for line in (base/'data'/(arm+'.txt')).read_text().splitlines()}
    with (base/'fit'/(name+'.csv')).open() as f:
        rows=list(csv.DictReader(f))
    assert all(r['arm']==arm and r['game'] in ids for r in rows)
    assert all(not any(w in c.lower() for w in ('proof','witness','reply')) for c in rows[0])
    print(name,len(rows),'rows, source IDs constrained to',arm)
for name in ('fit/model.json','fit/policy.txt','fit/training.csv','fit/development.csv','../axiom/acquisition.py','collect.cpp','experiment.h','../engine/search.h','proof/Protocol.md','proof/TransferLock.md','proof/transfer.cpp'):
    path=base/name
    if path.suffix in ('.py','.h','.cpp') and 'proof/' not in name:
        assert 'proof/' not in path.read_text(encoding='utf-8-sig')
    print(hashlib.sha256(path.read_bytes()).hexdigest(),name)
