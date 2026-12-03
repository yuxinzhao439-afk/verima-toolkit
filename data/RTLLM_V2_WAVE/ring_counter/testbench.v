module ring_counter_tb;

    reg clk;
    reg reset;
    wire [7:0] out;

    ring_counter dut (
        .clk(clk),
        .reset(reset),
        .out(out)
    );

    always begin
        #5 clk <= ~clk;
    end

    

    reg [3:0] i;
    reg [7:0] data [0:9];
    integer error = 0;

    initial begin
        data[0] = 8'b00000001;
        data[1] = 8'b00000010;
        data[2] = 8'b00000100;
        data[3] = 8'b00001000;
        data[4] = 8'b00010000;
        data[5] = 8'b00100000;
        data[6] = 8'b01000000;
        data[7] = 8'b10000000;
        data[8] = 8'b00000001;
        data[9] = 8'b00000010;
        clk = 0;
        reset = 1;
        i=0;
        #10 reset = 0;
    end
    // Check after the DUT's active clock edge has updated the output.
    always @(negedge clk) begin
        if (out !== data[i]) begin
            error = error + 1;
            $display("Failed at i=%d, out=%b, expected=%b", i, out, data[i]);
        end
        if (i == 9) begin
            if (error == 0)
                $display("=========== Your Design Passed ===========");
            else
                $display("=========== Test completed with %0d failures ===========", error);
            $finish;
        end
        i = i + 1;
    end

    // Guard against a stalled clock or testbench.
    initial begin
        #110 $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, ring_counter_tb);
end

wire [7:0] out_ref;

veri_ring_counter  ref_model (
    .clk(clk),
    .reset(reset),
    .out(out_ref)
);

wire [7:0] out_dut;
assign out_dut = out;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_out = 0;
integer wave_errortime_out = 0;
wire tb_match = (out_ref === out_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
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
