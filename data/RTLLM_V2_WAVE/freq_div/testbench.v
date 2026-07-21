module freq_div_tb;

reg  clk,rst;

wire out1;
wire out2;
wire out3;

freq_div dut (.CLK_in(clk),.RST(rst),.CLK_50(out1),.CLK_10(out2),.CLK_1(out3));

initial begin
	clk = 0;
	forever #5 clk = ~clk;
end

integer error=0;

initial begin 
	#10;
	rst = 1;
	#35;
	rst = 0;
	// 45, clk: 1, clk50: 0, rclk10: 0, clk1: 0
	error = (out1 != 0 || out2 != 0 || out3 !=0 ) ? error+1 : error;
	// 55, clk: 1, clk50: 1, rclk10: 0, clk1: 0
	#10;
	error = (out1 != 1 || out2 != 0 || out3 !=0 ) ? error+1 : error;
	// 95, clk50: 0, rclk10: 1, clk1: 0
	#40;
	error = (out1 != 1 || out2 != 1 || out3 !=0 ) ? error+1 : error;
	// 225, clk: 1, clk50: 0, rclk10: 1, clk1: 0
	#130;
	error = (out1 != 0 || out2 != 1 || out3 !=0 ) ? error+1 : error;
	// 625, clk: 1, clk50: 0, rclk10: 1, clk1: 1
	#400;
	error = (out1 != 0 || out2 != 1 || out3 !=1 ) ? error+1 : error;
	// 1035, clk: 1, clk50: 1, rclk10: 1, clk1: 1
	#410;
	error = (out1 != 1 || out2 != 1 || out3 !=1 ) ? error+1 : error;
	if (error == 0) begin
            $display("===========Your Design Passed===========");
        end
        else begin
        $display("===========Error===========", error);
        end
	$finish;
end

// initial begin 
// 	repeat(500) begin
// 		#5
// 		$display("Time: %t, clk: %b, clk50: %b, rclk10: %b, clk1: %b", $time, clk, out1, out2, out3);
// 	end
// end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, freq_div_tb);
end

wire CLK_50_ref;
wire CLK_10_ref;
wire CLK_1_ref;

veri_freq_div  ref_model (
    .CLK_in(clk),
    .CLK_50(CLK_50_ref),
    .CLK_10(CLK_10_ref),
    .CLK_1(CLK_1_ref),
    .RST(rst)
);

wire CLK_50_dut;
assign CLK_50_dut = out1;
wire CLK_10_dut;
assign CLK_10_dut = out2;
wire CLK_1_dut;
assign CLK_1_dut = out3;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_CLK_50 = 0;
integer wave_errortime_CLK_50 = 0;
integer wave_errors_CLK_10 = 0;
integer wave_errortime_CLK_10 = 0;
integer wave_errors_CLK_1 = 0;
integer wave_errortime_CLK_1 = 0;
wire tb_match = (CLK_50_ref === CLK_50_dut) && (CLK_10_ref === CLK_10_dut) && (CLK_1_ref === CLK_1_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (CLK_50_ref !== CLK_50_dut) begin
        if (wave_errors_CLK_50 == 0) wave_errortime_CLK_50 = $time;
        wave_errors_CLK_50 = wave_errors_CLK_50 + 1;
    end
    if (CLK_10_ref !== CLK_10_dut) begin
        if (wave_errors_CLK_10 == 0) wave_errortime_CLK_10 = $time;
        wave_errors_CLK_10 = wave_errors_CLK_10 + 1;
    end
    if (CLK_1_ref !== CLK_1_dut) begin
        if (wave_errors_CLK_1 == 0) wave_errortime_CLK_1 = $time;
        wave_errors_CLK_1 = wave_errors_CLK_1 + 1;
    end
end

final begin
    if (wave_errors_CLK_50)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "CLK_50", wave_errors_CLK_50, wave_errortime_CLK_50);
    else
        $display("Hint: Output '%s' has no mismatches.", "CLK_50");
    if (wave_errors_CLK_10)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "CLK_10", wave_errors_CLK_10, wave_errortime_CLK_10);
    else
        $display("Hint: Output '%s' has no mismatches.", "CLK_10");
    if (wave_errors_CLK_1)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "CLK_1", wave_errors_CLK_1, wave_errortime_CLK_1);
    else
        $display("Hint: Output '%s' has no mismatches.", "CLK_1");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule