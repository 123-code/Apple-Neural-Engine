module ane_fp16_to_fp32 (
    input  logic [15:0] fp16_in,
    output logic [31:0] fp32_out
);

    // 1. Unpack the FP16 wire
    logic        sign_16 = fp16_in[15];
    logic [4:0]  exp_16  = fp16_in[14:10];
    logic [9:0]  frac_16 = fp16_in[9:0];

    // 2. Create the destination FP32 wires
    logic        sign_32;
    logic [7:0]  exp_32;
    logic [22:0] frac_32;

    always_comb begin
        // 3. Up-convert the pieces!
        
        // Pass the sign bit straight through
        sign_32 = sign_16;
        
        // agregamos 112 como bias para no usar exponentes negativos, y comparadores estandar
        exp_32  = exp_16 + 112;
        
        // agregamos 13 0's para hacer espacio por los bits que faltan
        frac_32 = {frac_16,13'b0};
    end


    assign fp32_out = {sign_32, exp_32, frac_32};

endmodule