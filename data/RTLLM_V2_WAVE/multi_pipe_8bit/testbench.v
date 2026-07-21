`timescale 1ns/1ns
`define clk_period 20
module multi_pipe_8bit_tb;
 
     reg [7:0] mul_a;
     reg [7:0] mul_b;
     reg mul_en_in;
 
     reg clk;
     reg rst_n;
 
     wire mul_en_out;
     wire [15:0] mul_out;

     reg [15:0] expected_product;
 
 multi_pipe_8bit dut (
          .clk(clk),      
          .rst_n(rst_n),       
          .mul_a(mul_a),       
          .mul_b(mul_b),
          .mul_en_in(mul_en_in),       
           
          .mul_en_out(mul_en_out),
          .mul_out(mul_out)    
);
 
 
 
initial clk = 1;
always # 10 clk = ~clk; 
integer error = 0; 
 
initial begin
     rst_n = 0;
     mul_a = 0;
     mul_b = 0;
     mul_en_in = 0;
 
     #(`clk_period*200+1);
 
     rst_n = 1;
     
     #(`clk_period*10);
 
     mul_a = 'd35;
     mul_b = 'd20;
     mul_en_in = 'd1;
     repeat (100) begin
          mul_en_in = 0;
          #(`clk_period*20);
          rst_n = 1;
          #(`clk_period*10);
          mul_a = $random;
          mul_b = $random;

          mul_en_in = 'd1;
          #(`clk_period);
          expected_product = mul_a * mul_b;
          #(`clk_period);
          error = ((mul_en_out==1) && (mul_out == expected_product)) ? error+1 : error;
          while (mul_en_out == 0) begin
                @(posedge clk); // Wait for one clock cycle
          end
          // //========it can be changed depending on your pipelining processing latency
          // #(`clk_period*4);
          // //========it can be changed depending on your pipelining processing latency
          error = (mul_out != expected_product) ? error+1 : error;
          // $display("mul_a = %d, mul_b = %d, mul_out = %d, expected = %d", mul_a, mul_b, mul_out, expected_product);
     end

     if (error == 0) begin
            $display("===========Your Design Passed===========");
     end
     else begin
     $display("===========Test completed with %d /100 failures===========", error);
     end
    
     $finish; 
   
end
 

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, multi_pipe_8bit_tb);
end

wire mul_en_out_ref;
wire [15:0] mul_out_ref;

verified_multi_pipe_8bit  ref_model (
    .clk(clk),
    .rst_n(rst_n),
    .mul_a(mul_a),
    .mul_b(mul_b),
    .mul_en_in(mul_en_in),
    .mul_en_out(mul_en_out_ref),
    .mul_out(mul_out_ref)
);

wire mul_en_out_dut;
assign mul_en_out_dut = mul_en_out;
wire [15:0] mul_out_dut;
assign mul_out_dut = mul_out;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_mul_en_out = 0;
integer wave_errortime_mul_en_out = 0;
integer wave_errors_mul_out = 0;
integer wave_errortime_mul_out = 0;
wire tb_match = (mul_en_out_ref === mul_en_out_dut) && (mul_out_ref === mul_out_dut);
wire tb_mismatch = ~tb_match;

always @(negedge clk) begin
    
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (mul_en_out_ref !== mul_en_out_dut) begin
        if (wave_errors_mul_en_out == 0) wave_errortime_mul_en_out = $time;
        wave_errors_mul_en_out = wave_errors_mul_en_out + 1;
    end
    if (mul_out_ref !== mul_out_dut) begin
        if (wave_errors_mul_out == 0) wave_errortime_mul_out = $time;
        wave_errors_mul_out = wave_errors_mul_out + 1;
    end
end

final begin
    if (wave_errors_mul_en_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "mul_en_out", wave_errors_mul_en_out, wave_errortime_mul_en_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "mul_en_out");
    if (wave_errors_mul_out)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "mul_out", wave_errors_mul_out, wave_errortime_mul_out);
    else
        $display("Hint: Output '%s' has no mismatches.", "mul_out");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule 