import random
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge

from oracle.b1_unpack_oracle import FMT_FP16, FMT_INT4_LUT, FMT_SPARSE, ane_unpack_stage0


@cocotb.test()
async def test_brick1_randomized(dut):
    """Test M2 Brick 1 unpack (pass-through x + fp16/int4/sparse weight decode) over 10,000 inputs."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst_n.value = 0
    dut.valid_in.value = 0
    dut.x_in.value = 0
    dut.w_fp16_in.value = 0
    dut.w_nibble_in.value = 0
    dut.sparse_mask_in.value = 1
    dut.weight_fmt.value = 0
    dut.ready_out.value = 1
    lut_array = [random.randint(0, 0xFFFF) for _ in range(16)]
    for i in range(16):
        dut.lut[i].value = lut_array[i]

    await RisingEdge(dut.clk)
    dut.rst_n.value = 1

    for _ in range(10000):
        x_rand = random.randint(0, 0xFFFF)
        w_fp16_rand = random.randint(0, 0xFFFF)
        w_nibble = random.randint(0, 15)
        sparse_bit = random.randint(0, 1)
        weight_fmt = random.choice([FMT_FP16, FMT_INT4_LUT, FMT_SPARSE])

        expected_x, expected_w = ane_unpack_stage0(
            x_bits=x_rand,
            w_fp16_bits=w_fp16_rand,
            w_nibble=w_nibble,
            sparse_mask_bit=sparse_bit,
            weight_fmt=weight_fmt,
            lut_bits=lut_array,
        )

        dut.x_in.value = x_rand
        dut.w_fp16_in.value = w_fp16_rand
        dut.w_nibble_in.value = w_nibble
        dut.sparse_mask_in.value = sparse_bit
        dut.weight_fmt.value = weight_fmt
        dut.valid_in.value = 1

        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)

        assert int(dut.valid_out.value) == 1
        assert int(dut.x_out.value) == expected_x
        assert int(dut.w_out.value) == expected_w
