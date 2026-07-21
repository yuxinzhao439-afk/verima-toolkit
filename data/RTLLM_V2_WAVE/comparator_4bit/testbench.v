`timescale 1ns / 1ps

module comparator_4bit_tb;

  reg [3:0] A;          // Input A (4 bits)
  reg [3:0] B;          // Input B (4 bits)
  wire A_greater;       
  wire A_equal;         
  wire A_less;          
  integer i;            
  integer error = 0;    

  comparator_4bit dut (
    .A(A),
    .B(B),
    .A_greater(A_greater),
    .A_equal(A_equal),
    .A_less(A_less)
  );


  initial begin

    for (i = 0; i < 100; i = i + 1) begin
      // Generate random 4-bit inputs
      A = $random % 16;
      B = $random % 16;

      // Wait for the operation to complete
      #10;

      // Calculate expected results
      if ((A > B && !A_greater) || (A == B && !A_equal) || (A < B && !A_less)) begin
        error = error + 1;
        $display("Test failed: A = %b, B = %b, A_greater = %b, A_equal = %b, A_less = %b",
                  A, B, A_greater, A_equal, A_less);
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
    $dumpvars(0, comparator_4bit_tb);
end

wire A_greater_ref;
wire A_equal_ref;
wire A_less_ref;

veri_comparator_4bit  ref_model (
    .A(A),
    .B(B),
    .A_greater(A_greater_ref),
    .A_equal(A_equal_ref),
    .A_less(A_less_ref)
);

wire A_greater_dut;
assign A_greater_dut = A_greater;
wire A_equal_dut;
assign A_equal_dut = A_equal;
wire A_less_dut;
assign A_less_dut = A_less;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_A_greater = 0;
integer wave_errortime_A_greater = 0;
integer wave_errors_A_equal = 0;
integer wave_errortime_A_equal = 0;
integer wave_errors_A_less = 0;
integer wave_errortime_A_less = 0;
wire tb_match = (A_greater_ref === A_greater_dut) && (A_equal_ref === A_equal_dut) && (A_less_ref === A_less_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (A_greater_ref !== A_greater_dut) begin
        if (wave_errors_A_greater == 0) wave_errortime_A_greater = $time;
        wave_errors_A_greater = wave_errors_A_greater + 1;
    end
    if (A_equal_ref !== A_equal_dut) begin
        if (wave_errors_A_equal == 0) wave_errortime_A_equal = $time;
        wave_errors_A_equal = wave_errors_A_equal + 1;
    end
    if (A_less_ref !== A_less_dut) begin
        if (wave_errors_A_less == 0) wave_errortime_A_less = $time;
        wave_errors_A_less = wave_errors_A_less + 1;
    end
end

final begin
    if (wave_errors_A_greater)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "A_greater", wave_errors_A_greater, wave_errortime_A_greater);
    else
        $display("Hint: Output '%s' has no mismatches.", "A_greater");
    if (wave_errors_A_equal)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "A_equal", wave_errors_A_equal, wave_errortime_A_equal);
    else
        $display("Hint: Output '%s' has no mismatches.", "A_equal");
    if (wave_errors_A_less)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "A_less", wave_errors_A_less, wave_errortime_A_less);
    else
        $display("Hint: Output '%s' has no mismatches.", "A_less");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule