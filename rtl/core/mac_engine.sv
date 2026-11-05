module mac_engine (
    input  logic        clk,
    input  logic        rst_n,
    
   
    input  logic [31:0] s_axis_tdata,
    input  logic        s_axis_tvalid,
    output logic        s_axis_tready,


    output logic [15:0] mac_result,
    output logic        mac_valid
);

   
    logic [15:0] clean_x, clean_w;
    logic        clean_valid;
    logic [15:0] mult_result;
    logic [15:0] add_result;
  
    logic [15:0] accumulator;

    ane_fp16_unpack u_unpacker (
        .clk(clk), .rst_n(rst_n),
        .tdata(s_axis_tdata), .tvalid(s_axis_tvalid), .tready(s_axis_tready),
        .x_out(clean_x), .w_out(clean_w), .valid_out(clean_valid)
    );

    ane_fp16_multiplier u_multiplier (
        .a_in(clean_x), .b_in(clean_w),
        .z_out(mult_result)
    );

    ane_fp16_adder u_adder (
      
        .a_in(mult_result),
        .b_in(accumulator),
        
        
        .add_result( add_result )
    );


    always_ff @(posedge clk or negedge rst_n) begin
        if (!rst_n) begin

            accumulator <= 16'h0000;
        end else if (clean_valid == 1'b1) begin

            accumulator <= add_result;
        end
    end

    assign mac_result = accumulator;
    assign mac_valid  = clean_valid;

endmodule