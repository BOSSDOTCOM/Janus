import json
from pathlib import Path

def scan(x,n,contact=False):
    v=0
    for j in range(n):
        v|=1<<j
        if x>>j&1:
            return v+((1<<n) if contact else 0)
    return v

if __name__=='__main__':
    for label in 'AB':
        Path(label+'.input').write_text(json.dumps([scan(x,8,label=='B') for x in range(256)]))
