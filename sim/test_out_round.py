import random
import cocotb
from cocotb.triggers import Timer

from oracle.b1_unpack_oracle import FP16_POS_ZERO, FP16_POS_INF
from oracle.b4_wide_accum_oracle import ane_fp16_to_fp32_oracle, ane_out_round_oracle
from oracle.fp16_utils import float_to_fp16_bits


@cocotb.test()
async def test_out_round_directed(dut):
    """Directed tests for Brick 4b (ane_out_round), including 32752 vs 32768 ceiling."""
    cases = [
        0x00000000,  # +0.0
        0x80000000,  # -0.0
        0x7F800000,  # +Inf
        0xFF800000,  # -Inf
        ane_fp16_to_fp32_oracle(float_to_fp16_bits(1.0)),
        ane_fp16_to_fp32_oracle(float_to_fp16_bits(32752.0)),  # max below 2^15 ceiling -> passes (0x77FF)
        0x47000000,  # +32768.0 (2^15) in fp32 -> must saturate to +Inf (0x7C00)
        0xC7000000,  # -32768.0 (-2^15) in fp32 -> must saturate to -Inf (0xFC00)
        0x45000800,  # 2048.5 in fp32
        0x45001000,  # 2049.0 in fp32 -> tie-to-even at spacing 2 -> 2048.0 (0x6800)
    ]

    for fp32_val in cases:
        expected = ane_out_round_oracle(fp32_val)
        dut.fp32_in.value = fp32_val
        await Timer(1, unit="ns")
        actual = int(dut.fp16_out.value)
        assert actual == expected, (
            f"Directed mismatch at fp32=0x{fp32_val:08X}: "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )


@cocotb.test()
async def test_out_round_randomized(dut):
    """Test 50,000 randomized fp32 values in the fp16 dynamic range against the oracle."""
    rng = random.Random(404)
    for i in range(50000):
        sign = rng.randint(0, 1)
        # Focus exponents around fp16 range (exp_32 in 100..155) plus specials
        exp = rng.choice([0, 255]) if i < 500 else rng.randint(100, 155)
        frac = 0 if exp in (0, 255) else rng.randint(0, 0x7FFFFF)
        fp32_val = (sign << 31) | (exp << 23) | frac

        expected = ane_out_round_oracle(fp32_val)
        dut.fp32_in.value = fp32_val
        await Timer(1, unit="ns")
        actual = int(dut.fp16_out.value)
        assert actual == expected, (
            f"Vector {i} mismatch at fp32=0x{fp32_val:08X}: "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )
