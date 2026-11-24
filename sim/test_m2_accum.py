"""m2_accum unit test (make TOP=m2_accum TEST=test_m2_accum). Ports: PLAN.md section 3.
Reference = lane-order fold of the accumulator state machine (same rules as ref_c/m2_ref.h)."""
import random
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge

LIMIT = 1 << 31
FIN, PINF, NINF, ZERO = 0, 1, 2, 3


def fold(st, acc, inf, neg, p):
    if st == FIN:
        if inf: return (NINF if neg else PINF), acc
        s = acc + p
        if s >= LIMIT: return PINF, acc
        if s <= -LIMIT: return NINF, acc
        return FIN, s
    if inf and ((st == PINF and neg) or (st == NINF and not neg)): return ZERO, acc
    return st, acc


@cocotb.test()
async def test_m2_accum(dut):
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    rng = random.Random(9)
    dut.rst_n.value = 0; dut.valid.value = 0; dut.first.value = 0
    await RisingEdge(dut.clk); dut.rst_n.value = 1
    st, acc, bad = FIN, 0, 0
    for i in range(50000):
        valid = rng.random() < 0.85; first = i == 0 or rng.random() < 0.1
        mag = rng.choice([1 << 10, 1 << 20, 1 << 29, 1 << 31, 1 << 32])
        lanes = [(rng.random() < 0.01, rng.getrandbits(1), rng.randint(-mag, mag)) for _ in range(4)]
        b = (rng.random() < 0.005, rng.getrandbits(1), rng.randint(-(1 << 30), 1 << 30))
        dut.valid.value = int(valid); dut.first.value = int(first)
        dut.bias_inf.value = int(b[0]); dut.bias_inf_neg.value = b[1]; dut.bias_units.value = b[2]
        for k, (inf, neg, p) in enumerate(lanes):
            dut.p[k].value = p
        dut.inf.value = sum(int(l[0]) << k for k, l in enumerate(lanes))
        dut.inf_neg.value = sum(l[1] << k for k, l in enumerate(lanes))
        if valid:
            if first: st, acc = fold(FIN, 0, *b)
            for l in lanes: st, acc = fold(st, acc, *l)
        await RisingEdge(dut.clk); await FallingEdge(dut.clk)
        got_st = int(dut.st.value); got_acc = dut.acc.value.to_signed()
        if got_st != st or (st == FIN and got_acc != acc):
            bad += 1
            if bad <= 10: cocotb.log.error(f"beat {i}: expected st={st} acc={acc} got st={got_st} acc={got_acc}")
    assert bad == 0, f"{bad} mismatches"
