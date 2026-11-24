"""
mac_engine vs the M2 silicon (copy to ~/ane/sim/, run: make TOP=mac_engine TEST=test_mac_engine_m2).

Replays measured ANE outputs (silicon/vectors) wherever they exist, and oracle/m2_mac.py elsewhere.
Every group reports its mismatch count instead of stopping at the first one, so it doubles as a
progress meter while the datapath is being rewritten. M2_FULL=1 replays every vector (slow).

Port contract (PLAN.md section 3): unchanged mac_engine ports, new semantics:
  bias_in  -> enters the accumulator at the FIRST beat (rounded to 2^-16)
  gain_in  -> fp16 multiply AFTER conversion, ties away (1.0 = bypass)
  act_mode -> 0 bypass, 1 relu, 2 LUT (not bit-exact yet: not tested here)
"""
import json
import os
import random
import struct
import sys
from pathlib import Path

import cocotb
import numpy as np
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
V = ROOT / "silicon" / "vectors"
from oracle.m2_mac import m2_dot  # noqa: E402

FULL = os.environ.get("M2_FULL") == "1"
ONE = 0x3C00


def expected_dot(x, w, bias=0x0000, gain=ONE, relu=False):
    """Oracle: bias FIRST into the accumulator, convert, scale, relu (PLAN.md section 2)."""
    from oracle.m2_epilogue import fp16_mul_away
    y = m2_dot([bias] + list(x), [ONE] + list(w))        # bias as lane -1 == bias-first (measured)
    y = fp16_mul_away(y, gain)
    return 0x0000 if (relu and y >> 15) else y


def _pack4(v):
    return sum((int(v[i]) & 0xFFFF) << (16 * i) for i in range(4))


async def _reset(dut):
    dut.rst_n.value = 0; dut.valid_in.value = 0; dut.in_last.value = 0
    dut.x_in.value = 0; dut.w_fp16_in.value = 0; dut.w_nibble_in.value = 0
    dut.sparse_mask_in.value = 0xF; dut.weight_fmt.value = 0
    for i in range(16): dut.lut[i].value = 0
    dut.gain_in.value = ONE; dut.bias_in.value = 0; dut.act_mode.value = 0
    dut.lut_scale.value = ONE; dut.lut_offset.value = 0
    for i in range(33): dut.knots[i].value = 0
    await RisingEdge(dut.clk); dut.rst_n.value = 1; await RisingEdge(dut.clk)


async def _dot(dut, x, w, rng=None, timeout=64):
    xs, ws = list(map(int, x)), list(map(int, w))
    while len(xs) % 4: xs.append(0); ws.append(0)
    nb = len(xs) // 4
    for b in range(nb):
        while rng is not None and rng.random() < 0.2:
            dut.valid_in.value = 0; dut.in_last.value = 0; await RisingEdge(dut.clk)
        dut.valid_in.value = 1; dut.in_last.value = int(b == nb - 1)
        dut.x_in.value = _pack4(xs[4 * b:4 * b + 4]); dut.w_fp16_in.value = _pack4(ws[4 * b:4 * b + 4])
        await RisingEdge(dut.clk)
    dut.valid_in.value = 0; dut.in_last.value = 0
    for _ in range(timeout):                      # pipeline depth is yours to choose
        await FallingEdge(dut.clk)
        if int(dut.mac_valid.value) and int(dut.mac_last.value):
            return int(dut.mac_result.value)
        await RisingEdge(dut.clk)
    raise AssertionError("timed out waiting for mac_last")


class Tally:
    def __init__(self): self.groups = {}
    def check(self, group, got, exp, info=""):
        g = self.groups.setdefault(group, [0, 0, None]); g[1] += 1
        if got != exp:
            g[0] += 1
            if g[2] is None: g[2] = f"{info} expected {exp:04x} got {got:04x}"
    def report(self, log):
        bad = 0
        for k, (m, n, first) in self.groups.items():
            log.info(f"{k:34} {n - m:6d}/{n:<6d} ok" + (f"   first: {first}" if first else ""))
            bad += m
        assert bad == 0, f"{bad} mismatches vs M2 silicon/oracle"


def _sample(n, k, rng):
    idx = list(range(n))
    return idx if FULL or n <= k else rng.sample(idx, k)


