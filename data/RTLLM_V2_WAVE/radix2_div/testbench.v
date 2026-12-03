`timescale 1ns/1ps

module radix2_div_tb;
    reg clk;
    reg rst;
    reg [7:0] dividend, divisor;
    reg sign;
    reg opn_valid;
    reg res_ready;
    wire res_valid;
    wire [15:0] result;

    // Instantiate the radix2_div module
    radix2_div dut (
        .clk(clk),
        .rst(rst),
        .dividend(dividend),
        .divisor(divisor),
        .sign(sign),
        .opn_valid(opn_valid),
        .res_valid(res_valid),
        .res_ready(res_ready),
        .result(result)
    );

    integer i;
    integer error = 0;
    reg [7:0] a_test [0:7];
    reg [7:0] b_test [0:7];
    reg [15:0] expected_result [0:7];
    reg sign_test [0:7];

    initial begin
        // Initialize test vectors
        a_test[0] = 8'd100; b_test[0] = 8'd10; sign_test[0] = 0; expected_result[0] = {8'd0, 8'd10}; 
        a_test[1] = -8'd100; b_test[1] = 8'd10; sign_test[1] = 1; expected_result[1] = {8'd0, -8'd10};
        a_test[2] = 8'd100; b_test[2] = -8'd10; sign_test[2] = 1; expected_result[2] = {8'd0, -8'd10};
        a_test[3] = -8'd100; b_test[3] = -8'd10; sign_test[3] = 1; expected_result[3] = {8'd0, 8'd10};
        a_test[4] = 8'd123; b_test[4] = 8'd123; sign_test[4] = 0; expected_result[4] = {8'd0, 8'd1};
        a_test[5] = 8'd0; b_test[5] = 8'd123; sign_test[5] = 0; expected_result[5] = {8'd0, 8'd0};
        a_test[6] = 8'd123; b_test[6] = 8'd251; sign_test[6] = 0; expected_result[6] = {8'd123, 8'd0};
        a_test[7] = 8'd255; b_test[7] = 8'd7; sign_test[7] = 0; expected_result[7] = {8'd3, 8'd36};

        // Generate clock signal
        clk = 0;
        forever #5 clk = ~clk;
    end

    initial begin
        // Initialize
        rst = 1;
        opn_valid = 0;
        res_ready = 0;
        #20;
        rst = 0;

        for (i = 0; i < 8; i = i + 1) begin
            // Drive requests away from the active clock edge to avoid races.
            @(negedge clk);
            dividend = a_test[i];
            divisor = b_test[i];
            sign = sign_test[i];
            opn_valid = 1;
            @(negedge clk);
            opn_valid = 0;

            // Sample the result while res_valid is asserted, then acknowledge it.
            wait(res_valid === 1'b1);
            #1;

            if (result !== expected_result[i]) begin
                error = error + 1;
                $display("Error: dividend=%d, divisor=%d, expected=%h, got=%h", a_test[i], b_test[i], expected_result[i], result);
            end

            @(negedge clk);
            res_ready = 1;
            @(negedge clk);
            res_ready = 0;
            wait(res_valid === 1'b0);
        end

        // Display final result
        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end else begin
            $display("===========Failed: %0d cases===========", error);
        end

        $finish;
    end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, radix2_div_tb);
end

wire res_valid_ref;
wire [15:0] result_ref;

verified_radix2_div  ref_model (
    .clk(clk),
    .rst(rst),
    .dividend(dividend),
    .divisor(divisor),
    .sign(sign),
    .opn_valid(opn_valid),
    .res_valid(res_valid_ref),
    .res_ready(res_ready),
    .result(result_ref)
);

wire res_valid_dut;
assign res_valid_dut = res_valid;
wire [15:0] result_dut;
assign result_dut = result;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_res_valid = 0;
integer wave_errortime_res_valid = 0;
integer wave_errors_result = 0;
integer wave_errortime_result = 0;
wire tb_match = (res_valid_ref === res_valid_dut) && (result_ref === result_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (res_valid_ref !== res_valid_dut) begin
        if (wave_errors_res_valid == 0) wave_errortime_res_valid = $time;
        wave_errors_res_valid = wave_errors_res_valid + 1;
    end
    if (result_ref !== result_dut) begin
        if (wave_errors_result == 0) wave_errortime_result = $time;
        wave_errors_result = wave_errors_result + 1;
    end
end

final begin
    if (wave_errors_res_valid)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "res_valid", wave_errors_res_valid, wave_errortime_res_valid);
    else
        $display("Hint: Output '%s' has no mismatches.", "res_valid");
    if (wave_errors_result)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "result", wave_errors_result, wave_errortime_result);
    else
        $display("Hint: Output '%s' has no mismatches.", "result");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
