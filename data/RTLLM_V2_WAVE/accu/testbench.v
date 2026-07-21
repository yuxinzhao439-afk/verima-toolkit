`timescale 1ns / 1ps

module accu_tb;

parameter PERIOD = 10;

reg clk = 0;
reg rst_n = 0;
reg [7:0] data_in = 0;
reg valid_in = 0;

wire valid_out_ref;
wire [9:0] data_out_ref;
wire valid_out_dut;
wire [9:0] data_out_dut;

integer samples = 0;
integer mismatches = 0;
integer errortime = 0;
integer errors_valid_out = 0;
integer errortime_valid_out = 0;
integer errors_data_out = 0;
integer errortime_data_out = 0;

wire data_out_observable = valid_out_ref || valid_out_dut;
wire tb_match = (valid_out_ref === valid_out_dut) &&
                (!data_out_observable || (data_out_ref === data_out_dut));
wire tb_mismatch = ~tb_match;

initial begin
    forever #(PERIOD / 2) clk = ~clk;
end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, accu_tb);
end

initial begin
    #(PERIOD * 2) rst_n = 1;
end

verified_accu ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .data_in(data_in),
    .valid_in(valid_in),
    .valid_out(valid_out_ref),
    .data_out(data_out_ref)
);

accu dut (
    .clk(clk),
    .rst_n(rst_n),
    .data_in(data_in),
    .valid_in(valid_in),
    .valid_out(valid_out_dut),
    .data_out(data_out_dut)
);

initial begin
    #(PERIOD * 1 + 0.01);
    #(PERIOD) data_in = 8'd1;   valid_in = 1;
    #(PERIOD) data_in = 8'd2;
    #(PERIOD) data_in = 8'd3;
    #(PERIOD) data_in = 8'd14;

    #(PERIOD) data_in = 8'd5;
    #(PERIOD) data_in = 8'd2;
    #(PERIOD) data_in = 8'd103;
    #(PERIOD) data_in = 8'd4;

    #(PERIOD) data_in = 8'd5;
    #(PERIOD) data_in = 8'd6;
    #(PERIOD) data_in = 8'd3;
    #(PERIOD) data_in = 8'd54;
    #(PERIOD * 2);
    $finish;
end

always @(negedge clk) begin
    if (rst_n) begin
        samples = samples + 1;

        if (tb_mismatch) begin
            if (mismatches == 0) errortime = $time;
            mismatches = mismatches + 1;
        end

        if (valid_out_ref !== valid_out_dut) begin
            if (errors_valid_out == 0) errortime_valid_out = $time;
            errors_valid_out = errors_valid_out + 1;
        end

        if (data_out_observable && data_out_ref !== data_out_dut) begin
            if (errors_data_out == 0) errortime_data_out = $time;
            errors_data_out = errors_data_out + 1;
        end
    end
end

final begin
    if (errors_valid_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "valid_out", errors_valid_out, errortime_valid_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "valid_out");

    if (errors_data_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "data_out", errors_data_out, errortime_data_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "data_out");

    $display("Hint: Total mismatched samples is %0d out of %0d samples", mismatches, samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", mismatches, samples);

    if (mismatches == 0)
        $display("===========Your Design Passed===========");
    else
        $display("===========Error===========");
end

initial begin
    #(PERIOD * 1000);
    $display("TIMEOUT");
    $finish;
end

endmodule
