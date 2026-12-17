"""Independent E2 ray validator. Use python verify.py A A.json or B B.json."""
import copy
import json
import sys
from collections import Counter
from itertools import combinations, product

states = range(256)
edits = range(8)


def reference(x, b):
    visible = 0
    for i in edits:
        visible += 2 ** i
        if (x // 2 ** i) % 2:
            return visible + 256 * b
    return visible


def expert(x, b):
    # Every bit through the isolated low bit, handling zero explicitly.
    return ((x & -x) * 2 - 1 if x else 255) | (256 if b and x else 0)


def edit(x, i):
    return x + (-1 if x // 2**i % 2 else 1) * 2**i


def distinguish(x, z, m):
    """Independently derive a minimum distinguishing word, or None."""
    clear = []
    for i in range(m):
        if (x >> i) % 2 != (z >> i) % 2:
            return clear
        if (x >> i) % 2:
            clear.append(i)
    return None


def replay(x, word):
    for i in word:
        x = edit(x, i)
    return x


class Violation(Exception):
    pass


def check(condition, reason, **context):
    if not condition:
        raise Violation(dict(reason=reason, **context))


class Meter:
    # Only audit the explicit evaluator interface. Ordinary Python isn't sandboxed.
    def __init__(self, x):
        self.x = x
        self.reads = []

    def bit(self, i):
        self.reads.append(i)
        return self.x >> i & 1


def step(machine, summary, i, source, leak=False):
    if leak:
        source.bit(0)
    return machine['update'][summary][i]


def validate(machine, b, leak=False):
    m = 7 + b
    y, s, decoder = (machine[k] for k in ('y', 'classes', 'decode'))
    table, guard = machine['update'], machine['guards']
    check(machine['n'] == 8 and len(s) == len(y) == 256, 'domain')
    expected = [reference(x, b) for x in states]
    check(len(set(expected)) == m + 1, 'reference cardinality')
    for x in states:
        check(expert(x, b) == expected[x], 'expert disagreement', x=x)
        check(y[x] == expected[x], 'observation', x=x, expected=expected[x], got=y[x])
    essential = []
    for i in edits:
        if any(expected[x] != expected[edit(x, i)] for x in states):
            essential.append(i)
        check((i in machine['essential']) == (i in essential), 'coordinate', i=i,
              x=0, z=2**i, observations=[expected[0], expected[2**i]])
    check(sorted(machine['essential']) == essential == list(range(m)), 'support')
    # Check the complete pair relation even if IDs are permuted by the learner.
    hist = Counter()
    for x, z in combinations(states, 2):
        word = distinguish(x, z, m)
        check((s[x] == s[z]) == (word is None), 'partition', x=x, z=z, word=word)
        if word is not None:
            check(expected[replay(x, word)] != expected[replay(z, word)],
                  'analytical word', x=x, z=z, word=word)
            hist[len(word)] += 1
    check(set(s) == set(range(len(decoder))) and len(decoder) == 2**m, 'cardinality')
    check(len(table) == len(guard) == len(decoder)
          and all(len(row) == 8 for row in table + guard), 'table dimensions')
    check(len(machine['basis']) == m and all(type(r) is int and r in states for r in machine['basis']),
          'basis dimensions')
    signatures = {}
    for x in states:
        key = tuple((x & r).bit_count() % 2 for r in machine['basis'])
        check(signatures.setdefault(key, s[x]) == s[x], 'projection', x=x)
        check(decoder[s[x]] == expected[x], 'decoder', x=x)
    check(len(signatures) == 2**m, 'rank')
    lengths = []
    for x, z, word in machine['witnesses']:
        check(x in states and z in states and all(i in edits for i in word), 'witness domain')
        target = distinguish(x, z, m)
        check(target is not None and len(word) == len(target)
              and expected[replay(x, word)] != expected[replay(z, word)],
              'shortest witness', x=x, z=z, word=word)
        lengths.append(len(word))
    check(lengths and max(lengths) == max(hist) == m - 1, 'long witness')
    unchanged = hidden = 0
    for x, i in product(states, edits):
        z = edit(x, i)
        meter = Meter(z)
        q = step(machine, s[x], i, meter, leak)
        check(not meter.reads, 'source access', x=x, word=[i], reads=meter.reads)
        if q != s[z]:
            extra = distinguish(s.index(q), z, m)
            fail = [i] + extra
            check(False, 'update', x=x, word=fail, expected=expected[replay(x, fail)],
                  got=expected[replay(s.index(q), extra)])
        check(guard[s[x]][i] is (expected[x] == expected[z]), 'guard', x=x, word=[i])
        unchanged += expected[x] == expected[z]
        hidden += expected[x] == expected[z] and s[x] != q
    for x, i, j in product(states, edits, edits):
        q = s[x]
        z = x
        for k in (i, j, j, i):
            z = edit(z, k)
            q = table[q][k]
            check(s[z] == q and decoder[q] == expected[z], 'two-step and reversal',
                  x=x, sequence=[i,j,j,i])
        check(x == z and s[x] == q, 'restoration', x=x)
    return dict(classes=len(decoder), essential=essential, directed=2048, unchanged=unchanged,
                hidden=hidden, two_step_round_trips=16384, supplied_words=len(lengths),
                shortest_distances=dict(sorted(hist.items())), equivalent_pairs=32640-sum(hist.values()))


def mutation_test(original, b):
    mutants = {'omit': 'coordinate', 'merge': 'partition', 'skip_hidden': 'update',
               'corrupt': 'update', 'unreported': 'source access', 'wrong_contract': 'observation',
               'wrong_guard': 'guard'}
    failures = {}
    for name, reason in mutants.items():
        a = copy.deepcopy(original)
        s, table = a['classes'], a['update']
        if name == 'omit':
            a['essential'].remove(0)
        elif name == 'merge':
            a['classes'] = [s[1] if q == s[3] else q for q in s]
        elif name == 'skip_hidden':
            table[s[1]][1] = s[1]
        elif name == 'corrupt':
            table[s[0]][0] = s[0]
        elif name == 'wrong_contract':
            a['y'][128] = reference(128, not b)
        elif name == 'wrong_guard':
            a['guards'][s[0]][0] = True
        try:
            validate(a, b, leak=name == 'unreported')
        except Violation as exc:
            record = exc.args[0]
            check(record['reason'] == reason, 'unexpected rejection', name=name, record=record)
            failures[name] = record
        else:
            raise RuntimeError('surviving mutant ' + name)
    return failures


if __name__ == '__main__':
    task, file = sys.argv[1:]
    if task not in ('A', 'B'):
        raise SystemExit('use A or B and corresponding file')
    with open(file, encoding='utf-8-sig') as f:
        a = json.load(f)
    b = task == 'B'
    report = validate(a, b)
    report['task'] = task
    report['rejected'] = mutation_test(a, b)
    print(json.dumps(report, indent=2))
