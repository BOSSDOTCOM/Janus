import csv
from collections import Counter
rows=list(csv.DictReader(open('attribution.csv')))
for d in ('4','5'):
    group=[x for x in rows if x['d']==d]
    for feature in ('gross','net','pv24','tt24','killer24','history24','interaction'):
        def effect(x):
            if feature=='interaction':return (int(x['ttNewPv4'])-int(x['ttOldPv4']))/4
            return int(x[feature])/(24 if feature.endswith('24') else 1)
        largest=max(group,key=lambda x:abs(effect(x)))
        print(d,feature,'largest game',largest['game'],'contribution',round(effect(largest),2),'rest',round(sum(map(effect,group))-effect(largest),2))
    for changed in (False,True):
        subset=[x for x in group if (x['oldRoot']!=x['newRoot'])==changed]
        print(d,'changed',changed,'n',len(subset),'gross',sum(int(x['gross']) for x in subset),'PV',sum(int(x['pv24']) for x in subset)/24)
