module up_down_counter_tb;

    reg clk;
    reg reset;
    reg up_down;
    wire [15:0] count;

    // Instantiate the up_down_counter module
    up_down_counter dut (
        .clk(clk),
        .reset(reset),
        .up_down(up_down),
        .count(count)
    );

    integer error = 0;
    always begin
        #5 clk <= ~clk;
    end

    // Initial 
    initial begin
        clk = 0;
        reset = 1;
        up_down = 1; 
        #10 reset = 0;
    end

    // Monitor for displaying count
    // always @(posedge clk) begin
    //     $display("Count = %d", count);
    // end

    // Test counting up
    initial begin
        #20 up_down = 1;
        #100 up_down = 0; // Switch to counting down
        // $display("Count = %d", count);
        error = (count==11)?error : error+1;
        #200 up_down = 1; // Switch back to counting up
        // $display("Count = %d", count);
        error = (count==65527)?error : error+1;
        #300 ;
        // $display("Count = %d", count);
        error = (count==21)?error : error+1;
        if (error == 0) begin
        $display("=========== Your Design Passed ===========");
        end
        else begin
        $display("=========== Test completed with %d failures ===========", error);
        end

        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, up_down_counter_tb);
end

wire [15:0] count_ref;

veri_up_down_counter  ref_model (
    .clk(clk),
    .reset(reset),
    .up_down(up_down),
    .count(count_ref)
);

wire [15:0] count_dut;
assign count_dut = count;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_count = 0;
integer wave_errortime_count = 0;
wire tb_match = (count_ref === count_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (count_ref !== count_dut) begin
        if (wave_errors_count == 0) wave_errortime_count = $time;
        wave_errors_count = wave_errors_count + 1;
    end
end

final begin
    if (wave_errors_count)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "count", wave_errors_count, wave_errortime_count);
    else
        $display("Hint: Output '%s' has no mismatches.", "count");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
