SIM ?= verilator
TOPLEVEL_LANG = verilog

# Default target: Brick 1 (ane_fp16_unpack)
TOP  ?= ane_fp16_unpack
TEST ?= test_brick1

RTL_DIR := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/../rtl)

# Per-module RTL source lists
SRCS_ane_fp16_unpack     := $(RTL_DIR)/core/ane_fp16_unpack.sv
SRCS_ane_fp16_multiplier := $(RTL_DIR)/core/ane_fp16_multiplier.sv
SRCS_ane_fp16_adder      := $(RTL_DIR)/core/ane_fp16_adder.sv
SRCS_ane_radix4_mac_tile := \
	$(RTL_DIR)/core/ane_radix4_mac_tile.sv \
	$(RTL_DIR)/core/ane_fp16_multiplier.sv \
	$(RTL_DIR)/core/ane_fp16_adder.sv

# Verified, lint-clean top modules (grown file-by-file)
VERIFIED_TOPS := ane_fp16_unpack ane_fp16_multiplier ane_fp16_adder ane_radix4_mac_tile

VERILOG_SOURCES ?= $(SRCS_$(TOP))
ifeq ($(strip $(VERILOG_SOURCES)),)
$(error No VERILOG_SOURCES defined for TOP=$(TOP). Add SRCS_$(TOP) to sim/Makefile)
endif

COCOTB_TOPLEVEL     = $(TOP)
COCOTB_TEST_MODULES = $(TEST)
SIM_BUILD           = sim_build/$(TOP)

# cocotb 2.x ignores WAVES for verilator; this writes dump.fst
EXTRA_ARGS += --trace-fst --trace-structs -Wall
SIM_ARGS   += --trace

# Ensure `from oracle...` resolves
export PYTHONPATH := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..):$(PYTHONPATH)

include $(shell cocotb-config --makefiles)/Makefile.sim

.PHONY: lint lint-top lint-all test test-mul test-add test-tile waves

lint:
	@for top in $(VERIFIED_TOPS); do \
		$(MAKE) lint-top TOP=$$top || exit 1; \
	done

lint-top:
	verilator --lint-only -Wall --top-module $(TOP) $(SRCS_$(TOP))

lint-all:
	verilator --lint-only -Wall $(wildcard $(RTL_DIR)/core/*.sv)

test:
	$(MAKE) TOP=ane_fp16_unpack TEST=test_brick1
	$(MAKE) TOP=ane_fp16_multiplier TEST=test_fp16_mul
	$(MAKE) TOP=ane_fp16_adder TEST=test_fp16_add
	$(MAKE) TOP=ane_radix4_mac_tile TEST=test_tile4

test-mul:
	$(MAKE) TOP=ane_fp16_multiplier TEST=test_fp16_mul

test-add:
	$(MAKE) TOP=ane_fp16_adder TEST=test_fp16_add

test-tile:
	$(MAKE) TOP=ane_radix4_mac_tile TEST=test_tile4

waves:
	gtkwave dump.fst &
