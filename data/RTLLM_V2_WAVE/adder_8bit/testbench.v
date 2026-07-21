`timescale 1ns / 1ps

module adder_8bit_tb;
  
  reg [7:0] a;
  reg [7:0] b;
  reg cin;
  wire [7:0] sum;
  wire cout;
  
  integer i; // Declare the loop variable here
  integer fail_count;
  integer error = 0;
  
  // Instantiate the module
  adder_8bit dut (
    .a(a), 
    .b(b), 
    .cin(cin), 
    .sum(sum), 
    .cout(cout)
  );
  
  // Randomize inputs and check output
  initial begin
    for (i = 0; i < 100; i = i + 1) begin
        a = $random & 8'hff;
        b = $random & 8'hff;
        cin = $random & 1'b1;
        #10;
        error = (sum !== a + b + cin) ? error+1 : error; 
    end
    if (error == 0) begin
      $display("===========Your Design Passed===========");
    end
    else begin
      $display("===========Test completed with %d /100 failures===========", error);
    end

  end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, adder_8bit_tb);
end

wire [7:0] sum_ref;
wire cout_ref;

verified_adder_8bit  ref_model (
    .a(a),
    .b(b),
    .cin(cin),
    .sum(sum_ref),
    .cout(cout_ref)
);

wire [7:0] sum_dut;
assign sum_dut = sum;
wire cout_dut;
assign cout_dut = cout;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_sum = 0;
integer wave_errortime_sum = 0;
integer wave_errors_cout = 0;
integer wave_errortime_cout = 0;
wire tb_match = (sum_ref === sum_dut) && (cout_ref === cout_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (sum_ref !== sum_dut) begin
        if (wave_errors_sum == 0) wave_errortime_sum = $time;
        wave_errors_sum = wave_errors_sum + 1;
    end
    if (cout_ref !== cout_dut) begin
        if (wave_errors_cout == 0) wave_errortime_cout = $time;
        wave_errors_cout = wave_errors_cout + 1;
    end
end

final begin
    if (wave_errors_sum)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "sum", wave_errors_sum, wave_errortime_sum);
    else
        $display("Hint: Output '%s' has no mismatches.", "sum");
    if (wave_errors_cout)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "cout", wave_errors_cout, wave_errortime_cout);
    else
        $display("Hint: Output '%s' has no mismatches.", "cout");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule