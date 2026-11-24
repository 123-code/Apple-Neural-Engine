module tang_nano_20k_top (
    input  logic       clk_27m,   // Pin 4: 27 MHz crystal oscillator
    input  logic       btn_s1,    // Pin 88: S1 push button (active-high when pressed)
    output logic       uart_tx,   // Pin 69: UART TX to onboard BL616 USB-UART bridge
    output logic [5:0] led_n      // Pins 15..20: 6 active-low onboard status LEDs
);

    // Divide 27 MHz onboard crystal by 4 -> 6.75 MHz system clock
    // (safely below the 8.29 MHz single-cycle combinational Fmax of mac_engine)
    logic [1:0] clk_div = 2'd0;
    logic       clk_sys = 1'b0;

    always_ff @(posedge clk_27m) begin
        clk_div <= clk_div + 2'd1;
        clk_sys <= clk_div[1];
    end

    // Power-on + S1 button reset synchronizer (~9.7 ms hold at 6.75 MHz)
    logic [15:0] por_cnt = 16'd0;
    logic        rst_n;

    always_ff @(posedge clk_sys) begin
        if (btn_s1) begin
            por_cnt <= 16'd0;
        end else if (por_cnt != 16'hFFFF) begin
            por_cnt <= por_cnt + 16'd1;
        end
    end

    assign rst_n = (por_cnt == 16'hFFFF);

    /* verilator lint_off UNUSEDSIGNAL */
    logic        uart_byte_valid;
    logic [7:0]  uart_byte_data;
    /* verilator lint_on UNUSEDSIGNAL */
    logic        feeder_busy;
    logic        feeder_done;
    logic [15:0] tile0_result;
    logic        cpu_trap;

    ane_soc #(
        .NUM_TILES   (4),
        .UART_CLK_DIV(59)  // 6_750_000 / 115200 = 58.59 -> 59 (0.69% baud error)
    ) u_soc (
        .clk            (clk_sys),
        .rst_n          (rst_n),
        .uart_tx        (uart_tx),
        .uart_byte_valid(uart_byte_valid),
        .uart_byte_data (uart_byte_data),
        .feeder_busy    (feeder_busy),
        .feeder_done    (feeder_done),
        .tile0_result   (tile0_result),
        .cpu_trap       (cpu_trap)
    );

    // Active-low LEDs (0 = LED ON):
    //   led_n[0]: ON when feeder has completed a probe pass
    //   led_n[1]: ON when tile0_result == 0x6CFF (5116.0)
    //   led_n[2]: ON while feeder is streaming
    //   led_n[3]: Flashes with UART TX activity
    //   led_n[4]: ON when out of reset
    //   led_n[5]: ON only if CPU traps
    assign led_n[0] = ~feeder_done;
    assign led_n[1] = ~(tile0_result == 16'h6CFF);
    assign led_n[2] = ~feeder_busy;
    assign led_n[3] = uart_tx;
    assign led_n[4] = ~rst_n;
    assign led_n[5] = ~cpu_trap;

endmodule
