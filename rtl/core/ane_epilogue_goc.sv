// M2 Epilogue: Post-Conversion Scale (`gain_in`, Rule 9) + ReLU (Rule 10) + Legacy 33-Knot LUT (`act_mode==2`)
// Note: On M2, `bias_in` moved into the fixed-point accumulator (`m2_accum`), so GOC here is pure scale.
module ane_epilogue_goc (
    input  logic [15:0] x_in,
    input  logic [15:0] gain_in,
    input  logic [1:0]  act_mode,       // 0 = Bypass, 1 = ReLU, 2 = 33-Knot LUT (approximate)
    input  logic [15:0] lut_scale,      // Affine scale mapping domain -> [0, 32]
    input  logic [15:0] lut_offset,     // Affine offset mapping domain -> [0, 32]
    input  logic [15:0] knots [0:32],   // 33 stored fp16 curve points
    output logic [15:0] y_out
);

    // -------------------------------------------------------------------------
    // 1. M2 Scale Stage: goc_x = x_in * gain_in (ties away from zero, Rule 9)
    // -------------------------------------------------------------------------
    logic [15:0] goc_x;

    m2_fp16_mul_away u_scale (
        .a(x_in),
        .b(gain_in),
        .y(goc_x)
    );

    // -------------------------------------------------------------------------
    // 2. Legacy 33-Knot LUT Domain Mapping (kept behind act_mode == 2)
    // -------------------------------------------------------------------------
    logic [15:0] u_prod;
    logic [15:0] u_val;

    /* verilator lint_off PINMISSING */
    ane_fp16_multiplier u_lut_map_mul (
        .a_in (goc_x),
        .b_in (lut_scale),
        .z_out(u_prod)
    );
    /* verilator lint_on PINMISSING */

    ane_fp16_adder u_lut_map_add (
        .a_in      (u_prod),
        .b_in      (lut_offset),
        .add_result(u_val)
    );

    logic        u_sign;
    logic [4:0]  u_exp;
    logic [9:0]  u_frac;
    logic [14:0] u_shifted;
    logic [4:0]  seg_idx;
    logic [9:0]  rem_frac;
    logic [3:0]  msb_pos;
    logic [15:0] frac_fp16;

    assign u_sign = u_val[15];
    assign u_exp  = u_val[14:10];
    assign u_frac = u_val[9:0];

    always_comb begin
        u_shifted = 15'd0;
        seg_idx   = 5'd0;
        rem_frac  = 10'd0;
        msb_pos   = 4'd0;
        frac_fp16 = 16'h0000;

        if (!u_sign && (u_exp >= 5'd1) && (u_exp < 5'd15)) begin
            seg_idx   = 5'd0;
            frac_fp16 = u_val;
        end else if (!u_sign && (u_exp >= 5'd15) && (u_exp <= 5'd19)) begin
            u_shifted = {4'b0000, 1'b1, u_frac} << (u_exp - 5'd15);
            seg_idx   = u_shifted[14:10];
            rem_frac  = u_shifted[9:0];

            if (rem_frac != 10'd0) begin
                for (int i = 0; i < 10; i++) begin
                    if (rem_frac[i] == 1'b1) begin
                        msb_pos = 4'(i);
                    end
                end
                frac_fp16 = {1'b0, 5'd5 + {1'b0, msb_pos}, 10'(rem_frac << (4'd10 - msb_pos))};
            end
        end
    end

    logic [15:0] y0, y1, neg_y0, dy, delta, lut_interp;

    assign y0     = knots[{1'b0, seg_idx}];
    assign y1     = knots[{1'b0, seg_idx} + 6'd1];
    assign neg_y0 = (y0[14:10] == 5'd0) ? 16'h0000 : {~y0[15], y0[14:0]};

    ane_fp16_adder u_dy_sub (
        .a_in      (y1),
        .b_in      (neg_y0),
        .add_result(dy)
    );

    /* verilator lint_off PINMISSING */
    ane_fp16_multiplier u_interp_mul (
        .a_in (frac_fp16),
        .b_in (dy),
        .z_out(delta)
    );
    /* verilator lint_on PINMISSING */

    ane_fp16_adder u_interp_add (
        .a_in      (y0),
        .b_in      (delta),
        .add_result(lut_interp)
    );

    // -------------------------------------------------------------------------
    // 3. Activation Mux (0 = Bypass, 1 = ReLU, 2 = 33-Knot LUT)
    // -------------------------------------------------------------------------
    always_comb begin
        if (act_mode == 2'd1) begin
            if (goc_x[15] == 1'b1) begin
                y_out = 16'h0000;
            end else begin
                y_out = goc_x;
            end
        end else if (act_mode == 2'd2) begin
            if (u_sign == 1'b1 || u_exp == 5'd0) begin
                y_out = knots[0];
            end else if (u_exp >= 5'd20) begin
                y_out = knots[32];
            end else begin
                y_out = lut_interp;
            end
        end else begin
            y_out = goc_x;
        end
    end

endmodule
