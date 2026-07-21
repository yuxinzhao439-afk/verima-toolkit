module barrel_shifter_tb;
  reg [7:0] in;
  reg [2:0] ctrl;
  wire [7:0] out; 
  
barrel_shifter dut (.in(in), .ctrl(ctrl), .out(out));

integer error = 0;

initial 
    begin
        in= 8'd0;  ctrl=3'd0; //no shift
        #10 in=8'd128; ctrl= 3'd4; //shift 4 bit
        #10 error = (out==8)?error : error+1;
        #10 in=8'd128; ctrl= 3'd2; //shift 2 bit
        #10 error = (out==32)?error : error+1;
        #10 in=8'd128; ctrl= 3'd1; //shift by 1 bit
        #10 error = (out==64)?error : error+1;
        #10 in=8'd255; ctrl= 3'd7; //shift by 7bit
        #10 error = (out==1)?error : error+1;
    // end
    // initial begin
    //     $monitor("Input=%d, Control=%d, Output=%d",in,ctrl,out);
    // end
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
    $dumpvars(0, barrel_shifter_tb);
end

wire [7:0] out_ref;

veri_barrel_shifter  ref_model (
    .in(in),
    .ctrl(ctrl),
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

always @(*) begin
    #1;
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