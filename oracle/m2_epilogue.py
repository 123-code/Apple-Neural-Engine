"""
M2 (h14g) epilogue after the MAC, measured (silicon/vectors/epi_*.npz, act_*.npz).

  bias       : rounded to the 2^-16 grid (ties away, same rule as bias * 1.0) and added INTO the
               fixed-point accumulator, then one fp16 conversion. fp32 biases are first rounded
               to fp16 (RNE). [where the bias enters relative to overflow: not measured]
  scale      : a separate fp16 multiply on the converted MAC output, ties away from zero;
               a zero result is +0 (0 * -2.5 -> +0)
  relu       : on the fp16 output
  activation : the same 65,536-entry table as the standalone op (fused == standalone, all inputs).
               The tables are measured, not modelled: activation() looks them up.
"""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

import numpy as np

from oracle.m2_mac import LIMIT, NEG_INF, POS_INF, _decode, product_units, units_to_fp16

VECTORS = Path(__file__).resolve().parents[1] / "silicon" / "vectors"


def m2_dot_bias(x_bits: list[int], w_bits: list[int], bias16: int) -> int:
    """MAC + bias in the accumulator (finite inputs)."""
    acc = 0
    for xb, wb in zip(x_bits, w_bits):
        acc += product_units(xb, wb)
        if abs(acc) >= LIMIT:
            return NEG_INF if acc < 0 else POS_INF
    acc += product_units(bias16, 0x3C00)
    if abs(acc) >= LIMIT:
        return NEG_INF if acc < 0 else POS_INF
    return units_to_fp16(acc)


def fp16_mul_away(a: int, b: int) -> int:
    """fp16 x fp16 -> fp16, ties away from zero, full fp16 range (overflow past 65504 -> inf)."""
    da, db = _decode(a), _decode(b)
    if da[0] == "inf" or db[0] == "inf":
        o = db if da[0] == "inf" else da
        if o[0] != "inf" and o[1] == 0:
            return 0x0000
        sa = da[1] if da[0] == "inf" else da[0]; sb = db[1] if db[0] == "inf" else db[0]
        return NEG_INF if sa ^ sb else POS_INF
    (sa, ma, ea), (sb, mb, eb) = da, db
    s = (sa ^ sb) << 15; n = ma * mb; e = ea + eb             # value = n * 2^e
    if n == 0:
        return 0x0000                                          # zero loses its sign (measured)
    msb = n.bit_length() - 1
    lsb = max(msb + e - 10, -24) - e                           # bits of n below the fp16 LSB
    r = n << -lsb if lsb <= 0 else (n + (1 << (lsb - 1))) >> lsb
    E = e + lsb                                                # value = r * 2^E
    while r >= 2048:
        r = (r + 1) >> 1; E += 1
    if r < 1024:                                               # denormal (E == -24)
        return s | r if r else 0x0000
    exp = E + 10 + 15
    return s | POS_INF if exp >= 31 else s | exp << 10 | (r & 1023)


@lru_cache(maxsize=None)
def _table(name: str) -> np.ndarray:
    return np.load(VECTORS / f"act_{name}.npz")["standalone"]


def activation(name: str, bits: int) -> int:
    """Measured M2 activation table: relu, sigmoid, tanh, exp, gelu, silu, softplus, erf."""
    return int(_table(name)[bits & 0xFFFF])
