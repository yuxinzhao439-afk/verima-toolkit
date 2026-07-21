`timescale 1ns/1ps
module div_16bit_tb;

reg [15:0] A;
reg [7:0] B;
wire [15:0] result;
wire [15:0] odd;

integer i; 
integer error = 0; 
reg [15:0] expected_result;
reg [15:0] expected_odd;
initial begin
   for (i = 0; i < 100; i = i + 1) begin
      A = $urandom_range(1'b0, 16'b1111_1111_1111_1111);
      B = $urandom_range(1'b1, 8'b1111_1111);
      expected_result = A/B;
      expected_odd = A%B;
      #10; 
      error = (expected_odd != odd || expected_result != result) ? error+1 : error;
      // $display("A = %d, B = %d, Result = %d, odd = %d", A, B, result, odd);
   end
   
   if (error == 0) begin
            $display("===========Your Design Passed===========");
    end
    else begin
    $display("===========Test completed with %d /100 failures===========", error);
    end
    
    $finish;
end

div_16bit dut (.A(A), .B(B), .result(result), .odd(odd));


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, div_16bit_tb);
end

wire [15:0] result_ref;
wire [15:0] odd_ref;

verified_div_16bit  ref_model (
    .A(A),
    .B(B),
    .result(result_ref),
    .odd(odd_ref)
);

wire [15:0] result_dut;
assign result_dut = result;
wire [15:0] odd_dut;
assign odd_dut = odd;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_result = 0;
integer wave_errortime_result = 0;
integer wave_errors_odd = 0;
integer wave_errortime_odd = 0;
wire tb_match = (result_ref === result_dut) && (odd_ref === odd_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (result_ref !== result_dut) begin
        if (wave_errors_result == 0) wave_errortime_result = $time;
        wave_errors_result = wave_errors_result + 1;
    end
    if (odd_ref !== odd_dut) begin
        if (wave_errors_odd == 0) wave_errortime_odd = $time;
        wave_errors_odd = wave_errors_odd + 1;
    end
end

final begin
    if (wave_errors_result)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "result", wave_errors_result, wave_errortime_result);
    else
        $display("Hint: Output '%s' has no mismatches.", "result");
    if (wave_errors_odd)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "odd", wave_errors_odd, wave_errortime_odd);
    else
        $display("Hint: Output '%s' has no mismatches.", "odd");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule