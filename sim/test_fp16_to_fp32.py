import cocotb
from cocotb.triggers import Timer

from oracle.b1_unpack_oracle import clean_fp16_input
from oracle.b4_wide_accum_oracle import ane_fp16_to_fp32_oracle


@cocotb.test()
async def test_fp16_to_fp32_exhaustive(dut):
    """Exhaustively test all 65,536 cleaned fp16 inputs against the oracle."""
    for raw in range(0x10000):
        inp = clean_fp16_input(raw, op_is_mac=1)
        expected = ane_fp16_to_fp32_oracle(inp, frac_bits=10)
        dut.fp16_in.value = inp
        await Timer(1, unit="ns")
        actual = int(dut.fp32_out.value)
        assert actual == expected, (
            f"Mismatch at in=0x{inp:04X}: Oracle=0x{expected:08X} Hardware=0x{actual:08X}"
        )
