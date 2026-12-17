"""Independent audit of the emitted E4 table data. No input from the learner."""
import json
import re
from pathlib import Path


def scalar(n, t):
    a, b, far, wanted = n % 4, n // 4 % 4, t % 4, 2 + t // 4 % 2
    return sum((cell or far) == wanted for cell in (a, b))


def check():
    if not __debug__:
        raise ValueError("Enable Python assertions")
    s = Path(__file__).with_name("derived.h").read_text()
    table = {}
    for name, body in re.findall(r' (\w+)\[.*? = (\{.*?\});', s):
        data = body.replace("{", "[").replace("}", "]").replace("UINT64_MAX", str(2**64 - 1))
        table[name] = json.loads(data)
    assert table["static_hold"] == 15 * [0] + [1, 1, 1]
    mask = 0x5555555555555555
    for t in range(32):
        row = table["rowid"][t]
        c0, c1, c2, c3 = (table[f"coef{i}"][t] for i in range(4))
        for n in range(16):
            y = scalar(n, t)
            assert table["lut"][row][n] == y, (t, n)
            assert table["small"][(16*t+n) % 128] == table["full"][16*t+n] == y, (t, n)
            for j in range(16):
                base = 16**j
                x = n*base
                lo, hi = x & mask, (x >> 1) & mask
                p = (c0 & mask) ^ (c1 & lo) ^ (c2 & hi) ^ (c3 & lo & hi)
                assert (p // base) % 2 + (p // (4*base)) % 2 == y, (t, n, j)
        for g in (1, 2, 3):
            for n in range(16**g):
                value = sum(4**j * scalar(n // (16**j), t) for j in range(g))
                assert table[f"group{g}"][row][n] == value, (g, t, n)
    print("512 observations, 8192 lane coefficients tests, 139776 grouped addresses PASS")


if __name__ == "__main__":
    check()
