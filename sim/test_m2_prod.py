"""m2_prod unit test (copy to ~/ane/sim; make TOP=m2_prod TEST=test_m2_prod). Ports: PLAN.md section 3.
Exhaustive 2^32 check: ~/ane_rtl_kit/verilator (cocotb is too slow for that)."""
import random
import cocotb
from cocotb.triggers import Timer
from oracle.m2_mac import product_units

CLAMP = 1 << 32


def expect(x, w):
    p = product_units(x, w)
    if isinstance(p, str):
        return 0, 1, int(p == "-inf")
    return max(-CLAMP, min(CLAMP, p)), 0, 0


@cocotb.test()
async def test_m2_prod(dut):
    rng = random.Random(7)
    edge = [0x0000, 0x8000, 0x0001, 0x03FF, 0x0400, 0x3C00, 0xBC00, 0x3C01, 0x7BFF, 0xFBFF, 0x7C00, 0xFC00, 0x7E00, 0xFE00]
    vecs = [(a, b) for a in edge for b in edge] + [(rng.getrandbits(16), rng.getrandbits(16)) for _ in range(100000)]
    bad = 0
    for x, w in vecs:
        dut.x.value = x; dut.w.value = w
        await Timer(1, unit="ns")
        got = (dut.p.value.to_signed(), int(dut.inf.value), int(dut.inf_neg.value))
        exp = expect(x, w)
        if exp[1] and got[1:] == exp[1:]:
            continue                                  # p is don't-care when inf
        if got != exp:
            bad += 1
            if bad <= 10: cocotb.log.error(f"x={x:04x} w={w:04x} expected {exp} got {got}")
    assert bad == 0, f"{bad}/{len(vecs)} mismatches"
