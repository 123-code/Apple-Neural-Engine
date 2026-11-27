module m2_to_fp16 (
    input  logic signed [31:0] acc,
    input  logic [1:0]         st,   // 0=FIN, 1=+INF, 2=-INF, 3=ZERO
    output logic [15:0]        y
);

    // Micro-Step 1: Extract sign, unsigned magnitude `mag`, and highest 1-bit index `msb`


endmodule
