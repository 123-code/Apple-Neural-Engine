SIM ?= verilator
TOPLEVEL_LANG = verilog

VERILOG_SOURCES = $(PWD)/../rtl/core/ane_fp16_unpack.sv
COCOTB_TOPLEVEL = ane_fp16_unpack
COCOTB_TEST_MODULES = test_brick1

# cocotb 2.x ignores WAVES for verilator; this writes dump.fst
EXTRA_ARGS += --trace-fst --trace-structs
SIM_ARGS += --trace

# so `from oracle...` resolves
export PYTHONPATH := $(PWD)/..:$(PYTHONPATH)

include $(shell cocotb-config --makefiles)/Makefile.sim

waves:
	gtkwave dump.fst &
