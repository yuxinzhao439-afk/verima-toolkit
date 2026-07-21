module ROM_tb;

    reg [7:0] addr_tb;          // Address input for the ROM
    wire [15:0] dout_tb;        // Data output from the ROM

    ROM dut (
        .addr(addr_tb),
        .dout(dout_tb)
    );

    integer error;

    initial begin
        // Initialize simulation
        $display("Starting ROM Testbench...");
        error = 0;

        // Test reading data from different memory locations
        addr_tb = 8'h00;  // Read from address 0
        #10;
        if (dout_tb !== 16'hA0A0) begin
            $display("Error: Data read from address 0 is incorrect");
            error = error + 1;
        end

        addr_tb = 8'h01;  // Read from address 1
        #10;
        if (dout_tb !== 16'hB1B1) begin
            $display("Error: Data read from address 1 is incorrect");
            error = error + 1;
        end

        addr_tb = 8'h02;  // Read from address 2
        #10;
        if (dout_tb !== 16'hC2C2) begin
            $display("Error: Data read from address 2 is incorrect");
            error = error + 1;
        end

        addr_tb = 8'h03;  // Read from address 3
        #10;
        if (dout_tb !== 16'hD3D3) begin
            $display("Error: Data read from address 3 is incorrect");
            error = error + 1;
        end

        // Add more test cases here if needed

        // Check for errors
        if (error == 0) begin
            $display("=========== Your Design Passed ===========");
        end else begin
            $display("Test completed with %d errors.", error);
        end

        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, ROM_tb);
end

wire [15:0] dout_ref;

veri_ROM  ref_model (
    .addr(addr_tb),
    .dout(dout_ref)
);

wire [15:0] dout_dut;
assign dout_dut = dout_tb;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_dout = 0;
integer wave_errortime_dout = 0;
wire tb_match = (dout_ref === dout_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (dout_ref !== dout_dut) begin
        if (wave_errors_dout == 0) wave_errortime_dout = $time;
        wave_errors_dout = wave_errors_dout + 1;
    end
end

final begin
    if (wave_errors_dout)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "dout", wave_errors_dout, wave_errortime_dout);
    else
        $display("Hint: Output '%s' has no mismatches.", "dout");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule