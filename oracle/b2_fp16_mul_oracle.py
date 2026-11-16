"""
Brick 2 Golden Oracle: Bit-exact fp16 * fp16 multiplier (MAC mode).
"""

from oracle.ane_numerics import ane_fp16_mul
from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float


def ane_fp16_mul_oracle(a_bits: int, b_bits: int) -> int:
    """Bit-exact Brick 2 oracle matching ANE MAC-mode fp16 multiplication."""
    return ane_fp16_mul(a_bits & 0xFFFF, b_bits & 0xFFFF)


if __name__ == "__main__":
    cases = [
        (1.0, 1.0),
        (1.5, -2.0),
        (0.0, float("inf")),
        (float("-inf"), 0.0),
        (65504.0, 2.0),
        (2**-10, 2**-10),
    ]
    for a, b in cases:
        ab, bb = float_to_fp16_bits(a), float_to_fp16_bits(b)
        zb = ane_fp16_mul_oracle(ab, bb)
        print(f"{a} * {b} -> 0x{zb:04X} ({fp16_bits_to_float(zb)})")

