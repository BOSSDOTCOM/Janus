"""Check archived E4 data from scratch. No model imports or timing calls."""
import csv
import hashlib
import json
import random
from collections import Counter
from math import isclose
from pathlib import Path
from statistics import median, quantiles

base = Path(__file__).resolve().parent
M = "arithmetic vector word dense compact increment hybrid exact conservative masked predict group2 group3 shuffle polynomial".split()
C = M[:7]
controls = ["duplicate", "selector"]
training, testing, manifest = {}, {}, {}
if not __debug__:
    raise RuntimeError("Enable Python assertions")
for name in ["suite.freeze", "forecast.freeze"]:
    lines = (base/name).read_text().splitlines()
    for line in lines[int(name == "forecast.freeze"):]:
        sha, filename = line.split()
        assert hashlib.sha256((base/filename).read_bytes()).hexdigest() == sha.lower(), filename
    print(name, "verified")
with (base/"traces.csv").open() as src:
    for i, k, mode, mix, *_, checksum in csv.reader(src):
        manifest[i] = (k, mode, mix, checksum)
assert set(manifest) == set(map(str, range(54)))


def load(name, dest, methods, blocks):
    with (base/name).open() as src:
        order = {}
        for row in csv.DictReader(src):
            i, j, m = row["id"], int(row["trial"]), row["method"]
            assert manifest[i] == tuple(row[key] for key in ["k", "mode", "mix", "sum"])
            assert (manifest[i][2] in ["balanced", "quiet"]) == (name == "dev.csv")
            assert int(row["n"]) == 32768 and int(row["ns"]) > 0
            where = order.setdefault((i,j), [])
            assert int(row["order"]) == len(where) and m not in where
            where.append(m)
            if j:
                dest.setdefault(i, {}).setdefault(m, {})[j] = int(row["ns"])
    for i in dest:
        for j in range(blocks + 1):
            assert set(order[i,j]) == set(methods)
    assert len(order) == (blocks + 1) * len(dest)
    return {i:{m:median(times.values()) for m,times in d.items()} for i,d in dest.items()}


dev = load("dev.csv", training, M+controls[:1], 7)
test = load("test.csv", testing, M+controls, 13)
assert len(dev) == 18 and len(test) == 36
assert set(dev) | set(test) == set(manifest)
forecast = json.loads((base/"forecast.json").read_text())
policy = list(map(int, (base/"policy.txt").read_text().split()))
assert set(forecast) == set(test) and len(policy) == 54
by_key = {manifest[i][:3]:v for i,v in dev.items()}
train_best = min(C, key=lambda m:sum(d[m] for d in dev.values()))
for i, f in forecast.items():
    k, mode, mix, _ = manifest[i]
    assert (int(k),mode,mix) == (f["k"],f["mode"],f["mix"])
    a,b = [by_key[k, "S" if mode=="T" else mode, t] for t in ("quiet","balanced")]
    w = {"local":1, "broad":1/3, "cluster":0}[mix]
    s = {m:a[m]+w*(b[m]-a[m]) for m in M}
    assert all(isclose(v, f["score"][m]) for m,v in s.items())
    first, second = sorted(s,key=s.get)[:2]
    close = s[second] < s[first] * 1.03
    back = min(C, key=lambda m:a[m]+b[m])
    assert close == f["chosen_by_fallback"] and first == f["first"] and back == f["fallback"]
    assert M[policy[int(i)]] == f["primary"] == (back if close else first)
    assert train_best == f["fixed"]
print("36 forecast matches, fallback", sum(f["chosen_by_fallback"] for f in forecast.values()))
print("training best", train_best)
print("choices", Counter(f["primary"] for f in forecast.values()))
for name,d in [("dev",training),("test",testing)]:
    aa = [abs(t["duplicate"][j]/v-1) for t in d.values() for j,v in t["arithmetic"].items()]
    print(name, "A/A n, median, p95, max, count>5%",len(aa),median(aa),
          quantiles(aa,n=20,method="inclusive")[-1],max(aa),sum(v>.05 for v in aa))
totals = {m:sum(d[m] for d in test.values()) for m in M+["selector"]}
best = min(C,key=totals.get)
best_all = min(M,key=totals.get)
print("ns", totals)
print("conventional",best,"any",best_all)
oracle = {i:min(d[m] for m in M) for i,d in test.items()}
regret = {i:test[i]["selector"]/val-1 for i,val in oracle.items()}
print("oracle",sum(oracle.values()),"headroom from fixed conventional",1-sum(oracle.values())/totals[best])
print("near",sum(v<=.1 for v in regret.values()),"median regret",median(regret.values()),
      "worst",max(regret.items(),key=lambda p:p[1]))
print("selected kernels without dispatch",sum(test[i][f["primary"]] for i,f in forecast.items()))
print("saving",1-totals["selector"]/totals[best])
width_all = {}
for k in ("1","4","16"):
    def winner(cases):
        return min(M,key=lambda m:sum(d[m] for i,d in cases.items() if manifest[i][0]==k))
    width_all[k] = winner(dev)
    print("width",k,"training choice",width_all[k],"hindsight",winner(test),
          "absolute saving vs fixed",sum(d[best]-d['selector'] for i,d in test.items() if manifest[i][0]==k))
width_cost = sum(d[width_all[manifest[i][0]]] for i,d in test.items())
print("diagnostic width only",width_cost,"saving vs width",1-totals["selector"]/width_cost)
for mode in "IDST":
    v = [d for i,d in test.items() if manifest[i][1]==mode]
    print("mode",mode,"saving vs fixed",1-sum(d["selector"] for d in v)/sum(d[best] for d in v))
for i in sorted(test,key=int):
    if regret[i]>.1:
        print("miss",i,manifest[i][:3],forecast[i]["primary"], min(M,key=test[i].get),round(regret[i],4))


def saved(rows):
    costs = [sum(median(v) for v in col) for col in zip(*rows)]
    return 1-costs[-1]/min(costs[:-1])


cube = [[[d[m][j] for j in range(1,14)] for m in C+["selector"]] for i,d in sorted(testing.items())]
def draw(ids, block):
    return [[times[j] for j in ids] for times in block]
def bootstrap(sync, n=3000):
    rng = random.Random(144109)
    def sample():
        return rng.choices(range(13), k=13)
    results = []
    for _ in range(n):
        common = sample() if sync else None
        results.append(saved(draw(common or sample(), block) for block in cube))
    q = quantiles(results,n=40,method="inclusive")
    print("whole sweep" if sync else "within case",n,"95% savings",q[0],q[-1])
jack = [saved(cube[:i]+cube[i+1:]) for i in range(36)]
print("leave one case out", min(jack),max(jack))
for ids in (range(6),range(6,13)):
    print("blocks",ids,"saving",saved(draw(ids, block) for block in cube))
bootstrap(False)
bootstrap(True)
