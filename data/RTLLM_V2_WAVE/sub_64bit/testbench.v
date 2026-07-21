`timescale 1ns / 1ps

module sub_64bit_tb;

  reg [63:0] A;          // Input A (64 bits)
  reg [63:0] B;          // Input B (64 bits)
  wire [63:0] result;    // Subtraction result (64 bits)
  wire overflow;         // Overflow signal
  integer i;             // Loop variable
  integer error = 0;     // Error count for failed tests

  // Instantiate the verified_sub_64bit module
  sub_64bit dut (
    .A(A),
    .B(B),
    .result(result),
    .overflow(overflow)
  );

  // Randomize inputs and check output
  initial begin
    for (i = 0; i < 100; i = i + 1) begin
        // Generate random 64-bit inputs
        A = $random;
        B = $random;

        // Wait for the operation to complete
        #10;

        // Calculate expected result using system task
        // $monitor("A = %d, B = %d, Expected Result = %d, Overflow = %b", A, B, A - B, overflow);

        // Check the result of the subtraction
        if (result !== (A - B) || (A - B < 0 && overflow !== 1)) begin
            error = error + 1;
            $display("Test failed: A = %d, B = %d, Expected Result = %d, Got = %d, Overflow = %b", A, B, A - B, result, overflow);
        end
    end

    // Final test result summary
    if (error == 0) begin
      $display("=========== Your Design Passed ===========");
    end
    else begin
      $display("=========== Test completed with %d /100 failures ===========", error);
    end

    $finish;
  end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, sub_64bit_tb);
end

wire [63:0] result_ref;
wire overflow_ref;

veri_sub_64bit  ref_model (
    .A(A),
    .B(B),
    .result(result_ref),
    .overflow(overflow_ref)
);

wire [63:0] result_dut;
assign result_dut = result;
wire overflow_dut;
assign overflow_dut = overflow;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_result = 0;
integer wave_errortime_result = 0;
integer wave_errors_overflow = 0;
integer wave_errortime_overflow = 0;
wire tb_match = (result_ref === result_dut) && (overflow_ref === overflow_dut);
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
    if (overflow_ref !== overflow_dut) begin
        if (wave_errors_overflow == 0) wave_errortime_overflow = $time;
        wave_errors_overflow = wave_errors_overflow + 1;
    end
end

final begin
    if (wave_errors_result)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "result", wave_errors_result, wave_errortime_result);
    else
        $display("Hint: Output '%s' has no mismatches.", "result");
    if (wave_errors_overflow)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "overflow", wave_errors_overflow, wave_errortime_overflow);
    else
        $display("Hint: Output '%s' has no mismatches.", "overflow");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule