`timescale 1ns/1ns
module width_8to16_tb;
    reg rst,valid_in;
	reg clk=1;
	reg[7:0] data_in;
	wire valid_out;
	wire [15:0] data_out;

width_8to16 dut (
	.clk (clk),   
	.rst_n(rst),
	.valid_in(valid_in),
	.data_in(data_in),
	.valid_out(valid_out),
	.data_out(data_out)
);
	always #5 clk = ~clk;  

integer error = 0;
initial 
begin
	rst=0;valid_in=0;
 	#10 rst=1;valid_in=1;data_in=8'b10100000;
	// $display("data_out = %b", data_out);
	// $display("valid_out = %b", valid_out);
	error = valid_out ==0 ? error : error+1; 
	#10 data_in=8'b10100001; 
	// $display("data_out = %b", data_out); 
	#10 data_in=8'b10110000;
	// $display("data_out = %b", data_out); 
	// $display("valid_out = %b", valid_out);
	error = (data_out == 16'b1010000010100001 && valid_out ==1 )? error : error+1;
	#10 valid_in=0;
	#20 valid_in=1;data_in=8'b10110001; 
	#10 valid_in=0;
	// $display("data_out = %b", data_out); 
	// $display("valid_out = %b", valid_out);
	error = (data_out == 16'b1011000010110001 && valid_out ==1 )? error : error+1;
	#30

	if (error == 0) begin
		$display("===========Your Design Passed===========");
	end
	else begin
	$display("===========Test completed with %d / 3 failures===========", error);
	end

	$finish;
end  


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, width_8to16_tb);
end

wire valid_out_ref;
wire [15:0] data_out_ref;

verified_width_8to16  ref_model (
    .clk(clk),
    .rst_n(rst),
    .valid_in(valid_in),
    .data_in(data_in),
    .valid_out(valid_out_ref),
    .data_out(data_out_ref)
);

wire valid_out_dut;
assign valid_out_dut = valid_out;
wire [15:0] data_out_dut;
assign data_out_dut = data_out;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_valid_out = 0;
integer wave_errortime_valid_out = 0;
integer wave_errors_data_out = 0;
integer wave_errortime_data_out = 0;
wire tb_match = (valid_out_ref === valid_out_dut) && (data_out_ref === data_out_dut);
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
    if (data_out_ref !== data_out_dut) begin
        if (wave_errors_data_out == 0) wave_errortime_data_out = $time;
        wave_errors_data_out = wave_errors_data_out + 1;
    end
end

final begin
    if (wave_errors_valid_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "valid_out", wave_errors_valid_out, wave_errortime_valid_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "valid_out");
    if (wave_errors_data_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "data_out", wave_errors_data_out, wave_errortime_data_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "data_out");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule