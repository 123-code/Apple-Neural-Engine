import random
import cocotb
from cocotb.triggers import Timer

from oracle.b1_unpack_oracle import clean_fp16_input, FP16_POS_ZERO, FP16_POS_INF
from oracle.b2_fp16_mul_oracle import ane_fp16_mul_oracle
from oracle.fp16_utils import float_to_fp16_bits


def _clean(bits: int) -> int:
    """Apply Brick 1 MAC-mode input cleaning (NaN->+Inf, denormal->+0.0)."""
    return clean_fp16_input(bits, op_is_mac=1)


@cocotb.test()
async def test_fp16_mul_directed(dut):
    """Directed corner-case tests for Brick 2 (ane_fp16_multiplier)."""
    corner_cases = [
        (float_to_fp16_bits(1.0), float_to_fp16_bits(1.0)),
        (float_to_fp16_bits(1.5), float_to_fp16_bits(-2.0)),
        # ANE §3.6 indeterminate: 0 * Inf -> +0.0
        (FP16_POS_ZERO, FP16_POS_INF),
        (0x8000, FP16_POS_INF),
        (0xFC00, FP16_POS_ZERO),
        # Rounding mantissa carry-out: 1.1111111111^2
        (0x3FFF, 0x3FFF),
        # Tie-to-even at halfway point
        (0x3C01, 0x3C01),
        (0x3C02, 0x3C01),
        # Overflow & Underflow
        (float_to_fp16_bits(65504.0), float_to_fp16_bits(2.0)),
        (float_to_fp16_bits(2.0**-10), float_to_fp16_bits(2.0**-10)),
        # Min normal boundary
        (0x0400, 0x3C00),
        (0x0400, 0x3800),  # 2^-14 * 0.5 -> underflow flush
    ]

    for a_bits, b_bits in corner_cases:
        a_c, b_c = _clean(a_bits), _clean(b_bits)
        expected = ane_fp16_mul_oracle(a_c, b_c)
        dut.a_in.value = a_c
        dut.b_in.value = b_c
        await Timer(1, unit="ns")
        actual = int(dut.z_out.value)
        assert actual == expected, (
            f"Directed mismatch: 0x{a_c:04X} * 0x{b_c:04X} | "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )


@cocotb.test()
async def test_fp16_mul_randomized(dut):
    """Test 50,000 randomized fp16 pairs (including special values) against the oracle."""
    rng = random.Random(42)
    specials = [
        FP16_POS_ZERO,
        0x8000,        # -0.0
        FP16_POS_INF,  # +Inf
        0xFC00,        # -Inf
        0x3C00,        # 1.0
        0xBC00,        # -1.0
        0x3FFF,        # max mantissa < 2.0 (rounding carry trigger)
        0x7BFF,        # max finite (65504.0)
        0x0400,        # min normal (2^-14)
    ]

    for i in range(50000):
        if i < 500:
            a_bits = rng.choice(specials)
            b_bits = rng.choice(specials) if i % 2 == 0 else rng.randint(0, 0xFFFF)
        else:
            a_bits = rng.randint(0, 0xFFFF)
            b_bits = rng.randint(0, 0xFFFF)

        a_c, b_c = _clean(a_bits), _clean(b_bits)
        expected = ane_fp16_mul_oracle(a_c, b_c)

        dut.a_in.value = a_c
        dut.b_in.value = b_c
        await Timer(1, unit="ns")
        actual = int(dut.z_out.value)

        assert actual == expected, (
            f"Vector {i} mismatch: 0x{a_c:04X} * 0x{b_c:04X} | "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )

