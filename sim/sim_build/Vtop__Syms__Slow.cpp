// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Symbol table implementation internals

#include "Vtop__pch.h"

Vtop__Syms::Vtop__Syms(VerilatedContext* contextp, const char* namep, Vtop* modelp)
    : VerilatedSyms{contextp}
    // Setup internal state of the Syms class
    , __Vm_modelp{modelp}
    // Setup top module instance
    , TOP{this, namep}
{
    // Check resources
    Verilated::stackCheck(330);
    // Setup sub module instances
    // Configure time unit / time precision
    _vm_contextp__->timeunit(-9);
    _vm_contextp__->timeprecision(-12);
    // Setup each module's pointers to their submodules
    // Setup each module's pointer back to symbol table (for public functions)
    TOP.__Vconfigure(true);
    // Setup scopes
    __Vscopep_TOP = new VerilatedScope{this, "TOP", "TOP", "<null>", 0, VerilatedScope::SCOPE_OTHER};
    __Vscopep_ane_fp16_unpack = new VerilatedScope{this, "ane_fp16_unpack", "ane_fp16_unpack", "ane_fp16_unpack", -9, VerilatedScope::SCOPE_MODULE};
    // Set up scope hierarchy
    __Vhier.add(0, __Vscopep_ane_fp16_unpack);
    // Setup export functions - final: 0
    // Setup export functions - final: 1
    // Setup public variables
    __Vscopep_TOP->varInsert("clk", &(TOP.clk), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 0);
    __Vscopep_TOP->varInsert("lut", &(TOP.lut), false, VLVT_UINT16, VLVD_IN|VLVF_PUB_RW, 1, 1 ,0,15 ,15,0);
    __Vscopep_TOP->varInsert("op_is_mac", &(TOP.op_is_mac), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 0);
    __Vscopep_TOP->varInsert("rst_n", &(TOP.rst_n), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 0);
    __Vscopep_TOP->varInsert("sparse_mask_in", &(TOP.sparse_mask_in), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 0);
    __Vscopep_TOP->varInsert("valid_in", &(TOP.valid_in), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 0);
    __Vscopep_TOP->varInsert("valid_out", &(TOP.valid_out), false, VLVT_UINT8, VLVD_OUT|VLVF_PUB_RW, 0, 0);
    __Vscopep_TOP->varInsert("w_fp16_in", &(TOP.w_fp16_in), false, VLVT_UINT16, VLVD_IN|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_TOP->varInsert("w_nibble_in", &(TOP.w_nibble_in), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 1 ,3,0);
    __Vscopep_TOP->varInsert("w_out", &(TOP.w_out), false, VLVT_UINT16, VLVD_OUT|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_TOP->varInsert("weight_fmt", &(TOP.weight_fmt), false, VLVT_UINT8, VLVD_IN|VLVF_PUB_RW, 0, 1 ,1,0);
    __Vscopep_TOP->varInsert("x_in", &(TOP.x_in), false, VLVT_UINT16, VLVD_IN|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_TOP->varInsert("x_out", &(TOP.x_out), false, VLVT_UINT16, VLVD_OUT|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("clk", &(TOP.ane_fp16_unpack__DOT__clk), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 0);
    __Vscopep_ane_fp16_unpack->varInsert("lut", &(TOP.ane_fp16_unpack__DOT__lut), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 1, 1 ,0,15 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("op_is_mac", &(TOP.ane_fp16_unpack__DOT__op_is_mac), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 0);
    __Vscopep_ane_fp16_unpack->varInsert("raw_w", &(TOP.ane_fp16_unpack__DOT__raw_w), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("rst_n", &(TOP.ane_fp16_unpack__DOT__rst_n), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 0);
    __Vscopep_ane_fp16_unpack->varInsert("sparse_mask_in", &(TOP.ane_fp16_unpack__DOT__sparse_mask_in), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 0);
    __Vscopep_ane_fp16_unpack->varInsert("valid_in", &(TOP.ane_fp16_unpack__DOT__valid_in), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 0);
    __Vscopep_ane_fp16_unpack->varInsert("valid_out", &(TOP.ane_fp16_unpack__DOT__valid_out), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 0);
    __Vscopep_ane_fp16_unpack->varInsert("w_clean", &(TOP.ane_fp16_unpack__DOT__w_clean), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("w_fp16_in", &(TOP.ane_fp16_unpack__DOT__w_fp16_in), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("w_nibble_in", &(TOP.ane_fp16_unpack__DOT__w_nibble_in), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,3,0);
    __Vscopep_ane_fp16_unpack->varInsert("w_out", &(TOP.ane_fp16_unpack__DOT__w_out), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("weight_fmt", &(TOP.ane_fp16_unpack__DOT__weight_fmt), false, VLVT_UINT8, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,1,0);
    __Vscopep_ane_fp16_unpack->varInsert("x_clean", &(TOP.ane_fp16_unpack__DOT__x_clean), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("x_in", &(TOP.ane_fp16_unpack__DOT__x_in), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
    __Vscopep_ane_fp16_unpack->varInsert("x_out", &(TOP.ane_fp16_unpack__DOT__x_out), false, VLVT_UINT16, VLVD_NODIR|VLVF_PUB_RW, 0, 1 ,15,0);
}

Vtop__Syms::~Vtop__Syms() {
    // Tear down scope hierarchy
    __Vhier.remove(0, __Vscopep_ane_fp16_unpack);
    // Clear keys from hierarchy map after values have been removed
    __Vhier.clear();
    // Tear down scopes
    VL_DO_CLEAR(delete __Vscopep_TOP, __Vscopep_TOP = nullptr);
    VL_DO_CLEAR(delete __Vscopep_ane_fp16_unpack, __Vscopep_ane_fp16_unpack = nullptr);
    // Tear down sub module instances
}
