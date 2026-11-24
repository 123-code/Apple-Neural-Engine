"""
Step 3a: what happens after the M2 accumulator? (read-only measurement; no RTL involved)

  A. matmul + bias / + scale / + relu: test rounding hypotheses for each epilogue op
  B. activations on all 65,536 fp16 inputs, standalone and fused after a matmul (x @ [[1]]),
     to see whether the epilogue uses the same table as the standalone op

Run:  .venv/bin/python silicon/probe_m2_epilogue.py
"""
from __future__ import annotations

import json
import math
import sys
import warnings
from fractions import Fraction as Fr
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle.m2_mac import GRID, m2_dot, product_units_np  # noqa: E402

import aneforge as af  # noqa: E402

OUT = ROOT / "silicon" / "vectors"
rng = np.random.default_rng(3)
ALL = np.arange(65536, dtype=np.uint16)


def run(graph_out, x_bits):
    """Compile (opt=0) and run once; raw fp16 bits in and out."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = af.compile(graph_out, opt=0)
    name = m._inputs[0][0]
    out = m._prog.eval({name: x_bits.view(np.float16)})[m._out_name].view(np.uint16).copy()
    m.release()
    return out


def f16_val(b: int) -> Fr:
    s, e, m = b >> 15 & 1, b >> 10 & 31, b & 1023
    v = Fr(m, 1 << 24) if e == 0 else Fr(1024 | m, 1 << 10) * Fr(2) ** (e - 15)
    return -v if s else v


def to_f16(v: Fr, tie: str) -> int:
    """Exact rational -> fp16 bits (full fp16 range incl. denormals, overflow -> inf)."""
    if v == 0:
        return 0
    s = 0x8000 if v < 0 else 0; a = abs(v)
    e = a.numerator.bit_length() - a.denominator.bit_length()
    if Fr(2) ** e > a: e -= 1
    q = Fr(2) ** (max(e, -14) - 10)
    n, r = divmod(a, q)
    if r * 2 > q or (r * 2 == q and (tie == "away" or n % 2)): n += 1
    v2 = n * q
    if v2 >= 65520: return s | 0x7C00
    return s | int(np.float16(float(v2)).view(np.uint16))


def rand_fp16(shape, lo, hi):
    e = rng.integers(15 + lo, 15 + hi, shape)
    return ((rng.integers(0, 2, shape) << 15) | (e << 10) | rng.integers(0, 1024, shape)).astype(np.uint16)


def epilogue_tests(report):
    M, K, N = 64, 16, 64
    x = rand_fp16((M, K), -6, 3); w = rand_fp16((N, K), -6, 1)          # linear weight is [out, in]
    acc = product_units_np(x[:, None, :], w[None, :, :]).sum(-1)         # exact accumulator, units of 2^-16
    assert np.abs(acc).max() < 1 << 31
    A = [[Fr(int(acc[i, j]), 1 << GRID) for j in range(N)] for i in range(M)]
    acc16 = [[to_f16(A[i][j], "away") for j in range(N)] for i in range(M)]  # == m2 MAC output

    def score(name, ane, hyps):
        res = {h: int(sum(ane[i, j] != f(i, j) for i in range(M) for j in range(N))) for h, f in hyps.items()}
        report[name] = res
        print(f"{name:34}", "  ".join(f"{h}: {n:4d}" for h, n in res.items()), flush=True)

    for label, bias in (("bias (fp16-exact values)", rand_fp16((N,), -4, 4)),
                        ("bias (needs fp32 precision)", None)):
        if bias is None:
            bf = (rng.standard_normal(N) * 3).astype(np.float32)          # not fp16-representable
        else:
            bf = bias.view(np.float16).astype(np.float32)
        b16r = [int(np.float16(v).view(np.uint16)) for v in bf]             # fp32 -> fp16 RNE
        xi = af.input((M, K))
        ane = run(xi.linear(w.view(np.float16), bias=bf), x)
        score(label, ane, {
            "fp16(acc16+b16) RNE": lambda i, j: to_f16(f16_val(acc16[i][j]) + f16_val(b16r[j]), "even"),
            "fp16(acc16+b16) away": lambda i, j: to_f16(f16_val(acc16[i][j]) + f16_val(b16r[j]), "away"),
            "fp16(acc+b16) away": lambda i, j: to_f16(A[i][j] + f16_val(b16r[j]), "away"),
            "fp16(acc+b32) away": lambda i, j: to_f16(A[i][j] + Fr(float(bf[j])), "away"),
        })
        np.savez_compressed(OUT / f"epi_{'bias16' if bias is not None else 'bias32'}.npz",
                            x=x, w=w, bias_f32=bf, ane=ane)

    for s in (0.3, 1.7, -2.5):
        s16 = int(np.float16(s).view(np.uint16))
        xi = af.input((M, K))
        ane = run((xi @ np.ascontiguousarray(w.T).view(np.float16)) * s, x)
        score(f"scale x{s}", ane, {
            "fp16(acc16*s16) RNE": lambda i, j: to_f16(f16_val(acc16[i][j]) * f16_val(s16), "even"),
            "fp16(acc16*s16) away": lambda i, j: to_f16(f16_val(acc16[i][j]) * f16_val(s16), "away"),
            "fp16(acc*s16) away": lambda i, j: to_f16(A[i][j] * f16_val(s16), "away"),
        })

    xi = af.input((M, K))
    ane = run((xi @ np.ascontiguousarray(w.T).view(np.float16)).relu(), x)
    score("relu", ane, {"relu(acc16)": lambda i, j: acc16[i][j] if not acc16[i][j] >> 15 else 0})


REF = {"sigmoid": lambda v: 1 / (1 + math.exp(-v)), "tanh": math.tanh, "exp": math.exp,
       "gelu": lambda v: 0.5 * v * (1 + math.erf(v / math.sqrt(2))), "silu": lambda v: v / (1 + math.exp(-v)),
       "relu": lambda v: max(v, 0.0), "softplus": lambda v: math.log1p(math.exp(v)) if v < 30 else v,
       "erf": math.erf}


def activation_tests(report):
    xs = ALL.reshape(16, 4096)
    for act, ref in REF.items():
        xi = af.input(xs.shape)
        stand = run(getattr(xi, act)(), xs).reshape(-1)
        xi = af.input((16, 4096, 1))
        fused = run(getattr(xi @ np.array([[1.0]], np.float16), act)(), xs.reshape(16, 4096, 1)).reshape(-1)
        mac_in = np.array([m2_dot([int(b)], [0x3C00]) for b in ALL], dtype=np.uint16)
        same = int((fused != stand[mac_in]).sum())                     # fused == standalone(MAC output)?
        np.savez_compressed(OUT / f"act_{act}.npz", x=ALL, standalone=stand, fused_after_matmul=fused)
        fin = np.isfinite(ALL.view(np.float16)) & (np.abs(ALL.view(np.float16).astype(np.float64)) < 16)
        vals = ALL.view(np.float16).astype(np.float64)
        out = stand.view(np.float16).astype(np.float64)
        err = [abs(out[i] - ref(vals[i])) for i in np.flatnonzero(fin) if math.isfinite(out[i])]
        land = {k: float(stand[v].view(np.float16)) for k, v in
                (("f(0)", 0x0000), ("f(-0)", 0x8000), ("f(+inf)", 0x7C00), ("f(-inf)", 0xFC00), ("f(NaN)", 0x7E00))}
        nan_out = int(np.isnan(stand.view(np.float16)).sum())
        report[f"act_{act}"] = {"fused_vs_standalone_mismatches": same, "max_abs_err_|x|<16": max(err),
                                "nan_outputs": nan_out, **land}
        print(f"{act:9} fused!=standalone(MAC out): {same:5d}   max|err| (|x|<16) {max(err):.3g}   "
              f"NaN outs {nan_out}   " + "  ".join(f"{k}={v:.6g}" for k, v in land.items()), flush=True)


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    report = {}
    print("A. epilogue after the MAC (mismatches out of 4096 per hypothesis)")
    epilogue_tests(report)
    print("\nB. activations, all 65,536 inputs")
    activation_tests(report)
    (OUT / "epilogue_summary.json").write_text(json.dumps(report, indent=1))
