GOWIN_LIB := /Applications/GowinIDE.app/Contents/Resources/Gowin_EDA/IDE/lib
GW_SH     := /Applications/GowinIDE.app/Contents/Resources/Gowin_EDA/IDE/bin/gw_sh
LOADER    := /Users/joseignacio/oss-cad-suite/bin/openFPGALoader
BITSTREAM := impl/pnr/ane_tang_nano_20k.fs

.PHONY: all synth flash flash-sram clean

all: synth

synth:
	env DYLD_FRAMEWORK_PATH=$(GOWIN_LIB) DYLD_LIBRARY_PATH=$(GOWIN_LIB) $(GW_SH) synth.tcl

flash-sram: $(BITSTREAM)
	$(LOADER) -b tangnano20k $(BITSTREAM)

flash: $(BITSTREAM)
	$(LOADER) -b tangnano20k -f $(BITSTREAM)

clean:
	rm -rf impl
