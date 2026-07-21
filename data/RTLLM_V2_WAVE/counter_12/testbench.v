`timescale 1ns/1ps
module counter_12_tb;

  reg clk, rst_n, valid_count;
  wire [3:0] out;

  counter_12 dut (
    .rst_n(rst_n),
    .clk(clk),
    .valid_count(valid_count),
    .out(out)
  );


  always #5 clk = ~clk;
  integer i = 0;
  integer error = 0;
  initial begin
    clk = 0;
    rst_n = 0;
    valid_count = 0;

    #20 rst_n = 1;
    // testcase1: validation of valid_count
    repeat(15) begin	
      error = (out == 0) ?error:error+1;
      #10;
    end
    // testcase2: counter
    #100 valid_count = 1;
    repeat(11) begin	
      error = (out == i) ?error:error+1;
      i = i+1;
      #10;
    end
    // testcase3: the count is paused if valid_count is invalid
    valid_count = 0;
    repeat(5) begin	
      error = (out == 11) ?error:error+1;
      #10;
    end

    if (error == 0) begin
              $display("===========Your Design Passed===========");
          end
          else begin
          $display("===========Failed===========", error);
          end
    $finish;
  end



initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, counter_12_tb);
end

wire [3:0] out_ref;

verified_counter_12  ref_model (
    .rst_n(rst_n),
    .clk(clk),
    .valid_count(valid_count),
    .out(out_ref)
);

wire [3:0] out_dut;
assign out_dut = out;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_out = 0;
integer wave_errortime_out = 0;
wire tb_match = (out_ref === out_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (out_ref !== out_dut) begin
        if (wave_errors_out == 0) wave_errortime_out = $time;
        wave_errors_out = wave_errors_out + 1;
    end
end

final begin
    if (wave_errors_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "out", wave_errors_out, wave_errortime_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "out");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule