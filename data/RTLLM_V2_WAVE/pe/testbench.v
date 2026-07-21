`timescale 1ns / 1ps

module pe_tb;

    reg clk;
    reg rst;
    reg [31:0] a,b;
    wire [31:0] c;
    
    pe dut (clk,rst,a,b,c);


    initial begin

    a=0;
    b=0;
    clk=0;
    rst=1;
    #5;
    clk=1;
    #5;
    clk=0;
    rst=0;
    #5;

    a=1;
    b=1;
    #5;
    clk=1;
    #5;
    clk=0;

    a=2;
    b=2;
    #5;
    clk=1;
    #5;
    clk=0;

    a=3;
    b=3;
    #5;
    clk=1;
    #5;
    clk=0;

    //$display("%h", c);

	if(c==32'h0000000e)
	begin
		$display("===========Your Design Passed===========");
        end
	else
	begin
		$display("===========Error===========");
	end
    end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, pe_tb);
end

wire [31:0] c_ref;

verified_pe  ref_model (
    .clk(clk),
    .rst(rst),
    .a(a),
    .b(b),
    .c(c_ref)
);

wire [31:0] c_dut;
assign c_dut = c;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_c = 0;
integer wave_errortime_c = 0;
wire tb_match = (c_ref === c_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (c_ref !== c_dut) begin
        if (wave_errors_c == 0) wave_errortime_c = $time;
        wave_errors_c = wave_errors_c + 1;
    end
end

final begin
    if (wave_errors_c)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "c", wave_errors_c, wave_errortime_c);
    else
        $display("Hint: Output '%s' has no mismatches.", "c");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
