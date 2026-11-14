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



logic [5:0] normalized_exp;
logic [9:0] normalized_frac;


always_comb begin

        if (frac_out[21] == 1'b1) begin

            normalized_exp = exp_out + 1;

            
            normalized_frac =  frac_out[20:11];
        end else begin

            normalized_exp  = exp_out;
            normalized_frac = frac_out[19:10];
        end
        
end
assign z_out = {sign_out,normalized_exp[4:0],normalized_frac};

endmodule