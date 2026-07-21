`timescale 1ns / 1ps

module adder_bcd_tb;

  reg [3:0] A;    // First BCD input (4 bits)
  reg [3:0] B;    // Second BCD input (4 bits)
  reg Cin;        // Carry-in input (1 bit)
  wire [3:0] Sum; // BCD sum output (4 bits)
  wire Cout;      // Carry-out output (1 bit)

  integer i;      
  integer error = 0; 
  reg [4:0] expected_sum; 


  adder_bcd dut (
    .A(A),
    .B(B),
    .Cin(Cin),
    .Sum(Sum),
    .Cout(Cout)
  );

  initial begin
    for (i = 0; i < 100; i = i + 1) begin
        A = $random % 10; 
        B = $random % 10;
        Cin = $random % 2;
        if (A > 9) A = A % 10;
        if (B > 9) B = B % 10;
        // Wait for the operation to complete
        #10;

        expected_sum = A + B + Cin;

        // Adjust for BCD overflow (sum greater than 9)
        if (expected_sum > 9) begin
            expected_sum = expected_sum + 6;  // Correct the sum for BCD
        end

        // Check the result of the BCD adder
        if ({Cout, Sum} !== expected_sum) begin
            error = error + 1;
            $display("Test failed: A = %d, B = %d, Cin = %d | Expected = %d, Got = %d, Cout = %d", 
                     A, B, Cin, expected_sum, Sum, Cout);
        end
    end
    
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
    $dumpvars(0, adder_bcd_tb);
end

wire [3:0] Sum_ref;
wire Cout_ref;

veri_adder_bcd  ref_model (
    .A(A),
    .B(B),
    .Cin(Cin),
    .Sum(Sum_ref),
    .Cout(Cout_ref)
);

wire [3:0] Sum_dut;
assign Sum_dut = Sum;
wire Cout_dut;
assign Cout_dut = Cout;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_Sum = 0;
integer wave_errortime_Sum = 0;
integer wave_errors_Cout = 0;
integer wave_errortime_Cout = 0;
wire tb_match = (Sum_ref === Sum_dut) && (Cout_ref === Cout_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (Sum_ref !== Sum_dut) begin
        if (wave_errors_Sum == 0) wave_errortime_Sum = $time;
        wave_errors_Sum = wave_errors_Sum + 1;
    end
    if (Cout_ref !== Cout_dut) begin
        if (wave_errors_Cout == 0) wave_errortime_Cout = $time;
        wave_errors_Cout = wave_errors_Cout + 1;
    end
end

final begin
    if (wave_errors_Sum)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Sum", wave_errors_Sum, wave_errortime_Sum);
    else
        $display("Hint: Output '%s' has no mismatches.", "Sum");
    if (wave_errors_Cout)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Cout", wave_errors_Cout, wave_errortime_Cout);
    else
        $display("Hint: Output '%s' has no mismatches.", "Cout");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
