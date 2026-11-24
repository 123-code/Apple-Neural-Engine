"""m2_to_fp16 unit test (make TOP=m2_to_fp16 TEST=test_m2_to_fp16). Exhaustive version in ~/ane_rtl_kit/verilator."""
import random
import cocotb
from cocotb.triggers import Timer
from oracle.m2_mac import units_to_fp16


@cocotb.test()
async def test_m2_to_fp16(dut):
    rng = random.Random(8)
    lim = (1 << 31) - 1
    vals = [0, 1, -1, 2, 3, 4, 255, 256, 257, (1 << 31) - 1, -((1 << 31) - 1), 2049 << 16, (2049 << 16) + 1,
            -(2049 << 16), 32752 << 16, (32760 << 16) - 1, 32760 << 16]
    vals += [rng.randint(-lim, lim) >> rng.randint(0, 30) for _ in range(100000)]
    bad = 0
    for st, v in [(0, v) for v in vals] + [(1, 5), (2, 5), (3, 5)]:
        dut.acc.value = v; dut.st.value = st
        await Timer(1, unit="ns")
        exp = {0: units_to_fp16(v), 1: 0x7C00, 2: 0xFC00, 3: 0x0000}[st]
        got = int(dut.y.value)
        if got != exp:
            bad += 1
            if bad <= 10: cocotb.log.error(f"st={st} acc={v} expected {exp:04x} got {got:04x}")
    assert bad == 0, f"{bad} mismatches"
