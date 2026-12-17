# SPDX-License-Identifier: GPL-3.0-only
"""Janus N64 integer evaluation parity on the public tactical fixtures."""
from pathlib import Path
import hashlib
import json
import struct
import sys

FILES = {
    "E20/fits/f00/Neural/model.jn": "fb28cfe613471de117acc6ea065095317c8c02aa5b5a8609916936d98137b75d",
    "E6/corpus/roots.txt": "c1338a6548ddfbe99b5fa0dec403089c87ed2c0d785c2d1bcd8da563bf79e8c5",
    "E6/replica/corpus/roots.txt": "c0b986ac9e50a544d1196312da0ffc4b2e5c344c94fa2f1670fbec55332fdf50",
}


def inputs(fen):
    board, turn = fen.split()[:2]
    stm = int(turn == 'b')
    views = [[], []]
    material = 0
    for rank, row in enumerate(reversed(board.split('/'))):
        file = 0
        for c in row:
            if c.isdigit():
                file += int(c)
                continue
            color, piece = int(c.islower()), 'pnbrqk'.index(c.lower())
            material += (1 if color == stm else -1) * (100, 320, 330, 500, 900, 0)[piece]
            for i, pov in enumerate((stm, 1 - stm)):
                sq = 8 * (7 - rank if pov else rank) + file
                views[i].append(384 * (pov ^ color) + 64 * piece + sq)
            file += 1
        assert file == 8
    return views, material


def scalar(item, table, intercept):
    views, material = item
    total = 8192 * intercept
    for ids, w in zip(views, table[-2:]):
        for i, weight in enumerate(w):
            r = table[-3][i] + sum(table[k][i] for k in ids)
            r = max(0, min(1024, r))
            total += ((r * r + 64) // 128) * weight
    correction = (abs(total) + 32768) // 65536
    return min(26000, max(-26000, material + (-correction if total < 0 else correction)))


def gpu(items, table, intercept):
    import torch
    if not torch.cuda.is_available():
        raise RuntimeError("A CUDA GPU is required for this test")
    def tensor(data):
        return torch.tensor(data, dtype=torch.int64, device="cuda")
    params = tensor(table)
    features = torch.cat((params[:768], torch.zeros_like(params[:1])))
    ids = tensor([[v + [768] * (32 - len(v)) for v in pair] for pair, _ in items])
    activations = (features[ids].sum(dim=2) + params[-3]).clamp(0, 1024)
    output = ((activations.square() + 64) // 128 * params[-2:]).sum(dim=(1, 2)) + 8192 * intercept
    result = tensor([m for _, m in items]) + output.sign() * ((output.abs() + 32768) // 65536)
    return result.clamp(-26000, 26000).cpu().tolist(), torch.cuda.get_device_name(0)


def verify(read, use_gpu=True):
    payload = []
    for path, expected in FILES.items():
        content = read(path)
        if hashlib.sha256(content).hexdigest() != expected:
            raise ValueError(f"Invalid digest for {path}")
        payload.append(content)
    raw = payload[0]
    assert hashlib.sha256(raw[:-64]).hexdigest().encode() == raw[-64:]
    table = list(struct.iter_unpack("<64h", raw[48:-64]))
    intercept = struct.unpack_from("<i", raw, 44)[0]
    items = [inputs(line.split('|')[-1]) for block in payload[1:] for line in block.decode().splitlines()]
    assert len(items) == 480
    reference = [scalar(item, table, intercept) for item in items]
    digest = hashlib.sha256(struct.pack("<480i", *reference)).hexdigest()
    device = "CPU"
    if use_gpu:
        result, device = gpu(items, table, intercept)
        if result != reference:
            raise RuntimeError(f"CPU and GPU disagree on {sum(a != b for a,b in zip(result, reference))} positions")
    report = dict(device=device, positions=len(items), sha256=digest, gpu_verified=use_gpu,
                  model_sha256=raw[-64:].decode())
    print(json.dumps(report, sort_keys=True))
    return report


if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    checked = verify(lambda p: (root / p).read_bytes(), use_gpu="--cpu" not in sys.argv)
    if len(sys.argv) == 3 and sys.argv[1] == "--cpu":
        import subprocess
        positions = b"".join((root / p).read_bytes() for p in list(FILES)[1:])
        values = subprocess.check_output([sys.argv[2], root / next(iter(FILES))], input=positions)
        packed = struct.pack("<480i", *map(int, values.split()))
        if hashlib.sha256(packed).hexdigest() != checked["sha256"]:
            raise ValueError("C++ and Python evaluations disagree")
