`timescale 1ns/1ns
module right_shifter_tb;
  reg clk;
  reg d;
  wire [7:0] q;

  // Instantiate the DUT (Design Under Test)
  right_shifter dut (
    .clk(clk),
    .d(d),
    .q(q)
  );

  // Generate clock
  always #5 clk = ~clk;

  initial begin
    // Initialize inputs
    clk = 0;
    d = 0;
    #20;
    d = 1;
    #10;
    d = 0;
    #10;
    d = 1;
    #10;
    d = 0;
    #10;
    d = 1;
    #10;
    d = 1;
    #10;
    d = 1;
    #10;
    
    // Check the output
    if(q==8'b11101010) begin
      $display("===========Your Design Passed===========");
    end
    else begin
      $display("===========Failed===========");
    end
    // Finish simulation
    $finish;
  end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, right_shifter_tb);
end

wire [7:0] q_ref;

verified_right_shifter  ref_model (
    .clk(clk),
    .q(q_ref),
    .d(d)
);

wire [7:0] q_dut;
assign q_dut = q;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_q = 0;
integer wave_errortime_q = 0;
wire tb_match = (q_ref === q_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (q_ref !== q_dut) begin
        if (wave_errors_q == 0) wave_errortime_q = $time;
        wave_errors_q = wave_errors_q + 1;
    end
end

final begin
    if (wave_errors_q)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "q", wave_errors_q, wave_errortime_q);
    else
        $display("Hint: Output '%s' has no mismatches.", "q");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
