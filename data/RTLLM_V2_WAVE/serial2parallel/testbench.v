module serial2parallel_tb;
	reg clk,rst_n;
	reg din_serial,din_valid;
	wire dout_valid;
	wire[7:0]dout_parallel;
 
	always #5 clk = ~clk;
  integer error = 0;
	initial begin
		clk  <= 1'b0;
		rst_n <= 1'b0;
		#12
		rst_n <= 1'b1;
		din_valid  <= 1'b1;

		din_serial <= 1'b1; #10;
		din_serial <= 1'b1; #10;
		din_serial <= 1'b1; #10;
		din_serial <= 1'b1; #10;
    error = (dout_valid == 0) ?error:error+1;
		din_serial <= 1'b0; #10;
    din_serial <= 1'b0; #10;
    din_serial <= 1'b0; #10;
    din_serial <= 1'b0; #10;
    while(dout_valid == 0) begin
      #5;
    end
    // $display("%b",dout_parallel);
    error = (dout_parallel == 8'b11110000) ?error:error+1;
    
    din_valid  <= 1'b0; 
		#30;
		din_valid  <= 1'b1;

    din_serial <= 1'b1; #10
    din_serial <= 1'b1; #10
    din_serial <= 1'b0; #10
		din_serial <= 1'b0; #10
    error = (dout_valid == 0) ?error:error+1;
		din_serial <= 1'b0; #10
		din_serial <= 1'b0; #10
		din_serial <= 1'b1; #10
		din_serial <= 1'b1; #20
		din_valid  <= 1'b0;
    while(dout_valid == 0) begin
      #5;
    end
    // $display("%b",dout_parallel);
    error = (dout_parallel == 8'b11000011) ?error:error+1;
		#10
    error = (dout_valid == 0) ?error:error+1;
    #10

    if (error == 0) begin
        $display("===========Your Design Passed===========");
    end
    else begin
    $display("===========Error===========");
    end
		$finish;
	end 
	serial2parallel dut (
    .clk           (clk)           ,
    .rst_n          (rst_n)          ,
    .din_serial    (din_serial)    ,
    .dout_parallel (dout_parallel) ,
    .din_valid     (din_valid)     ,
    .dout_valid    (dout_valid)
	);  

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, serial2parallel_tb);
end

wire [7:0] dout_parallel_ref;
wire dout_valid_ref;

verified_serial2parallel  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .din_serial(din_serial),
    .din_valid(din_valid),
    .dout_parallel(dout_parallel_ref),
    .dout_valid(dout_valid_ref)
);

wire [7:0] dout_parallel_dut;
assign dout_parallel_dut = dout_parallel;
wire dout_valid_dut;
assign dout_valid_dut = dout_valid;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_dout_parallel = 0;
integer wave_errortime_dout_parallel = 0;
integer wave_errors_dout_valid = 0;
integer wave_errortime_dout_valid = 0;
wire tb_match = (dout_parallel_ref === dout_parallel_dut) && (dout_valid_ref === dout_valid_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (dout_parallel_ref !== dout_parallel_dut) begin
        if (wave_errors_dout_parallel == 0) wave_errortime_dout_parallel = $time;
        wave_errors_dout_parallel = wave_errors_dout_parallel + 1;
    end
    if (dout_valid_ref !== dout_valid_dut) begin
        if (wave_errors_dout_valid == 0) wave_errortime_dout_valid = $time;
        wave_errors_dout_valid = wave_errors_dout_valid + 1;
    end
end

final begin
    if (wave_errors_dout_parallel)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "dout_parallel", wave_errors_dout_parallel, wave_errortime_dout_parallel);
    else
        $display("Hint: Output '%s' has no mismatches.", "dout_parallel");
    if (wave_errors_dout_valid)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "dout_valid", wave_errors_dout_valid, wave_errortime_dout_valid);
    else
        $display("Hint: Output '%s' has no mismatches.", "dout_valid");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
