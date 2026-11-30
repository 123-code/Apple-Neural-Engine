"""
Bit-exact check of mac_engine on the Tang Nano 20K (fpga/top.sv) against the M2 ANE.

  replay  every output measured on the M2 ANE in silicon/vectors/ (no sampling), board vs silicon
  random  random dots (NaN/inf/denormals/overflow, bias/gain/relu), board vs oracle/m2_mac.py
  live    fresh random graphs run now on this Mac's ANE (aneforge) and on the board, board vs ANE

Run: make -C fpga flash && .venv/bin/python fpga/verify.py [replay] [random] [live]
"""
import json
import os
import sys
import time
from pathlib import Path

import numpy as np
import serial

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from oracle.m2_epilogue import fp16_mul_away, m2_dot_bias  # noqa: E402

V = ROOT / "silicon" / "vectors"
PORT = os.environ.get("PORT", "/dev/cu.usbserial-20250303171")   # higher-numbered = BL616 UART side
BAUD = int(os.environ.get("BAUD", 1_500_000))                     # must match fpga/Makefile C (27e6 / C)
ONE = 0x3C00
CFG = np.dtype([("b", "<u2"), ("g", "<u2"), ("a", "u1")])


class Board:
    # The BL616 USB bridge drops FPGA->host bytes when more than ~10 results come back while the
    # host is still streaming in (measured: 10 in flight 0 loss, 20 lose all past ~10). So send at
    # most CHUNK dots, read their results, repeat. A dropped byte shows up as a short read -> retry.
    CHUNK = 8

    def __init__(self):
        self.ser = serial.Serial(PORT, BAUD, timeout=1)
        self.retries = 0

    def run(self, X, W, bias=0, gain=ONE, act=0):
        """D dot products of equal length K: X, W [D, K] fp16 bits -> [D] fp16 bits."""
        X = np.atleast_2d(np.asarray(X, np.uint16)); W = np.atleast_2d(np.asarray(W, np.uint16))
        D, K = X.shape; nb = -(-K // 4)
        X = np.pad(X, ((0, 0), (0, 4 * nb - K))).astype("<u2"); W = np.pad(W, ((0, 0), (0, 4 * nb - K))).astype("<u2")
        cfg = np.zeros(D, CFG); cfg["b"], cfg["g"], cfg["a"] = bias, gain, act
        f = np.zeros((D, 6 + 17 * nb), np.uint8)
        f[:, 0] = 1; f[:, 1:6] = cfg.view(np.uint8).reshape(D, 5)
        beats = f[:, 6:].reshape(D, nb, 17)
        beats[:, :, 0] = 2; beats[:, -1, 0] = 3
        beats[:, :, 1:9] = X.view(np.uint8).reshape(D, nb, 8)
        beats[:, :, 9:] = W.view(np.uint8).reshape(D, nb, 8)
        out = np.empty(D, np.uint16)
        for i in range(0, D, self.CHUNK):
            out[i:i + self.CHUNK] = self._xfer(f[i:i + self.CHUNK].tobytes(), min(self.CHUNK, D - i))
        return out

    def _xfer(self, data, n):
        for _ in range(4):
            self.ser.reset_input_buffer()
            self.ser.timeout = 1.5 * len(data) * 10 / BAUD + 0.2
            self.ser.write(data)
            r = self.ser.read(2 * n)
            if len(r) == 2 * n:
                return np.frombuffer(r, "<u2")
            self.retries += 1
            time.sleep(0.05)                                          # idle > 4.9 ms resyncs the parser
        raise RuntimeError(f"board returned {len(r)}/{2 * n} bytes 4x in a row (baud/bitstream mismatch?)")


class Tally:
    def __init__(self): self.g = {}

    def add(self, group, got, exp, ref_name="ANE"):
        got, exp = np.asarray(got, np.uint16).ravel(), np.asarray(exp, np.uint16).ravel()
        g = self.g.setdefault((group, ref_name), [0, 0, None, ref_name]); g[0] += int((got != exp).sum()); g[1] += got.size
        if g[2] is None and (got != exp).any():
            i = int(np.flatnonzero(got != exp)[0]); g[2] = f"#{i}: expected {exp[i]:04x} got {got[i]:04x}"

    def report(self):
        bad = 0
        for (k, _), (m, n, first, ref) in self.g.items():
            who = "oracle==ANE" if ref == "oracle" and k.startswith("live") else f"board=={ref}"
            print(f"  {k:40} {who:13} {n - m:7d}/{n:<7d}" + (f"   first: {first}" if first else ""))
            bad += m
        return bad


def expected(x, w, b=0, g=ONE, relu=False):
    y = fp16_mul_away(m2_dot_bias(list(map(int, x)), list(map(int, w)), int(b)), int(g))
    return 0 if relu and y >> 15 else y


def matmul_pairs(x, w):
    """x [M,K], w [K,N] -> X, W [M*N, K], row-major (i, j)."""
    M, N = x.shape[0], w.shape[1]
    return np.repeat(x, N, axis=0), np.tile(w.T, (M, 1))


def conv_pairs(d):
    x, w = d["x"], d["w"]; st, pd, g = int(d["stride"]), int(d["pad"]), int(d["groups"])
    Cout, cg, k, _ = w.shape; Ho, Wo = d["ane"].shape[2:]
    xp = np.pad(x[0], ((0, 0), (pd, pd), (pd, pd)))
    X, W = [], []
    for co in range(Cout):
        gi = co // (Cout // g)
        for i in range(Ho):
            for j in range(Wo):
                X.append(xp[gi * cg:(gi + 1) * cg, i * st:i * st + k, j * st:j * st + k].reshape(-1))
                W.append(w[co].reshape(-1))
    return np.array(X), np.array(W), d["ane"][0].reshape(-1)


def replay(bd, t):
    f16 = lambda v: int(np.float16(v).view(np.uint16))
    for r in json.loads((V / "m2_probes.json").read_text())["probes"]:
        if isinstance(r.get("x"), str):
            x = [int(r["x"][i:i + 4], 16) for i in range(0, len(r["x"]), 4)]
            t.add("probes (paper/edge rows)", bd.run([x], [[ONE] * len(x)]), [int(r["ane"], 16)])
    for f in sorted(V.glob("m2_products_*.npz")):
        d = np.load(f); X, W = matmul_pairs(d["x"][:, None], d["w"][None, :])
        t.add(f"products {f.stem[12:]} (K=1)", bd.run(X, W), d["ane"])
    for f in sorted(V.glob("step2_matmul_*.npz"), key=lambda p: int(p.stem.split("K")[1])) + [V / "step2_order.npz"]:
        d = np.load(f)
        t.add(f"matmul {f.stem[13:] or 'order'} {d['ane'].shape}", bd.run(*matmul_pairs(d["x"], d["w"])), d["ane"])
    for f in sorted(V.glob("step2_conv_*.npz")):
        X, W, exp = conv_pairs(np.load(f))
        t.add(f"conv {f.stem[11:]} (K={X.shape[1]})", bd.run(X, W), exp)
    for name in ("epi_bias16", "epi_bias32", "epi_bias_tiny"):
        d = np.load(V / f"{name}.npz"); M = d["x"].shape[0]
        b16 = d["bias16"] if "bias16" in d else d["bias_f32"].astype(np.float16).view(np.uint16)
        X, W = matmul_pairs(d["x"], d["w"].T)
        t.add(f"bias {name[4:]}", bd.run(X, W, bias=np.tile(b16, M)), d["ane"])
    for f in sorted(V.glob("epi_scale_*.npz")):
        d = np.load(f)
        t.add("scale (gain_in)", bd.run(*matmul_pairs(d["x"], d["w"]), gain=int(d["scale16"])), d["ane"])
    q = json.loads((V / "open_questions.json").read_text())
    rows = [[f16(a), f16(b)] for a, b in [[20000, -20000], [-20000, 20000], [10000, 10000], [30000, -30000]]]
    t.add("bias before products (overflow)", bd.run(rows, [[ONE] * 2] * 4, bias=f16(20000)),
          [f16(v) for v in q["bias_position"]["ane"]])
    rows = [[f16(20000), f16(20000), 0xFC00, 0], [f16(20000), f16(20000), 0x7C00, 0],
            [0xFC00, f16(20000), f16(20000), 0], [f16(-20000), f16(-20000), 0x7C00, 0]]
    t.add("overflow then inf", bd.run(rows, [[ONE] * 4] * 4), [f16(v) for v in q["overflow_then_inf"]["ane"]])
    d = np.load(V / "act_relu.npz")
    t.add("relu, all 65536 inputs (fused)", bd.run(d["x"][:, None], np.full((65536, 1), ONE), act=1),
          d["fused_after_matmul"])


def random_vs_oracle(bd, t, n_per_k=1000):
    rng = np.random.default_rng(int(os.environ.get("SEED", 2026)))
    for K in (1, 2, 3, 4, 5, 8, 16, 33, 64, 200, 1000):
        ranges = np.array([(0, 0xFFFF), (0x2000, 0x5800), (0x0000, 0x0400), (0x7000, 0x7BFF)])
        lo, hi = ranges[rng.integers(4, size=2 * n_per_k)].T
        sgn = rng.integers(0, 2, (2, n_per_k, K)) << 15
        X = (rng.integers(lo[:n_per_k, None], hi[:n_per_k, None] + 1, (n_per_k, K)) ^ sgn[0]).astype(np.uint16)
        W = (rng.integers(lo[n_per_k:, None], hi[n_per_k:, None] + 1, (n_per_k, K)) ^ sgn[1]).astype(np.uint16)
        b = np.where(rng.random(n_per_k) < 0.5, 0, rng.integers(0, 0x10000, n_per_k)).astype(np.uint16)
        g = np.where(rng.random(n_per_k) < 0.5, ONE, rng.integers(0, 0x10000, n_per_k)).astype(np.uint16)
        a = (rng.random(n_per_k) < 0.3).astype(np.uint8)
        exp = [expected(X[i], W[i], b[i], g[i], a[i]) for i in range(n_per_k)]
        t.add(f"random K={K} (NaN/inf/denorm/ovf, bias/gain/relu)", bd.run(X, W, b, g, a), exp, "oracle")


def live(bd, t):
    import aneforge as af
    from silicon.probe_m2_step2 import compile_run, rand_fp16
    from oracle.m2_mac import matmul_np
    rng = np.random.default_rng(int(time.time()))
    import silicon.probe_m2_step2 as p; p.rng = rng                   # fresh inputs every run

    def check(name, ane, X, W, oracle=None, **kw):
        t.add(f"live {name}", bd.run(X, W, **kw), ane)
        if oracle is not None:
            t.add(f"live {name}", oracle, ane, "oracle")
        print(f"    {name}: done", flush=True)

    # (K, M, x exponent range, w exponent range); the last case drives the accumulator past 2^15
    for K, M, xe, we in [(1, 32, (-14, 15), (-14, 15)), (3, 32, (-8, 3), (-8, 1)), (4, 32, (-8, 3), (-8, 1)),
                         (7, 32, (-12, 8), (-12, 1)), (64, 32, (-8, 3), (-8, 1)), (513, 32, (-8, 3), (-8, 1)),
                         (4096, 16, (-8, 3), (-8, 1)), (256, 16, (6, 14), (-1, 1))]:
        x = rand_fp16((M, K), *xe); w = rand_fp16((K, M), *we)
        ane, det, _ = compile_run(af.input((M, K)) @ w.view(np.float16), x)
        assert det, "ANE output not deterministic"
        check(f"matmul K={K}", ane.ravel(), *matmul_pairs(x, w), oracle=matmul_np(x, w).ravel())
    M, K, N = 32, 16, 32
    x = rand_fp16((M, K), -6, 3); w = rand_fp16((N, K), -6, 1); b = rand_fp16((N,), -4, 6)
    ane, _, _ = compile_run(af.input((M, K)).linear(w.view(np.float16), bias=b.view(np.float16).astype(np.float32)), x)
    check("linear + bias", ane.ravel(), *matmul_pairs(x, w.T), bias=np.tile(b, M))
    for s in (0.3, -2.5, 7.0):
        s16 = int(np.float16(s).view(np.uint16))
        ane, _, _ = compile_run((af.input((M, K)) @ np.ascontiguousarray(w.T).view(np.float16)) * s, x)
        check(f"matmul * {s}", ane.ravel(), *matmul_pairs(x, w.T), gain=s16)
    ane, _, _ = compile_run((af.input((M, K)) @ np.ascontiguousarray(w.T).view(np.float16)).relu(), x)
    check("matmul relu", ane.ravel(), *matmul_pairs(x, w.T), act=1)


if __name__ == "__main__":
    modes = sys.argv[1:] or ["replay", "random", "live"]
    bd, t = Board(), Tally()
    probe = bd.run([[ONE]], [[ONE]])                                  # 1 * 1
    assert probe[0] == ONE, f"board link check: 1*1 returned {probe[0]:04x}"
    for m in modes:
        t0 = time.time(); print(f"== {m}", flush=True)
        {"replay": replay, "random": random_vs_oracle, "live": live}[m](bd, t)
        print(f"   ({time.time() - t0:.0f}s)", flush=True)
    bad = t.report()
    print(f"  (link retries: {bd.retries})")
    print("PASS: board bit-exact" if bad == 0 else f"FAIL: {bad} mismatches")
    sys.exit(bad != 0)
