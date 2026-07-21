`timescale 1ns/1ns

module parallel2serial_tb;
  reg clk;
  reg rst_n;
  reg [3:0] d;
  wire valid_out;
  wire dout;

  initial
  begin
    $dumpfile("wave.vcd");
  //生成的vcd文件名称
    $dumpvars(0, parallel2serial_tb);
    //tb模块名称
  end

  // Instantiate the DUT (Design Under Test)
  parallel2serial dut (
    .clk(clk),
    .rst_n(rst_n),
    .d(d),
    .valid_out(valid_out),
    .dout(dout)
  );

  // Generate clock
  always #5 clk = ~clk;
  integer error = 0;
  integer failcase = 0;
  integer i = 0;
  initial begin
    for (i=0; i<100; i=i+1) begin
        error = 0;
        // Initialize inputs
        clk = 0;
        rst_n = 0;
        d = 4'b0;

        #10;
        rst_n = 1;
        #10;
        d = $random;
        while (valid_out == 0) begin
            @(posedge clk); // Wait for one clock cycle
        end
        // $display("dout = %b, valid_out = %b", dout, valid_out);
        error = (dout == d[3] && valid_out==1) ? error : error+1;
        #10;
        // $display("dout = %b, valid_out = %b", dout, valid_out);
        error = (dout == d[2] && valid_out==0) ? error : error+1;
        #10;
        // $display("dout = %b, valid_out = %b", dout, valid_out);
        error = (dout == d[1] && valid_out==0) ? error : error+1;
        #10;
        // $display("dout = %b, valid_out = %b", dout, valid_out);
        error = (dout == d[0] && valid_out==0) ? error : error+1;
        #10;
        // $display("dout = %b, valid_out = %b", dout, valid_out);
        error = (valid_out==1) ? error : error+1;
        #10;
        failcase = (error==0)? failcase :failcase+1;

    end
    if(failcase==0) begin
      $display("===========Your Design Passed===========");
    end
    else begin
      $display("===========Test completed with %d /100 failures===========", failcase);
    end
    $finish; 
  end


wire valid_out_ref;
wire dout_ref;

verified_parallel2serial  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .d(d),
    .valid_out(valid_out_ref),
    .dout(dout_ref)
);

wire valid_out_dut;
assign valid_out_dut = valid_out;
wire dout_dut;
assign dout_dut = dout;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_valid_out = 0;
integer wave_errortime_valid_out = 0;
integer wave_errors_dout = 0;
integer wave_errortime_dout = 0;
wire tb_match = (valid_out_ref === valid_out_dut) && (dout_ref === dout_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (valid_out_ref !== valid_out_dut) begin
        if (wave_errors_valid_out == 0) wave_errortime_valid_out = $time;
        wave_errors_valid_out = wave_errors_valid_out + 1;
    end
    if (dout_ref !== dout_dut) begin
        if (wave_errors_dout == 0) wave_errortime_dout = $time;
        wave_errors_dout = wave_errors_dout + 1;
    end
end

final begin
    if (wave_errors_valid_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "valid_out", wave_errors_valid_out, wave_errortime_valid_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "valid_out");
    if (wave_errors_dout)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "dout", wave_errors_dout, wave_errortime_dout);
    else
        $display("Hint: Output '%s' has no mismatches.", "dout");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule

