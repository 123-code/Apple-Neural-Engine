module ane_fp16_unpack (
    input  logic        clk,
    input  logic        rst_n,
    input  logic        valid_in,

    // Inputs from DMA and L2/KMEM
    input  logic [15:0] x_in,             // Raw activation
    input  logic [15:0] w_fp16_in,        // Raw 16-bit weight (if uncompressed/sparse)
    input  logic [3:0]  w_nibble_in,      // 4-bit index (if int4)
    input  logic        sparse_mask_in,   // 1-bit mask (if sparse)
    input  logic [1:0]  weight_fmt,       // 0=FP16, 1=INT4_LUT, 2=SPARSE
    input  logic        op_is_mac,        // 1=MAC path, 0=Elementwise path
    input  logic [15:0] lut [0:15],       // 16-entry 16-bit palette codebook

    // Outputs to the Multiplier Array (Stage 1)
    output logic        valid_out,
    output logic [15:0] x_out,
    output logic [15:0] w_out
);

    // --------------------------------------------------------
    // 1. Weight Unzipper Mux (Translating the if/elif block)
    // --------------------------------------------------------
    logic [15:0] raw_w;
    always_comb begin
        case (weight_fmt)
            2'd0: raw_w = w_fp16_in;
            2'd1: raw_w = lut[w_nibble_in];
            2'd2: raw_w = sparse_mask_in ? w_fp16_in : 16'h0000;
            default: raw_w = 16'h0000;
        endcase
    end

    // --------------------------------------------------------
    // 2. Clean fp16 Input Function (Translating clean_fp16_input)
    // --------------------------------------------------------
    function automatic logic [15:0] clean_fp16(input logic [15:0] val, input logic mac_mode);
        logic [4:0] exp  = val[14:10];
        logic [9:0] frac = val[9:0];
        
        logic is_nan    = (exp == 5'b11111) && (frac != 10'd0);
        logic is_denorm = (exp == 5'b00000) && (frac != 10'd0);

        if (is_nan)
            return 16'h7C00;              // Rule 1: Force NaN to +Inf
        else if (is_denorm && mac_mode)
            return 16'h0000;              // Rule 2: MAC flushes denormals to +0.0
        else
            return val;                   // Pass through unchanged
    endfunction

    logic [15:0] x_clean;
    logic [15:0] w_clean;

    always_comb begin
        x_clean = clean_fp16(x_in, op_is_mac);
        w_clean = clean_fp16(raw_w, op_is_mac);
    end

    // --------------------------------------------------------
    // 3. Register Pipeline (The Clock Tick)
    // --------------------------------------------------------
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            valid_out <= 1'b0;
            x_out     <= 16'h0000;
            w_out     <= 16'h0000;
        end else begin
            valid_out <= valid_in;
            x_out     <= x_clean;
            w_out     <= w_clean;
        end
    end

endmodule