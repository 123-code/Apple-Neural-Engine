"""
Brick 3 Golden Oracle: Fixed-window fp adder & Left-to-Right Radix-4 Tile.

Matches `docs/numerics.md` and `oracle/ane_numerics.py`:
  - `ane_tile_add_oracle(a_bits, b_bits, frac_bits=10)`:
      Adds two fp numbers of format {sign[1], exp[5], frac[frac_bits]}
      using fixed-width `(1 + frac_bits)`-bit alignment (shifts >= 1 + frac_bits
      truncate to 0) and leading-zero normalization.
      Special cases (§3.6):
        * Inf - Inf -> +0.0
        * Inf + finite -> Inf
        * 0 + x -> x (+0 + -0 -> +0)
        * Exact cancellation -> +0.0
  - `ane_radix4_tile_oracle(x_list, w_list)`:
      Runs 4 lanes through Brick 2 `ane_fp16_mul_oracle`, widens each product
      by 1 trailing zero bit (frac_bits=11, 12-bit significand), and reduces
      left-to-right `((l0 + l1) + l2) + l3` using `ane_tile_add_oracle(..., frac_bits=11)`.
"""

from oracle.ane_numerics import FpVal, ane_fp_add, ane_tile4, ane_fp16_mul_exact
from oracle.b2_fp16_mul_oracle import ane_fp16_mul_oracle
from oracle.fp16_utils import float_to_fp16_bits


def _bits_to_fpval(bits: int, frac_bits: int) -> FpVal:
    frac_mask = (1 << frac_bits) - 1
    sign = (bits >> (5 + frac_bits)) & 1
    exp = (bits >> frac_bits) & 0x1F
    frac = bits & frac_mask
    if exp == 0x1F:
        return FpVal.inf(0) if frac != 0 else FpVal.inf(sign)
    if exp == 0:
        return FpVal.zero(sign)
    return FpVal(sign=sign, exp=exp - 15, sig=(1 << frac_bits) | frac, frac_bits=frac_bits)


def _fpval_to_bits(v: FpVal, frac_bits: int) -> int:
    total_bits = 6 + frac_bits
    if v.is_inf:
        return ((v.sign & 1) << (5 + frac_bits)) | (0x1F << frac_bits)
    if v.is_zero or v.sig == 0:
        return (v.sign & 1) << (5 + frac_bits)
    exp_biased = v.exp + 15
    if exp_biased <= 0:
        return (v.sign & 1) << (5 + frac_bits)
    if exp_biased >= 0x1F:
        return ((v.sign & 1) << (5 + frac_bits)) | (0x1F << frac_bits)
    frac_mask = (1 << frac_bits) - 1
    # Shift sig so it has `frac_bits` fractional bits
    if v.frac_bits == frac_bits:
        sig = v.sig
    elif v.frac_bits < frac_bits:
        sig = v.sig << (frac_bits - v.frac_bits)
    else:
        sig = v.sig >> (v.frac_bits - frac_bits)
    return (((v.sign & 1) << (5 + frac_bits)) | (exp_biased << frac_bits) | (sig & frac_mask)) & ((1 << total_bits) - 1)


def ane_fp16_add_oracle(a_bits: int, b_bits: int, frac_bits: int = 10) -> int:
    """Bit-exact oracle for `ane_fp16_adder #(.FRAC_BITS(frac_bits))`."""
    sig_bits = 1 + frac_bits
    va = _bits_to_fpval(a_bits, frac_bits)
    vb = _bits_to_fpval(b_bits, frac_bits)
    res = ane_fp_add(
        va,
        vb,
        target_sig_bits=sig_bits,
        min_exp=-14,
        max_exp=15,
        flush_subnormals=True,
        align_sig_bits=sig_bits,
    )
    return _fpval_to_bits(res, frac_bits)


def ane_radix4_tile_oracle(x_bits_4: list[int], w_bits_4: list[int]) -> int:
    """
    Bit-exact oracle for `ane_radix4_mac_tile`.
    Returns a 17-bit tile sum {sign[1], exp[5], frac[11]} (12-bit significand).
    """
    assert len(x_bits_4) == 4 and len(w_bits_4) == 4
    lanes_17b = [ane_fp16_mul_oracle(x, w) << 1 for x, w in zip(x_bits_4, w_bits_4)]
    s = ane_fp16_add_oracle(lanes_17b[0], lanes_17b[1], frac_bits=11)
    s = ane_fp16_add_oracle(s, lanes_17b[2], frac_bits=11)
    s = ane_fp16_add_oracle(s, lanes_17b[3], frac_bits=11)
    return s


if __name__ == "__main__":
    a = float_to_fp16_bits(4096.0)
    b = float_to_fp16_bits(-4095.0) if False else float_to_fp16_bits(-4096.0)
    one = float_to_fp16_bits(1.0)
    print("4096 + (-4096):", hex(ane_fp16_add_oracle(a, b, frac_bits=10)))
    print("1.5 + (-1.25):", hex(ane_fp16_add_oracle(float_to_fp16_bits(1.5), float_to_fp16_bits(-1.25), frac_bits=10)))
    # Check tile [4096, 1, 1, 1] -> 4096 (17-bit {0, 5'd27, 11'd0})
    t = ane_radix4_tile_oracle([a, one, one, one], [one, one, one, one])
    print("tile [4096, 1, 1, 1] (17b):", hex(t), "expected:", hex(a << 1))
