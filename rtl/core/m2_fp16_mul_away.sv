// M2 ANE Post-Conversion Scale Multiplier (PLAN.md Section 1, Rule 9)
// Multiplies converted MAC output `a` by scale factor `b` (`gain_in`) -> fp16 `y`,
// rounding ties away from zero across full fp16 range (with zero results forced to +0).
module m2_fp16_mul_away (
    input  logic [15:0] a,
    input  logic [15:0] b,
    output logic [15:0] y
);

    logic              sign_a, sign_b;
    logic [4:0]        exponent_a, exponent_b;
    logic [9:0]        frac_a, frac_b;
    logic [10:0]       sig_a, sig_b;
    logic signed [6:0] eff_ea, eff_eb;
    logic              prod_sign;
    logic              a_is_zero, b_is_zero;
    logic              a_is_inf, b_is_inf;
    logic [21:0]       raw_prod;

    logic [4:0]        msb;
    logic signed [6:0] e, target_raw, target, lsb, exp_biased;
    logic [11:0]       r_sig;
    logic [10:0]       r_adj;

    // -------------------------------------------------------------------------
    // Step 1: Unpack a and b, and multiply 11-bit significands (1 DSP block)
    // -------------------------------------------------------------------------
    assign sign_a     = a[15];
    assign sign_b     = b[15];
    assign exponent_a = a[14:10];
    assign exponent_b = b[14:10];
    assign frac_a     = a[9:0];
    assign frac_b     = b[9:0];

    assign prod_sign  = sign_a ^ sign_b;

    assign a_is_zero  = (exponent_a == 5'd0) && (frac_a == 10'd0) ? 1'b1 : 1'b0;
    assign b_is_zero  = (exponent_b == 5'd0) && (frac_b == 10'd0) ? 1'b1 : 1'b0;
    assign a_is_inf   = (exponent_a == 5'd31) ? 1'b1 : 1'b0;
    assign b_is_inf   = (exponent_b == 5'd31) ? 1'b1 : 1'b0;

    always_comb begin
        if (exponent_a == 5'd0) begin
            sig_a  = {1'b0, frac_a};
            eff_ea = 7'sd1;
        end else begin
            sig_a  = {1'b1, frac_a};
            eff_ea = $signed({2'b00, exponent_a});
        end

        if (exponent_b == 5'd0) begin
            sig_b  = {1'b0, frac_b};
            eff_eb = 7'sd1;
        end else begin
            sig_b  = {1'b1, frac_b};
            eff_eb = $signed({2'b00, exponent_b});
        end
    end

    assign raw_prod = sig_a * sig_b;

    // -------------------------------------------------------------------------
    // Step 2: Find top 1-bit `msb`, drop/round excess bits to 10-bit fraction
    // -------------------------------------------------------------------------
    always_comb begin
        msb = 5'd0;
        for (int i = 0; i < 22; i++) begin
            if (raw_prod[i] == 1'b1) begin
                msb = 5'(i);
            end
        end

        // Combined binary exponent of raw_prod, and shift distance `lsb`
        e          = eff_ea + eff_eb - 7'sd50;
        target_raw = $signed({2'b00, msb}) + e - 7'sd10;
        target     = (target_raw < -7'sd24) ? -7'sd24 : target_raw;
        lsb        = target - e;

        // Drop excess bits with ties-away rounding
        if (lsb > 7'sd22) begin
            r_sig = 12'd0;
        end else if (lsb > 7'sd0) begin
            r_sig = 12'(({2'b00, raw_prod} + (24'd1 << 5'(lsb - 7'sd1))) >> 5'(lsb));
        end else begin
            r_sig = 12'({2'b00, raw_prod} << 4'(-lsb));
        end

        // Adjust if rounding carried into bit 11
        if (r_sig[11] == 1'b1) begin
            r_adj      = 11'((r_sig + 12'd1) >> 1);
            exp_biased = target + 7'sd26;
        end else begin
            r_adj      = r_sig[10:0];
            exp_biased = target + 7'sd25;
        end

        // ---------------------------------------------------------------------
        // Step 3: Pack final 16-bit fp16 output `y`
        // ---------------------------------------------------------------------
        if (a_is_inf || b_is_inf) begin
            if (a_is_zero || b_is_zero) begin
                y = 16'h0000;                          // 0 * Inf -> +0.0
            end else begin
                y = prod_sign ? 16'hFC00 : 16'h7C00;   // +-Inf
            end
        end else if ((raw_prod == 22'd0) || (r_adj == 11'd0)) begin
            y = 16'h0000;                              // Zero is always +0.0
        end else if (r_adj[10] == 1'b0) begin
            y = {prod_sign, 5'd0, r_adj[9:0]};         // Subnormal (< 2^-14)
        end else if (exp_biased >= 7'sd31) begin
            y = prod_sign ? 16'hFC00 : 16'h7C00;       // Overflow (> 65,504) -> +-Inf
        end else begin
            y = {prod_sign, exp_biased[4:0], r_adj[9:0]};
        end
    end

endmodule
