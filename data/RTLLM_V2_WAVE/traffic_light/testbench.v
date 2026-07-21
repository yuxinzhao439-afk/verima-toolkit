`timescale 1ns/1ns

module traffic_light_tb;
  
  reg clk;
  reg rst_n;
  reg pass_request;
  wire [7:0] clock;
  wire red;
  wire yellow;
  wire green;
  integer i;
  // Instantiate the module
  traffic_light dut (
    .clk(clk), 
    .rst_n(rst_n),
    .pass_request(pass_request), 
    .clock(clock), 
    .red(red),
    .yellow(yellow),
    .green(green)
  );
  
  // Clock generation
  always begin
    #5 clk = ~clk;
  end

  integer error = 0;
  integer clock_cnt;
  // Test sequence
  initial begin
    clk = 0; // Initialize clock
    rst_n = 1; // De-assert reset
    pass_request = 0; // No pass request initially

    // Perform reset
    rst_n = 0;
    #10;
    rst_n = 1;
    #30;
    
    // test red
    $display("At time %t, clock = %d, red = %b, yellow = %b, green = %b", 
               $time, clock, red, yellow, green);
    error = (red==1)&&(yellow==0)&&(green==0) ?error :error+1;
    #100;
    // test green
    $display("At time %t, clock = %d, red = %b, yellow = %b, green = %b", 
               $time, clock, red, yellow, green);
    error = (red==0)&&(yellow==0)&&(green==1) ?error :error+1;
    #600;
    // test yellow
    $display("At time %t, clock = %d, red = %b, yellow = %b, green = %b", 
               $time, clock, red, yellow, green);
    error = (red==0)&&(yellow==1)&&(green==0) ?error :error+1;
    #150;
    $display("At time %t, clock = %d, red = %b, yellow = %b, green = %b", 
               $time, clock, red, yellow, green);
    clock_cnt = clock;
    // test pass_request
    #30;
    $display("At time %t, clock = %d, red = %b, yellow = %b, green = %b", 
               $time, clock, red, yellow, green);
    error = (clock!=(clock_cnt+3)) ?error :error+1;
    pass_request = 1;
    #10;
    $display("At time %t, clock = %d, red = %b, yellow = %b, green = %b", 
               $time, clock, red, yellow, green);
    error = (clock==10)&&(green==1) ?error :error+1;
    if (error == 0) begin
      $display("===========Your Design Passed===========");
    end
    else begin
    $display("===========Failed===========", error);
    end

    $finish; // End of test
  end


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, traffic_light_tb);
end

wire [7:0] clock_ref;
wire red_ref;
wire yellow_ref;
wire green_ref;

verified_traffic_light  ref_model (
    .rst_n(rst_n),
    .clk(clk),
    .pass_request(pass_request),
    .clock(clock_ref),
    .red(red_ref),
    .yellow(yellow_ref),
    .green(green_ref)
);

wire [7:0] clock_dut;
assign clock_dut = clock;
wire red_dut;
assign red_dut = red;
wire yellow_dut;
assign yellow_dut = yellow;
wire green_dut;
assign green_dut = green;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_clock = 0;
integer wave_errortime_clock = 0;
integer wave_errors_red = 0;
integer wave_errortime_red = 0;
integer wave_errors_yellow = 0;
integer wave_errortime_yellow = 0;
integer wave_errors_green = 0;
integer wave_errortime_green = 0;
wire tb_match = (clock_ref === clock_dut) && (red_ref === red_dut) && (yellow_ref === yellow_dut) && (green_ref === green_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (clock_ref !== clock_dut) begin
        if (wave_errors_clock == 0) wave_errortime_clock = $time;
        wave_errors_clock = wave_errors_clock + 1;
    end
    if (red_ref !== red_dut) begin
        if (wave_errors_red == 0) wave_errortime_red = $time;
        wave_errors_red = wave_errors_red + 1;
    end
    if (yellow_ref !== yellow_dut) begin
        if (wave_errors_yellow == 0) wave_errortime_yellow = $time;
        wave_errors_yellow = wave_errors_yellow + 1;
    end
    if (green_ref !== green_dut) begin
        if (wave_errors_green == 0) wave_errortime_green = $time;
        wave_errors_green = wave_errors_green + 1;
    end
end

final begin
    if (wave_errors_clock)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "clock", wave_errors_clock, wave_errortime_clock);
    else
        $display("Hint: Output '%s' has no mismatches.", "clock");
    if (wave_errors_red)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "red", wave_errors_red, wave_errortime_red);
    else
        $display("Hint: Output '%s' has no mismatches.", "red");
    if (wave_errors_yellow)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "yellow", wave_errors_yellow, wave_errortime_yellow);
    else
        $display("Hint: Output '%s' has no mismatches.", "yellow");
    if (wave_errors_green)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "green", wave_errors_green, wave_errortime_green);
    else
        $display("Hint: Output '%s' has no mismatches.", "green");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
