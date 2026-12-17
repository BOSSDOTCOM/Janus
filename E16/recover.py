from common16 import *
import re,ctypes
def history():
 b=ctypes.create_string_buffer(16384);n=ctypes.c_ulong(len(b));assert ctypes.windll.kernel32.GetLogicalProcessorInformationEx(0,b,ctypes.byref(n))
 i=0;l=[]
 while i<n.value:
    l.append(hex(int.from_bytes(b[i+32:i+40],'little')));i+=int.from_bytes(b[i+4:i+8],'little')
 print('masks',l)
 for name in ['HC','BTFT','BTH']:
    y=[]
    for file in sorted((here/'games').glob(name+'-*/b*/games.pgn')):
        for g in file.read_text().split('[Event ')[1:]:
            z=dict(re.findall(r'^\[(\w+) "(.*?)"\]',g,re.M));a=z['Result']
            y.append(.5 if a=='1/2-1/2' else int((a=='1-0')==(z['White']=='Janus')))
    p=[(a+b)/2 for a,b in zip(y[::2],y[1::2])]
    assert st.mean(p)==read('results/'+name+'.json')['p']
    print(name,len(p),st.mean(p),st.variance(p))
 q=Counter()
 with ExitStack() as s:
    players=clients(s,['H','BT','D','K','C'])
    for a in ('l1','l2'):
        src=sample(a)
        for i in range(200):
            z=read(f'scan/{a}/{i:03}.json')
            r=z['pair'];p=src[i]['moves']
            if 'B' not in r or not r['quiet'] or r['gap']>150:continue
            u,v=r['moves']
            if u!=z['q']['H']['3']['move']:continue
            predicted=dot(read('weights.json')['BT'],r['B'])
            if predicted>=0:continue
            q['predicted']+=1
            if z['q']['BT']['3']['move']==v:
                t=z['labels']['60000']['forced'];best=max(t[m]['cp'] for m in t)
                d=max(best-300,t[v]['cp'])-max(best-300,t[u]['cp'])
                q['help' if d>=25 else 'harm' if d<=-25 else 'near']+=1
            if (a,i) not in [('l1',9),('l2',18),('l2',24),('l2',185)]:continue
            c=players['BT'];old=[];new=[]
            for m,t in zip(r['moves'],r['a']):
                old.append(-last(query(c,p+[m],'depth 2 searchmoves '+last(t)['pv'][1]))['score'])
                new.append(last(query(c,p,'depth 3 searchmoves '+m))['score'])
            print(a,i,r['moves'],r['gap'],predicted,old[0]-old[1],new[0]-new[1],query(c,p,'depth 3')['move'])
            for lim in ['depth 4','nodes 30000']:
                assert sig(query(players['H'],p,lim))==sig(query(players['D'],p,lim))
 assert q==dict(predicted=50,help=15,harm=9,near=12)
 print(q)
 for m in ('H','K','C','D','A'):
    assert sha(command(m))==get('pins.json')[str(command(m).relative_to(base))]
if __name__=='__main__':history()
