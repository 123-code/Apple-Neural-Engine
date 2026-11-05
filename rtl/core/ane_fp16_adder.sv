module ane_fp16_adder(
    input  logic [15:0] a_in,
    input  logic [15:0] b_in,
    output logic [15:0] add_result
);


    logic sign_a = a_in[15];
    logic [4:0]  exp_a  = a_in[14:10];
    logic [9:0]  frac_a = a_in[9:0];
    
    logic        sign_b = b_in[15];
    logic [4:0]  exp_b  = b_in[14:10];
    logic [9:0]  frac_b = b_in[9:0];
    logic [4:0] exp_larger; 
    logic [4:0] exp_diff;   
    logic       a_is_larger; 

    always_comb begin

        if (exp_a > exp_b) begin
            a_is_larger = 1'b1;

            exp_larger  = exp_a;

            exp_diff    = exp_a - exp_b;
            
        end else begin
            a_is_larger = 1'b0;
            
        
            exp_larger  = exp_b;

            exp_diff    = exp_b - exp_a;
            
        end
    end
// Phase 2: Fraction Alignment
    logic [10:0] frac_a_full;
    logic [10:0] frac_b_full;
    logic [10:0] aligned_frac_a;
    logic [10:0] aligned_frac_b;

    assign frac_a_full = {1'b1, frac_a};
    assign frac_b_full = {1'b1, frac_b};

    always_comb begin
        if (a_is_larger == 1'b1) begin
            // A is larger, so A stays put. B gets shifted right by exp_diff.
            aligned_frac_a = frac_a_full;
            aligned_frac_b = frac_b_full >> exp_diff;
        end else begin
            // B is larger (or equal), so B stays put. A gets shifted right by exp_diff.
            aligned_frac_a = frac_a_full >> exp_diff;
            aligned_frac_b = frac_b_full;
        end
    end


// Phase 3: The Math
    logic [11:0] math_result;
    logic        final_sign;

    always_comb begin

        if (sign_a == sign_b) begin
       
            math_result = aligned_frac_a + aligned_frac_b;
            final_sign  = sign_a; 
            
        end else begin

            if (a_is_larger == 1'b1) begin
                math_result = aligned_frac_a - aligned_frac_b;
                final_sign  = sign_a; 
            end else begin
                math_result = aligned_frac_b - aligned_frac_a;
                final_sign  = sign_b;
            end
        end
    end



    logic [4:0] final_exp;
    logic [9:0] final_frac;

    always_comb begin
        if (math_result[11] == 1'b1) begin
         
            final_exp  = exp_larger + 1;
            final_frac = math_result [10:1];
        end else begin
        
            final_exp  = exp_larger;
            final_frac = math_result[9:0];
        end
    end
    
    assign add_result = {final_sign, final_exp, final_frac};

endmodule