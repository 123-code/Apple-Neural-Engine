import math
import random
import cocotb
from cocotb.triggers import Timer

from oracle.b1_unpack_oracle import clean_fp16_input, FP16_POS_ZERO
from oracle.b5_epilogue_lut_oracle import (
    ACT_LUT,
    ACT_NONE,
    ACT_RELU,
    ane_epilogue_goc_oracle,
    build_pwl_table,
)
from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float


def _clean(bits: int) -> int:
    return clean_fp16_input(bits, op_is_mac=1)


@cocotb.test()
async def test_epilogue_goc_directed(dut):
    """Test GOC Bypass, ReLU, and 33-Knot PWL LUT (Sigmoid + Table 3.3 GELU origin bias)."""
    one = float_to_fp16_bits(1.0)
    zero = float_to_fp16_bits(0.0)

    # 1. Build 33-knot GELU table with Table 3.3 origin bias (-0.000543 at x=0, knot 16)
    scale_b, off_b, gelu_knots = build_pwl_table(
        lambda x: 0.5 * x * (1.0 + math.erf(x / math.sqrt(2.0))), -8.0, 8.0
    )
    gelu_knots[16] = float_to_fp16_bits(-0.000543)

    dut.lut_scale.value = scale_b
    dut.lut_offset.value = off_b
    for i in range(33):
        dut.knots[i].value = gelu_knots[i]

    # Check GELU(0.0) == -0.000543 (Table 3.3 probe)
    dut.x_in.value = zero
    dut.gain_in.value = one
    dut.bias_in.value = zero
    dut.act_mode.value = ACT_LUT
    await Timer(1, unit="ns")
    assert int(dut.y_out.value) == gelu_knots[16], (
        f"GELU(0) mismatch: got 0x{int(dut.y_out.value):04X}, expected 0x{gelu_knots[16]:04X}"
    )

    # 2. Check ReLU and Bypass with Gain/Bias: (-2.0 * 1.5 + 1.0 = -2.0 -> ReLU = +0.0)
    dut.x_in.value = float_to_fp16_bits(-2.0)
    dut.gain_in.value = float_to_fp16_bits(1.5)
    dut.bias_in.value = float_to_fp16_bits(1.0)
    dut.act_mode.value = ACT_NONE
    await Timer(1, unit="ns")
    assert fp16_bits_to_float(int(dut.y_out.value)) == -2.0

    dut.act_mode.value = ACT_RELU
    await Timer(1, unit="ns")
    assert int(dut.y_out.value) == FP16_POS_ZERO

    # 3. Check 33-knot Sigmoid across domain & clamping past [-8, +8]
    scale_s, off_s, sig_knots = build_pwl_table(lambda x: 1.0 / (1.0 + math.exp(-x)), -8.0, 8.0)
    dut.lut_scale.value = scale_s
    dut.lut_offset.value = off_s
    for i in range(33):
        dut.knots[i].value = sig_knots[i]

    for xv in (-20.0, -8.0, -3.25, -0.5, 0.0, 0.25, 3.75, 8.0, 20.0):
        xb = float_to_fp16_bits(xv)
        expected = ane_epilogue_goc_oracle(xb, one, zero, ACT_LUT, scale_s, off_s, sig_knots)
        dut.x_in.value = xb
        dut.gain_in.value = one
        dut.bias_in.value = zero
        dut.act_mode.value = ACT_LUT
        await Timer(1, unit="ns")
        actual = int(dut.y_out.value)
        assert actual == expected, (
            f"Sigmoid({xv}) mismatch: Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )


@cocotb.test()
async def test_epilogue_goc_randomized(dut):
    """Test 20,000 randomized (x, gain, bias, mode) combinations against the oracle."""
    rng = random.Random(505)
    scale_s, off_s, sig_knots = build_pwl_table(lambda x: 1.0 / (1.0 + math.exp(-x)), -8.0, 8.0)
    dut.lut_scale.value = scale_s
    dut.lut_offset.value = off_s
    for i in range(33):
        dut.knots[i].value = sig_knots[i]

    for i in range(20000):
        xb = _clean(rng.randint(0, 0xFFFF))
        gb = _clean(rng.randint(0, 0xFFFF))
        bb = _clean(rng.randint(0, 0xFFFF))
        mode = rng.choice([ACT_NONE, ACT_RELU, ACT_LUT])

        expected = ane_epilogue_goc_oracle(xb, gb, bb, mode, scale_s, off_s, sig_knots)
        dut.x_in.value = xb
        dut.gain_in.value = gb
        dut.bias_in.value = bb
        dut.act_mode.value = mode
        await Timer(1, unit="ns")
        actual = int(dut.y_out.value)
        assert actual == expected, (
            f"Vector {i} (mode={mode}) mismatch: x=0x{xb:04X} g=0x{gb:04X} b=0x{bb:04X} | "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )
