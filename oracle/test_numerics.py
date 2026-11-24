from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float
from oracle.b1_unpack_oracle import FP16_POS_ZERO, FP16_POS_INF
from oracle.b5_epilogue_lut_oracle import ACT_NONE, ACT_RELU, ane_epilogue_goc_oracle
from oracle.ane_numerics import (
    FP16_NEG_INF,
    ane_dot_product,
    ane_fp16_mul,
    ane_fp_add,
    fp16_bits_to_fpval,
    fpval_to_fp16_bits,
    fpval_to_fp32_bits,
    fp32_bits_to_fpval,
)


def test_table_3_1_cancellation_both_orders():
    one = float_to_fp16_bits(1.0)
    expected = {
        1024.0: 16.0,
        3000.0: 16.0,
        4090.0: 16.0,
        4096.0: 4.0,
        8000.0: 4.0,
        16000.0: 4.0,
        30000.0: 4.0,
    }
    for B, exp_out in expected.items():
        v1 = [float_to_fp16_bits(B), float_to_fp16_bits(-B), one] * 16
        v2 = [float_to_fp16_bits(B), one, float_to_fp16_bits(-B)] * 16
        out1 = fp16_bits_to_float(ane_dot_product(v1, [one] * len(v1)))
        out2 = fp16_bits_to_float(ane_dot_product(v2, [one] * len(v2)))
        assert out1 == exp_out, f"[B,-B,1] failed at B={B}: got {out1}, expected {exp_out}"
        assert out2 == exp_out, f"[B,1,-B] failed at B={B}: got {out2}, expected {exp_out}"


def test_5116_and_16000_ones():
    one = float_to_fp16_bits(1.0)
    v5116 = [float_to_fp16_bits(4096.0)] + [one] * 1024
    assert fp16_bits_to_float(ane_dot_product(v5116, [one] * len(v5116))) == 5116.0

    v16k = [one] * 16000
    assert fp16_bits_to_float(ane_dot_product(v16k, v16k)) == 16000.0


def test_output_ceiling_and_tie_rounding():
    one = float_to_fp16_bits(1.0)
    assert ane_dot_product([float_to_fp16_bits(32752.0)], [one]) == float_to_fp16_bits(32752.0)
    assert ane_dot_product([float_to_fp16_bits(32768.0)], [one]) == FP16_POS_INF
    assert ane_dot_product([float_to_fp16_bits(-32768.0)], [one]) == FP16_NEG_INF

    # 2048 + 1 at fp16 spacing 2 -> 2048 (round half to even)
    v2049 = [float_to_fp16_bits(2048.0), one]
    assert fp16_bits_to_float(ane_dot_product(v2049, [one, one])) == 2048.0


def test_indeterminate_rules():
    # 0 * Inf -> +0.0
    assert ane_fp16_mul(FP16_POS_ZERO, FP16_POS_INF) == FP16_POS_ZERO
    assert ane_fp16_mul(FP16_POS_INF, FP16_POS_ZERO) == FP16_POS_ZERO
    assert ane_fp16_mul(0x8000, FP16_POS_INF) == FP16_POS_ZERO

    # Inf - Inf -> +0.0 in accumulator
    pos_inf = fp16_bits_to_fpval(FP16_POS_INF)
    neg_inf = fp16_bits_to_fpval(FP16_NEG_INF)
    res = ane_fp_add(pos_inf, neg_inf, target_sig_bits=24)
    assert fpval_to_fp16_bits(res) == FP16_POS_ZERO

    # Dot product of [Inf, 1.0] * [0.0, 1.0] -> 1.0 (not NaN)
    assert fp16_bits_to_float(
        ane_dot_product([FP16_POS_INF, float_to_fp16_bits(1.0)], [FP16_POS_ZERO, float_to_fp16_bits(1.0)])
    ) == 1.0


def test_fp32_roundtrip_and_goc():
    for val in (0.0, -0.0, 1.0, -3.5, 4096.0, 32752.0, float("inf"), float("-inf")):
        b16 = float_to_fp16_bits(val)
        b32 = fpval_to_fp32_bits(fp16_bits_to_fpval(b16))
        back = fpval_to_fp16_bits(fp32_bits_to_fpval(b32), ceiling_exp=None)
        assert back == b16

    # Post op: (-2.0) * 1.5 + 1.0 = -2.0; with ReLU -> +0.0
    x = float_to_fp16_bits(-2.0)
    s = float_to_fp16_bits(1.5)
    b = float_to_fp16_bits(1.0)
    assert fp16_bits_to_float(ane_epilogue_goc_oracle(x, s, b, ACT_NONE)) == -2.0
    assert ane_epilogue_goc_oracle(x, s, b, ACT_RELU) == FP16_POS_ZERO

