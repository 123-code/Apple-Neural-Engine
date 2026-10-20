# oracle/b1_unpack_oracle.py
from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float, unpack_fp16

# Weight format modes
FMT_FP16     = 0
FMT_INT4_LUT = 1
FMT_SPARSE   = 2

FP16_POS_ZERO = 0x0000
FP16_POS_INF  = 0x7C00

def clean_fp16_input(bits: int, op_is_mac: int) -> int:
    """
    Implements Chapter 3.6 Input Boundary Rules:
      1. Any NaN (exp == 0x1F and frac != 0) is coerced to +Infinity (0x7C00).
      2. Any Denormal (exp == 0x00 and frac != 0) is flushed to +0.0 (0x0000)
         when op_is_mac == 1, but preserved bit-exact when op_is_mac == 0.
    """
    _, exp, frac = unpack_fp16(bits)

    if exp == 0x1F and frac != 0:
        return FP16_POS_INF          # Rule 1: NaN -> +Inf (0x7C00)
    if exp == 0x00 and frac != 0 and op_is_mac == 1:
        return FP16_POS_ZERO         # Rule 2: MAC flushes denormals to +0.0
    return bits & 0xFFFF             # Otherwise preserve bit-for-bit


def ane_unpack_stage0(
    x_bits: int,
    w_fp16_bits: int,
    w_nibble: int,
    sparse_mask_bit: int,
    weight_fmt: int,
    op_is_mac: int,
    lut_bits: list[int],
) -> tuple[int, int]:
    """
    Golden behavioral model of Brick 1 (Stage 0).
    Returns (x_out_bits, w_out_bits) after 1 clock cycle.
    """
    # 1. Unzip the weight according to weight_fmt (Ch. 7.2 & 25.2)
    if weight_fmt == FMT_FP16:
        raw_w = w_fp16_bits & 0xFFFF
    elif weight_fmt == FMT_INT4_LUT:
        raw_w = lut_bits[w_nibble & 0xF] & 0xFFFF
    elif weight_fmt == FMT_SPARSE:
        raw_w = (w_fp16_bits & 0xFFFF) if (sparse_mask_bit & 1) else FP16_POS_ZERO
    else:
        raw_w = FP16_POS_ZERO

    # 2. Apply input boundary NaN/Denormal rules to both activation and weight
    x_out = clean_fp16_input(x_bits, op_is_mac)
    w_out = clean_fp16_input(raw_w, op_is_mac)
    return x_out, w_out


if __name__ == "__main__":
    # Self-test using the exact examples from Chapters 3.6 and 7.2!
    lut = [float_to_fp16_bits(0.0), float_to_fp16_bits(1.0)] + [0]*14

    print("=== Brick 1 Golden Oracle Self-Test ===")
    # Test 1: NaN coercion (0x7E00 is quiet NaN -> must become 0x7C00 = +Inf)
    x_out, _ = ane_unpack_stage0(0x7E00, 0x3C00, 0, 1, FMT_FP16, 1, lut)
    print(f"1. NaN (0x7E00)       -> 0x{x_out:04X} ({fp16_bits_to_float(x_out)}) [Expected: 0x7C00 (+inf)]")

    # Test 2: Denormal 2^-24 (0x0001) in MAC vs Elementwise path (Ch. 3.6 p. 17)
    x_mac, _ = ane_unpack_stage0(0x0001, 0x3C00, 0, 1, FMT_FP16, op_is_mac=1, lut_bits=lut)
    x_ew,  _ = ane_unpack_stage0(0x0001, 0x3C00, 0, 1, FMT_FP16, op_is_mac=0, lut_bits=lut)
    print(f"2. Denorm 2^-24 MAC   -> 0x{x_mac:04X} [Expected: 0x0000 (flushed)]")
    print(f"   Denorm 2^-24 EW    -> 0x{x_ew:04X} [Expected: 0x0001 (preserved!)]")

    # Test 3: Ch. 7.2 (p. 42) int4 LUT packed bytes 0x01 and 0x10 -> nibbles [1, 0, 0, 1]
    packed_bytes = [0x01, 0x10]
    nibbles = [b & 0xF for b in packed_bytes] + [(b >> 4) & 0xF for b in packed_bytes]
    # Note: byte 0x01 has low nibble 1, high nibble 0; byte 0x10 has low nibble 0, high nibble 1
    nibbles_ordered = [0x01 & 0xF, (0x01 >> 4) & 0xF, 0x10 & 0xF, (0x10 >> 4) & 0xF]
    unzipped = [fp16_bits_to_float(ane_unpack_stage0(0x3C00, 0, n, 1, FMT_INT4_LUT, 1, lut)[1]) for n in nibbles_ordered]
    print(f"3. int4 LUT 0x01,0x10 -> {unzipped} [Expected: [1.0, 0.0, 0.0, 1.0]]")