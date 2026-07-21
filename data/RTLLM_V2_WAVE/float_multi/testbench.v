module float_multi_tb;

reg [31:0] a, b;
wire [31:0] z;
reg clk, rst;

float_multi dut (clk , rst, a, b, z);
integer error = 0;
initial begin
	clk <= 0;
	rst <= 1;
	repeat(17000)
		#5 clk <= ~clk;
end

initial #13 rst <= 0;

initial begin
// $monitor("a=%b, b=%b, z=%b", a,b,z);
	#3
	repeat(2) begin
		#80
		a = 32'b00111110100110011001100110011010;
		b = 32'b00111110100110011001100110011010;
	end
	
	#80
    error = (z==32'b00111101101110000101000111101100) ? error:error+1;
    if (error == 0) begin
            $display("=========== Your Design Passed ===========");
            end
    else begin
        $display("=========== Test completed with %d/20 failures ===========", error);
    end
    $finish;
end



initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, float_multi_tb);
end

wire [31:0] z_ref;

veri_float_multi  ref_model (
    .clk(clk),
    .rst(rst),
    .a(a),
    .b(b),
    .z(z_ref)
);

wire [31:0] z_dut;
assign z_dut = z;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_z = 0;
integer wave_errortime_z = 0;
wire tb_match = (z_ref === z_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (z_ref !== z_dut) begin
        if (wave_errors_z == 0) wave_errortime_z = $time;
        wave_errors_z = wave_errors_z + 1;
    end
end

final begin
    if (wave_errors_z)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "z", wave_errors_z, wave_errortime_z);
    else
        $display("Hint: Output '%s' has no mismatches.", "z");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule