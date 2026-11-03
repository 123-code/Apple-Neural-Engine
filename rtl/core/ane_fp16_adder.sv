// Phase 1: Exponent Comparison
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
            
        
            exp_larger  = exp_b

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
        // Check if the signs are the same
        if (sign_a == sign_b) begin
            // 1. The signs match, so we add the fractions
            math_result = // YOUR CODE HERE
            
            // 2. The final sign is just the sign of either input
            final_sign  = sign_a; 
            
        end else begin
            // The signs are different, so we must subtract.
            // Remember: we always subtract the smaller from the larger to avoid negative binary!
            if (a_is_larger == 1'b1) begin
                math_result = // YOUR CODE HERE
                final_sign  = sign_a; // The larger magnitude dictates the final sign
            end else begin
                math_result = // YOUR CODE HERE
                final_sign  = sign_b;
            end
        end
    end