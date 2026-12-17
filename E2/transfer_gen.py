"""One fixed transfer instance. No learning or policy code."""
import json
from pathlib import Path


def tone(x):
    a, b, gate, c, d, left, right = [(x >> i) & 1 for i in range(7)]
    if not (gate ^ left ^ right):
        return 0
    return ((a ^ left) & (b ^ left)) + ((c ^ right) & (d ^ right))


if __name__ == '__main__':
    Path(__file__).with_name('T.input').write_bytes(
        (json.dumps([tone(x) for x in range(128)], separators=(',', ':')) + '\n').encode('ascii'))
