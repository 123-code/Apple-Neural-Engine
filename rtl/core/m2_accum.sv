module m2_accum (
    input  logic               clk,
    input  logic               rst_n,
    input  logic               valid,
    input  logic               first,          // 1 on first beat: load bias before lanes 0..3
    input  logic signed [33:0] bias_units,
    input  logic               bias_inf,
    input  logic               bias_inf_neg,
    input  logic signed [33:0] p [4],          // 4 fixed-point lane products (units of 2^-16)
    input  logic [3:0]         inf,
    input  logic [3:0]         inf_neg,
    output logic signed [31:0] acc,            // |acc| < 2^31
    output logic [1:0]         st              // 0=FIN, 1=+INF, 2=-INF, 3=ZERO
);

    // Internal wires go below `);` and above `endmodule`
    logic signed [31:0] next_acc, cur_acc;
    logic [1:0]         next_st, cur_st;
    logic signed [33:0] item_p;
    logic               item_inf, item_neg;
    logic signed [34:0] sum;

    // Micro-Step 1: Combinational next-state logic (`next_acc`, `next_st`)
    always_comb begin
        cur_acc  = first ? 32'sd0 : acc;
        cur_st   = first ? 2'd0   : st;
        item_p   = 34'sd0;
        item_inf = 1'b0;
        item_neg = 1'b0;
        sum      = 35'sd0;

        for (int s = 0; s < 5; s++) begin
            if (s == 0) begin
                item_p   = bias_units;
                item_inf = bias_inf;
                item_neg = bias_inf_neg;
            end else begin
                item_p   = p[s - 1];
                item_inf = inf[s - 1];
                item_neg = inf_neg[s - 1];
            end

            // Step 0 runs only on `first` beat; Steps 1..4 (lanes 0..3) always run
            if ((s > 0) || first) begin
                if (cur_st == 2'd0) begin
                    if (item_inf) begin
                        cur_st = item_neg ? 2'd2 : 2'd1;
                    end else begin
                        sum = 35'(cur_acc) + 35'(item_p);
                        if (sum >= 35'sd2147483648) begin
                            cur_st = 2'd1;             // >= +2^31 (+32,768.0) -> +INF
                        end else if (sum <= -35'sd2147483648) begin
                            cur_st = 2'd2;             // <= -2^31 (-32,768.0) -> -INF
                        end else begin
                            cur_acc = sum[31:0];
                        end
                    end
                end else if (item_inf) begin
                    // Already infinite: opposite-sign Inf locks state to sticky ZERO (+0)
                    if (((cur_st == 2'd1) && item_neg) || ((cur_st == 2'd2) && !item_neg)) begin
                        cur_st = 2'd3;
                    end
                end
            end
        end

        next_acc = cur_acc;
        next_st  = cur_st;
    end

    // Micro-Step 2: Clocked register update
    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            acc <= 32'sd0;
            st  <= 2'd0;
        end else if (valid) begin
            acc <= next_acc;
            st  <= next_st;
        end
    end

endmodule
