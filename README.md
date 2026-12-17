# Janus

[![Verify Janus](https://github.com/BOSSDOTCOM/Janus/actions/workflows/verify.yml/badge.svg)](https://github.com/BOSSDOTCOM/Janus/actions/workflows/verify.yml)

Janus is a CPU chess research project. It includes a conventional UCI player, an experimental 64-channel neural player, Axiom research tools and the source for the experiments that led here. The long-term question is which representations and search algorithms buy the strongest play at a fixed thinking time.

## Build and play

Use CMake 3.20+, a C++20 compiler, Python 3.9+ and a little-endian x86-64 machine. On Ubuntu, install g++, cmake, python3 and libssl-dev. On Windows use LLVM-MinGW and Ninja, with `-G Ninja` on the configure command. The default build uses portable instructions.

~~~sh
cmake -S . -B build -DCMAKE_BUILD_TYPE=Release
cmake --build build --parallel 3
ctest --test-dir build --output-on-failure
./build/janus-n64 E20/fits/f00/Neural/model.jn
~~~

For the conventional 0.1 player use `./build/janus-uci` without a model. For Windows add `.exe`. The neural program takes the model file as its first argument. Give a chess GUI an absolute model path if its working directory differs. For an interactive check send `uci`, `isready`, `position startpos` and `go depth 4` on separate lines. Wait for `bestmove` before sending `quit`.

## Verification and compute

[GitHub Actions](https://github.com/BOSSDOTCOM/Janus/actions/workflows/verify.yml) builds with GCC and Clang on Ubuntu on pushes to main, pull requests and manual dispatch. The workflow runs move generation, rule, tactical, protocol, corrupt-model and score checks. It needs only read access. No external service credentials are used in CI.

The portable C++ and Python implementations must agree on 480 evaluation positions. Run `python3 compute/check.py --cpu` for the Python reference, or `python3 compute/check.py` with PyTorch and CUDA for a GPU comparison. The GPU test checks exact scores. It makes no claim about playing strength or GPU throughput.

### Kaggle

The [public Kaggle GPU test](https://www.kaggle.com/code/bossdotcom/janus-chess-n64-gpu-check) runs independently of Actions. Its small launcher checks the SHA-256 of a pinned public checker before execution. The checker verifies every model and fixture digest before use. The job reads public files, compares CUDA and CPU scores and produces a single JSON result. Its first revision contains the same checker and inputs as this checkout.

To compare the published result with your checkout using an authenticated Kaggle CLI, run these commands from the repository root. They do not start a GPU session.

~~~sh
kaggle kernels output bossdotcom/janus-chess-n64-gpu-check -p out/remote --file-pattern parity.json
python3 compute/receipt.py out/remote/parity.json
~~~

The project maintainer can dispatch another bounded test with `kaggle kernels push -p compute/kaggle --accelerator NvidiaTeslaT4 -t 300`. Forks should first set their own account and unique slug in the metadata. Review the code and privacy setting before upload. The job is public. Keep access tokens outside this directory. Only explicit pushes to Kaggle consume GPU time.

## Source map

| Path | Contents |
| --- | --- |
| `engine/` and `engine/v01/` | Chess rules, move generation, search and conventional player |
| `E20/` | N64 trainer, network arithmetic and player adapter. The CMake target `janus-train` builds the experimental trainer. |
| `E20/fits/` | Original exported weights for 24 training runs with three evaluator variants. The N64 executable accepts the Neural files. The demonstration fit is f00. |
| `axiom/` | Generators, selection experiments and exact checks |
| `lab/` and `tests/` | Laboratory programs and regression tests |
| `E1/` through `E21/` | Historical research source snapshots. E21 is preliminary. |

This is a source distribution. The original private Git history, raw game and analyst archives, machine logs, personal paths, vendor packages, credentials and prebuilt executables are excluded. Historical analysis scripts may require the original measurements, Windows tools or other external programs. The supported public build and regression suite are self-contained apart from the dependencies above. New experiments stay separate from the archived comparisons.

## License and provenance

The original code and Janus models here are released under [GNU GPL version 3 only](LICENSE) (SPDX `GPL-3.0-only`). Janus models were trained within this project. Training used positions derived from the [Lichess open database](https://database.lichess.org/) and independent Stockfish analysis. The tactical fixtures use positions and numeric traces with local sequence numbers. We do not include external engine binaries, third-party networks, user records or authentication files. See the [Stockfish project](https://github.com/official-stockfish/Stockfish) for the analyst and its license. Historical research code may refer to external tools with their own licenses.
