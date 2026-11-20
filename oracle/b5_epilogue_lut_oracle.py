"""
Brick 5a Golden Oracle: Epilogue Gain/Offset (GOC) + ReLU & 33-Knot PWL Lookup Table.

Matches §3.5, §20.8, and §25.4 of the paper:
  1. GOC affine transform:
       goc_x = (x_in * gain_in) + bias_in   [using ANE fp16 mul & add]
  2. Activation mode (`act_mode`):
       - ACT_NONE (0): y_out = goc_x
       - ACT_RELU (1): y_out = +0.0 if goc_x < 0 else goc_x
       - ACT_LUT  (2): 33-knot piecewise-linear interpolation:
           * Map input affinely onto [0, 32]:
               u = (goc_x * lut_scale) + lut_offset
           * Clamp outside domain:
               if u <= 0:  return knots[0]
               if u >= 32: return knots[32]
           * Split u in (0, 32) into integer segment index `idx in 0..31`
             and fp16 fractional position `frac in [0.0, 1.0)`.
           * Linearly interpolate between knots[idx] and knots[idx + 1]:
               dy    = knots[idx + 1] - knots[idx]
               y_out = knots[idx] + frac * dy
"""

import math
from oracle.b2_fp16_mul_oracle import ane_fp16_mul_oracle
from oracle.b3_radix4_adder_oracle import ane_fp16_add_oracle
from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float, unpack_fp16

ACT_NONE = 0
ACT_RELU = 1
ACT_LUT  = 2


def split_u_to_seg_and_frac(u_bits: int) -> tuple[int, int]:
    """
    Split an fp16 value `u` in (0.0, 32.0) (sign==0, 1 <= exp <= 19)
    into (seg_idx [0..31], frac_fp16_bits [0.0..1.0)).
    """
    sign, exp, frac = unpack_fp16(u_bits)
    if sign == 1 or exp == 0:
        return 0, 0x0000
    if exp >= 20:
        return 31, 0x0000
    if exp < 15:
        # 0 < u < 1.0 -> segment 0, fractional part is u itself
        return 0, u_bits & 0xFFFF

    # 15 <= exp <= 19 -> shift 11-bit significand left by (exp - 15)
    sig = (1 << 10) | frac
    shifted = sig << (exp - 15)
    seg_idx = (shifted >> 10) & 0x1F
    rem_frac = shifted & 0x3FF

    if rem_frac == 0:
        return seg_idx, 0x0000

    # Normalize 10-bit fixed-point fraction `rem_frac / 2^10` into fp16
    msb = rem_frac.bit_length() - 1  # 0..9 (msb=9 -> 0.5 = 2^-1 -> exp=14)
    frac_exp = 5 + msb
    frac_mant = (rem_frac << (10 - msb)) & 0x3FF
    frac_fp16 = (frac_exp << 10) | frac_mant
    return seg_idx, frac_fp16


def ane_epilogue_goc_oracle(
    x_bits: int,
    gain_bits: int,
    bias_bits: int,
    act_mode: int,
    lut_scale_bits: int = 0x3C00,
    lut_offset_bits: int = 0x0000,
    knots_bits: list[int] | None = None,
) -> int:
    """Bit-exact Brick 5a oracle for GOC + ReLU / 33-Knot PWL LUT."""
    scaled = ane_fp16_mul_oracle(x_bits, gain_bits)
    goc_x = ane_fp16_add_oracle(scaled, bias_bits, frac_bits=10)

    if act_mode == ACT_NONE:
        return goc_x
    if act_mode == ACT_RELU:
        # Negative numbers (sign bit == 1) flush to +0.0
        return 0x0000 if ((goc_x >> 15) & 1) else goc_x
    if act_mode == ACT_LUT:
        assert knots_bits is not None and len(knots_bits) == 33
        u_prod = ane_fp16_mul_oracle(goc_x, lut_scale_bits)
        u_val = ane_fp16_add_oracle(u_prod, lut_offset_bits, frac_bits=10)

        u_sign, u_exp, _ = unpack_fp16(u_val)
        if u_sign == 1 or u_exp == 0:
            return knots_bits[0] & 0xFFFF
        if u_exp >= 20:  # u >= 32.0
            return knots_bits[32] & 0xFFFF

        seg_idx, frac_fp16 = split_u_to_seg_and_frac(u_val)
        y0 = knots_bits[seg_idx] & 0xFFFF
        y1 = knots_bits[seg_idx + 1] & 0xFFFF
        neg_y0 = y0 ^ 0x8000 if (y0 & 0x7C00) != 0 else 0x0000
        dy = ane_fp16_add_oracle(y1, neg_y0, frac_bits=10)
        delta = ane_fp16_mul_oracle(frac_fp16, dy)
        return ane_fp16_add_oracle(y0, delta, frac_bits=10)

    return goc_x


def build_pwl_table(fn, x_min: float = -8.0, x_max: float = 8.0) -> tuple[int, int, list[int]]:
    """
    Build (lut_scale_bits, lut_offset_bits, knots_33_bits) for a function `fn(x)`
    over [x_min, x_max] mapped onto 32 segments [0, 32].
    """
    scale = 32.0 / (x_max - x_min)
    offset = -x_min * scale
    step = (x_max - x_min) / 32.0
    knots = [float_to_fp16_bits(fn(x_min + i * step)) for i in range(33)]
    return float_to_fp16_bits(scale), float_to_fp16_bits(offset), knots


if __name__ == "__main__":
    # Self-test: Sigmoid and GELU (with Table 3.3 origin bias -0.000543 at x=0)
    scale_b, off_b, sig_knots = build_pwl_table(lambda x: 1.0 / (1.0 + math.exp(-x)), -8.0, 8.0)
    one = float_to_fp16_bits(1.0)
    zero = float_to_fp16_bits(0.0)
    for xv in (-10.0, -2.0, 0.0, 0.25, 2.0, 10.0):
        out = ane_epilogue_goc_oracle(float_to_fp16_bits(xv), one, zero, ACT_LUT, scale_b, off_b, sig_knots)
        print(f"sigmoid({xv:5.2f}) -> 0x{out:04X} ({fp16_bits_to_float(out):.4f})")
