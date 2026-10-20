// Verilated -*- C++ -*-
// DESCRIPTION: Verilator output: Design implementation internals
// See Vtop.h for the primary calling header

#include "Vtop__pch.h"

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtop___024root___dump_triggers__ico(const VlUnpacked<QData/*63:0*/, 1> &triggers, const std::string &tag);
#endif  // VL_DEBUG

void Vtop___024root___eval_triggers__ico(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_triggers__ico\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    vlSelfRef.__VicoTriggered[0U] = ((0xfffffffffffffffeULL 
                                      & vlSelfRef.__VicoTriggered
                                      [0U]) | (IData)((IData)(vlSelfRef.__VicoFirstIteration)));
    vlSelfRef.__VicoFirstIteration = 0U;
#ifdef VL_DEBUG
    if (VL_UNLIKELY(vlSymsp->_vm_contextp__->debug())) {
        Vtop___024root___dump_triggers__ico(vlSelfRef.__VicoTriggered, "ico"s);
    }
#endif
}

bool Vtop___024root___trigger_anySet__ico(const VlUnpacked<QData/*63:0*/, 1> &in) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___trigger_anySet__ico\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        if (in[n]) {
            return (1U);
        }
        n = ((IData)(1U) + n);
    } while ((1U > n));
    return (0U);
}

