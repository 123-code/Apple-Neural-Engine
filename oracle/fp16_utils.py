# oracle/fp16_utils.py
import numpy as np

def float_to_fp16_bits(val: float) -> int:
    """Convert a Python float into its raw 16-bit IEEE-754 fp16 integer (0x0000..0xFFFF)."""
    return int(np.float16(val).view(np.uint16))

def fp16_bits_to_float(bits: int) -> float:
    """Convert a raw 16-bit integer (0x0000..0xFFFF) back into a Python float."""
    return float(np.uint16(bits & 0xFFFF).view(np.float16))

def unpack_fp16(bits: int) -> tuple[int, int, int]:
    """Slice a 16-bit fp16 word into (sign_1b, exp_5b, frac_10b)."""
    sign = (bits >> 15) & 0x1
    exp  = (bits >> 10) & 0x1F
    frac = bits & 0x3FF
    return sign, exp, frac
    