`timescale 1ns / 1ps

module multi_8bit_tb;

  reg [7:0] A;          // Input A (8 bits)
  reg [7:0] B;          // Input B (8 bits)
  wire [15:0] product;  // Product result (16 bits)
  integer i;            // Loop variable
  integer error = 0;    // Error count for failed tests

  multi_8bit dut (
    .A(A),
    .B(B),
    .product(product)
  );

  // Test cases
  initial begin

    for (i = 0; i < 100; i = i + 1) begin
      // Generate random 8-bit inputs
      A = $random;
      B = $random;

      // Wait for the operation to complete
      #10;

    //   $display("A = %d, B = %d, Expected Product = %d", A, B, A * B);

      // Check the result of the multiplication
      if (product !== A * B) begin
        error = error + 1;
        $display("Test failed: A = %d, B = %d, Expected Product = %d, Got = %d", A, B, A * B, product);
      end
    end

    // Final test result summary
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
    $dumpvars(0, multi_8bit_tb);
end

wire [15:0] product_ref;

veri_multi_8bit  ref_model (
    .A(A),
    .B(B),
    .product(product_ref)
);

wire [15:0] product_dut;
assign product_dut = product;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_product = 0;
integer wave_errortime_product = 0;
wire tb_match = (product_ref === product_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (product_ref !== product_dut) begin
        if (wave_errors_product == 0) wave_errortime_product = $time;
        wave_errors_product = wave_errors_product + 1;
    end
end

final begin
    if (wave_errors_product)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "product", wave_errors_product, wave_errortime_product);
    else
        $display("Hint: Output '%s' has no mismatches.", "product");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule