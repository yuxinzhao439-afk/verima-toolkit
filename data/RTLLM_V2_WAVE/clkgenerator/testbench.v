module clkgenerator_tb;

    reg clk_tb; // Clock signal from the testbench
    reg res = 1'b0;
    integer error = 0;
    // Instantiate the clkgenerator module
    clkgenerator dut (
        .clk(clk_tb)
    );

    initial begin
        // Monitor the clock signal
        // $monitor("Time=%0t, clk=%b", $time, clk_tb);

        // Simulate for a certain number of clock cycles
        repeat (20) begin // Simulate 20 clock cycles
            #5; // Time delay between clock cycles
            error = (res == clk_tb) ? error :error+1;
            res = res + 1;
            // $display(clk_tb);
        end
        if (error == 0) begin
        $display("=========== Your Design Passed ===========");
        end
        else begin
        $display("=========== Test completed with %d failures ===========", error);
        end
        // Finish simulation
        $finish;
    end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, clkgenerator_tb);
end

wire clk_ref;

veri_clkgenerator  ref_model (
    .clk(clk_ref)
);

wire clk_dut;
assign clk_dut = clk_tb;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_clk = 0;
integer wave_errortime_clk = 0;
wire tb_match = (clk_ref === clk_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk_tb) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (clk_ref !== clk_dut) begin
        if (wave_errors_clk == 0) wave_errortime_clk = $time;
        wave_errors_clk = wave_errors_clk + 1;
    end
end

final begin
    if (wave_errors_clk)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "clk", wave_errors_clk, wave_errortime_clk);
    else
        $display("Hint: Output '%s' has no mismatches.", "clk");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
