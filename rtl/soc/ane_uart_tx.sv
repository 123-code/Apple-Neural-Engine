module ane_uart_tx #(
    parameter int CLK_DIV = 234  // 27 MHz / 115200 baud = 234
) (
    input  logic       clk,
    input  logic       rst_n,
    input  logic       tx_start,
    input  logic [7:0] tx_data,
    output logic       tx_pin,
    output logic       tx_busy,
    output logic       tx_byte_valid,
    output logic [7:0] tx_byte_latched
);

    logic [15:0] div_cnt;
    logic [3:0]  bit_idx;
    logic [9:0]  shifter;

    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin
            div_cnt         <= 16'd0;
            bit_idx         <= 4'd0;
            shifter         <= 10'h3FF;
            tx_pin          <= 1'b1;
            tx_busy         <= 1'b0;
            tx_byte_valid   <= 1'b0;
            tx_byte_latched <= 8'h00;
        end else begin
            tx_byte_valid <= 1'b0;
            if (!tx_busy) begin
                tx_pin <= 1'b1;
                if (tx_start) begin
                    // Frame: {stop=1, data[7:0], start=0}
                    shifter         <= {1'b1, tx_data, 1'b0};
                    div_cnt         <= 16'd0;
                    bit_idx         <= 4'd0;
                    tx_pin          <= 1'b0;
                    tx_busy         <= 1'b1;
                    tx_byte_valid   <= 1'b1;
                    tx_byte_latched <= tx_data;
                end
            end else begin
                if (div_cnt == 16'(CLK_DIV - 1)) begin
                    div_cnt <= 16'd0;
                    if (bit_idx == 4'd9) begin
                        tx_busy <= 1'b0;
                        tx_pin  <= 1'b1;
                    end else begin
                        bit_idx <= bit_idx + 4'd1;
                        tx_pin  <= shifter[bit_idx + 4'd1];
                    end
                end else begin
                    div_cnt <= div_cnt + 16'd1;
                end
            end
        end
    end

endmodule
