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
SRCS_ane_fp16_to_fp32    := $(RTL_DIR)/core/fp16_to_fp32.sv
SRCS_ane_out_round       := $(RTL_DIR)/core/ane_out_round.sv
SRCS_ane_wide_accum      := $(RTL_DIR)/core/ane_wide_accum.sv
SRCS_mac_engine          := \
	$(RTL_DIR)/core/mac_engine.sv \
	$(RTL_DIR)/core/ane_fp16_unpack.sv \
	$(RTL_DIR)/core/ane_radix4_mac_tile.sv \
	$(RTL_DIR)/core/ane_fp16_multiplier.sv \
	$(RTL_DIR)/core/ane_fp16_adder.sv \
	$(RTL_DIR)/core/fp16_to_fp32.sv \
	$(RTL_DIR)/core/ane_wide_accum.sv \
	$(RTL_DIR)/core/ane_out_round.sv \
	$(RTL_DIR)/core/ane_epilogue_goc.sv
SRCS_ane_epilogue_goc    := \
	$(RTL_DIR)/core/ane_epilogue_goc.sv \
	$(RTL_DIR)/core/ane_fp16_multiplier.sv \
	$(RTL_DIR)/core/ane_fp16_adder.sv
SRCS_m2_prod             := $(RTL_DIR)/core/m2_prod.sv
SRCS_m2_to_fp16          := $(RTL_DIR)/core/m2_to_fp16.sv
SRCS_m2_accum            := $(RTL_DIR)/core/m2_accum.sv
SRCS_m2_fp16_mul_away    := $(RTL_DIR)/core/m2_fp16_mul_away.sv

# Verified, lint-clean top modules (grown file-by-file)
VERIFIED_TOPS := ane_fp16_unpack ane_fp16_multiplier ane_fp16_adder ane_radix4_mac_tile ane_fp16_to_fp32 ane_out_round ane_wide_accum ane_epilogue_goc mac_engine m2_prod m2_to_fp16 m2_fp16_mul_away

VERILOG_SOURCES ?= $(SRCS_$(TOP))
ifeq ($(strip $(VERILOG_SOURCES)),)
$(error No VERILOG_SOURCES defined for TOP=$(TOP). Add SRCS_$(TOP) to sim/Makefile)
endif

COCOTB_TOPLEVEL     = $(TOP)
COCOTB_TEST_MODULES = $(TEST)
SIM_BUILD           = sim_build/$(TOP)

# cocotb 2.x ignores WAVES for verilator; this writes dump.fst
EXTRA_ARGS += --trace-fst --trace-structs -Wall -Wno-DECLFILENAME
SIM_ARGS   += --trace

# Ensure `from oracle...` resolves
export PYTHONPATH := $(abspath $(dir $(lastword $(MAKEFILE_LIST)))/..):$(PYTHONPATH)

include $(shell cocotb-config --makefiles)/Makefile.sim

.PHONY: lint lint-top lint-all test test-mul test-add test-tile test-upcast test-round test-accum test-mac test-goc waves

lint:
	@for top in $(VERIFIED_TOPS); do \
		$(MAKE) lint-top TOP=$$top || exit 1; \
	done

lint-top:
	verilator --lint-only -Wall -Wno-DECLFILENAME --top-module $(TOP) $(SRCS_$(TOP))

lint-all:
	verilator --lint-only -Wall -Wno-DECLFILENAME $(wildcard $(RTL_DIR)/core/*.sv)

test:
	$(MAKE) TOP=ane_fp16_unpack TEST=test_brick1
	$(MAKE) TOP=ane_fp16_multiplier TEST=test_fp16_mul
	$(MAKE) TOP=ane_fp16_adder TEST=test_fp16_add
	$(MAKE) TOP=ane_radix4_mac_tile TEST=test_tile4
	$(MAKE) TOP=ane_fp16_to_fp32 TEST=test_fp16_to_fp32
	$(MAKE) TOP=ane_out_round TEST=test_out_round
	$(MAKE) TOP=ane_wide_accum TEST=test_wide_accum
	$(MAKE) TOP=mac_engine TEST=test_mac_engine

test-mul:
	$(MAKE) TOP=ane_fp16_multiplier TEST=test_fp16_mul

test-add:
	$(MAKE) TOP=ane_fp16_adder TEST=test_fp16_add

test-tile:
	$(MAKE) TOP=ane_radix4_mac_tile TEST=test_tile4

test-upcast:
	$(MAKE) TOP=ane_fp16_to_fp32 TEST=test_fp16_to_fp32

test-round:
	$(MAKE) TOP=ane_out_round TEST=test_out_round

test-accum:
	$(MAKE) TOP=ane_wide_accum TEST=test_wide_accum

test-mac:
	$(MAKE) TOP=mac_engine TEST=test_mac_engine

test-goc:
	$(MAKE) TOP=ane_epilogue_goc TEST=test_epilogue_goc

test-m2-prod:
	$(MAKE) TOP=m2_prod TEST=test_m2_prod

test-m2-conv:
	$(MAKE) TOP=m2_to_fp16 TEST=test_m2_to_fp16

test-m2-accum:
	$(MAKE) TOP=m2_accum TEST=test_m2_accum

test-m2-mac:
	$(MAKE) TOP=mac_engine TEST=test_mac_engine_m2

waves:
	gtkwave dump.fst &
