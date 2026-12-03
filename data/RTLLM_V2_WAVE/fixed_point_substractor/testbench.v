`timescale 1ns / 1ps

module fixed_point_substractor_tb;

    // Parameters
    parameter Q = 15;
    parameter N = 32;

    // Inputs
    reg [N-1:0] a;
    reg [N-1:0] b;

    // Output
    wire [N-1:0] c;
    integer error = 0;
    reg [N-1:0] expected_result;

    // Instantiate the fixed point subtractor module
    fixed_point_subtractor #(.Q(Q), .N(N)) dut (
        .a(a),
        .b(b),
        .c(c)
    );

    // Initial values for inputs
    initial begin


        for (integer i = 0; i < 100; i = i + 1) begin
            // Generate random N-bit inputs
            a = $urandom;
            b = $urandom;

            // Delay for the operation to complete
            #10;

            // Calculate expected results
            if (a[N-1] == b[N-1]) begin
                expected_result[N-2:0] = a[N-2:0] - b[N-2:0];
                expected_result[N-1] = a[N-1];
            end
            else if (a[N-1] == 0) begin
                expected_result[N-2:0] = a[N-2:0] + b[N-2:0];
                if (a[N-2:0] > b[N-2:0])
                    expected_result[N-1] = 0;
                else
                    expected_result[N-1] = (expected_result[N-2:0] == 0) ? 0 : 1;
            end
            else begin
                expected_result[N-2:0] = a[N-2:0] + b[N-2:0];
                if (a[N-2:0] > b[N-2:0])
                    expected_result[N-1] = (expected_result[N-2:0] == 0) ? 0 : 1;
                else
                    expected_result[N-1] = 0;
            end

            if (c !== expected_result) begin
                error = error + 1;
                $display("Test failed: a = %b, b = %b, c = %b, expected_result = %b", a, b, c, expected_result);
            end
        end

        // Final test result summary
        if (error == 0) begin
            $display("=========== Your Design Passed ===========");
        end
        else begin
            $display("=========== Test completed with %d /100 failures ===========", error);
        end

        // End simulation
        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, fixed_point_substractor_tb);
end

wire [N-1:0] c_ref;

veri_fixed_point_subtractor #(.Q(Q), .N(N)) ref_model (
    .a(a),
    .b(b),
    .c(c_ref)
);

wire [N-1:0] c_dut;
assign c_dut = c;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_c = 0;
integer wave_errortime_c = 0;
wire tb_match = (c_ref === c_dut);
wire tb_mismatch = ~tb_match;

always @(a or b) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (c_ref !== c_dut) begin
        if (wave_errors_c == 0) wave_errortime_c = $time;
        wave_errors_c = wave_errors_c + 1;
    end
end

final begin
    if (wave_errors_c)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "c", wave_errors_c, wave_errortime_c);
    else
        $display("Hint: Output '%s' has no mismatches.", "c");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
