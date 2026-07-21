`timescale 1ns/1ps

module adder_16bit_tb;

    reg [15:0] a;
    reg [15:0] b;
    reg Cin;

    wire [15:0] y;
    wire Co;

    wire [16:0] tb_sum;
    wire tb_co;

    assign tb_sum = a + b;
    assign tb_co = tb_sum[16];

    integer i;
    integer error = 0;

    initial begin
        for (i = 0; i < 100; i = i + 1) begin
            a = {$random};
            b = {$random};
            Cin = 0;

            #10;
            error = (y !== tb_sum[15:0] || Co !== tb_co) ? error + 1 : error;
        end

        if (error == 0) begin
            $display("===========Your Design Passed===========");
        end
        else begin
            $display("===========Test completed with %d / 100 failures===========", error);
        end
    end

    adder_16bit dut (
        .a(a),
        .b(b),
        .Cin(Cin),

        .y(y),
        .Co(Co)
    );


initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, adder_16bit_tb);
end

wire [15:0] y_ref;
wire Co_ref;

verified_adder_16bit  ref_model (
    .a(a),
    .b(b),
    .Cin(Cin),
    .y(y_ref),
    .Co(Co_ref)
);

wire [15:0] y_dut;
assign y_dut = y;
wire Co_dut;
assign Co_dut = Co;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_y = 0;
integer wave_errortime_y = 0;
integer wave_errors_Co = 0;
integer wave_errortime_Co = 0;
wire tb_match = (y_ref === y_dut) && (Co_ref === Co_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (y_ref !== y_dut) begin
        if (wave_errors_y == 0) wave_errortime_y = $time;
        wave_errors_y = wave_errors_y + 1;
    end
    if (Co_ref !== Co_dut) begin
        if (wave_errors_Co == 0) wave_errortime_Co = $time;
        wave_errors_Co = wave_errors_Co + 1;
    end
end

final begin
    if (wave_errors_y)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "y", wave_errors_y, wave_errortime_y);
    else
        $display("Hint: Output '%s' has no mismatches.", "y");
    if (wave_errors_Co)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "Co", wave_errors_Co, wave_errortime_Co);
    else
        $display("Hint: Output '%s' has no mismatches.", "Co");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule