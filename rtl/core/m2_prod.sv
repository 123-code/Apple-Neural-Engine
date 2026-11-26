module m2_prod (
    input  logic [15:0]        x,
    input  logic [15:0]        w,
    output logic signed [33:0] p,
    output logic               inf,
    output logic               inf_neg
);


    logic[10:0]       sign_x, sign_w;
    logic [4:0] exponent_x, exponent_w;
    logic [9:0] frac_x, frac_w;
    logic signed [6:0] eff_ex,eff_ew;
    logic       prod_sign;
    logic       x_is_zero, w_is_zero;
    logic       x_is_inf, w_is_inf;
    logic [10:0] sig_x, sig_w;


    assign sign_w = w[15];
    assign sign_x = x[15];

    assign exponent_x = x[14:10];
    assign exponent_w = w[14:10];

    assign frac_x = x[9:0];
    assign frac_w = w[9:0];

    assign prod_sign = sign_x ^ sign_w;

    assign x_is_zero = (exponent_x == 5'd0) && (frac_x == 10'd0) ? 1'b1 : 1'b0;
    assign w_is_zero = (exponent_w == 5'd0) && (frac_w == 10'd0) ? 1'b1 : 1'b0;

    assign x_is_inf = (exponent_x == 5'd31) ? 1'b1 : 1'b0;
    assign w_is_inf = (exponent_w == 5'd31) ? 1'b1 : 1'b0;

    // Micro-Step 2: Drive `inf`, `inf_neg`, 11-bit significands (`sig_x`, `sig_w`), and effective exponents (`eff_ex`, `eff_ew`)
    always_comb begin
if(x_is_inf || w_is_inf & !x_is_zero) begin
    p = inf;
end
else if(inf&prod_sign)begin
    inf_neg = 1;
end
else if(exponent_x == 5'd0)begin
    frac_x = {1'b1,frac_x};
    sig_w = {1'b1, sig_w};
    else
    frac_x = {1'b1, frac_x};
    sig_w = {1'b1, frac_x};
end
else if(exponent_x == 5'd0)begin
    eff_ex = 7'sd1;
    eff_ew
    else
    eff_ex = exponent_x;
    eff_ew = exponent_w;
end

end



endmodule
