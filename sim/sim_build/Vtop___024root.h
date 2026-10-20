// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design internal header
// See Vtop.h for the primary calling header

#ifndef VERILATED_VTOP___024ROOT_H_
#define VERILATED_VTOP___024ROOT_H_  // guard

#include "verilated.h"


class Vtop__Syms;

class alignas(VL_CACHE_LINE_BYTES) Vtop___024root final {
  public:

    // DESIGN SPECIFIC STATE
    VL_IN8(clk,0,0);
    VL_IN8(rst_n,0,0);
    VL_IN8(valid_in,0,0);
    VL_IN8(w_nibble_in,3,0);
    VL_IN8(sparse_mask_in,0,0);
    VL_IN8(weight_fmt,1,0);
    VL_IN8(op_is_mac,0,0);
    VL_OUT8(valid_out,0,0);
    CData/*0:0*/ ane_fp16_unpack__DOT__clk;
    CData/*0:0*/ ane_fp16_unpack__DOT__rst_n;
    CData/*0:0*/ ane_fp16_unpack__DOT__valid_in;
    CData/*3:0*/ ane_fp16_unpack__DOT__w_nibble_in;
    CData/*0:0*/ ane_fp16_unpack__DOT__sparse_mask_in;
    CData/*1:0*/ ane_fp16_unpack__DOT__weight_fmt;
    CData/*0:0*/ ane_fp16_unpack__DOT__op_is_mac;
    CData/*0:0*/ ane_fp16_unpack__DOT__valid_out;
    CData/*0:0*/ __VstlFirstIteration;
    CData/*0:0*/ __VicoFirstIteration;
    CData/*0:0*/ __Vtrigprevexpr___TOP__ane_fp16_unpack__DOT__clk__0;
    CData/*0:0*/ __Vtrigprevexpr___TOP__ane_fp16_unpack__DOT__rst_n__0;
    VL_IN16(x_in,15,0);
    VL_IN16(w_fp16_in,15,0);
    VL_OUT16(x_out,15,0);
    VL_OUT16(w_out,15,0);
    SData/*15:0*/ ane_fp16_unpack__DOT__x_in;
    SData/*15:0*/ ane_fp16_unpack__DOT__w_fp16_in;
    SData/*15:0*/ ane_fp16_unpack__DOT__x_out;
    SData/*15:0*/ ane_fp16_unpack__DOT__w_out;
    SData/*15:0*/ ane_fp16_unpack__DOT__raw_w;
    SData/*15:0*/ ane_fp16_unpack__DOT__x_clean;
    SData/*15:0*/ ane_fp16_unpack__DOT__w_clean;
    IData/*31:0*/ __VactIterCount;
    VL_IN16(lut[16],15,0);
    VlUnpacked<SData/*15:0*/, 16> ane_fp16_unpack__DOT__lut;
    VlUnpacked<QData/*63:0*/, 1> __VstlTriggered;
    VlUnpacked<QData/*63:0*/, 1> __VicoTriggered;
    VlUnpacked<QData/*63:0*/, 1> __VactTriggered;
    VlUnpacked<QData/*63:0*/, 1> __VnbaTriggered;

    // INTERNAL VARIABLES
    Vtop__Syms* vlSymsp;
    const char* vlNamep;

    // CONSTRUCTORS
    Vtop___024root(Vtop__Syms* symsp, const char* namep);
    ~Vtop___024root();
    VL_UNCOPYABLE(Vtop___024root);

    // INTERNAL METHODS
    void __Vconfigure(bool first);
};


#endif  // guard
