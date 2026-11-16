import random
import cocotb
from cocotb.triggers import Timer

from oracle.b1_unpack_oracle import clean_fp16_input, FP16_POS_ZERO, FP16_POS_INF
from oracle.b3_radix4_adder_oracle import ane_radix4_tile_oracle
from oracle.fp16_utils import float_to_fp16_bits


def _pack4(vals: list[int]) -> int:
    return (
        ((vals[3] & 0xFFFF) << 48)
        | ((vals[2] & 0xFFFF) << 32)
        | ((vals[1] & 0xFFFF) << 16)
        | (vals[0] & 0xFFFF)
    )


def _clean4(vals: list[int]) -> list[int]:
    return [clean_fp16_input(v, op_is_mac=1) for v in vals]


@cocotb.test()
async def test_tile4_directed(dut):
    """Directed tests for Brick 3b (ane_radix4_mac_tile), including Table 3.1 tiles."""
    one = float_to_fp16_bits(1.0)
    b4090 = float_to_fp16_bits(4090.0)
    nb4090 = float_to_fp16_bits(-4090.0)
    b4096 = float_to_fp16_bits(4096.0)
    nb4096 = float_to_fp16_bits(-4096.0)

    cases = [
        ([one, one, one, one], [one, one, one, one]),
        # §3.2: [4096, 1, 1, 1] drops the trailing 1s inside the tile
        ([b4096, one, one, one], [one, one, one, one]),
        # Table 3.1 cancellation tiles: B=4090 keeps 1s; B=4096 drops 1 before cancel, keeps trailing 1 after cancel
        ([one, b4090, nb4090, one], [one, one, one, one]),
        ([one, b4096, nb4096, one], [one, one, one, one]),
        ([b4096, one, nb4096, b4096], [one, one, one, one]),
        # §3.6 indeterminate combinations inside tile
        ([FP16_POS_ZERO, one, FP16_POS_INF, one], [FP16_POS_INF, one, one, FP16_POS_ZERO]),
        ([FP16_POS_INF, FP16_POS_INF, one, one], [one, float_to_fp16_bits(-1.0), one, one]),
    ]

    for x4, w4 in cases:
        xc, wc = _clean4(x4), _clean4(w4)
        expected = ane_radix4_tile_oracle(xc, wc)
        dut.x_bus.value = _pack4(xc)
        dut.w_bus.value = _pack4(wc)
        await Timer(1, unit="ns")
        actual = int(dut.tile_sum.value)
        assert actual == expected, (
            f"Directed tile mismatch: x={[hex(v) for v in xc]} w={[hex(v) for v in wc]} | "
            f"Oracle=0x{expected:05X} Hardware=0x{actual:05X}"
        )


@cocotb.test()
async def test_tile4_randomized(dut):
    """Test 50,000 randomized 4-lane MAC tiles against the oracle."""
    rng = random.Random(303)
    for i in range(50000):
        x4 = _clean4([rng.randint(0, 0xFFFF) for _ in range(4)])
        w4 = _clean4([rng.randint(0, 0xFFFF) for _ in range(4)])
        expected = ane_radix4_tile_oracle(x4, w4)
        dut.x_bus.value = _pack4(x4)
        dut.w_bus.value = _pack4(w4)
        await Timer(1, unit="ns")
        actual = int(dut.tile_sum.value)
        assert actual == expected, (
            f"Vector {i} tile mismatch: x={[hex(v) for v in x4]} w={[hex(v) for v in w4]} | "
            f"Oracle=0x{expected:05X} Hardware=0x{actual:05X}"
        )
