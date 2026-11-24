module ane_feeder #(
    parameter int NUM_TILES  = 4,
    parameter int BRAM_BEATS = 512  // 512 beats * 4 lanes = 2048 fp16 elements
) (
    input  logic        clk,
    input  logic        rst_n,

    // Activation Block RAM write port (host writes 16-bit fp16 at element index 0..2047)
    input  logic        bram_we,
    input  logic [10:0] bram_waddr,   // element index: [10:2] = beat (0..511), [1:0] = lane (0..3)
    input  logic [15:0] bram_wdata,

    // Control & status interface from PicoRV32 MMIO
    input  logic        len_we,
    input  logic [11:0] len_wdata,    // number of fp16 elements (e.g. 1025)
    input  logic        start_pulse,  // 1-cycle start trigger
    input  logic [NUM_TILES-1:0] weight_we,
    input  logic [15:0]          weight_wdata,

    output logic [11:0] len_elems_out,
    output logic        busy,
    output logic        done_latched,
    output logic [15:0] tile_result [0:NUM_TILES-1],
    output logic [15:0] tile_weight [0:NUM_TILES-1]
);

    // -------------------------------------------------------------------------
    // 1. 4-Lane Synchronous Activation Block RAM (512 x 64-bit)
    // -------------------------------------------------------------------------
    logic [15:0] ram_lane0 [0:BRAM_BEATS-1];
    logic [15:0] ram_lane1 [0:BRAM_BEATS-1];
    logic [15:0] ram_lane2 [0:BRAM_BEATS-1];
    logic [15:0] ram_lane3 [0:BRAM_BEATS-1];

    logic [8:0]  bram_raddr;
    logic [15:0] rdata_l0, rdata_l1, rdata_l2, rdata_l3;

    always_ff @(posedge clk) begin
        if (bram_we) begin
            case (bram_waddr[1:0])
                2'd0: ram_lane0[bram_waddr[10:2]] <= bram_wdata;
                2'd1: ram_lane1[bram_waddr[10:2]] <= bram_wdata;
                2'd2: ram_lane2[bram_waddr[10:2]] <= bram_wdata;
                2'd3: ram_lane3[bram_waddr[10:2]] <= bram_wdata;
            endcase
        end
        rdata_l0 <= ram_lane0[bram_raddr];
        rdata_l1 <= ram_lane1[bram_raddr];
        rdata_l2 <= ram_lane2[bram_raddr];
        rdata_l3 <= ram_lane3[bram_raddr];
    end

    logic [63:0] stream_x_in;
    assign stream_x_in = {rdata_l3, rdata_l2, rdata_l1, rdata_l0};

    // -------------------------------------------------------------------------
    // 2. Feeder Streaming FSM
    // -------------------------------------------------------------------------
    typedef enum logic [1:0] {
        S_IDLE     = 2'd0,
        S_STREAM   = 2'd1,
        S_WAIT_MAC = 2'd2
    } state_e;

    state_e      state;
    logic [11:0] len_elems;
    logic [9:0]  num_beats;
    logic [9:0]  beats_rem;
    logic        pipe_valid;
    logic        pipe_last;

    assign len_elems_out = len_elems;
    assign num_beats     = 10'((len_elems + 12'd3) >> 2);
    assign busy          = (state != S_IDLE);

    // Tile outputs
    logic [15:0] mac_res   [0:NUM_TILES-1];
    logic        mac_val   [0:NUM_TILES-1];
    logic        mac_lst   [0:NUM_TILES-1];
    /* verilator lint_off UNUSEDSIGNAL */
    logic        mac_ready [0:NUM_TILES-1];
    /* verilator lint_on UNUSEDSIGNAL */

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            state        <= S_IDLE;
            len_elems    <= 12'd0;
            bram_raddr   <= 9'd0;
            beats_rem    <= 10'd0;
            pipe_valid   <= 1'b0;
            pipe_last    <= 1'b0;
            done_latched <= 1'b0;
            for (int t = 0; t < NUM_TILES; t++) begin
                tile_result[t] <= 16'h0000;
                tile_weight[t] <= 16'h3C00;  // Default fp16 1.0
            end
        end else begin
            if (len_we) begin
                len_elems <= len_wdata;
            end
            for (int t = 0; t < NUM_TILES; t++) begin
                if (weight_we[t]) begin
                    tile_weight[t] <= weight_wdata;
                end
            end

            case (state)
                S_IDLE: begin
                    pipe_valid <= 1'b0;
                    pipe_last  <= 1'b0;
                    if (start_pulse && (num_beats != 10'd0)) begin
                        done_latched <= 1'b0;
                        bram_raddr   <= 9'd0;
                        beats_rem    <= num_beats;
                        state        <= S_STREAM;
                    end
                end

                S_STREAM: begin
                    // Issue synchronous BRAM read for current `bram_raddr`;
                    // `rdata_l0..3` and `pipe_valid`/`pipe_last` align on next cycle.
                    pipe_valid <= 1'b1;
                    pipe_last  <= (beats_rem == 10'd1);
                    bram_raddr <= bram_raddr + 9'd1;
                    beats_rem  <= beats_rem - 10'd1;
                    if (beats_rem == 10'd1) begin
                        state <= S_WAIT_MAC;
                    end
                end

                S_WAIT_MAC: begin
                    pipe_valid <= 1'b0;
                    pipe_last  <= 1'b0;
                    if (mac_val[0] && mac_lst[0]) begin
                        for (int t = 0; t < NUM_TILES; t++) begin
                            tile_result[t] <= mac_res[t];
                        end
                        done_latched <= 1'b1;
                        state        <= S_IDLE;
                    end
                end

                default: begin
                    state <= S_IDLE;
                end
            endcase
        end
    end

    // -------------------------------------------------------------------------
    // 3. Neural Unit: NUM_TILES Parallel `mac_engine` Instances
    // -------------------------------------------------------------------------
    logic [15:0] zero_lut   [0:15];
    logic [15:0] zero_knots [0:32];

    always_comb begin
        for (int k = 0; k < 16; k++) begin
            zero_lut[k] = 16'h0000;
        end
        for (int k = 0; k < 33; k++) begin
            zero_knots[k] = 16'h0000;
        end
    end

    genvar t;
    generate
        for (t = 0; t < NUM_TILES; t++) begin : gen_tiles
            mac_engine u_mac_engine (
                .clk           (clk),
                .rst_n         (rst_n),
                .valid_in      (pipe_valid),
                .ready_in      (mac_ready[t]),
                .in_last       (pipe_last),
                .x_in          (stream_x_in),
                .w_fp16_in     ({4{tile_weight[t]}}),
                .w_nibble_in   (16'h0000),
                .sparse_mask_in(4'hF),
                .weight_fmt    (2'd0),       // FMT_FP16
                .lut           (zero_lut),
                .gain_in       (16'h3C00),   // 1.0
                .bias_in       (16'h0000),   // 0.0
                .act_mode      (2'd0),       // ACT_NONE (Bypass)
                .lut_scale     (16'h3C00),
                .lut_offset    (16'h0000),
                .knots         (zero_knots),
                .mac_result    (mac_res[t]),
                .mac_valid     (mac_val[t]),
                .mac_last      (mac_lst[t])
            );
        end
    endgenerate

endmodule
