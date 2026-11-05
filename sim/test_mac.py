import cocotb
import numpy as np

@cocotb.test()
async def run_randomized_fuzz(dut):
    """Feed 10,000 random FP16 numbers into the hardware and compare against NumPy."""
    
    for i in range(10000):
        # 1. Generate two random 16-bit binary strings
        rand_a = generate_random_16_bits()
        rand_b = generate_random_16_bits()
        
        # 2. Feed them into YOUR physical silicon (the DUT - Device Under Test)
        dut.a_in.value = rand_a
        dut.b_in.value = rand_b
        await Timer(1, units="ns") # Wait for electricity to flow through your gates
        
        # 3. Ask the Oracle (NumPy) what the answer SHOULD be
        # (We convert the raw binary to a Python float16, multiply, and convert back to binary)
        float_a = binary_to_np_float16(rand_a)
        float_b = binary_to_np_float16(rand_b)
        oracle_answer = float_a * float_b 
        oracle_binary = np_float16_to_binary(oracle_answer)
        
        # 4. Compare your silicon against the Oracle
        silicon_answer = dut.z_out.value
        
        assert silicon_answer == oracle_binary, f"BUG! Silicon: {silicon_answer}, Oracle: {oracle_binary}"