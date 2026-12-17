from pathlib import Path
from infer import infer
from plans import frontier
import sys,json,time
assert __debug__
p=Path(sys.argv[1])
t=time.perf_counter()
y=json.loads(p.read_text(encoding="utf-8-sig"))
out,layers=infer(y)
p.with_suffix(".json").write_text(json.dumps(out))
f=frontier(y,layers)
p.with_suffix(".plans").write_text(json.dumps(f))
print({k:out[k] for k in ("essential","basis","checks","sizes","stats","witnesses")})
print("tested",len(f["records"]),"rejected",f["rejected"])
labels={a["label"] for a in f["policies"]}|{"depth0"}
for row in f["records"]:
    if row[0] in labels: print(row)
print("seconds",time.perf_counter()-t)
