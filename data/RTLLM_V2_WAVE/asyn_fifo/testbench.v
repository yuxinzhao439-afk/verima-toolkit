`timescale 1ns/1ns

module asyn_fifo_tb;

  reg wclk, rclk, wrstn, rrstn, winc, rinc;
  reg [7:0] wdata;
  wire wfull, rempty;
  wire [7:0] rdata;
  
  asyn_fifo #(.WIDTH(8), .DEPTH(16)) dut (
    .wclk(wclk),
    .rclk(rclk),
    .wrstn(wrstn),
    .rrstn(rrstn),
    .winc(winc),
    .rinc(rinc),
    .wdata(wdata),
    .wfull(wfull),
    .rempty(rempty),
    .rdata(rdata)
  );
  
  always #5 wclk = ~wclk;
  always #10 rclk = ~rclk;
  
  initial begin
    wclk = 0;
    rclk = 0;
    wrstn = 0;
    rrstn = 0;
    winc = 0;
    rinc = 0;
    wdata = 0;

    #20 wrstn = 1;
    #20 rrstn = 1;

    for (int i = 0; i < 16; i = i + 1) begin
      #10;
      winc = 1;
      wdata = i;
    end

    rinc = 1;
    #130;
    rinc = 1;
    if(rdata==15)begin
                $display("===========Your Design Passed===========");
    end
    else begin
                $display("===========Error===========");
    end


    #10 $finish;
  end
  

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, asyn_fifo_tb);
end

wire wfull_ref;
wire rempty_ref;
wire [7:0] rdata_ref;

verified_asyn_fifo #(.WIDTH(8), .DEPTH(16)) ref_model (
    .wclk(wclk),
    .rclk(rclk),
    .wrstn(wrstn),
    .rrstn(rrstn),
    .winc(winc),
    .rinc(rinc),
    .wdata(wdata),
    .wfull(wfull_ref),
    .rempty(rempty_ref),
    .rdata(rdata_ref)
);

wire wfull_dut;
assign wfull_dut = wfull;
wire rempty_dut;
assign rempty_dut = rempty;
wire [7:0] rdata_dut;
assign rdata_dut = rdata;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_wfull = 0;
integer wave_errortime_wfull = 0;
integer wave_errors_rempty = 0;
integer wave_errortime_rempty = 0;
integer wave_errors_rdata = 0;
integer wave_errortime_rdata = 0;
wire tb_match = (wfull_ref === wfull_dut) && (rempty_ref === rempty_dut) && (rdata_ref === rdata_dut);
wire tb_mismatch = ~tb_match;

always @(negedge wclk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (wfull_ref !== wfull_dut) begin
        if (wave_errors_wfull == 0) wave_errortime_wfull = $time;
        wave_errors_wfull = wave_errors_wfull + 1;
    end
    if (rempty_ref !== rempty_dut) begin
        if (wave_errors_rempty == 0) wave_errortime_rempty = $time;
        wave_errors_rempty = wave_errors_rempty + 1;
    end
    if (rdata_ref !== rdata_dut) begin
        if (wave_errors_rdata == 0) wave_errortime_rdata = $time;
        wave_errors_rdata = wave_errors_rdata + 1;
    end
end

final begin
    if (wave_errors_wfull)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "wfull", wave_errors_wfull, wave_errortime_wfull);
    else
        $display("Hint: Output '%s' has no mismatches.", "wfull");
    if (wave_errors_rempty)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "rempty", wave_errors_rempty, wave_errortime_rempty);
    else
        $display("Hint: Output '%s' has no mismatches.", "rempty");
    if (wave_errors_rdata)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "rdata", wave_errors_rdata, wave_errortime_rdata);
    else
        $display("Hint: Output '%s' has no mismatches.", "rdata");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule