`timescale 1ns/1ns

module JC_counter_tb;

    // Parameters
    parameter CLK_PERIOD = 10; // Clock period in simulation time units
    
    // Inputs
    reg clk;
    reg rst_n;
    
    // Outputs
    wire [63:0] Q;

    // Instantiate the module
    JC_counter dut (
        .clk(clk),
        .rst_n(rst_n),
        .Q(Q)
    );
    
    // Clock generation
    always #((CLK_PERIOD)/2) clk = ~clk;
    
    integer error=0;
    // Initial block for stimulus generation
    initial begin
        // Initialize inputs
        clk = 0;
        rst_n = 1;
        
        // Wait for a few clock cycles
        #((CLK_PERIOD) * 2);
        
        // Release reset
        rst_n = 0;
        #((CLK_PERIOD) * 2);
        rst_n = 1;
        
        // Simulate for a number of clock cycles
        #((CLK_PERIOD) * 20);
        error = (Q ==64'b 1111111111111111111100000000000000000000000000000000000000000000)? error : error+1;
        #((CLK_PERIOD) * 44);
        error = (Q ==64'b 1111111111111111111111111111111111111111111111111111111111111111)? error : error+1;
        #((CLK_PERIOD) * 1);
        error = (Q ==64'b 0111111111111111111111111111111111111111111111111111111111111111)? error : error+1;
        #((CLK_PERIOD) * 62);
        error = (Q ==64'b 0000000000000000000000000000000000000000000000000000000000000001)? error : error+1;

        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end
        else begin
        $display("===========Error===========");
        end
        // $display("Q = %b", Q); 
        
        // Finish simulation
        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, JC_counter_tb);
end

wire [63:0] Q_ref;

verified_JC_counter  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .Q(Q_ref)
);

wire [63:0] Q_dut;
assign Q_dut = Q;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_Q = 0;
integer wave_errortime_Q = 0;
wire tb_match = (Q_ref === Q_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (Q_ref !== Q_dut) begin
        if (wave_errors_Q == 0) wave_errortime_Q = $time;
        wave_errors_Q = wave_errors_Q + 1;
    end
end

final begin
    if (wave_errors_Q)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Q", wave_errors_Q, wave_errortime_Q);
    else
        $display("Hint: Output '%s' has no mismatches.", "Q");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule

