"""Resolve a star import that replaced contrasts.pos with the UCI position builder."""
import curves
from contrasts import pos
curves.pos=pos
if __name__=='__main__':
 for a in ['test','repeat']:
    for n in [60000,180000]:
        curves.evaluate(a,n);print('pass',a,n,flush=True)
