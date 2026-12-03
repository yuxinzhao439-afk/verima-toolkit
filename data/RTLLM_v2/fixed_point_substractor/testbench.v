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
    fixed_point_subtractor #(.Q(Q), .N(N)) uut (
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

endmodule
