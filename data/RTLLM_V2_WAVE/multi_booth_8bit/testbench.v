`timescale 1ns/1ns
`define width 8
`define TESTFILE "test_data.dat"

module multi_booth_8bit_tb;
    reg signed [`width-1:0] a, b;
    reg             clk, reset;

    wire signed [2*`width-1:0] p;
    wire           rdy;

    integer total, err;
    integer i, s, fp, numtests;

    wire signed [2*`width-1:0] ans = a*b;

    multi_booth_8bit dut ( .clk(clk),
        .reset(reset),
        .a(a),
        .b(b),
        .p(p),
        .rdy(rdy));

    // Set up 10ns clock
    always #5 clk = ~clk;

    task apply_and_check;
        input [`width-1:0] ain;
        input [`width-1:0] bin;
        begin
            // Set the inputs
            a = ain;
            b = bin;
            // Reset the DUT for one clock cycle
            reset = 1;
            @(posedge clk);
            // Remove reset 
            #1 reset = 0;

            while (rdy == 0) begin
                @(posedge clk); // Wait for one clock cycle
            end
            if (p == ans) begin
                // $display($time, " Passed %d * %d = %d", a, b, p);
            end else begin
                // $display($time, " Fail %d * %d: %d instead of %d", a, b, p, ans);
                err = err + 1;
            end
            total = total + 1;
        end
    endtask // apply_and_check

    initial begin
        clk = 1;
        total = 0;
        err = 0;

        // Get all inputs from file: 1st line has number of inputs
        fp = $fopen(`TESTFILE, "r");
        s = $fscanf(fp, "%d\n", numtests);
        // Sequences of values pumped through DUT 
        for (i=0; i<numtests; i=i+1) begin
            s = $fscanf(fp, "%d %d\n", a, b);
            apply_and_check(a, b);
        end
        if (err > 0) begin
            $display("=========== Failed ===========");
        end else begin
            $display("===========Your Design Passed===========");
        end
        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, multi_booth_8bit_tb);
end

wire [2*`width-1:0] p_ref;
wire rdy_ref;

verified_multi_booth_8bit  ref_model (
    .p(p_ref),
    .rdy(rdy_ref),
    .clk(clk),
    .reset(reset),
    .a(a),
    .b(b)
);

wire [2*`width-1:0] p_dut;
assign p_dut = p;
wire rdy_dut;
assign rdy_dut = rdy;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_p = 0;
integer wave_errortime_p = 0;
integer wave_errors_rdy = 0;
integer wave_errortime_rdy = 0;
wire tb_match = (p_ref === p_dut) && (rdy_ref === rdy_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (p_ref !== p_dut) begin
        if (wave_errors_p == 0) wave_errortime_p = $time;
        wave_errors_p = wave_errors_p + 1;
    end
    if (rdy_ref !== rdy_dut) begin
        if (wave_errors_rdy == 0) wave_errortime_rdy = $time;
        wave_errors_rdy = wave_errors_rdy + 1;
    end
end

final begin
    if (wave_errors_p)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "p", wave_errors_p, wave_errortime_p);
    else
        $display("Hint: Output '%s' has no mismatches.", "p");
    if (wave_errors_rdy)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "rdy", wave_errors_rdy, wave_errortime_rdy);
    else
        $display("Hint: Output '%s' has no mismatches.", "rdy");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule