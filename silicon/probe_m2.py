"""
Step 1: measure the real ANE on this Mac and diff it bit-for-bit against oracle/ane_numerics.py.

Every probe is a dot product run as `x[M,K] @ W[K,N]` on the ANE (ANEForge, opt=0 = no graph
rewrites). Inputs/outputs are raw fp16 bit patterns. Results go to silicon/vectors/ so the oracle
can be regression-tested against silicon later.

Run:  .venv/bin/python silicon/probe_m2.py
"""
from __future__ import annotations

import hashlib
import json
import platform
import subprocess
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle.ane_numerics import ane_dot_product  # noqa: E402
from oracle.m2_mac import m2_dot  # noqa: E402

import aneforge as af  # noqa: E402

OUT = ROOT / "silicon" / "vectors"
REPEATS = 50          # determinism check: identical output bytes on every rerun
F = lambda v: int(np.float16(v).view(np.uint16))  # float -> fp16 bits


def run_matmul(x_bits: np.ndarray, w_bits: np.ndarray) -> tuple[np.ndarray, bool, float]:
    """x_bits [M,K], w_bits [K,N] uint16 -> (out_bits [M,N], deterministic, compile_s)."""
    x = af.input(x_bits.shape)
    t0 = time.time()
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")          # precision/dispatch-floor advice, not errors
        model = af.compile(x @ w_bits.view(np.float16), opt=0)
    compile_s = time.time() - t0
    xin = x_bits.view(np.float16)
    first = model(xin).astype(np.float16).view(np.uint16)   # fp32 round-trip of fp16 is exact
    det = all(np.array_equal(first, model(xin).astype(np.float16).view(np.uint16))
              for _ in range(REPEATS - 1))
    model.release()
    return first, det, compile_s


def dot_rows(name: str, rows: list[list[int]], note: str = "", m1: list[float] | None = None) -> list[dict]:
    """Rows of equal length K, each dotted with a ones vector (the paper's reduce_via_matmul)."""
    K = len(rows[0])
    x = np.array(rows, dtype=np.uint16)
    w = np.full((K, 1), F(1.0), dtype=np.uint16)
    out, det, cs = run_matmul(x, w)
    recs = []
    for i, r in enumerate(rows):
        ane = int(out[i, 0])
        orc = ane_dot_product(r, [F(1.0)] * K)
        mdl = m2_dot(r, [F(1.0)] * K)
        recs.append({"probe": name, "row": i, "K": K, "x": "".join(f"{v:04x}" for v in r),
                     "x_sha256": hashlib.sha256(np.array(r, np.uint16).tobytes()).hexdigest(),
                     "w": "ones", "ane": f"{ane:04x}", "oracle": f"{orc:04x}", "match": ane == orc,
                     "m2_model": f"{mdl:04x}", "m2_match": ane == mdl,
                     "deterministic": det, "m1_paper": None if m1 is None else m1[i], "note": note,
                     "compile_s": round(cs, 2)})
    return recs


