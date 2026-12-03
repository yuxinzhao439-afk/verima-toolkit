module ring_counter_tb;

    reg clk;
    reg reset;
    wire [7:0] out;

    ring_counter ring_counter_inst (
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

endmodule
