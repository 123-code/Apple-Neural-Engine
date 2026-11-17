"""
Brick 4 Golden Oracle:
  1. `ane_fp16_to_fp32_oracle(bits, frac_bits=10)` -> 32-bit IEEE fp32 int
  2. `ane_out_round_oracle(fp32_bits)`             -> 16-bit fp16 int (with 2^15 = 32768 ceiling -> ±Inf)
  3. `ane_wide_accum_add_oracle(acc_fp32, tile_fp32)` -> 32-bit IEEE fp32 int (Inf - Inf -> +0.0)
"""

from oracle.ane_numerics import (
    FpVal,
    ane_fp_add,
    fp32_bits_to_fpval,
    fpval_to_fp16_bits,
    fpval_to_fp32_bits,
)
from oracle.b3_radix4_adder_oracle import _bits_to_fpval


def ane_fp16_to_fp32_oracle(bits: int, frac_bits: int = 10) -> int:
    """Up-convert {sign[1], exp[5], frac[frac_bits]} to 32-bit IEEE fp32."""
    v = _bits_to_fpval(bits, frac_bits=frac_bits)
    return fpval_to_fp32_bits(v)


def ane_out_round_oracle(fp32_bits: int) -> int:
    """Round 32-bit IEEE fp32 to 16-bit fp16 with ANE MAC ceiling (|val| >= 32768 -> ±Inf)."""
    v = fp32_bits_to_fpval(fp32_bits & 0xFFFFFFFF)
    return fpval_to_fp16_bits(v, ceiling_exp=15)


def ane_wide_accum_add_oracle(acc_fp32_bits: int, in_fp32_bits: int) -> int:
    """Add two 32-bit IEEE fp32 numbers in the wide accumulator (Inf - Inf -> +0.0)."""
    va = fp32_bits_to_fpval(acc_fp32_bits & 0xFFFFFFFF)
    vb = fp32_bits_to_fpval(in_fp32_bits & 0xFFFFFFFF)
    # Use fixed 24-bit alignment matching `ane_fp16_adder #(.FRAC_BITS(23))`
    res = ane_fp_add(
        va,
        vb,
        target_sig_bits=24,
        min_exp=-126,
        max_exp=127,
        flush_subnormals=True,
        align_sig_bits=24,
    )
    return fpval_to_fp32_bits(res)
