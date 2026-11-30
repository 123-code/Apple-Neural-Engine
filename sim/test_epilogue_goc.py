import random
import cocotb
from cocotb.triggers import Timer

from oracle.m2_epilogue import fp16_mul_away


@cocotb.test()
async def test_epilogue_goc_m2(dut):
    """Test M2 epilogue scale (`m2_fp16_mul_away`) + Bypass/ReLU across 20,000 random pairs."""
    rng = random.Random(505)
    dut.lut_scale.value = 0x3C00
    dut.lut_offset.value = 0x0000
    for i in range(33):
        dut.knots[i].value = 0

    for i in range(20000):
        xb = rng.randint(0, 0xFFFF)
        gb = rng.randint(0, 0xFFFF)
        relu = rng.randint(0, 1)

        scaled = fp16_mul_away(xb, gb)
        expected = 0x0000 if (relu and (scaled >> 15)) else scaled

        dut.x_in.value = xb
        dut.gain_in.value = gb
        dut.act_mode.value = relu
        await Timer(1, unit="ns")
        actual = int(dut.y_out.value)
        assert actual == expected, (
            f"Vector {i} (relu={relu}) mismatch: x=0x{xb:04X} g=0x{gb:04X} | "
            f"Oracle=0x{expected:04X} Hardware=0x{actual:04X}"
        )
