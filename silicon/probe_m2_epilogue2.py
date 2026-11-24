"""Step 3a follow-up: tiny biases (do they snap to the 2^-16 grid?) and saved vectors for the scale op."""
import sys, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
import aneforge as af
OUT = ROOT / "silicon" / "vectors"; rng = np.random.default_rng(5)
def run(g, x):
    with warnings.catch_warnings():
        warnings.simplefilter("ignore"); m = af.compile(g, opt=0)
    o = m._prog.eval({m._inputs[0][0]: x.view(np.float16)})[m._out_name].view(np.uint16).copy(); m.release(); return o
# tiny biases on top of an exact accumulator value: acc = 0 and acc = 1.0
b = np.concatenate([np.arange(1, 129), np.arange(0x0080, 0x0480, 8)]).astype(np.uint16)   # denormals .. 2^-14
b = np.concatenate([b, b | 0x8000])
x = np.array([[0x0000], [0x3C00]], np.uint16)                                              # x*1 -> acc 0 or 1.0
xi = af.input(x.shape)
ane = run(xi.linear(np.ones((len(b), 1), np.float16), bias=b.view(np.float16).astype(np.float32)), x)
np.savez_compressed(OUT / "epi_bias_tiny.npz", x=x, w=np.full((len(b), 1), 0x3C00, np.uint16), bias16=b, ane=ane)
# scale vectors: random acc values times scalars, ties included
x = rng.integers(0, 65536, (64, 1)).astype(np.uint16); x = np.where(np.isfinite(x.view(np.float16)), x, 0).astype(np.uint16)
w = np.ones((1, 1), np.uint16) * 0x3C00
for s in (0.3, 1.7, -2.5, 0.5, 3.0):
    xi = af.input(x.shape)
    ane = run((xi @ w.view(np.float16)) * s, x)
    np.savez_compressed(OUT / f"epi_scale_{s}.npz", x=x, w=w, scale16=np.float16(s).view(np.uint16), ane=ane)
print("saved", len(b), "tiny-bias outputs x2 and 5 scale sets")
