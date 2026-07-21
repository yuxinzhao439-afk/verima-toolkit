`timescale 1ns/1ns
module calendar_tb;
reg clk,rst;

wire[5:0] out1,out2,out3;

calendar dut (.CLK(clk),.RST(rst),.Hours(out1),.Mins(out2),.Secs(out3));

initial begin
	clk=0;
	forever #5 clk=~clk;
end

integer outfile;
reg [17:0] clocktime;
always @(posedge clk) begin
    clocktime[17:12] <= out1;
    clocktime[11:6] <= out2;
    clocktime[5:0] <= out3;
end

reg [17:0] reference_data [0:4000];
integer i=0;
integer error = 0;
initial begin
	#10;
	rst = 1;
	#25;
	rst = 0;
	// outfile = $fopen("data/RTLLM/calendar/reference.txt", "w");
	$readmemh("data/RTLLM/calendar/reference.txt",reference_data);
	repeat(4000) begin	
		// $fwrite(outfile, "%h\n", clocktime);
		error = (reference_data[i] == clocktime) ? error :error +1;
		i = i + 1;

		#10;
	end
	if(error==0)
	begin
		$display("===========Your Design Passed===========");
        end
	else
	begin
		$display("===========Error===========");
	end
	// $fclose(outfile);
	$finish;
end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, calendar_tb);
end

wire [5:0] Hours_ref;
wire [5:0] Mins_ref;
wire [5:0] Secs_ref;

verified_calendar  ref_model (
    .CLK(clk),
    .RST(rst),
    .Hours(Hours_ref),
    .Mins(Mins_ref),
    .Secs(Secs_ref)
);

wire [5:0] Hours_dut;
assign Hours_dut = out1;
wire [5:0] Mins_dut;
assign Mins_dut = out2;
wire [5:0] Secs_dut;
assign Secs_dut = out3;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_Hours = 0;
integer wave_errortime_Hours = 0;
integer wave_errors_Mins = 0;
integer wave_errortime_Mins = 0;
integer wave_errors_Secs = 0;
integer wave_errortime_Secs = 0;
wire tb_match = (Hours_ref === Hours_dut) && (Mins_ref === Mins_dut) && (Secs_ref === Secs_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (Hours_ref !== Hours_dut) begin
        if (wave_errors_Hours == 0) wave_errortime_Hours = $time;
        wave_errors_Hours = wave_errors_Hours + 1;
    end
    if (Mins_ref !== Mins_dut) begin
        if (wave_errors_Mins == 0) wave_errortime_Mins = $time;
        wave_errors_Mins = wave_errors_Mins + 1;
    end
    if (Secs_ref !== Secs_dut) begin
        if (wave_errors_Secs == 0) wave_errortime_Secs = $time;
        wave_errors_Secs = wave_errors_Secs + 1;
    end
end

final begin
    if (wave_errors_Hours)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Hours", wave_errors_Hours, wave_errortime_Hours);
    else
        $display("Hint: Output '%s' has no mismatches.", "Hours");
    if (wave_errors_Mins)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Mins", wave_errors_Mins, wave_errortime_Mins);
    else
        $display("Hint: Output '%s' has no mismatches.", "Mins");
    if (wave_errors_Secs)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Secs", wave_errors_Secs, wave_errortime_Secs);
    else
        $display("Hint: Output '%s' has no mismatches.", "Secs");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule