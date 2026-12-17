from common16 import *
import consequences
def stable(k,out):
 for v in out.values():
    for t in v['q'].values():del t['ms']
 save(k,out)
consequences.save=stable
if __name__=='__main__':
 pin(0)
 for a in 'abc':consequences.trace(a)
