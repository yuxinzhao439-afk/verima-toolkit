module multi_16bit_tb;
  
  reg clk;
  reg rst_n;
  reg start;
  reg [15:0] ain;
  reg [15:0] bin;
  wire [31:0] yout;
  wire done;

  integer i; // Declare the loop variable here
  integer fail_count = 0; // Declare a variable to count the failures
  integer timeout; // Declare a timeout counter here
  reg [31:0] expected_product; // Declare a variable to store the expected product

  // Instantiate the module
  multi_16bit dut (
    .clk(clk), 
    .rst_n(rst_n),
    .start(start),
    .ain(ain), 
    .bin(bin), 
    .yout(yout),
    .done(done)
  );
  
  // Clock generation
  always begin
    #5 clk = ~clk;
  end

  // Randomize inputs and check output
  initial begin
    clk = 0; // Initialize clock
    rst_n = 1; // De-assert reset
    start = 0; // Initialize start

    // Perform reset
    rst_n = 0;
    for (i = 0; i < 100; i = i + 1) begin
      #100;
      rst_n = 1;
      #50;
      ain = $random;
      bin = $random;
      #50;
      start = 1; // Start the operation
      while(done !== 1) begin
        #10;
      end
      expected_product = ain * bin;
      
      if (done == 1) begin
        fail_count = (yout == expected_product)? fail_count:fail_count+1;
      end
      start = 0; // Stop the operation
      rst_n = 0;
      #100;
    end
    
    if (fail_count == 0) begin
        $display("===========Your Design Passed===========");
    end
    else begin
    $display("===========Test completed with %d / 100 failures===========", fail_count);
    end
    $finish;
  end

  initial begin
    #50000;
    $finish;
  end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, multi_16bit_tb);
end

wire [31:0] yout_ref;
wire done_ref;

verified_multi_16bit  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .start(start),
    .ain(ain),
    .bin(bin),
    .yout(yout_ref),
    .done(done_ref)
);

wire [31:0] yout_dut;
assign yout_dut = yout;
wire done_dut;
assign done_dut = done;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_yout = 0;
integer wave_errortime_yout = 0;
integer wave_errors_done = 0;
integer wave_errortime_done = 0;
wire tb_match = (yout_ref === yout_dut) && (done_ref === done_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (yout_ref !== yout_dut) begin
        if (wave_errors_yout == 0) wave_errortime_yout = $time;
        wave_errors_yout = wave_errors_yout + 1;
    end
    if (done_ref !== done_dut) begin
        if (wave_errors_done == 0) wave_errortime_done = $time;
        wave_errors_done = wave_errors_done + 1;
    end
end

final begin
    if (wave_errors_yout)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "yout", wave_errors_yout, wave_errortime_yout);
    else
        $display("Hint: Output '%s' has no mismatches.", "yout");
    if (wave_errors_done)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "done", wave_errors_done, wave_errortime_done);
    else
        $display("Hint: Output '%s' has no mismatches.", "done");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule