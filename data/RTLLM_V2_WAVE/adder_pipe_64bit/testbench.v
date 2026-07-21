module adder_pipe_64bit_tb;

  parameter DATA_WIDTH = 64;
  parameter STG_WIDTH = 16;

  reg CLK;
  reg RST;
  reg i_en;
  wire o_en;
  reg [DATA_WIDTH-1:0] PLUS_A;
  reg [DATA_WIDTH-1:0] PLUS_B;
  wire [DATA_WIDTH:0] SUM_OUT;
  wire [DATA_WIDTH:0] sum_out_golden;
  reg [DATA_WIDTH:0] sum_out_golden_ff1;
  reg [DATA_WIDTH:0] sum_out_golden_ff2;
  reg [DATA_WIDTH:0] sum_out_golden_ff3;
  reg [DATA_WIDTH:0] sum_out_golden_ff4;

  assign {sum_out_golden} = PLUS_A + PLUS_B;

  always #2 CLK = ~CLK;

  integer error = 0;
  initial begin
    CLK = 0;
    repeat (100) begin
      RST = 0;
      i_en = 0;
      #8 RST = 1;
      i_en = 1'b1;
      PLUS_A = $random * $random;
      PLUS_B = $random * $random;
      while(o_en==0) begin
        @(negedge CLK);
      end
        error = ((PLUS_A + PLUS_B) == SUM_OUT && o_en ==1 ) ? error : error + 1;
      @(negedge CLK);
    end

    if (error == 0) begin
      $display("=========== Your Design Passed ===========");
    end
    else begin
      $display("=========== Test completed with %d / 100 failures ===========", error);
    end

    $finish;
  end

  always @(posedge CLK, negedge RST) begin
    if (!RST) begin
      sum_out_golden_ff1 <= 'd0;
      sum_out_golden_ff2 <= 'd0;
      sum_out_golden_ff3 <= 'd0;
      sum_out_golden_ff4 <= 'd0;
    end
    else begin
      sum_out_golden_ff1 <= sum_out_golden;
      sum_out_golden_ff2 <= sum_out_golden_ff1;
      sum_out_golden_ff3 <= sum_out_golden_ff2;
      sum_out_golden_ff4 <= sum_out_golden_ff3;
    end
  end

  adder_pipe_64bit #(
    .DATA_WIDTH(DATA_WIDTH),
    .STG_WIDTH(STG_WIDTH)
  )
  dut (
    .clk (CLK),
    .rst_n (RST),
    .i_en (i_en),
    .adda (PLUS_A),
    .addb (PLUS_B),
    .result (SUM_OUT),
    .o_en (o_en)
  );


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, adder_pipe_64bit_tb);
end

wire [DATA_WIDTH:0] result_ref;
wire o_en_ref;

verified_adder_64bit #(
    .DATA_WIDTH(DATA_WIDTH),
    .STG_WIDTH(STG_WIDTH)
  ) ref_model (
    .clk(CLK),
    .rst_n(RST),
    .i_en(i_en),
    .adda(PLUS_A),
    .addb(PLUS_B),
    .result(result_ref),
    .o_en(o_en_ref)
);

wire [DATA_WIDTH:0] result_dut;
assign result_dut = SUM_OUT;
wire o_en_dut;
assign o_en_dut = o_en;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_result = 0;
integer wave_errortime_result = 0;
integer wave_errors_o_en = 0;
integer wave_errortime_o_en = 0;
wire tb_match = (result_ref === result_dut) && (o_en_ref === o_en_dut);
wire tb_mismatch = ~tb_match;

always @(negedge CLK) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (result_ref !== result_dut) begin
        if (wave_errors_result == 0) wave_errortime_result = $time;
        wave_errors_result = wave_errors_result + 1;
    end
    if (o_en_ref !== o_en_dut) begin
        if (wave_errors_o_en == 0) wave_errortime_o_en = $time;
        wave_errors_o_en = wave_errors_o_en + 1;
    end
end

final begin
    if (wave_errors_result)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "result", wave_errors_result, wave_errortime_result);
    else
        $display("Hint: Output '%s' has no mismatches.", "result");
    if (wave_errors_o_en)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "o_en", wave_errors_o_en, wave_errortime_o_en);
    else
        $display("Hint: Output '%s' has no mismatches.", "o_en");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule