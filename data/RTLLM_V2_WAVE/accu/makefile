.PHONY: sim clean

TEST_DESIGN = accu

sim:
	iverilog -Wall -Winfloop -Wno-timescale -g2012 -s $(TEST_DESIGN)_tb -o test_$(TEST_DESIGN).vvp $(TEST_DESIGN).v verified_$(TEST_DESIGN).v testbench.v
	vvp test_$(TEST_DESIGN).vvp

clean:
	rm -rf *.vvp *.vcd