@cocotb.test()
async def test_silicon_replay(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await _reset(dut)
    rng = random.Random(1); t = Tally()

    for r in json.loads((V / "m2_probes.json").read_text())["probes"]:
        if isinstance(r.get("x"), str):
            x = [int(r["x"][i:i + 4], 16) for i in range(0, len(r["x"]), 4)]
            t.check("paper/edge probes", await _dot(dut, x, [ONE] * len(x)), int(r["ane"], 16), r["probe"])

    for f in sorted(V.glob("m2_products_*.npz")):
        d = np.load(f)
        for n in _sample(d["ane"].size, 2048, rng):
            i, j = divmod(n, d["ane"].shape[1])
            t.check(f"products {f.stem[12:]}", await _dot(dut, [d["x"][i]], [d["w"][j]]), int(d["ane"][i, j]))

    for f in sorted(V.glob("step2_matmul_*.npz"), key=lambda p: int(p.stem.split("K")[1])) + [V / "step2_order.npz"]:
        d = np.load(f); M, N = d["ane"].shape
        for n in _sample(M * N, 64 if "K16384" not in f.stem else 8, rng):
            i, j = divmod(n, N)
            t.check(f"matmul {f.stem[6:]}", await _dot(dut, d["x"][i], d["w"][:, j]), int(d["ane"][i, j]))

    for f in sorted(V.glob("step2_conv_*.npz")):
        d = np.load(f); x, w = d["x"], d["w"]; st, pd, g = int(d["stride"]), int(d["pad"]), int(d["groups"])
        Cout, cg, k, _ = w.shape; xp = np.pad(x[0], ((0, 0), (pd, pd), (pd, pd))); Ho = d["ane"].shape[2]
        for n in _sample(Cout * Ho * Ho, 128, rng):
            co, rem = divmod(n, Ho * Ho); i, j = divmod(rem, Ho); gi = co // (Cout // g)
            patch = xp[gi * cg:(gi + 1) * cg, i * st:i * st + k, j * st:j * st + k].reshape(-1)
            t.check(f"conv {f.stem[11:]}", await _dot(dut, patch, w[co].reshape(-1)), int(d["ane"][0, co, i, j]))

    for name in ("epi_bias16", "epi_bias32", "epi_bias_tiny"):
        d = np.load(V / f"{name}.npz")
        b16 = d["bias16"] if "bias16" in d else d["bias_f32"].astype(np.float16).view(np.uint16)
        M, N = d["ane"].shape
        for n in _sample(M * N, 256, rng):
            i, j = divmod(n, N); dut.bias_in.value = int(b16[j])
            t.check(f"bias {name[4:]}", await _dot(dut, d["x"][i], d["w"][j]), int(d["ane"][i, j]))
    dut.bias_in.value = 0

    for f in sorted(V.glob("epi_scale_*.npz")):
        d = np.load(f); dut.gain_in.value = int(d["scale16"])
        for i in range(d["x"].shape[0]):
            t.check("scale (gain_in)", await _dot(dut, d["x"][i], d["w"][:, 0]), int(d["ane"][i, 0]))
    dut.gain_in.value = ONE

    oq = V / "open_questions.json"                       # copied from ~/ane_rtl_kit/vectors by patch 01
    if oq.exists():
        q = json.loads(oq.read_text()); f16 = lambda v: int(np.float16(v).view(np.uint16))
        dut.bias_in.value = f16(20000)
        for row, ane in zip([[20000, -20000], [-20000, 20000], [10000, 10000], [30000, -30000]], q["bias_position"]["ane"]):
            t.check("bias before products (overflow)", await _dot(dut, [f16(v) for v in row], [ONE, ONE]), f16(ane))
        dut.bias_in.value = 0
    t.report(cocotb.log)


@cocotb.test()
async def test_random_vs_oracle(dut):
    """Random dots incl. NaN/inf/denormals/overflow, random bias/gain/relu, random valid bubbles."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    await _reset(dut)
    rng = random.Random(2026); t = Tally()
    for idx in range(2000 if not FULL else 20000):
        K = rng.choice([1, 2, 3, 4, 5, 8, 16, 33, 64, 200])
        lo, hi = rng.choice([(0, 0xFFFF), (0x2000, 0x5800), (0x0000, 0x0400), (0x7000, 0x7BFF)])
        x = [rng.randint(lo, hi) ^ (rng.getrandbits(1) << 15) for _ in range(K)]
        w = [rng.randint(lo, hi) ^ (rng.getrandbits(1) << 15) for _ in range(K)]
        bias = rng.choice([0, 0, rng.randint(0, 0xFFFF)]); gain = rng.choice([ONE, ONE, rng.randint(0, 0xFFFF)])
        relu = rng.random() < 0.3
        dut.bias_in.value = bias; dut.gain_in.value = gain; dut.act_mode.value = int(relu)
        t.check("random dots", await _dot(dut, x, w, rng), expected_dot(x, w, bias, gain, relu), f"#{idx} K={K}")
    t.report(cocotb.log)
