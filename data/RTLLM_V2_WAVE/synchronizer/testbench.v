`timescale 1ns/1ns

module synchronizer_tb;
    // Inputs
    reg clk_a;
    reg clk_b;
    reg arstn;
    reg brstn;
    reg [3:0] data_in;
    reg data_en;

    // Outputs
    wire [3:0] dataout;

    // Instantiate the mux module
    synchronizer dut (
        .clk_a(clk_a),
        .clk_b(clk_b),
        .arstn(arstn),
        .brstn(brstn),
        .data_in(data_in),
        .data_en(data_en),
        .dataout(dataout)
    );

    // Clock generation
    always #5 clk_a = ~clk_a;
    always #10 clk_b = ~clk_b;

    integer error=0;
    initial begin
        clk_a = 0;
        clk_b = 0;
        arstn = 0;
        brstn = 0;
        data_en = 0;
        data_in = 0;
        
        #20 arstn = 1; // Release reset
		#5 brstn = 1; 
        #50 data_in = 4; // Set data_in to 4
        #10 data_en = 1; // Enable data
        // $display(dataout);
        #100;
        error = (dataout == 4)? error : error+1;
        #10 data_en = 0; // Disable data
        #100;
        #50 data_in = 7; // Set data_in to 7
        #10 data_en = 1; // Enable data
        // $display(dataout);
        #80;
        error = (dataout == 7)? error : error+1;
        #10 data_en = 0; // Disable data
        #100;
        #50;
        #20 arstn = 0; // Assert reset
        #100;
        #20 arstn = 1; // Release reset
        #50 data_in = 9; // Set data_in to 9
        #10 data_en = 1; // Enable data
        // $display(dataout);
        #100;
        error = (dataout == 9)? error : error+1;
        #10 data_en = 0; // Disable data
        #100;

        // Display results
        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end
        else begin
        $display("===========Test completed with %d /3 failures===========", error);
        end
        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, synchronizer_tb);
end

wire [3:0] dataout_ref;

verified_synchronizer  ref_model (
    .clk_a(clk_a),
    .clk_b(clk_b),
    .arstn(arstn),
    .brstn(brstn),
    .data_in(data_in),
    .data_en(data_en),
    .dataout(dataout_ref)
);

wire [3:0] dataout_dut;
assign dataout_dut = dataout;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_dataout = 0;
integer wave_errortime_dataout = 0;
wire tb_match = (dataout_ref === dataout_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk_a) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (dataout_ref !== dataout_dut) begin
        if (wave_errors_dataout == 0) wave_errortime_dataout = $time;
        wave_errors_dataout = wave_errors_dataout + 1;
    end
end

final begin
    if (wave_errors_dataout)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "dataout", wave_errors_dataout, wave_errortime_dataout);
    else
        $display("Hint: Output '%s' has no mismatches.", "dataout");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
