`timescale 1ns / 1ps
module freq_divbyfrac_tb;
    // Inputs
    reg clk;
    reg rst_n;
    // Outputs
    wire clk_div;
 
    // Instantiate the Unit Under Test (UUT)
    freq_divbyfrac dut (
        .clk(clk), 
        .rst_n(rst_n), 
        .clk_div(clk_div)
    );
    always #5 clk = ~clk;
    
    integer error = 0;
    integer expected_value = 1;
    integer i;
    initial begin
        // Initialize Inputs
        clk = 1;
        rst_n = 0;
        # 10 rst_n = 1;
        #120;

        $finish;
    end
    initial begin
        // $monitor("clk=%d, clk_div=%d",clk,clk_div);
        #15;
        for (i = 0; i < 20; i = i + 1) begin
            if (clk_div !== expected_value) begin
                error = error + 1; 
                $display("Failed at%d: clk=%d, clk_div=%d (expected %d)", i,clk, clk_div, expected_value);
            end

            if (i < 2) expected_value = 1; 
            else if (i < 6) expected_value = 0; 
            else if (i < 9) expected_value = 1; 
            else if (i < 13) expected_value = 0; 
            else if (i < 16) expected_value = 1; 
            else if (i < 20) expected_value = 0; 
            else expected_value = 1; // Last five pairs
            #5;
        end
        if (error == 0) begin
            $display("=========== Your Design Passed ===========");
            end
        else begin
            $display("=========== Test completed with %d/20 failures ===========", error);
        end
    end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, freq_divbyfrac_tb);
end

wire clk_div_ref;

veri_freq_divbyfrac  ref_model (
    .rst_n(rst_n),
    .clk(clk),
    .clk_div(clk_div_ref)
);

wire clk_div_dut;
assign clk_div_dut = clk_div;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_clk_div = 0;
integer wave_errortime_clk_div = 0;
wire tb_match = (clk_div_ref === clk_div_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (clk_div_ref !== clk_div_dut) begin
        if (wave_errors_clk_div == 0) wave_errortime_clk_div = $time;
        wave_errors_clk_div = wave_errors_clk_div + 1;
    end
end

final begin
    if (wave_errors_clk_div)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "clk_div", wave_errors_clk_div, wave_errortime_clk_div);
    else
        $display("Hint: Output '%s' has no mismatches.", "clk_div");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
 