SIM ?= verilator
TOPLEVEL_LANG = verilog

# Default target: Brick 1 (ane_fp16_unpack)
TOP  ?= ane_fp16_unpack
TEST ?= test_brick1

RTL_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../rtl)

# Per-module RTL source lists
SRCS_ane_fp16_unpack := $(RTL_DIR)/core/ane_fp16_unpack.sv

# Verified, lint-clean RTL modules (grown file-by-file across phases)
VERIFIED_SRCS := \
	$(RTL_DIR)/core/ane_fp16_unpack.sv

VERILOG_SOURCES ?= $(SRCS_$(TOP))
ifeq ($(strip $(VERILOG_SOURCES)),)
$(error No VERILOG_SOURCES defined for TOP=$(TOP). Add SRCS_$(TOP) to sim/Makefile)
endif

COCOTB_TOPLEVEL     = $(TOP)
COCOTB_TEST_MODULES = $(TEST)

# cocotb 2.x ignores WAVES for verilator; this writes dump.fst
EXTRA_ARGS += --trace-fst --trace-structs -Wall
SIM_ARGS   += --trace

# Ensure `from oracle...` resolves
export PYTHONPATH := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..):$(PYTHONPATH)

include $(shell cocotb-config --makefiles)/Makefile.sim

.PHONY: lint lint-all test waves

lint:
	verilator --lint-only -Wall $(VERIFIED_SRCS)

lint-all:
	verilator --lint-only -Wall $(wildcard $(RTL_DIR)/core/*.sv)

test:
	$(MAKE) TOP=ane_fp16_unpack TEST=test_brick1

waves:
	gtkwave dump.fst &
