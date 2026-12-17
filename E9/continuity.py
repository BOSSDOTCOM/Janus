from pathlib import Path
import hashlib,csv
for name in ['archive','freeze']:
 rows=Path('../E8/'+name+'.sha256').read_text().splitlines()
 for line in rows:
    h,p=line.split(' ',1)
    assert hashlib.sha256((Path('../E8')/p).read_bytes()).hexdigest()==h,p
 print(name,len(rows))
for arm in ['test','replica']:
 for method in ['0','15']:
    def records(tag):
        return {row['game']:row for row in csv.DictReader(open('../E8/raw/'+arm+tag+'.csv')) if row['method']==method}
    a,b=map(records,['4','pvs'])
    assert list(a)[:192]==list(b) and all(a[g]['value']==b[g]['value'] for g in b)
    x,y=[sum(int(r[g]['n']) for g in b) for r in (a,b)]
    print(arm,method,x,y,100*(y/x-1))
