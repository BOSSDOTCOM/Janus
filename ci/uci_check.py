# SPDX-License-Identifier: GPL-3.0-only
"""Exercise both UCI players and reject a bad model before any search."""
import hashlib
from pathlib import Path
import subprocess as sp
import sys
import tempfile

classic, neural, model = sys.argv[1:]
raw = Path(model).read_bytes()
digest = hashlib.sha256(raw[:-64]).hexdigest()
assert digest == raw[-64:].decode() == "d7a028f9a78216e98631e43f80262d00607d807896873a203779384d88f20a60"
legal = {f"{f}2{f}{r}" for f in "abcdefgh" for r in "34"} | {"b1a3", "b1c3", "g1f3", "g1h3"}

for command in ([classic], [neural, model, digest]):
    with sp.Popen(command, stdin=sp.PIPE, stdout=sp.PIPE, text=True) as p:
        def until(prefix):
            lines = []
            for line in p.stdout:
                lines.append(line.strip())
                if line.startswith(prefix):
                    return lines
            raise RuntimeError(lines)
        def send(line):
            print(line, file=p.stdin, flush=True)
        try:
            send("uci")
            hello = until("uciok")
            if command[0] == neural:
                assert any(digest in line for line in hello), hello
            send("ucinewgame")
            send("isready")
            until("readyok")
            send("position startpos")
            send("go depth 3")
            trace = until("bestmove ")
            assert trace[-1].split()[1] in legal, trace
            assert any("depth 3 " in line for line in trace), trace
            print(Path(command[0]).name, trace[-1])
            send("quit")
            assert p.wait(timeout=5) == 0
        finally:
            if p.poll() is None:
                p.kill()
with tempfile.TemporaryDirectory() as td:
    damaged = Path(td) / "bad.jn"
    bad = bytearray(raw)
    bad[70] ^= 1
    damaged.write_bytes(bad)
    result = sp.run([neural, damaged], input=b"quit\n", capture_output=True, timeout=10)
    assert result.returncode == 2 and b"model identity" in result.stderr, result.stderr
print("PASS two depth-three UCI searches and a rejected corrupt model")
