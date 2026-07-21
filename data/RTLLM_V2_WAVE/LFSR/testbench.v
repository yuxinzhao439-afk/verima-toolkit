module LFSR_tb();
reg clk_tb;
reg rst_tb;
wire [3:0] out_tb;

LFSR dut (out_tb,clk_tb,rst_tb);

initial
begin
    clk_tb = 0;
    rst_tb = 1;
    #15;
    
    rst_tb = 0;
    #200;
    // $display("Failed: out=%b (expected 1101)", out_tb);
    if (out_tb == 4'b1101) begin
      $display("=========== Your Design Passed ===========");
    end
    else begin
      $display("=========== Failed ===========");
    end
    $finish;
end

always
begin
    #5;
    clk_tb = ~ clk_tb;
end



initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, LFSR_tb);
end

wire [3:0] out_ref;

veri_LFSR  ref_model (
    .out(out_ref),
    .clk(clk_tb),
    .rst(rst_tb)
);

wire [3:0] out_dut;
assign out_dut = out_tb;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_out = 0;
integer wave_errortime_out = 0;
wire tb_match = (out_ref === out_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk_tb) begin
    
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
