"""Run Janus's GPL-3.0-only checker on an explicit public revision.
Source and license at https://github.com/BOSSDOTCOM/Janus
Only published model parameters and two chess fixtures are needed.
"""
from hashlib import sha256
from pathlib import Path
from urllib.request import urlopen
import json

revision = "0b6faedc34c83e9fb000e5e68f7cbbd46e9e0412"
prefix = f"https://raw.githubusercontent.com/BOSSDOTCOM/Janus/{revision}/"


def fetch(path):
    with urlopen(prefix + path, timeout=45) as response:
        return response.read(256 * 1024)


source = fetch("compute/check.py")
if sha256(source).hexdigest() != "844c3c12ec66e5a7be0421b1c70578e6c244b8d13e27a3505dbd14492d936ede":
    raise ValueError("The public checker did not match the pinned revision")
scope = {"__name__": "janus_check"}
exec(compile(source, "compute/check.py", "exec"), scope)
result = scope["verify"](fetch, use_gpu=True)
if not result["gpu_verified"] or result["sha256"] != "0e7e81142c2deceea667d349be778a9aebc91c6f7e54bf0ee244524eb722e163":
    raise ValueError("Expected the same 480 evaluations as the Janus CPU build")
result["revision"] = revision
Path("parity.json").write_text(json.dumps(result, indent=2) + "\n")