def h(v: float) -> float:
    return float(np.uint16(v).view(np.float16))


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    one, z = F(1.0), 0
    recs: list[dict] = []

    # A. Reproduce the paper's M1 probes on this chip -------------------------------------------
    Bs = [1024.0, 3000.0, 4090.0, 4096.0, 8000.0, 16000.0, 30000.0]
    m1 = [16, 16, 16, 4, 4, 4, 4]
    recs += dot_rows("table3.1 [B,-B,1]x16", [[F(B), F(-B), one] * 16 for B in Bs], "paper Table 3.1", m1)
    recs += dot_rows("table3.1 [B,1,-B]x16", [[F(B), one, F(-B)] * 16 for B in Bs], "paper: same as above", m1)
    recs += dot_rows("4096 + 1024 ones", [[F(4096.0)] + [one] * 1024], "paper 3.2", [5116])
    recs += dot_rows("16000 ones", [[one] * 16000], "paper 3.2", [16000])
    recs += dot_rows("K=1 ceiling", [[F(32752.0)], [F(32768.0)], [F(-32768.0)], [F(65504.0)]],
                     "paper 3.7: MAC port saturates at 2^15", [32752, float("inf"), float("-inf"), float("inf")])
    recs += dot_rows("K=2 ties/ceiling", [[F(2048.0), one], [F(2050.0), one], [F(16376.0), F(16376.0)],
                                          [F(16384.0), F(16384.0)]],
                     "2048+1 tie: M1 2048, M5 2050", [2048, None, 32752, float("inf")])

    # B. Probes that separate hypotheses the ones-vector table cannot -----------------------------
    recs += dot_rows("interior partial > 2^15", [
        [F(20000.0), F(20000.0), F(-20000.0), F(-20000.0), z, z, z, z],   # inside one tile
        [F(20000.0), F(20000.0), z, z, F(-20000.0), F(-20000.0), z, z],   # across tiles
        [F(30000.0), F(-30000.0), F(30000.0), F(-30000.0), z, z, z, z],
        [F(10000.0), F(10000.0), F(-10000.0), F(-10000.0), z, z, z, z],   # control, stays < 2^15
    ], "paper 3.7 says an interior partial > 2^15 becomes inf even if later cancelled", [None] * 4)

    tiny = F(2.0 ** -14)
    recs += dot_rows("accumulator window", [
        [F(A), z, z, z] + [tiny, z, z, z] * 64 + [F(-A), z, z, z] for A in (256.0, 512.0, 1024.0, 2048.0, 4096.0)
    ], "A + 64 x 2^-14 - A: residue 2^-8 survives only if the accumulator keeps 2^-14 next to A", [None] * 5)

    recs += dot_rows("denormals in MAC", [
        [0x0200, 0x0200, z, z],   # 2^-15 + 2^-15 = 2^-14 (normal) ; M1 flushes inputs -> 0
        [0x0001, z, z, z],
        [0x03FF, 0x0001, z, z],   # sums exactly to the min normal 0x0400
    ], "paper: M1 flushes denormals inside the MAC, M5 keeps them, M2 never measured", [0, 0, 0])

    # C. Products: K=1 outer products, 256x256 = 65,536 MAC products per dispatch ----------------
    rng = np.random.default_rng(2026)
    def rand_fp16(n, lo, hi):             # finite normals with |v| in [2^lo, 2^hi)
        e = rng.integers(15 + lo, 15 + hi, n)
        return ((rng.integers(0, 2, n) << 15) | (e << 10) | rng.integers(0, 1024, n)).astype(np.uint16)
    def products(name, xs, ws, note):
        prod, det, cs = run_matmul(xs.reshape(-1, 1), ws.reshape(1, -1))
        orc = np.array([[ane_dot_product([int(a)], [int(b)]) for b in ws] for a in xs], dtype=np.uint16)
        mdl = np.array([[m2_dot([int(a)], [int(b)]) for b in ws] for a in xs], dtype=np.uint16)
        np.savez_compressed(OUT / f"m2_products_{name}.npz", x=xs, w=ws, ane=prod, oracle=orc, m2_model=mdl)
        mo, mm = int((prod != orc).sum()), int((prod != mdl).sum())
        recs.append({"probe": f"K=1 products {name}", "K": 1, "ane": f"{int(prod[0, 0]):04x}",
                     "oracle": f"{int(orc[0, 0]):04x}", "match": mo == 0, "mismatches": mo,
                     "m2_model": f"{int(mdl[0, 0]):04x}", "m2_match": mm == 0, "m2_mismatches": mm,
                     "deterministic": det, "note": note, "compile_s": round(cs, 2)})
    xs, ws = rand_fp16(256, -7, 7), rand_fp16(256, -7, 7)
    xs[0], ws[0] = 0x3C01, 0x3E01         # (1+2^-10)(1.5+2^-10): oracle 0x3E03, exact-to-12-bits 0x3E02
    products("k1", xs, ws, "|x|,|w| in [2^-7,2^7); [0,0] is 0x3C01*0x3E01")
    products("small_w", rand_fp16(256, -4, 1), rand_fp16(256, -12, -7),
             "does the 2^-16 step scale with the weights? products in [2^-16, 2^-6)")

    # D. Open questions of the fixed-point model (oracle/m2_mac.py) ---------------------------
    A0 = 0x00A0                           # 0.625 * 2^-16
    recs += dot_rows("grid: per-product vs sum", [
        [A0, A0, z, z, z, z, z, z],       # per-product rounding: 2 units (0x0200); exact sum: 1 unit (0x0100)
        [A0, z, z, z, A0, z, z, z],       # same, across tiles
        [A0, A0, A0, A0, z, z, z, z],     # per-product 4 units; tile-exact 2.5 -> 3 units
    ], "x = 0.625 * 2^-16", [None] * 3)
    recs += dot_rows("K=1 denormal out / specials", [[0x0040], [0x0080], [0x00C0], [0x7E00], [0x7C00], [0xFC00]],
                     "inputs 2^-18, 2^-17, 3*2^-18 (0.25/0.5/0.75 grid steps); NaN, +inf, -inf", [None] * 6)
    recs += dot_rows("NaN sign", [[0xFE00, z, z, z], [0x7E00, z, z, z], [0xFE00, one, z, z], [0xFE00, 0x7C00, z, z],
                                [0x7E00, 0xFC00, z, z], [0xFE00, 0xFE00, z, z]],
                     "M2: NaN acts as inf with its own sign (paper M1: always +inf)", [None] * 6)
    recs += dot_rows("K=2 tie rule / sign", [[F(2052.0), one], [F(-2048.0), F(-1.0)], [F(-20000.0), F(-20000.0)]],
                     "2053: RNE 2052, ties-away 2054; -2049; -40000 overflow sign", [None] * 3)

    arch = subprocess.run(["ioreg", "-r", "-c", "H11ANEIn", "-d", "1", "-w0"], capture_output=True, text=True).stdout
    arch = arch.split('ArchitectureTypeStr"="')[1].split('"')[0] if 'ArchitectureTypeStr"="' in arch else "unknown"
    meta = {"chip": platform.processor() or platform.machine(), "ane_arch": arch,
            "macos": platform.mac_ver()[0], "aneforge": af.__version__, "repeats": REPEATS,
            "date": time.strftime("%Y-%m-%d %H:%M:%S")}
    (OUT / "m2_probes.json").write_text(json.dumps({"meta": meta, "probes": recs}, indent=1))

    print(f"ANE {meta['ane_arch']}  macOS {meta['macos']}  aneforge {meta['aneforge']}\n")
    print(f"{'probe':30} {'row':>3}  {'ANE':>11} {'oracle':>11} {'m2_model':>11} {'M1 paper':>9}  orc  m2  det")
    for r in recs:
        a, o, m = (h(int(r[k], 16)) for k in ("ane", "oracle", "m2_model"))
        p = r.get("m1_paper"); p = "" if p is None else p
        extra = (f"  mismatches oracle {r['mismatches']} / m2_model {r['m2_mismatches']} of 65536"
                 if "mismatches" in r else "")
        print(f"{r['probe']:30} {r.get('row', ''):>3}  {a:>11.6g} {o:>11.6g} {m:>11.6g} {p!s:>9}  "
              f"{'Y' if r['match'] else 'N':>3}  {'Y' if r['m2_match'] else 'N':>2}  "
              f"{'Y' if r['deterministic'] else 'N':>3}{extra}")
    print(f"\noracle/ane_numerics.py matches {sum(r['match'] for r in recs)}/{len(recs)}; "
          f"oracle/m2_mac.py matches {sum(r['m2_match'] for r in recs)}/{len(recs)}; "
          f"{sum(not r['deterministic'] for r in recs)} non-deterministic. Saved to {OUT}")


if __name__ == "__main__":
    main()
