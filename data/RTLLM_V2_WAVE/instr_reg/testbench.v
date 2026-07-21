`timescale 1ns / 1ps

module instr_reg_tb;

reg clk;
reg rst;
reg [1:0] fetch;
reg [7:0] data;

wire [2:0] ins;
wire [4:0] ad1;
wire [7:0] ad2;

instr_reg dut (
    .clk(clk),
    .rst(rst),
    .fetch(fetch),
    .data(data),
    .ins(ins),
    .ad1(ad1),
    .ad2(ad2)
);

integer error;
integer expected_ins;
integer expected_ad1;
integer expected_ad2;

initial begin
    // Initialize Inputs
    clk = 0;
    rst = 0;
    fetch = 2'b00;
    data = 8'h00;
    error = 0;

    // Wait 100 ns for initialization
    #100;

    // De-assert reset
    rst = 1;
    #10;

    // Perform fetch operation 1 from register
    fetch = 2'b01;
    #5;
    data = 8'b01011100;
    expected_ins = 3'b010;
    expected_ad1 = 5'b11100;
    expected_ad2 = 8'b00;
    #20;

    // Check the values
    if (ins !== expected_ins) begin
        error = error + 1; 
        $display("Failed at fetch operation 1: clk=%d, ins=%b (expected %d)", clk, ins, expected_ins);
    end

    if (ad1 !== expected_ad1) begin
        error = error + 1; 
        $display("Failed at fetch operation 1: clk=%d, ad1=%b (expected %d)", clk, ad1, expected_ad1);
    end

    if (ad2 !== expected_ad2) begin
        error = error + 1; 
        $display("Failed at fetch operation 1: clk=%d, ad2=%b (expected %d)", clk, ad2, expected_ad2);
    end

    // Additional test cases can be added here

    // Finish simulation and display total errors
    if (error == 0) begin
            $display("=========== Your Design Passed ===========");
            end
    else begin
        $display("=========== Test completed with %d failures ===========", error);
    end
    $finish;
end

always #5 clk = ~clk;


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, instr_reg_tb);
end

wire [2:0] ins_ref;
wire [4:0] ad1_ref;
wire [7:0] ad2_ref;

veri_instr_reg  ref_model (
    .clk(clk),
    .rst(rst),
    .fetch(fetch),
    .data(data),
    .ins(ins_ref),
    .ad1(ad1_ref),
    .ad2(ad2_ref)
);

wire [2:0] ins_dut;
assign ins_dut = ins;
wire [4:0] ad1_dut;
assign ad1_dut = ad1;
wire [7:0] ad2_dut;
assign ad2_dut = ad2;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_ins = 0;
integer wave_errortime_ins = 0;
integer wave_errors_ad1 = 0;
integer wave_errortime_ad1 = 0;
integer wave_errors_ad2 = 0;
integer wave_errortime_ad2 = 0;
wire tb_match = (ins_ref === ins_dut) && (ad1_ref === ad1_dut) && (ad2_ref === ad2_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (ins_ref !== ins_dut) begin
        if (wave_errors_ins == 0) wave_errortime_ins = $time;
        wave_errors_ins = wave_errors_ins + 1;
    end
    if (ad1_ref !== ad1_dut) begin
        if (wave_errors_ad1 == 0) wave_errortime_ad1 = $time;
        wave_errors_ad1 = wave_errors_ad1 + 1;
    end
    if (ad2_ref !== ad2_dut) begin
        if (wave_errors_ad2 == 0) wave_errortime_ad2 = $time;
        wave_errors_ad2 = wave_errors_ad2 + 1;
    end
end

final begin
    if (wave_errors_ins)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "ins", wave_errors_ins, wave_errortime_ins);
    else
        $display("Hint: Output '%s' has no mismatches.", "ins");
    if (wave_errors_ad1)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "ad1", wave_errors_ad1, wave_errortime_ad1);
    else
        $display("Hint: Output '%s' has no mismatches.", "ad1");
    if (wave_errors_ad2)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "ad2", wave_errors_ad2, wave_errortime_ad2);
    else
        $display("Hint: Output '%s' has no mismatches.", "ad2");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule