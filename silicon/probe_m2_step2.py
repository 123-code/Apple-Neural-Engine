"""
Step 2: does oracle/m2_mac.py hold for general dot products and convolutions?

  A. x[M,K] @ W[K,N] with random activations AND random weights, K from 2 to 16384
     (large K is where the compiler may split the reduction into passes)
  B. summation-order probes: partials that overflow in some orders but not in index order
  C. convolutions: 1x1, 3x3 s1 with many channels (Winograd candidate), 3x3 small, 3x3 s2, depthwise

Model: oracle/m2_mac.py (scalar m2_dot, vectorized matmul_np/conv_np).
Run:  .venv/bin/python silicon/probe_m2_step2.py
"""
from __future__ import annotations

import json
import sys
import time
import warnings
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle.m2_mac import m2_dot, matmul_np as model_matmul, conv_np  # noqa: E402

import aneforge as af  # noqa: E402

OUT = ROOT / "silicon" / "vectors"
rng = np.random.default_rng(7)


def rand_fp16(shape, lo, hi, p_zero=0.02, p_denorm=0.02):
    e = rng.integers(15 + lo, 15 + hi, shape)
    b = (rng.integers(0, 2, shape) << 15) | (e << 10) | rng.integers(0, 1024, shape)
    u = rng.random(shape)
    b = np.where(u < p_zero, 0, b)
    b = np.where((u >= p_zero) & (u < p_zero + p_denorm), (b & 0x8000) | rng.integers(1, 1024, shape), b)
    return b.astype(np.uint16)


def compile_run(graph_out, *inputs):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        t0 = time.time(); model = af.compile(graph_out, opt=0); cs = time.time() - t0
    feed = [i.view(np.float16) for i in inputs]
    a = model(*feed).astype(np.float16).view(np.uint16)
    det = all(np.array_equal(a, model(*feed).astype(np.float16).view(np.uint16)) for _ in range(9))
    model.release()
    return a, det, cs


results = []


def record(name, ane, mdl, det, cs, **extra):
    mism = int((ane != mdl).sum())
    ulps = np.abs(ane.astype(np.int64) - mdl.astype(np.int64))      # same sign -> bit distance = ulps
    results.append({"test": name, "outputs": int(ane.size), "mismatches": mism,
                    "max_bit_distance": int(ulps.max()), "deterministic": det,
                    "compile_s": round(cs, 2), **extra})
    print(f"{name:42} {ane.size:6d} outputs  mismatches {mism:5d}  max |bits| {int(ulps.max()):4d}  "
          f"det {'Y' if det else 'N'}  ({cs:.1f}s compile)", flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)

    # self-check: vectorized model == scalar reference
    xs = rand_fp16((8, 37), -8, 4); ws = rand_fp16((37, 8), -8, 2)
    ref = np.array([[m2_dot(list(map(int, xs[i])), list(map(int, ws[:, j]))) for j in range(8)] for i in range(8)])
    assert np.array_equal(model_matmul(xs, ws), ref), "vectorized model disagrees with m2_dot"

    # A. random x random, many K -----------------------------------------------------------------
    for K in (2, 3, 5, 8, 16, 31, 64, 127, 256, 1024, 2048, 4096, 8192, 16384):
        M = N = 32 if K <= 4096 else 16
        x = rand_fp16((M, K), -8, 3); w = rand_fp16((K, N), -8, 1)
        xi = af.input((M, K))
        ane, det, cs = compile_run(xi @ w.view(np.float16), x)
        mdl = model_matmul(x, w)
        np.savez_compressed(OUT / f"step2_matmul_K{K}.npz", x=x, w=w, ane=ane, m2_model=mdl)
        record(f"matmul random x random K={K}", ane, mdl, det, cs)

    # B. summation order: overflow depends on which partials exist -------------------------------
    P, Nn = 20000.0, -20000.0
    f = lambda v: int(np.float16(v).view(np.uint16))
    K = 256
    rows = []
    def row(pairs):
        r = [0] * K
        for i, v in pairs: r[i] = f(v)
        return r
    rows.append(row([(0, P), (1, Nn), (4, P), (5, Nn)]))          # index order never > 2^15; lanes k%4 would hit 40000
    rows.append(row([(0, P), (128, P), (1, Nn), (129, Nn)]))      # index order fine; chunks of 128 summed per lane?
    rows.append(row([(0, P), (255, Nn), (127, P), (128, Nn)]))    # index order: 20000, 40000 at 127 -> inf
    rows.append(row([(0, P), (1, P), (2, Nn), (3, Nn)]))          # control: overflows in every order
    rows.append(row([(3, P), (4, Nn), (7, P), (8, Nn)]))          # pairs straddle 4-lane tile boundaries
    x = np.array(rows, dtype=np.uint16); w = np.full((K, 1), f(1.0), dtype=np.uint16)
    xi = af.input(x.shape)
    ane, det, cs = compile_run(xi @ w.view(np.float16), x)
    mdl = model_matmul(x, w)
    np.savez_compressed(OUT / "step2_order.npz", x=x, w=w, ane=ane, m2_model=mdl)
    record("summation order probes (K=256)", ane, mdl, det, cs,
           ane_values=[float(np.uint16(v).view(np.float16)) for v in ane[:, 0]],
           model_values=[float(np.uint16(v).view(np.float16)) for v in mdl[:, 0]])

    # C. convolutions ------------------------------------------------------------------------------
    def conv_case(name, Cin, Cout, H, k, stride, pad, groups=1):
        x = rand_fp16((1, Cin, H, H), -6, 2); w = rand_fp16((Cout, Cin // groups, k, k), -6, 0)
        xi = af.input(x.shape)
        ane, det, cs = compile_run(af.conv(xi, w.view(np.float16), stride=stride, pad=pad, groups=groups), x)
        mdl = conv_np(x, w, stride, pad, groups)
        cg = Cin // groups
        np.savez_compressed(OUT / f"step2_conv_{name}.npz", x=x, w=w, ane=ane, m2_model=mdl,
                            stride=stride, pad=pad, groups=groups)
        record(f"conv {name} (K={cg * k * k})", ane, mdl, det, cs)

    conv_case("1x1_c64", 64, 16, 8, 1, 1, 0)
    conv_case("3x3_s1_c64", 64, 32, 16, 3, 1, 1)
    conv_case("3x3_s1_c4", 4, 8, 8, 3, 1, 1)
    conv_case("3x3_s2_c32", 32, 16, 16, 3, 2, 1)
    conv_case("3x3_depthwise_c16", 16, 16, 8, 3, 1, 1, groups=16)

    (OUT / "step2_summary.json").write_text(json.dumps(results, indent=1))
    tot = sum(r["outputs"] for r in results); bad = sum(r["mismatches"] for r in results)
    print(f"\nm2_model vs silicon: {bad} mismatches / {tot} outputs across {len(results)} tests")


if __name__ == "__main__":
    main()
