module mac_engine_half (
    input  logic        clk,
    input  logic        rst_n,
    

    input  logic [31:0] s_axis_tdata,
    input  logic        s_axis_tvalid,
    output logic        s_axis_tready,

  
    output logic [15:0] mult_result,
    output logic        mult_valid
);


    logic [15:0] clean_x;
    logic [15:0] clean_w;
    logic        clean_valid;


    ane_fp16_unpack u_unpacker (
        .clk(clk),
        .rst_n(rst_n),
        .tdata(s_axis_tdata),
        .tvalid(s_axis_tvalid),
        .tready(s_axis_tready),
        
      
        .x_out(clean_x),
        .w_out(clean_w),
        .valid_out(clean_valid)
    );


    ane_fp16_multiplier u_multiplier (
    
        .a_in( clean_x ),
        .b_in( clean_w ),
        
        
        .z_out( mult_result )
    );

    assign mult_valid = clean_valid;

endmodule