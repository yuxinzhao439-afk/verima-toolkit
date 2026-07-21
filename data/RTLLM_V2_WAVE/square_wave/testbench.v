module square_wave_tb;

    reg clk_tb = 0;        
    reg [8:0] freq_tb = 8'b0000100; 
    wire wave_out_tb;       
    integer ones_count = 0;  // Counter for consecutive ones
    integer error = 0;       // Error flag

    square_wave dut (
        .clk(clk_tb),
        .freq(freq_tb),
        .wave_out(wave_out_tb)
    );

    initial begin
        // Monitor output
        // $monitor("Time: %0t | Clock: %b | Frequency: %d | Square Wave Output: %b | Error: %d", $time, clk_tb, freq_tb, wave_out_tb, error);

        // Simulate for a certain time
        repeat (200) begin
            if (wave_out_tb == 1) begin
                ones_count = ones_count + 1;
                if (ones_count > 8) begin
                    $display("Error: More than 8 consecutive ones detected at time %0t", $time);
                    error = 1;  // Set error flag
                    $finish;    // Stop the simulation
                end
            end else begin
                ones_count = 0;
            end
            #5; // Time delay between clock cycles
        end
        if (error == 0) begin
            $display("=========== Your Design Passed ===========");
        end
        $finish;  // Finish the simulation
    end

    always #5 clk_tb = ~clk_tb;


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, square_wave_tb);
end

wire wave_out_ref;

veri_square_wave  ref_model (
    .clk(clk_tb),
    .freq(freq_tb),
    .wave_out(wave_out_ref)
);

wire wave_out_dut;
assign wave_out_dut = wave_out_tb;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_wave_out = 0;
integer wave_errortime_wave_out = 0;
wire tb_match = (wave_out_ref === wave_out_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk_tb) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (wave_out_ref !== wave_out_dut) begin
        if (wave_errors_wave_out == 0) wave_errortime_wave_out = $time;
        wave_errors_wave_out = wave_errors_wave_out + 1;
    end
end

final begin
    if (wave_errors_wave_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "wave_out", wave_errors_wave_out, wave_errortime_wave_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "wave_out");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule