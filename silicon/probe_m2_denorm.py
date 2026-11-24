"""K=1 outer products with denormal operands, to pin down how the MAC treats them (step 2 follow-up)."""
import sys, warnings
from pathlib import Path
import numpy as np
ROOT = Path(__file__).resolve().parents[1]; sys.path.insert(0, str(ROOT))
from oracle.m2_mac import m2_dot
import aneforge as af
rng = np.random.default_rng(11)
den = lambda n: ((rng.integers(0, 2, n) << 15) | rng.integers(1, 1024, n)).astype(np.uint16)
nrm = lambda n, lo, hi: ((rng.integers(0, 2, n) << 15) | (rng.integers(15 + lo, 15 + hi, n) << 10)
                         | rng.integers(0, 1024, n)).astype(np.uint16)
xs = np.concatenate([den(192), nrm(64, -14, 4)])          # mostly denormal activations
ws = np.concatenate([nrm(224, -4, 15), den(32)])          # weights large enough to lift denormals onto the grid
xi = af.input((256, 1))
with warnings.catch_warnings():
    warnings.simplefilter("ignore"); m = af.compile(xi @ ws.reshape(1, -1).view(np.float16), opt=0)
ane = m(xs.reshape(-1, 1).view(np.float16)).astype(np.float16).view(np.uint16); m.release()
mdl = np.array([[m2_dot([int(a)], [int(b)]) for b in ws] for a in xs], dtype=np.uint16)
np.savez_compressed(ROOT / "silicon/vectors/m2_products_denorm.npz", x=xs, w=ws, ane=ane, m2_model=mdl)
mm = ane != mdl
print("mismatches:", int(mm.sum()), "/", mm.size)
xd = ((xs >> 10) & 31) == 0; wd = ((ws >> 10) & 31) == 0
print(" denormal x * normal w :", int(mm[np.ix_(xd, ~wd)].sum()), "/", int(xd.sum() * (~wd).sum()))
print(" normal x * normal w   :", int(mm[np.ix_(~xd, ~wd)].sum()))
print(" any * denormal w      :", int(mm[:, wd].sum()))
for i, j in np.argwhere(mm)[:8]:
    X = float(xs[i].view(np.float16)); W = float(ws[j].view(np.float16))
    print(f"  x={xs[i]:04x} ({X:.4g}) w={ws[j]:04x} ({W:.6g}) exact={X*W:.8g} ane={float(ane[i,j].view(np.float16)):.8g} model={float(mdl[i,j].view(np.float16)):.8g}")
