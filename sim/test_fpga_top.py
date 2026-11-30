"""fpga/top.sv through its UART pins: frames in, fp16 results out, vs oracle/m2_mac.py.
Run: make -C sim TOP=top TEST=test_fpga_top"""
import random
import struct
import sys
from pathlib import Path

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, RisingEdge

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from test_mac_engine_m2 import expected_dot  # noqa: E402

C = 18                      # must match fpga/top.sv default


def frames(x, w, bias=0, gain=0x3C00, act=0):
    xs, ws = list(x), list(w)
    while len(xs) % 4: xs.append(0); ws.append(0)
    out = bytes([1]) + struct.pack("<HHB", bias, gain, act)
    for b in range(0, len(xs), 4):
        out += bytes([3 if b + 4 == len(xs) else 2]) + struct.pack("<8H", *xs[b:b + 4], *ws[b:b + 4])
    return out


async def send(dut, data):
    for byte in data:
        for bit in [0] + [byte >> i & 1 for i in range(8)] + [1]:
            dut.uart_rx_in.value = bit
            await ClockCycles(dut.clk, C)


async def recv(dut, n, out):
    for _ in range(n):
        while int(dut.uart_tx_out.value):
            await RisingEdge(dut.clk)
        await ClockCycles(dut.clk, C + C // 2)
        v = 0
        for i in range(8):
            v |= int(dut.uart_tx_out.value) << i
            await ClockCycles(dut.clk, C)
        out.append(v)


@cocotb.test()
async def test_uart_dots(dut):
    cocotb.start_soon(Clock(dut.clk, 37, unit="ns").start())
    dut.uart_rx_in.value = 1
    await ClockCycles(dut.clk, 40)
    rng = random.Random(7)
    cases = [([0x3C00], [0x3C00], 0, 0x3C00, 0)]           # 1*1
    for _ in range(40):
        K = rng.choice([1, 3, 4, 5, 9])
        x = [rng.randint(0, 0xFFFF) for _ in range(K)]; w = [rng.randint(0x2000, 0x5800) for _ in range(K)]
        cases.append((x, w, rng.choice([0, rng.randint(0, 0xFFFF)]), rng.choice([0x3C00, rng.randint(0, 0xFFFF)]),
                      rng.choice([0, 1])))
    got = []
    rx = cocotb.start_soon(recv(dut, 2, got))
    await send(dut, b"\x02\x11\x22")                       # truncated frame: must be dropped after idle
    await ClockCycles(dut.clk, 1 << 17)
    await send(dut, frames(*cases[0][:2]))
    await rx
    assert got == [0x00, 0x3C], f"resync/1*1: {got}"
    got = []
    rx = cocotb.start_soon(recv(dut, 2 * (len(cases) - 1), got))
    await send(dut, b"".join(frames(*c) for c in cases[1:]))  # back-to-back, no gaps
    await rx
    res = [got[i] | got[i + 1] << 8 for i in range(0, len(got), 2)]
    exp = [expected_dot(x, w, b, g, bool(a)) for x, w, b, g, a in cases[1:]]
    assert res == exp, [(i, f"{r:04x}", f"{e:04x}") for i, (r, e) in enumerate(zip(res, exp)) if r != e]
    assert int(dut.led.value) & 0x30 == 0x30, "frame_err/ovf LED lit"
