import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, FallingEdge
import random

# Import your Golden Oracle
from oracle.b1_unpack_oracle import ane_unpack_stage0, FMT_INT4_LUT, FMT_FP16

@cocotb.test()
async def test_brick1_randomized(dut):
    """Test Brick 1 SystemVerilog against the Python Oracle using 10,000 random inputs."""
    
    # 1. Start the hardware clock (100 MHz / 10ns period)
    cocotb.start_soon(Clock(dut.clk, 10, unit="ns").start())
    
    # 2. Reset the hardware
    dut.rst_n.value = 0
    await RisingEdge(dut.clk)
    dut.rst_n.value = 1
    
    # Initialize the hardware 16-entry Palette (LUT) with some random 16-bit numbers
    lut_array = [random.randint(0, 0xFFFF) for _ in range(16)]
    for i in range(16):
        dut.lut[i].value = lut_array[i]

    # Downstream always ready so the 1-cycle pipe never stalls
    dut.ready_out.value = 1
    dut.sparse_mask_in.value = 1

    print("Running 10,000 randomized bit-exact tests...")

    # 3. The Verification Loop
    for _ in range(10000):
        # Generate random inputs
        x_rand       = random.randint(0, 0xFFFF) # Random 16-bit fp16
        w_fp16_rand  = random.randint(0, 0xFFFF) # Random 16-bit fp16
        w_nibble     = random.randint(0, 15)     # Random 4-bit key
        op_is_mac    = random.choice([0, 1])     # MAC or Elementwise?
        weight_fmt   = random.choice([FMT_FP16, FMT_INT4_LUT])
        
        # A. Ask the Python Oracle what the answer SHOULD be
        expected_x, expected_w = ane_unpack_stage0(
            x_bits=x_rand, 
            w_fp16_bits=w_fp16_rand, 
            w_nibble=w_nibble, 
            sparse_mask_bit=1, 
            weight_fmt=weight_fmt, 
            op_is_mac=op_is_mac, 
            lut_bits=lut_array
        )
        
        # B. Feed the exact same inputs into the Verilog hardware pins
        dut.x_in.value        = x_rand
        dut.w_fp16_in.value   = w_fp16_rand
        dut.w_nibble_in.value = w_nibble
        dut.weight_fmt.value  = weight_fmt
        dut.op_is_mac.value   = op_is_mac
        dut.valid_in.value    = 1
        
        # Tick the clock exactly once (since Brick 1 is a 1-clock-cycle stage)
        await RisingEdge(dut.clk)
        await FallingEdge(dut.clk)  # let the flop outputs settle before sampling
        
        # C. Read the hardware wires coming out the other side
        assert int(dut.valid_out.value) == 1, "valid_out should be high after accepting a beat"
        actual_x = int(dut.x_out.value)
        actual_w = int(dut.w_out.value)
        
        # D. The Ultimate Test: Do they match?
        assert actual_x == expected_x, f"X Mismatch! In:{hex(x_rand)} | Oracle:{hex(expected_x)} | Hardware:{hex(actual_x)}"
        assert actual_w == expected_w, f"W Mismatch! In:{hex(w_nibble)} | Oracle:{hex(expected_w)} | Hardware:{hex(actual_w)}"

    print("SUCCESS: Hardware perfectly matches the Golden Oracle for 10,000 edge cases!")