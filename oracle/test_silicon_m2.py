"""Replay every vector measured on the M2 ANE (silicon/vectors/) through oracle/m2_mac.py: must be bit-exact."""
import json
from pathlib import Path

import numpy as np
import pytest

from oracle.m2_mac import conv_np, m2_dot, matmul_np, product_units_np, sum_units_np

V = Path(__file__).resolve().parents[1] / "silicon" / "vectors"


def test_vectorized_equals_scalar_reference():
    rng = np.random.default_rng(0)
    e = rng.integers(0, 31, (16, 40)); m = rng.integers(0, 1024, (16, 40)); s = rng.integers(0, 2, (16, 40))
    bits = ((s << 15) | (e << 10) | m).astype(np.uint16)           # finite, incl. zeros and denormals
    x, w = bits[:, :20], bits[:, 20:].T.copy()
    ref = [[m2_dot(list(map(int, x[i])), list(map(int, w[:, j]))) for j in range(16)] for i in range(16)]
    assert np.array_equal(matmul_np(x, w), np.array(ref, dtype=np.uint16))


def test_probe_rows():
    probes = json.loads((V / "m2_probes.json").read_text())["probes"]
    rows = [r for r in probes if isinstance(r.get("x"), str)]
    assert rows
    for r in rows:
        x = [int(r["x"][i:i + 4], 16) for i in range(0, len(r["x"]), 4)]
        assert m2_dot(x, [0x3C00] * len(x)) == int(r["ane"], 16), (r["probe"], r["row"])


@pytest.mark.parametrize("f", sorted(V.glob("m2_products_*.npz")), ids=lambda p: p.stem)
def test_k1_products(f):
    d = np.load(f)
    got = sum_units_np(product_units_np(d["x"][:, None], d["w"][None, :])[..., None])
    assert int((got != d["ane"]).sum()) == 0


@pytest.mark.parametrize("f", sorted(V.glob("step2_matmul_*.npz")) + [V / "step2_order.npz"], ids=lambda p: p.stem)
def test_matmul(f):
    d = np.load(f)
    assert int((matmul_np(d["x"], d["w"]) != d["ane"]).sum()) == 0


@pytest.mark.parametrize("f", sorted(V.glob("step2_conv_*.npz")), ids=lambda p: p.stem)
def test_conv(f):
    d = np.load(f)
    got = conv_np(d["x"], d["w"], int(d["stride"]), int(d["pad"]), int(d["groups"]))
    assert int((got != d["ane"]).sum()) == 0


# ---- epilogue (oracle/m2_epilogue.py) -----------------------------------------------------------
from oracle.m2_epilogue import activation, fp16_mul_away, m2_dot_bias  # noqa: E402
from oracle.m2_mac import m2_dot  # noqa: E402,F811


@pytest.mark.parametrize("f", ["epi_bias16", "epi_bias32", "epi_bias_tiny"])
def test_bias_in_accumulator(f):
    d = np.load(V / f"{f}.npz")
    x, w, ane = d["x"], d["w"], d["ane"]
    b16 = d["bias16"] if "bias16" in d else d["bias_f32"].astype(np.float16).view(np.uint16)
    for i in range(x.shape[0]):
        for j in range(w.shape[0]):
            assert m2_dot_bias(list(map(int, x[i])), list(map(int, w[j])), int(b16[j])) == ane[i, j], (f, i, j)


def test_bias_before_products_and_inf_after_overflow():
    q = json.loads((V / "open_questions.json").read_text())
    f16 = lambda v: int(np.float16(v).view(np.uint16))
    for row, ane in zip([[20000, -20000], [-20000, 20000], [10000, 10000], [30000, -30000]], q["bias_position"]["ane"]):
        assert m2_dot_bias([f16(v) for v in row], [0x3C00] * 2, f16(20000)) == f16(ane), row
    rows = [[f16(20000), f16(20000), 0xFC00, 0], [f16(20000), f16(20000), 0x7C00, 0], [0xFC00, f16(20000), f16(20000), 0],
            [f16(-20000), f16(-20000), 0x7C00, 0]]
    for row, ane in zip(rows, q["overflow_then_inf"]["ane"]):
        assert m2_dot(row, [0x3C00] * 4) == f16(ane), row


@pytest.mark.parametrize("f", sorted(V.glob("epi_scale_*.npz")), ids=lambda p: p.stem)
def test_scale_after_conversion(f):
    d = np.load(f)
    for i in range(d["x"].shape[0]):
        mac = m2_dot([int(d["x"][i, 0])], [int(d["w"][0, 0])])
        assert fp16_mul_away(mac, int(d["scale16"])) == d["ane"][i, 0], i


@pytest.mark.parametrize("act", ["relu", "sigmoid", "tanh", "exp", "gelu", "silu", "softplus", "erf"])
def test_activation_fused_equals_table(act):
    d = np.load(V / f"act_{act}.npz")
    mac = np.array([m2_dot([b], [0x3C00]) for b in range(65536)], dtype=np.uint16)
    assert int((d["fused_after_matmul"] != d["standalone"][mac]).sum()) == 0
    assert activation(act, 0x3C00) == d["standalone"][0x3C00]
