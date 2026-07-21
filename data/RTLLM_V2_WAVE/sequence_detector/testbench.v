`timescale 1ns / 1ps

module sequence_detector_tb;

    reg clk, rst_n, data_in;
    wire sequence_detected;

    sequence_detector dut (
        .clk(clk),
        .rst_n(rst_n),
        .data_in(data_in),
        .sequence_detected(sequence_detected)
    );
    integer error = 0;  
    // Clock generation
    always #5 clk = ~clk;

    initial begin
        // Initialize signals
        clk = 0;
        rst_n = 0;
        data_in = 1;
        #2 rst_n = 1;


        // Sending 1001
        #6 data_in = 1;
        #10 data_in = 1;
        #10 data_in = 0;
        #10 data_in = 0;
        #10 data_in = 1;
        #10;data_in = 1; 
        if (!sequence_detected)
            error = error+1;
        #10;data_in = 1;
        #10 data_in = 0;
        if (sequence_detected)
            error = error+1;
        #10 data_in = 0;
        #10 data_in = 1;
        #10;
        if (!sequence_detected)
            error = error+1;
    if (error == 0) begin
      $display("=========== Your Design Passed ===========");
    end
    else begin
      $display("=========== Test completed with %d /100 failures ===========", error);
    end           
        $finish;
    end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, sequence_detector_tb);
end

wire sequence_detected_ref;

veri_sequence_detector  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .data_in(data_in),
    .sequence_detected(sequence_detected_ref)
);

wire sequence_detected_dut;
assign sequence_detected_dut = sequence_detected;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_sequence_detected = 0;
integer wave_errortime_sequence_detected = 0;
wire tb_match = (sequence_detected_ref === sequence_detected_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (sequence_detected_ref !== sequence_detected_dut) begin
        if (wave_errors_sequence_detected == 0) wave_errortime_sequence_detected = $time;
        wave_errors_sequence_detected = wave_errors_sequence_detected + 1;
    end
end

final begin
    if (wave_errors_sequence_detected)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "sequence_detected", wave_errors_sequence_detected, wave_errortime_sequence_detected);
    else
        $display("Hint: Output '%s' has no mismatches.", "sequence_detected");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule