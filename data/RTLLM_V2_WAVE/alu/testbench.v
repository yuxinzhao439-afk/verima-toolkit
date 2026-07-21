`timescale 1ns / 1ps

module alu_tb;

    reg [31:0] a;
    reg [31:0] b;
    reg [5:0] aluc;
    wire [31:0] r;
    wire zero;
    wire carry;
    wire negative;
    wire overflow;
    wire flag;
    reg[4:0]cnt;
    
    alu dut (a,b,aluc,r,zero,carry,negative,overflow,flag);

    parameter ADD = 6'b100000;
    parameter ADDU = 6'b100001;
    parameter SUB = 6'b100010;
    parameter SUBU = 6'b100011;
    parameter AND = 6'b100100;
    parameter OR = 6'b100101;
    parameter XOR = 6'b100110;
    parameter NOR = 6'b100111;
    parameter SLT = 6'b101010;
    parameter SLTU = 6'b101011;
    parameter SLL = 6'b000000;
    parameter SRL = 6'b000010;
    parameter SRA = 6'b000011;
    parameter SLLV = 6'b000100;
    parameter SRLV = 6'b000110;
    parameter SRAV = 6'b000111;
    parameter JR = 6'b001000;
    parameter LUI = 6'b001111;

    reg[5:0]opcodes[0:31];
    reg[31:0]reference[0:31];
    reg error=0;
    integer file_open;
    initial begin

    $readmemh("data/RTLLM/alu/reference.dat",reference);

    opcodes[0]=ADD;
    opcodes[1]=ADDU;
    opcodes[2]=SUB;
    opcodes[3]=SUBU;
    opcodes[4]=AND;
    opcodes[5]=OR;
    opcodes[6]=XOR;
    opcodes[7]=NOR;
    opcodes[8]=SLT;
    opcodes[9]=SLTU;
    opcodes[10]=SLL;
    opcodes[11]=SRL;
    opcodes[12]=SRA;
    opcodes[13]=SLLV;
    opcodes[14]=SRLV;
    opcodes[15]=SRAV;
    //opcodes[16]=JR;
    opcodes[16]=LUI;
    a=32'h0000001c;
    b=32'h00000021;
    #5;

    cnt = 0;

    
    for(cnt=0;cnt<17;cnt=cnt+1)
        begin
        #5;
        aluc=opcodes[cnt];
        #5;
        error=error|(reference[cnt]!=r);
    end

	if(error==0)
	begin
		$display("===========Your Design Passed===========");
        end
	else
	begin
		$display("===========Error===========");
	end
    $finish;
    end

initial begin
    $dumpfile("wave.vcd");
    $dumpvars(0, alu_tb);
end

wire [31:0] r_ref;
wire zero_ref;
wire carry_ref;
wire negative_ref;
wire overflow_ref;
wire flag_ref;

verified_alu  ref_model (
    .a(a),
    .b(b),
    .aluc(aluc),
    .r(r_ref),
    .zero(zero_ref),
    .carry(carry_ref),
    .negative(negative_ref),
    .overflow(overflow_ref),
    .flag(flag_ref)
);

wire [31:0] r_dut;
assign r_dut = r;
wire zero_dut;
assign zero_dut = zero;
wire carry_dut;
assign carry_dut = carry;
wire negative_dut;
assign negative_dut = negative;
wire overflow_dut;
assign overflow_dut = overflow;
wire flag_dut;
assign flag_dut = flag;

integer wave_samples = 0;
integer wave_mismatches = 0;
integer wave_errortime = 0;
integer wave_errors_r = 0;
integer wave_errortime_r = 0;
integer wave_errors_zero = 0;
integer wave_errortime_zero = 0;
integer wave_errors_carry = 0;
integer wave_errortime_carry = 0;
integer wave_errors_negative = 0;
integer wave_errortime_negative = 0;
integer wave_errors_overflow = 0;
integer wave_errortime_overflow = 0;
integer wave_errors_flag = 0;
integer wave_errortime_flag = 0;
wire tb_match = (r_ref === r_dut) && (zero_ref === zero_dut) && (carry_ref === carry_dut) && (negative_ref === negative_dut) && (overflow_ref === overflow_dut) && (flag_ref === flag_dut);
wire tb_mismatch = ~tb_match;

always @(*) begin
    #1;
    wave_samples = wave_samples + 1;
    if (tb_mismatch) begin
        if (wave_mismatches == 0) wave_errortime = $time;
        wave_mismatches = wave_mismatches + 1;
    end
    if (r_ref !== r_dut) begin
        if (wave_errors_r == 0) wave_errortime_r = $time;
        wave_errors_r = wave_errors_r + 1;
    end
    if (zero_ref !== zero_dut) begin
        if (wave_errors_zero == 0) wave_errortime_zero = $time;
        wave_errors_zero = wave_errors_zero + 1;
    end
    if (carry_ref !== carry_dut) begin
        if (wave_errors_carry == 0) wave_errortime_carry = $time;
        wave_errors_carry = wave_errors_carry + 1;
    end
    if (negative_ref !== negative_dut) begin
        if (wave_errors_negative == 0) wave_errortime_negative = $time;
        wave_errors_negative = wave_errors_negative + 1;
    end
    if (overflow_ref !== overflow_dut) begin
        if (wave_errors_overflow == 0) wave_errortime_overflow = $time;
        wave_errors_overflow = wave_errors_overflow + 1;
    end
    if (flag_ref !== flag_dut) begin
        if (wave_errors_flag == 0) wave_errortime_flag = $time;
        wave_errors_flag = wave_errors_flag + 1;
    end
end

final begin
    if (wave_errors_r)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "r", wave_errors_r, wave_errortime_r);
    else
        $display("Hint: Output '%s' has no mismatches.", "r");
    if (wave_errors_zero)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "zero", wave_errors_zero, wave_errortime_zero);
    else
        $display("Hint: Output '%s' has no mismatches.", "zero");
    if (wave_errors_carry)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "carry", wave_errors_carry, wave_errortime_carry);
    else
        $display("Hint: Output '%s' has no mismatches.", "carry");
    if (wave_errors_negative)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "negative", wave_errors_negative, wave_errortime_negative);
    else
        $display("Hint: Output '%s' has no mismatches.", "negative");
    if (wave_errors_overflow)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "overflow", wave_errors_overflow, wave_errortime_overflow);
    else
        $display("Hint: Output '%s' has no mismatches.", "overflow");
    if (wave_errors_flag)
        $display("Hint: Output '%s' has %0d mismatches. First mismatch occurred at time %0d.", "flag", wave_errors_flag, wave_errortime_flag);
    else
        $display("Hint: Output '%s' has no mismatches.", "flag");
    $display("Hint: Total mismatched samples is %0d out of %0d samples", wave_mismatches, wave_samples);
    $display("Simulation finished at %0d ns", $time);
    $display("Mismatches: %0d in %0d samples", wave_mismatches, wave_samples);
end

endmodule
