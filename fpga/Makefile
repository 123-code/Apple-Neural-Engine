# Tang Nano 20K bitstream for mac_engine + UART harness (fpga/top.sv), open-source flow:
#   sv2v -> yosys synth_gowin -> nextpnr-himbaechel -> gowin_pack -> openFPGALoader
#   make            build impl/ane.fs
#   make flash      load into SRAM (volatile)
#   make C=27       UART clocks per bit at 27 MHz: 18 = 1.5 Mbaud (default), 27 = 1 Mbaud
#                   (3 Mbaud, C=9, works too but the BL616 bridge limits throughput anyway)
OSS ?= $(HOME)/oss-cad-suite
C   ?= 18
B   := impl
SRC := top.sv $(wildcard ../rtl/core/*.sv)

$(B)/ane.fs: $(B)/pnr.json
	$(OSS)/bin/gowin_pack -d GW2A-18C -o $@ $<

$(B)/pnr.json: $(B)/syn.json tangnano20k.cst
	$(OSS)/bin/nextpnr-himbaechel --json $< --write $@ --device GW2AR-LV18QN88C8/I7 \
		--vopt family=GW2A-18C --vopt cst=tangnano20k.cst --freq 27 2>&1 | tee $(B)/pnr.log; \
		exit $${PIPESTATUS[0]}

$(B)/C.$(C):
	mkdir -p $(B); rm -f $(B)/C.*; touch $@

$(B)/syn.json: $(SRC) Makefile $(B)/C.$(C)
	sv2v $(SRC) -w $(B)/ane.v
	$(OSS)/bin/yosys -q -l $(B)/syn.log -p "read_verilog $(B)/ane.v; chparam -set C $(C) top; synth_gowin -top top -json $@"

flash: $(B)/ane.fs
	openFPGALoader -b tangnano20k $<

soc:
	env DYLD_FRAMEWORK_PATH=/Applications/GowinIDE.app/Contents/Resources/Gowin_EDA/IDE/lib \
		DYLD_LIBRARY_PATH=/Applications/GowinIDE.app/Contents/Resources/Gowin_EDA/IDE/lib \
		/Applications/GowinIDE.app/Contents/Resources/Gowin_EDA/IDE/bin/gw_sh synth.tcl

flash-soc: $(B)/pnr/ane_tang_nano_20k.fs
	openFPGALoader -b tangnano20k $<

lint:
	verilator --lint-only -Wall -Wno-DECLFILENAME --top-module top $(SRC)

clean:
	rm -rf $(B)

.PHONY: flash lint clean
SHELL := /bin/bash
