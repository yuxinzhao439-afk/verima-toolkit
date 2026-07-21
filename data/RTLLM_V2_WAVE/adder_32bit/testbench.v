`timescale  1ns/1ns
module adder_32bit_tb;
  
  reg [31:0] A;
  reg [31:0] B;
  wire [31:0] S;
  wire C32;
  
  integer i; 
  integer error = 0; 
  reg [33:0] expected_sum; 
  
  // Instantiate the module
  adder_32bit dut (
    .A(A), 
    .B(B), 
    .S(S), 
    .C32(C32)
  );
  
  // Randomize inputs and check output
  initial begin
    for (i = 0; i < 100; i = i + 1) begin
      A = $random;
      B = $random;
      #10; 
      // Calculate expected sum and carry out
      expected_sum = A + B;
      error = (S !== expected_sum[31:0] || C32 !== expected_sum[32]) ? error+1 : error; 
    end
    if (error == 0) begin
            $display("===========Your Design Passed===========");
    end
    else begin
    $display("===========Test completed with %d /100 failures===========", error);
    end
  end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, adder_32bit_tb);
end

wire [31:0] S_ref;
wire C32_ref;

verified_adder_32bit  ref_model (
    .A(A),
    .B(B),
    .S(S_ref),
    .C32(C32_ref)
);

wire [31:0] S_dut;
assign S_dut = S;
wire C32_dut;
assign C32_dut = C32;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_S = 0;
integer wave_errortime_S = 0;
integer wave_errors_C32 = 0;
integer wave_errortime_C32 = 0;
wire tb_match = (S_ref === S_dut) && (C32_ref === C32_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (S_ref !== S_dut) begin
        if (wave_errors_S == 0) wave_errortime_S = $time;
        wave_errors_S = wave_errors_S + 1;
    end
    if (C32_ref !== C32_dut) begin
        if (wave_errors_C32 == 0) wave_errortime_C32 = $time;
        wave_errors_C32 = wave_errors_C32 + 1;
    end
end

final begin
    if (wave_errors_S)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "S", wave_errors_S, wave_errortime_S);
    else
        $display("Hint: Output '%s' has no mismatches.", "S");
    if (wave_errors_C32)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "C32", wave_errors_C32, wave_errortime_C32);
    else
        $display("Hint: Output '%s' has no mismatches.", "C32");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule