from trial import *
def suite(root):
 jobs=[]
 def add(arm,tag,n,d,methods,ev=0,arch=0):
  jobs.append((root,arm+tag,'stat',arm,n,d,names(methods),0,1,ev,arch))
 p=pick(); key=names(['99','0','1','2','3','4','5','6','7','8','9','24',p['W'],p['A'],p['B']])
 for arm in ['test','replica']:
  add(arm,'4',128,4,key)
  add(arm,'5',128,5,key)
  add(arm,'6',32,6,names(['0','1','2','3','6','9','24',p['A'],p['B']]))
  add(arm,'7',6,7,['0','1','2','3','6','24'])
  add(arm,'alt',32,5,['1','2','3','6','24'],1)
  add(arm,'ray',32,5,['1','6','24'],2)
  for a in [1,2,3]:add(arm,'style'+str(a),16,5,['0','1','2','3','6','9'],0,a)
  add(arm,'grid',16,5,['99']+A+B+[str(m) for m in range(25)]+['6:'+str(1024<<i) for i in range(1,7)]+['24:2048','24:4096','24:8192','6:11776','24:11776','6:256','7:256','7:8192'])
 add('stress','4',32,4,key)
 with cf.ThreadPoolExecutor(3) as pool:list(pool.map(lambda args:run(*args),jobs))
def pairs():
 o=pick()
 v={'science':[o['A'],o['B']],'engine':['99',o['W']]}
 if o['W']!=o['C']:v['compact']=['99',o['C']]
 return v
def clocks():
 for i in [0,1]:
  for j,arm in enumerate(['test','replica'][::1-2*i]):
   for k,(name,methods) in enumerate(pairs().items()):
    run('raw',arm+name+str(i),'main',arm,128,5,methods,i,8,seed=10100+100*i+10*j+k)
 for i in [1,0]:
  for j,a in enumerate(['test','replica']):
   for k,(tag,n,d,ev,ids) in enumerate([('cap',16,5,0,['99']+A+B+['0','1','2','3','4','5','8','23']+['6:'+str(1024<<i) for i in range(1,7)]+['24:2048','24:4096','24:8192','6:11776','24:11776','6:256']),
        ('depth',8,6,0,['0','1','2','3','6','24']),('raytime',16,5,2,['1','6','24']),('alttime',16,5,1,['1','2','6','24'])]):
    run('raw',a+tag+str(i),'grid',a,n,d,names(ids),i,4,ev,seed=10700+100*i+10*j+k)
if __name__=='__main__':
 assert pick()==json.load(open('choice.json'))
 for row in Path('freeze.sha256').read_text().splitlines():
  h,f=row.split(' ',1)
  assert digest(f)==h,f
 if sys.argv[1]=='clock':clocks()
 else:suite(sys.argv[1])
