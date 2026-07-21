`timescale 1ns/1ns

module edge_detect_tb;
    reg clk;
    reg rst_n;
    reg a;
    wire rise;
    wire down;

    edge_detect dut (
        .clk(clk),
        .rst_n(rst_n),
        .a(a),
        .rise(rise),
        .down(down)
    );

    integer error=0;
    initial begin
        // Initialize inputs
        clk = 0;
        rst_n = 1;
        a = 0;

        // Wait for a few clock cycles to ensure the module stabilizes
        #5;

        // Test scenario 1: No edge
        a = 0;
        #10;
        a = 0;
        #10;
        // $display("rise: %b, down: %b", rise, down);
        error = (rise != 0 && down != 0) ? error+1 : error;
        // Test scenario 2: Rising edge
        a = 0;
        #10;
        a = 1;
        #10;
        a = 1;
        // $display("rise: %b, down: %b", rise, down);
        error = (rise != 1 && down != 0) ? error+1 : error;
        // Test scenario 3: Falling edge
        a = 1;
        #10;
        a = 0;
        #10;
        a = 0;
        // $display("rise: %b, down: %b", rise, down);
        error = (rise != 0 && down != 1) ? error+1 : error;
       // Test scenario 4: Reset
        rst_n = 0;
        #10;
        rst_n = 1;
        #10;
        // $display("rise: %b, down: %b", rise, down);
        error = (rise != 0 && down != 0) ? error+1 : error;
        
        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end
        else begin
        $display("===========Error===========", error);
        end

        // Finish simulation
        $finish;
    end

    always #5 clk = ~clk;
    

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, edge_detect_tb);
end

wire rise_ref;
wire down_ref;

verified_edge_detect  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .a(a),
    .rise(rise_ref),
    .down(down_ref)
);

wire rise_dut;
assign rise_dut = rise;
wire down_dut;
assign down_dut = down;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_rise = 0;
integer wave_errortime_rise = 0;
integer wave_errors_down = 0;
integer wave_errortime_down = 0;
wire tb_match = (rise_ref === rise_dut) && (down_ref === down_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (rise_ref !== rise_dut) begin
        if (wave_errors_rise == 0) wave_errortime_rise = $time;
        wave_errors_rise = wave_errors_rise + 1;
    end
    if (down_ref !== down_dut) begin
        if (wave_errors_down == 0) wave_errortime_down = $time;
        wave_errors_down = wave_errors_down + 1;
    end
end

final begin
    if (wave_errors_rise)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "rise", wave_errors_rise, wave_errortime_rise);
    else
        $display("Hint: Output '%s' has no mismatches.", "rise");
    if (wave_errors_down)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "down", wave_errors_down, wave_errortime_down);
    else
        $display("Hint: Output '%s' has no mismatches.", "down");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