void Vtop___024root___ico_sequent__TOP__0(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___ico_sequent__TOP__0\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    SData/*15:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__Vfuncout;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__Vfuncout = 0;
    SData/*15:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__val;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__val = 0;
    CData/*0:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__mac_mode;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__mac_mode = 0;
    CData/*4:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__exp;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__exp = 0;
    SData/*9:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__frac;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__frac = 0;
    CData/*0:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_nan;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_nan = 0;
    CData/*0:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_denorm;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_denorm = 0;
    SData/*15:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__Vfuncout;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__Vfuncout = 0;
    SData/*15:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__val;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__val = 0;
    CData/*0:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__mac_mode;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__mac_mode = 0;
    CData/*4:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__exp;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__exp = 0;
    SData/*9:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__frac;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__frac = 0;
    CData/*0:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_nan;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_nan = 0;
    CData/*0:0*/ __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_denorm;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_denorm = 0;
    // Body
    vlSelfRef.ane_fp16_unpack__DOT__clk = vlSelfRef.clk;
    vlSelfRef.ane_fp16_unpack__DOT__rst_n = vlSelfRef.rst_n;
    vlSelfRef.ane_fp16_unpack__DOT__valid_in = vlSelfRef.valid_in;
    vlSelfRef.valid_out = vlSelfRef.ane_fp16_unpack__DOT__valid_out;
    vlSelfRef.x_out = vlSelfRef.ane_fp16_unpack__DOT__x_out;
    vlSelfRef.w_out = vlSelfRef.ane_fp16_unpack__DOT__w_out;
    vlSelfRef.ane_fp16_unpack__DOT__x_in = vlSelfRef.x_in;
    vlSelfRef.ane_fp16_unpack__DOT__lut[0U] = vlSelfRef.lut
        [0U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[1U] = vlSelfRef.lut
        [1U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[2U] = vlSelfRef.lut
        [2U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[3U] = vlSelfRef.lut
        [3U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[4U] = vlSelfRef.lut
        [4U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[5U] = vlSelfRef.lut
        [5U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[6U] = vlSelfRef.lut
        [6U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[7U] = vlSelfRef.lut
        [7U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[8U] = vlSelfRef.lut
        [8U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[9U] = vlSelfRef.lut
        [9U];
    vlSelfRef.ane_fp16_unpack__DOT__lut[0x0000000aU] 
        = vlSelfRef.lut[0x0000000aU];
    vlSelfRef.ane_fp16_unpack__DOT__lut[0x0000000bU] 
        = vlSelfRef.lut[0x0000000bU];
    vlSelfRef.ane_fp16_unpack__DOT__lut[0x0000000cU] 
        = vlSelfRef.lut[0x0000000cU];
    vlSelfRef.ane_fp16_unpack__DOT__lut[0x0000000dU] 
        = vlSelfRef.lut[0x0000000dU];
    vlSelfRef.ane_fp16_unpack__DOT__lut[0x0000000eU] 
        = vlSelfRef.lut[0x0000000eU];
    vlSelfRef.ane_fp16_unpack__DOT__lut[0x0000000fU] 
        = vlSelfRef.lut[0x0000000fU];
    vlSelfRef.ane_fp16_unpack__DOT__w_fp16_in = vlSelfRef.w_fp16_in;
    vlSelfRef.ane_fp16_unpack__DOT__w_nibble_in = vlSelfRef.w_nibble_in;
    vlSelfRef.ane_fp16_unpack__DOT__sparse_mask_in 
        = vlSelfRef.sparse_mask_in;
    vlSelfRef.ane_fp16_unpack__DOT__weight_fmt = vlSelfRef.weight_fmt;
    vlSelfRef.ane_fp16_unpack__DOT__op_is_mac = vlSelfRef.op_is_mac;
    vlSelfRef.ane_fp16_unpack__DOT__raw_w = ((0U == (IData)(vlSelfRef.ane_fp16_unpack__DOT__weight_fmt))
                                              ? (IData)(vlSelfRef.ane_fp16_unpack__DOT__w_fp16_in)
                                              : ((1U 
                                                  == (IData)(vlSelfRef.ane_fp16_unpack__DOT__weight_fmt))
                                                  ? 
                                                 vlSelfRef.ane_fp16_unpack__DOT__lut
                                                 [vlSelfRef.ane_fp16_unpack__DOT__w_nibble_in]
                                                  : 
                                                 ((2U 
                                                   == (IData)(vlSelfRef.ane_fp16_unpack__DOT__weight_fmt))
                                                   ? 
                                                  ((IData)(vlSelfRef.ane_fp16_unpack__DOT__sparse_mask_in)
                                                    ? (IData)(vlSelfRef.ane_fp16_unpack__DOT__w_fp16_in)
                                                    : 0U)
                                                   : 0U)));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__mac_mode 
        = vlSelfRef.ane_fp16_unpack__DOT__op_is_mac;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__val 
        = vlSelfRef.ane_fp16_unpack__DOT__x_in;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__exp 
        = (0x0000001fU & ((IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__val) 
                          >> 0x0aU));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__frac 
        = (0x000003ffU & (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__val));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_nan 
        = ((0x1fU == (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__exp)) 
           & (0U != (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__frac)));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_denorm 
        = ((0U == (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__exp)) 
           & (0U != (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__frac)));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__Vfuncout 
        = ((IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_nan)
            ? 0x7c00U : (((IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__is_denorm) 
                          & (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__mac_mode))
                          ? 0U : (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__val)));
    vlSelfRef.ane_fp16_unpack__DOT__x_clean = __Vfunc_ane_fp16_unpack__DOT__clean_fp16__0__Vfuncout;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__mac_mode 
        = vlSelfRef.ane_fp16_unpack__DOT__op_is_mac;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__val 
        = vlSelfRef.ane_fp16_unpack__DOT__raw_w;
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__exp 
        = (0x0000001fU & ((IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__val) 
                          >> 0x0aU));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__frac 
        = (0x000003ffU & (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__val));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_nan 
        = ((0x1fU == (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__exp)) 
           & (0U != (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__frac)));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_denorm 
        = ((0U == (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__exp)) 
           & (0U != (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__frac)));
    __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__Vfuncout 
        = ((IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_nan)
            ? 0x7c00U : (((IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__is_denorm) 
                          & (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__mac_mode))
                          ? 0U : (IData)(__Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__val)));
    vlSelfRef.ane_fp16_unpack__DOT__w_clean = __Vfunc_ane_fp16_unpack__DOT__clean_fp16__1__Vfuncout;
}

void Vtop___024root___eval_ico(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_ico\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    if ((1ULL & vlSelfRef.__VicoTriggered[0U])) {
        Vtop___024root___ico_sequent__TOP__0(vlSelf);
    }
}

bool Vtop___024root___eval_phase__ico(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_phase__ico\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    CData/*0:0*/ __VicoExecute;
    // Body
    Vtop___024root___eval_triggers__ico(vlSelf);
    __VicoExecute = Vtop___024root___trigger_anySet__ico(vlSelfRef.__VicoTriggered);
    if (__VicoExecute) {
        Vtop___024root___eval_ico(vlSelf);
    }
    return (__VicoExecute);
}

#ifdef VL_DEBUG
VL_ATTR_COLD void Vtop___024root___dump_triggers__act(const VlUnpacked<QData/*63:0*/, 1> &triggers, const std::string &tag);
#endif  // VL_DEBUG

void Vtop___024root___eval_triggers__act(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_triggers__act\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    vlSelfRef.__VactTriggered[0U] = (QData)((IData)(
                                                    ((((~ (IData)(vlSelfRef.ane_fp16_unpack__DOT__rst_n)) 
                                                       & (IData)(vlSelfRef.__Vtrigprevexpr___TOP__ane_fp16_unpack__DOT__rst_n__0)) 
                                                      << 1U) 
                                                     | ((IData)(vlSelfRef.ane_fp16_unpack__DOT__clk) 
                                                        & (~ (IData)(vlSelfRef.__Vtrigprevexpr___TOP__ane_fp16_unpack__DOT__clk__0))))));
    vlSelfRef.__Vtrigprevexpr___TOP__ane_fp16_unpack__DOT__clk__0 
        = vlSelfRef.ane_fp16_unpack__DOT__clk;
    vlSelfRef.__Vtrigprevexpr___TOP__ane_fp16_unpack__DOT__rst_n__0 
        = vlSelfRef.ane_fp16_unpack__DOT__rst_n;
#ifdef VL_DEBUG
    if (VL_UNLIKELY(vlSymsp->_vm_contextp__->debug())) {
        Vtop___024root___dump_triggers__act(vlSelfRef.__VactTriggered, "act"s);
    }
#endif
}

bool Vtop___024root___trigger_anySet__act(const VlUnpacked<QData/*63:0*/, 1> &in) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___trigger_anySet__act\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        if (in[n]) {
            return (1U);
        }
        n = ((IData)(1U) + n);
    } while ((1U > n));
    return (0U);
}

void Vtop___024root___nba_sequent__TOP__0(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___nba_sequent__TOP__0\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    vlSelfRef.ane_fp16_unpack__DOT__valid_out = ((IData)(vlSelfRef.ane_fp16_unpack__DOT__rst_n) 
                                                 && (IData)(vlSelfRef.ane_fp16_unpack__DOT__valid_in));
    if (vlSelfRef.ane_fp16_unpack__DOT__rst_n) {
        vlSelfRef.ane_fp16_unpack__DOT__w_out = vlSelfRef.ane_fp16_unpack__DOT__w_clean;
        vlSelfRef.ane_fp16_unpack__DOT__x_out = vlSelfRef.ane_fp16_unpack__DOT__x_clean;
    } else {
        vlSelfRef.ane_fp16_unpack__DOT__w_out = 0U;
        vlSelfRef.ane_fp16_unpack__DOT__x_out = 0U;
    }
    vlSelfRef.valid_out = vlSelfRef.ane_fp16_unpack__DOT__valid_out;
    vlSelfRef.w_out = vlSelfRef.ane_fp16_unpack__DOT__w_out;
    vlSelfRef.x_out = vlSelfRef.ane_fp16_unpack__DOT__x_out;
}

void Vtop___024root___eval_nba(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_nba\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    if ((3ULL & vlSelfRef.__VnbaTriggered[0U])) {
        vlSelfRef.ane_fp16_unpack__DOT__valid_out = 
            ((IData)(vlSelfRef.ane_fp16_unpack__DOT__rst_n) 
             && (IData)(vlSelfRef.ane_fp16_unpack__DOT__valid_in));
        if (vlSelfRef.ane_fp16_unpack__DOT__rst_n) {
            vlSelfRef.ane_fp16_unpack__DOT__w_out = vlSelfRef.ane_fp16_unpack__DOT__w_clean;
            vlSelfRef.ane_fp16_unpack__DOT__x_out = vlSelfRef.ane_fp16_unpack__DOT__x_clean;
        } else {
            vlSelfRef.ane_fp16_unpack__DOT__w_out = 0U;
            vlSelfRef.ane_fp16_unpack__DOT__x_out = 0U;
        }
        vlSelfRef.valid_out = vlSelfRef.ane_fp16_unpack__DOT__valid_out;
        vlSelfRef.w_out = vlSelfRef.ane_fp16_unpack__DOT__w_out;
        vlSelfRef.x_out = vlSelfRef.ane_fp16_unpack__DOT__x_out;
    }
}

void Vtop___024root___trigger_orInto__act(VlUnpacked<QData/*63:0*/, 1> &out, const VlUnpacked<QData/*63:0*/, 1> &in) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___trigger_orInto__act\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        out[n] = (out[n] | in[n]);
        n = ((IData)(1U) + n);
    } while ((1U > n));
}

bool Vtop___024root___eval_phase__act(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_phase__act\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    Vtop___024root___eval_triggers__act(vlSelf);
    Vtop___024root___trigger_orInto__act(vlSelfRef.__VnbaTriggered, vlSelfRef.__VactTriggered);
    return (0U);
}

void Vtop___024root___trigger_clear__act(VlUnpacked<QData/*63:0*/, 1> &out) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___trigger_clear__act\n"); );
    // Locals
    IData/*31:0*/ n;
    // Body
    n = 0U;
    do {
        out[n] = 0ULL;
        n = ((IData)(1U) + n);
    } while ((1U > n));
}

bool Vtop___024root___eval_phase__nba(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_phase__nba\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    CData/*0:0*/ __VnbaExecute;
    // Body
    __VnbaExecute = Vtop___024root___trigger_anySet__act(vlSelfRef.__VnbaTriggered);
    if (__VnbaExecute) {
        Vtop___024root___eval_nba(vlSelf);
        Vtop___024root___trigger_clear__act(vlSelfRef.__VnbaTriggered);
    }
    return (__VnbaExecute);
}

void Vtop___024root___eval(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Locals
    IData/*31:0*/ __VicoIterCount;
    IData/*31:0*/ __VnbaIterCount;
    // Body
    __VicoIterCount = 0U;
    vlSelfRef.__VicoFirstIteration = 1U;
    do {
        if (VL_UNLIKELY(((0x00000064U < __VicoIterCount)))) {
#ifdef VL_DEBUG
            Vtop___024root___dump_triggers__ico(vlSelfRef.__VicoTriggered, "ico"s);
#endif
            VL_FATAL_MT("/Users/joseignacio/ane/sim/../rtl/core/ane_fp16_unpack.sv", 1, "", "Input combinational region did not converge after 100 tries");
        }
        __VicoIterCount = ((IData)(1U) + __VicoIterCount);
    } while (Vtop___024root___eval_phase__ico(vlSelf));
    __VnbaIterCount = 0U;
    do {
        if (VL_UNLIKELY(((0x00000064U < __VnbaIterCount)))) {
#ifdef VL_DEBUG
            Vtop___024root___dump_triggers__act(vlSelfRef.__VnbaTriggered, "nba"s);
#endif
            VL_FATAL_MT("/Users/joseignacio/ane/sim/../rtl/core/ane_fp16_unpack.sv", 1, "", "NBA region did not converge after 100 tries");
        }
        __VnbaIterCount = ((IData)(1U) + __VnbaIterCount);
        vlSelfRef.__VactIterCount = 0U;
        do {
            if (VL_UNLIKELY(((0x00000064U < vlSelfRef.__VactIterCount)))) {
#ifdef VL_DEBUG
                Vtop___024root___dump_triggers__act(vlSelfRef.__VactTriggered, "act"s);
#endif
                VL_FATAL_MT("/Users/joseignacio/ane/sim/../rtl/core/ane_fp16_unpack.sv", 1, "", "Active region did not converge after 100 tries");
            }
            vlSelfRef.__VactIterCount = ((IData)(1U) 
                                         + vlSelfRef.__VactIterCount);
        } while (Vtop___024root___eval_phase__act(vlSelf));
    } while (Vtop___024root___eval_phase__nba(vlSelf));
}

#ifdef VL_DEBUG
void Vtop___024root___eval_debug_assertions(Vtop___024root* vlSelf) {
    VL_DEBUG_IF(VL_DBG_MSGF("+    Vtop___024root___eval_debug_assertions\n"); );
    Vtop__Syms* const __restrict vlSymsp VL_ATTR_UNUSED = vlSelf->vlSymsp;
    auto& vlSelfRef = std::ref(*vlSelf).get();
    // Body
    if (VL_UNLIKELY(((vlSelfRef.clk & 0xfeU)))) {
        Verilated::overWidthError("clk");
    }
    if (VL_UNLIKELY(((vlSelfRef.rst_n & 0xfeU)))) {
        Verilated::overWidthError("rst_n");
    }
    if (VL_UNLIKELY(((vlSelfRef.valid_in & 0xfeU)))) {
        Verilated::overWidthError("valid_in");
    }
    if (VL_UNLIKELY(((vlSelfRef.w_nibble_in & 0xf0U)))) {
        Verilated::overWidthError("w_nibble_in");
    }
    if (VL_UNLIKELY(((vlSelfRef.sparse_mask_in & 0xfeU)))) {
        Verilated::overWidthError("sparse_mask_in");
    }
    if (VL_UNLIKELY(((vlSelfRef.weight_fmt & 0xfcU)))) {
        Verilated::overWidthError("weight_fmt");
    }
    if (VL_UNLIKELY(((vlSelfRef.op_is_mac & 0xfeU)))) {
        Verilated::overWidthError("op_is_mac");
    }
}
#endif  // VL_DEBUG
