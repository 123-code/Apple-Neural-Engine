module ane_fp16_multiplier (
    input  logic [15:0] a_in,
    input  logic [15:0] b_in,

    // The raw, un-normalized outputs
    output logic        sign_out,
    output logic [5:0]  exp_out,
    output logic [21:0] frac_out,
    output logic[11:0] frac_1_out,
    output logic [11:0] frac_2_out
);


    assign sign_out = a_in[15] ^ b_in[15];


    assign exp_out = a_in[14:10] + b_in[14:10];
    assign frac_out = {1'b1,a_in[9:0]} * {1'b1,b_in[9:0]};

endmodule