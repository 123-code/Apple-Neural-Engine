module ane_fp16_unpack (
    input  logic        clk,
    input  logic        rst_n,

    // Upstream handshake & data (From Memory/DMA)
    input  logic        valid_in,
    output logic        ready_in,
    input  logic [15:0] x_in,
    input  logic [15:0] w_fp16_in,
    input  logic [3:0]  w_nibble_in,
    input  logic        sparse_mask_in,
    input  logic [1:0]  weight_fmt,
    input  logic [15:0] lut [0:15],

    output logic        valid_out,
    input  logic        ready_out,
    output logic [15:0] x_out,
    output logic [15:0] w_out
);

    logic [15:0] raw_w;

    always_comb begin
        unique case (weight_fmt)
            2'd0:    raw_w = w_fp16_in;
            2'd1:    raw_w = lut[w_nibble_in];
            2'd2:    raw_w = sparse_mask_in ? w_fp16_in : 16'h0000;
            default: raw_w = 16'h0000;
        endcase
    end

    assign ready_in = ready_out || !valid_out;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            valid_out <= 1'b0;
            x_out     <= 16'h0000;
            w_out     <= 16'h0000;
        end else if (ready_in) begin
            x_out     <= x_in;
            w_out     <= raw_w;
            valid_out <= valid_in;
        end
    end

endmodule
