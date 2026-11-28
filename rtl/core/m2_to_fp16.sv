module m2_to_fp16 (
    input  logic signed [31:0] acc,
    input  logic [1:0]         st,   // 0=FIN, 1=+INF, 2=-INF, 3=ZERO
    output logic [15:0]        y

);

    // Micro-Step 1: Extract sign, unsigned magnitude `mag`, and highest 1-bit index `msb`
    logic sign;
    logic [31:0] mag;
    logic [4:0] msb;
    
    assign sign = acc[31];
    assign mag = (sign == 1'b1?32'(-acc):32'(acc));

    always_comb begin
        msb = 5'd0;
        for(int i = 0;i<32;i++)begin
            if(mag[i] == 1'b1) begin
                msb = 5'(i);
            end
        end
        
    end

endmodule
