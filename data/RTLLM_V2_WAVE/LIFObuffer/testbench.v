`timescale 1ns / 1ps

module LIFObuffer_tb;

// Inputs
reg [3:0] dataIn;
reg RW;
reg EN;
reg Rst;
reg Clk;

// Outputs
wire [3:0] dataOut;
wire EMPTY;
wire FULL;

// Instantiate the Unit Under Test (UUT)
LIFObuffer dut (
    .dataIn(dataIn),
    .dataOut(dataOut),
    .RW(RW),
    .EN(EN),
    .Rst(Rst),
    .EMPTY(EMPTY),
    .FULL(FULL),
    .Clk(Clk)
);
integer error = 0;
initial begin
    // Initialize Inputs
    dataIn = 4'h0;
    RW = 1'b0;
    EN = 1'b0;
    Rst = 1'b1;
    Clk = 1'b0;

    // Wait 100 ns for global reset to finish
    #100;

    // Add stimulus here
    EN = 1'b1;
    Rst = 1'b1;
    #40;
    Rst = 1'b0;
    RW = 1'b0;
    dataIn = 4'h0;
    #20;
    dataIn = 4'h2;
    #20;
    dataIn = 4'h4;
    #20;
    dataIn = 4'h6;
    #20;
    RW = 1'b1;
    #5;
    // $display(FULL,EMPTY);
    error = (FULL && !EMPTY) ? error : error+1;
    #20;
    // $display(dataOut);
    error = (dataOut==6) ? error : error+1;
    #20;
    // $display(dataOut);
    error = (dataOut==4) ? error : error+1;
    if (error == 0) begin
            $display("=========== Your Design Passed ===========");
            end
        else begin
            $display("=========== Test completed with %d/20 failures ===========", error);
    end
    $finish;
end

always #10 Clk = ~Clk;


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, LIFObuffer_tb);
end

wire EMPTY_ref;
wire FULL_ref;
wire [3:0] dataOut_ref;

veri_LIFObuffer  ref_model (
    .dataIn(dataIn),
    .RW(RW),
    .EN(EN),
    .Rst(Rst),
    .Clk(Clk),
    .EMPTY(EMPTY_ref),
    .FULL(FULL_ref),
    .dataOut(dataOut_ref)
);

wire EMPTY_dut;
assign EMPTY_dut = EMPTY;
wire FULL_dut;
assign FULL_dut = FULL;
wire [3:0] dataOut_dut;
assign dataOut_dut = dataOut;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_EMPTY = 0;
integer wave_errortime_EMPTY = 0;
integer wave_errors_FULL = 0;
integer wave_errortime_FULL = 0;
integer wave_errors_dataOut = 0;
integer wave_errortime_dataOut = 0;
wire tb_match = (EMPTY_ref === EMPTY_dut) && (FULL_ref === FULL_dut) && (dataOut_ref === dataOut_dut);
wire tb_mismatch = ~tb_match;

always @(negedge Clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (EMPTY_ref !== EMPTY_dut) begin
        if (wave_errors_EMPTY == 0) wave_errortime_EMPTY = $time;
        wave_errors_EMPTY = wave_errors_EMPTY + 1;
    end
    if (FULL_ref !== FULL_dut) begin
        if (wave_errors_FULL == 0) wave_errortime_FULL = $time;
        wave_errors_FULL = wave_errors_FULL + 1;
    end
    if (dataOut_ref !== dataOut_dut) begin
        if (wave_errors_dataOut == 0) wave_errortime_dataOut = $time;
        wave_errors_dataOut = wave_errors_dataOut + 1;
    end
end

final begin
    if (wave_errors_EMPTY)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "EMPTY", wave_errors_EMPTY, wave_errortime_EMPTY);
    else
        $display("Hint: Output '%s' has no mismatches.", "EMPTY");
    if (wave_errors_FULL)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "FULL", wave_errors_FULL, wave_errortime_FULL);
    else
        $display("Hint: Output '%s' has no mismatches.", "FULL");
    if (wave_errors_dataOut)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "dataOut", wave_errors_dataOut, wave_errortime_dataOut);
    else
        $display("Hint: Output '%s' has no mismatches.", "dataOut");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
