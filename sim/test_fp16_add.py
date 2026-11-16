import random
import cocotb
from cocotb.triggers import Timer

from oracle.b1_unpack_oracle import clean_fp16_input, FP16_POS_ZERO, FP16_POS_INF
from oracle.b3_radix4_adder_oracle import ane_fp16_add_oracle
from oracle.fp16_utils import float_to_fp16_bits


def _clean(bits: int) -> int:
    return clean_fp16_input(bits, op_is_mac=1)


@cocotb.test()
async def test_fp16_add_directed(dut):
    """Directed corner-case tests for Brick 3a (ane_fp16_adder, FRAC_BITS=10)."""
    corner_cases = [
        (float_to_fp16_bits(1.0), float_to_fp16_bits(1.0)),
        # Equal exponent, different fraction (tests {exp, frac} compare)
        (float_to_fp16_bits(1.5), float_to_fp16_bits(-1.25)),
        (float_to_fp16_bits(-1.5), float_to_fp16_bits(1.25)),
        # Cancellation to exact +0.0
        (float_to_fp16_bits(4096.0), float_to_fp16_bits(-4096.0)),
        # Large cancellation needing multi-bit left shift (LZC)
        (float_to_fp16_bits(1024.0), float_to_fp16_bits(-1023.0)),
        # Zero & Infinity rules (§3.6)
        (FP16_POS_ZERO, float_to_fp16_bits(3.5)),
        (0x8000, 0x8000),
        (FP16_POS_ZERO, 0x8000),
        (FP16_POS_INF, 0xFC00),  # Inf - Inf -> +0.0
        (FP16_POS_INF, FP16_POS_INF),
        # Overflow
        (float_to_fp16_bits(65504.0), float_to_fp16_bits(65504.0)),
    ]

    for a_bits, b_bits in corner_cases:
        a_c, b_c = _clean(a_bits), _clean(b_bits)
        expected = ane_fp16_add_oracle(a_c, b_c, frac_bits=10)
        dut.a_in.value = a_c
        dut.b_in.value = b_c
        await Timer(1, unit="ns")
        actual = int(dut.add_result.value)
        assert actual == expected, (
            f"Directed mismatch: 0x{a_c:04X} + 0x{b_c:04X} | "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )


@cocotb.test()
async def test_fp16_add_randomized(dut):
    """Test 50,000 randomized fp16 pairs (plus near-cancellations) against the oracle."""
    rng = random.Random(123)
    specials = [
        FP16_POS_ZERO,
        0x8000,
        FP16_POS_INF,
        0xFC00,
        0x3C00,
        0xBC00,
        0x7BFF,
        0xFBFF,
        0x0400,
        0x8400,
    ]

    for i in range(50000):
        if i < 500:
            a_bits = rng.choice(specials)
            b_bits = rng.choice(specials) if i % 2 == 0 else rng.randint(0, 0xFFFF)
        elif i < 5000:
            # Bias toward same/close exponents and opposite signs to stress LZC
            a_bits = rng.randint(0, 0xFFFF)
            b_bits = a_bits ^ 0x8000 ^ rng.randint(0, 0x7)
        else:
            a_bits = rng.randint(0, 0xFFFF)
            b_bits = rng.randint(0, 0xFFFF)

        a_c, b_c = _clean(a_bits), _clean(b_bits)
        expected = ane_fp16_add_oracle(a_c, b_c, frac_bits=10)

        dut.a_in.value = a_c
        dut.b_in.value = b_c
        await Timer(1, unit="ns")
        actual = int(dut.add_result.value)

        assert actual == expected, (
            f"Vector {i} mismatch: 0x{a_c:04X} + 0x{b_c:04X} | "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )
