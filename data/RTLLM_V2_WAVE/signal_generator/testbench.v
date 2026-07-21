module signal_generator_tb;
reg				clk,rst_n;
wire[4:0]		wave;

signal_generator dut (
				.clk(clk),
				.rst_n(rst_n),
				.wave(wave)
				);

reg[31:0]reference[0:99];

integer i = 0;
integer error = 0;
// integer outfile;
initial begin
      $readmemh("tri_gen.txt",reference);
			clk = 0;
      rst_n = 0;
			#10
      rst_n =1;
      // outfile = $fopen("tri_gen.txt", "w");
			repeat(100) begin
        // $fwrite(outfile, "%h\n", wave);
        // $display(wave);
        error=(wave==reference[i])?error:error+1;
        #10;
        i = i+1;
      end
      // $fclose(outfile);
      if(error==0)
      begin
        $display("===========Your Design Passed===========");
            end
      else
      begin
        $display("===========Error===========");
      end
      $finish;
end
 
always #5 clk =~clk;
 

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, signal_generator_tb);
end

wire [4:0] wave_ref;

verified_signal_generator  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .wave(wave_ref)
);

wire [4:0] wave_dut;
assign wave_dut = wave;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_wave = 0;
integer wave_errortime_wave = 0;
wire tb_match = (wave_ref === wave_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (wave_ref !== wave_dut) begin
        if (wave_errors_wave == 0) wave_errortime_wave = $time;
        wave_errors_wave = wave_errors_wave + 1;
    end
end

final begin
    if (wave_errors_wave)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "wave", wave_errors_wave, wave_errortime_wave);
    else
        $display("Hint: Output '%s' has no mismatches.", "wave");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule

