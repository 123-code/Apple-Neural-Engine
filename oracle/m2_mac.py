"""
Golden MAC model of the Apple M2 ANE (h14g), fitted to and replayed against silicon/vectors/.

  1. product = exact fp16 x fp16 product (a NaN acts as inf WITH ITS OWN SIGN; 0 x inf -> +0)
  2. if Ea + Eb < -16 the product is dropped (denormals count as exponent -14),
     else it is rounded to a multiple of 2^-16, ties away from zero
  3. products are summed exactly (sign + 31-bit fixed point, LSB 2^-16)
  4. a running sum with |sum| >= 2^15 sticks at +/-inf (no wrap-around); inf - inf -> +0
  5. the sum is converted to fp16, ties away from zero; fp16 denormal outputs are kept

Step 2 (all ~221k silicon outputs) matched bit-for-bit. Epilogue: see docs/numerics.md.
Not yet measured: NaN/inf inside long sums, and summation order when overflow
happens in a different order than index order (index order matched every probe so far).

m2_dot is the scalar reference; *_np are vectorized copies (finite inputs) checked against it.
"""
from __future__ import annotations

import numpy as np

GRID = 16                  # accumulator LSB = 2^-GRID
LIMIT = 1 << (15 + GRID)   # |sum| >= 2^15 overflows
MAX_SHIFT = 20             # products needing a right shift > 20 to reach the grid are dropped
POS_INF, NEG_INF = 0x7C00, 0xFC00


# ---- scalar reference --------------------------------------------------------------------------
def _decode(b: int):
    """fp16 bits -> ('inf', sign) or (sign, integer significand, exponent of its LSB)."""
    s, e, m = b >> 15 & 1, b >> 10 & 31, b & 1023
    if e == 31:
        return ("inf", s)                      # NaN keeps its sign (M2 measured)
    return (s, m, -24) if e == 0 else (s, 1024 | m, e - 25)


def _div_round_away(n: int, sh: int) -> int:
    """round(n / 2^sh) for n >= 0, ties away from zero."""
    return n << -sh if sh <= 0 else (n + (1 << (sh - 1))) >> sh


def product_units(xb: int, wb: int):
    """Product in accumulator units (multiples of 2^-16), or 'inf'/'-inf'."""
    a, b = _decode(xb), _decode(wb)
    if a[0] == "inf" or b[0] == "inf":
        other = b if a[0] == "inf" else a
        if other[0] != "inf" and other[1] == 0:
            return 0
        sa = a[1] if a[0] == "inf" else a[0]
        sb = b[1] if b[0] == "inf" else b[0]
        return "-inf" if sa ^ sb else "inf"
    (sa, ma, ea), (sb, mb, eb) = a, b
    r = -(ea + eb + GRID)
    u = 0 if r > MAX_SHIFT else _div_round_away(ma * mb, r)
    return -u if sa ^ sb else u


def units_to_fp16(u: int) -> int:
    """Accumulator units -> fp16 bits, ties away from zero; reaching 2^15 -> inf."""
    if u == 0:
        return 0x0000
    s, a = (1, -u) if u < 0 else (0, u)
    msb = a.bit_length() - 1
    if msb - GRID < -14:                       # fp16 denormal range: exact (grid is coarser)
        return s << 15 | (a << (24 - GRID))
    r = _div_round_away(a, msb - 10)
    if r >> 11:
        r >>= 1; msb += 1
    e = msb - GRID + 15
    if e >= 30:
        return NEG_INF if s else POS_INF
    return s << 15 | e << 10 | (r & 1023)


def m2_dot(x_bits: list[int], w_bits: list[int]) -> int:
    acc, inf = 0, None
    for xb, wb in zip(x_bits, w_bits):
        p = product_units(xb, wb)
        if isinstance(p, str):
            inf = p if inf in (None, p) else "zero"
            continue
        if inf is None:
            acc += p
            if abs(acc) >= LIMIT:
                inf = "-inf" if acc < 0 else "inf"
    if inf == "zero":
        return 0x0000
    if inf:
        return NEG_INF if inf == "-inf" else POS_INF
    return units_to_fp16(acc)


# ---- vectorized copies (finite inputs only) ----------------------------------------------------
def _decode_np(b):
    b = np.asarray(b).astype(np.int64); e = (b >> 10) & 31; m = b & 1023
    return (b >> 15) & 1, np.where(e == 0, m, m | 1024), np.where(e == 0, -24, e - 25)


def product_units_np(xb, wb):
    sa, ma, ea = _decode_np(xb); sb, mb, eb = _decode_np(wb)
    n = ma * mb; r = -(ea + eb + GRID)
    rp = np.clip(r, 0, 62)
    down = (n + np.where(rp > 0, np.left_shift(1, np.maximum(rp - 1, 0)), 0)) >> rp
    u = np.where(r <= 0, np.left_shift(n, np.clip(-r, 0, 62)), down)
    u = np.where(r > MAX_SHIFT, 0, u)
    return np.where(sa ^ sb, -u, u)


def sum_units_np(u):
    """Sequential exact sum along the last axis, sticky overflow -> fp16 bits."""
    pre = np.cumsum(u, axis=-1)
    over = np.abs(pre) >= LIMIT
    first = np.argmax(over, axis=-1)
    neg = np.take_along_axis(pre, first[..., None], axis=-1)[..., 0] < 0
    out = np.vectorize(lambda a: units_to_fp16(int(a)), otypes=[np.uint16])(pre[..., -1])
    return np.where(over.any(axis=-1), np.where(neg, NEG_INF, POS_INF), out).astype(np.uint16)


def matmul_np(x, w):
    """x [M,K] @ w [K,N] fp16 bits -> [M,N] fp16 bits."""
    return np.stack([sum_units_np(product_units_np(x[i][:, None], w).T) for i in range(x.shape[0])])


def conv_np(x, w, stride=1, pad=0, groups=1):
    """x [1,Cin,H,W], w [Cout,Cin/groups,k,k] fp16 bits, zero padding -> [1,Cout,Ho,Wo]."""
    _, Cin, H, W = x.shape; Cout, cg, kh, kw = w.shape
    xp = np.pad(x[0], ((0, 0), (pad, pad), (pad, pad)))
    Ho = (H + 2 * pad - kh) // stride + 1; Wo = (W + 2 * pad - kw) // stride + 1
    out = np.zeros((1, Cout, Ho, Wo), np.uint16)
    for co in range(Cout):
        g = co // (Cout // groups)
        P = np.stack([xp[g * cg:(g + 1) * cg, i * stride:i * stride + kh, j * stride:j * stride + kw].reshape(-1)
                      for i in range(Ho) for j in range(Wo)])
        out[0, co] = sum_units_np(product_units_np(P, w[co].reshape(-1)[None, :])).reshape(Ho, Wo)
    return out
