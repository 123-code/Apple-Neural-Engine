set_device -name GW2AR-18C GW2AR-LV18QN88C8/I7

add_file -type verilog ../rtl/core/ane_fp16_unpack.sv
add_file -type verilog ../rtl/core/ane_fp16_multiplier.sv
add_file -type verilog ../rtl/core/ane_fp16_adder.sv
add_file -type verilog ../rtl/core/ane_radix4_mac_tile.sv
add_file -type verilog ../rtl/core/fp16_to_fp32.sv
add_file -type verilog ../rtl/core/ane_wide_accum.sv
add_file -type verilog ../rtl/core/ane_out_round.sv
add_file -type verilog ../rtl/core/ane_epilogue_goc.sv
add_file -type verilog ../rtl/core/mac_engine.sv

add_file -type verilog ../rtl/soc/picorv32.v
add_file -type verilog ../rtl/soc/ane_prog_mem.sv
add_file -type verilog ../rtl/soc/ane_uart_tx.sv
add_file -type verilog ../rtl/soc/ane_feeder.sv
add_file -type verilog ../rtl/soc/ane_soc.sv
add_file -type verilog tang_nano_20k_top.sv

add_file -type cst tang_nano_20k.cst
add_file -type sdc tang_nano_20k.sdc

set_option -synthesis_tool gowinsynthesis
set_option -top_module tang_nano_20k_top
set_option -verilog_std sysv2017
set_option -use_sspi_as_gpio 1
set_option -use_mspi_as_gpio 1
set_option -output_base_name ane_tang_nano_20k

run all
