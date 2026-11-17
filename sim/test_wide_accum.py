import random
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge

from oracle.b1_unpack_oracle import clean_fp16_input
from oracle.b3_radix4_adder_oracle import ane_radix4_tile_oracle
from oracle.b4_wide_accum_oracle import (
    ane_fp16_to_fp32_oracle,
    ane_out_round_oracle,
    ane_wide_accum_add_oracle,
)
from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float


@cocotb.test()
async def test_wide_accum_5116_and_table_3_1(dut):
    """Verify the paper's 5116 probe and Table 3.1 cancellation probes through the wide accumulator."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())

    dut.rst_n.value = 0
    dut.valid_in.value = 0
    dut.clear.value = 0
    dut.fp32_in.value = 0
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    await RisingEdge(dut.clk)

    one = float_to_fp16_bits(1.0)

    async def run_dot_product(x_vec: list[int]) -> int:
        padded = list(x_vec)
        while len(padded) % 4 != 0:
            padded.append(0x0000)

        acc_oracle = 0x00000000
        for idx in range(0, len(padded), 4):
            tile_17b = ane_radix4_tile_oracle(padded[idx : idx + 4], [one] * 4)
            tile_fp32 = ane_fp16_to_fp32_oracle(tile_17b, frac_bits=11)
            is_first = 1 if idx == 0 else 0
            acc_oracle = (
                ane_wide_accum_add_oracle(0x00000000, tile_fp32)
                if is_first
                else ane_wide_accum_add_oracle(acc_oracle, tile_fp32)
            )

            dut.valid_in.value = 1
            dut.clear.value = is_first
            dut.fp32_in.value = tile_fp32
            await RisingEdge(dut.clk)
            await FallingEdge(dut.clk)
            assert int(dut.valid_out.value) == 1
            assert int(dut.fp32_out.value) == acc_oracle, (
                f"Beat {idx//4} mismatch: Oracle=0x{acc_oracle:08X} Hardware=0x{int(dut.fp32_out.value):08X}"
            )

        dut.valid_in.value = 0
        return ane_out_round_oracle(int(dut.fp32_out.value))

    # 1. [4096.0] + [1.0]*1024 -> 5116.0
    v5116 = [float_to_fp16_bits(4096.0)] + [one] * 1024
    out_5116 = fp16_bits_to_float(await run_dot_product(v5116))
    assert out_5116 == 5116.0, f"Expected 5116.0, got {out_5116}"

    # 2. Table 3.1 cancellation probes: B=4090 -> 16.0, B=4096 -> 4.0
    for B, exp_val in ((1024.0, 16.0), (3000.0, 16.0), (4090.0, 16.0), (4096.0, 4.0), (8000.0, 4.0), (30000.0, 4.0)):
        vec = [float_to_fp16_bits(B), float_to_fp16_bits(-B), one] * 16
        got = fp16_bits_to_float(await run_dot_product(vec))
        assert got == exp_val, f"B={B}: expected {exp_val}, got {got}"


@cocotb.test()
async def test_wide_accum_randomized(dut):
    """Test 10,000 random accumulation beats with random clear/valid gaps."""
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    rng = random.Random(405)

    dut.rst_n.value = 0
    dut.valid_in.value = 0
    dut.clear.value = 0
    dut.fp32_in.value = 0
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1

    acc_oracle = 0x00000000
    for i in range(10000):
        valid = 1 if rng.random() < 0.8 else 0
        clear = 1 if (i == 0 or rng.random() < 0.05) else 0
        raw_fp16 = clean_fp16_input(rng.randint(0, 0xFFFF), op_is_mac=1)
        in_fp32 = ane_fp16_to_fp32_oracle(raw_fp16, frac_bits=10)

        if valid:
            base = 0x00000000 if clear else acc_oracle
            acc_oracle = ane_wide_accum_add_oracle(base, in_fp32)

        dut.valid_in.value = valid
        dut.clear.value = clear
        dut.fp32_in.value = in_fp32
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)

        assert int(dut.valid_out.value) == valid
        assert int(dut.fp32_out.value) == acc_oracle, (
            f"Step {i} mismatch: Oracle=0x{acc_oracle:08X} Hardware=0x{int(dut.fp32_out.value):08X}"
        )
