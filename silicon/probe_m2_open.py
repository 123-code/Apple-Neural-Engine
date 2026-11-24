"""Open questions that decide RTL structure (read-only ANE measurement).
Run: .venv/bin/python silicon/probe_m2_open.py"""
import json, sys, warnings
from pathlib import Path
import numpy as np
ANE = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ANE))
from oracle.m2_mac import m2_dot
from oracle.m2_epilogue import m2_dot_bias, fp16_mul_away
import aneforge as af
OUT = ANE / "silicon" / "vectors"
f = lambda v: int(np.float16(v).view(np.uint16))
def run(g, x):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); m = af.compile(g, opt=0)
    o = m._prog.eval({m._inputs[0][0]: x.view(np.float16)})[m._out_name].view(np.uint16).copy(); m.release(); return o
h = lambda b: float(np.uint16(b).view(np.float16))
res = {}
# 1. bias position vs overflow: bias=20000, products [+20000,-20000] / [-20000,+20000]
x = np.array([[f(20000), f(-20000)], [f(-20000), f(20000)], [f(10000), f(10000)], [f(30000), f(-30000)]], np.uint16)
xi = af.input(x.shape); bias = np.array([20000.0], np.float32)
ane = run(xi.linear(np.ones((1, 2), np.float16), bias=bias), x)[:, 0]
first = []; last = []
for r in x:   # bias-first: start acc at bias ; bias-last: oracle m2_dot_bias
    acc = 20000 * 65536; ovf = None
    for v in r:
        acc += int(h(v) * 65536)
        if abs(acc) >= 1 << 31 and ovf is None: ovf = acc < 0
    first.append(0xFC00 if ovf is True else 0x7C00 if ovf is False else m2_dot_bias(list(map(int, r)), [0x3C00] * 2, 0))
    last.append(m2_dot_bias(list(map(int, r)), [0x3C00] * 2, f(20000)))
res["bias_position"] = {"rows": ["+2e4,-2e4", "-2e4,+2e4", "1e4,1e4", "3e4,-3e4"], "ane": [h(v) for v in ane],
                        "bias_first": [h(v) for v in first], "bias_last_(oracle)": [h(v) for v in last]}
# 2. bias + scale: linear(W, bias) * s
x2 = np.random.default_rng(1).integers(0x3000, 0x5000, (32, 4)).astype(np.uint16)
xi = af.input(x2.shape); bvals = np.array([1.37], np.float32)
ane2 = run(xi.linear(np.ones((1, 4), np.float16), bias=bvals) * -2.5, x2)[:, 0]
pred = [fp16_mul_away(m2_dot_bias(list(map(int, r)), [0x3C00] * 4, f(1.37)), f(-2.5)) for r in x2]
res["bias_then_scale_mismatches"] = int(sum(int(a) != b for a, b in zip(ane2, pred)))
# 3. overflow, then an infinity of the opposite sign / same sign
x3 = np.array([[f(20000), f(20000), 0xFC00, 0], [f(20000), f(20000), 0x7C00, 0], [0xFC00, f(20000), f(20000), 0],
               [f(-20000), f(-20000), 0x7C00, 0]], np.uint16)
xi = af.input(x3.shape)
ane3 = run(xi @ np.ones((4, 1), np.float16), x3)[:, 0]
res["overflow_then_inf"] = {"rows": ["ovf+ then -inf", "ovf+ then +inf", "-inf then ovf+", "ovf- then +inf"],
                            "ane": [h(v) for v in ane3], "oracle": [h(m2_dot(list(map(int, r)), [0x3C00] * 4)) for r in x3]}
(OUT / "open_questions.json").write_text(json.dumps(res, indent=1))
print(json.dumps(res, indent=1))
