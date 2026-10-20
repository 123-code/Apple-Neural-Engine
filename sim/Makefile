SIM ?= verilator
TOPLEVEL_LANG = verilog

VERILOG_SOURCES = $(PWD)/../rtl/core/ane_fp16_unpack.sv
COCOTB_TOPLEVEL = ane_fp16_unpack
COCOTB_TEST_MODULES = test_brick1

# so `from oracle...` resolves
export PYTHONPATH := $(PWD)/..:$(PYTHONPATH)

include $(shell cocotb-config --makefiles)/Makefile.sim
