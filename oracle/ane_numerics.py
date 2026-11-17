"""
Golden bit-exact integer-only numerics oracle for the ANE-inspired fp16 MAC core.

All arithmetic is implemented with Python integers (no numpy/float arithmetic
inside the datapath model) so every shift, sticky bit, tie-break, and saturation
rule maps 1-to-1 to RTL.
"""

from __future__ import annotations
from dataclasses import dataclass

from oracle.fp16_utils import float_to_fp16_bits, fp16_bits_to_float, unpack_fp16
from oracle.b1_unpack_oracle import clean_fp16_input, FP16_POS_ZERO, FP16_POS_INF


FP16_NEG_INF = 0xFC00
FP16_NEG_ZERO = 0x8000


@dataclass(frozen=True)
class FpVal:
    """Internal exact floating-point representation:
    value = (-1)^sign * sig * 2^(exp - frac_bits).
    """
    sign: int
    exp: int        # unbiased exponent (for finite non-zero)
    sig: int        # integer significand, >= 0
    frac_bits: int  # number of fractional bits in sig (e.g. 10 for fp16, 23 for fp32)
    is_zero: bool = False
    is_inf: bool = False

    @staticmethod
    def zero(sign: int = 0) -> "FpVal":
        return FpVal(sign=sign & 1, exp=0, sig=0, frac_bits=0, is_zero=True, is_inf=False)

    @staticmethod
    def inf(sign: int = 0) -> "FpVal":
        return FpVal(sign=sign & 1, exp=0, sig=0, frac_bits=0, is_zero=False, is_inf=True)


def fp16_bits_to_fpval(bits: int) -> FpVal:
    """Decode cleaned 16-bit fp16 (no NaN; denormals already flushed in MAC mode)."""
    sign, exp, frac = unpack_fp16(bits)
    if exp == 0x1F:
        if frac != 0:
            return FpVal.inf(0)
        return FpVal.inf(sign)
    if exp == 0:
        if frac == 0:
            return FpVal.zero(sign)
        return FpVal(sign=sign, exp=-14, sig=frac, frac_bits=10)
    return FpVal(sign=sign, exp=exp - 15, sig=(1 << 10) | frac, frac_bits=10)


def _rshift_rne(val: int, shift: int) -> int:
    """Right-shift non-negative integer `val` by `shift` bits with round-half-to-even."""
    if shift <= 0:
        return val << (-shift)
    if val == 0:
        return 0
    if shift > val.bit_length() + 1:
        return 0
    q = val >> shift
    rem = val & ((1 << shift) - 1)
    half = 1 << (shift - 1)
    if rem > half or (rem == half and (q & 1) == 1):
        q += 1
    return q


def _normalize_and_round(
    sign: int,
    exp: int,
    sig: int,
    frac_bits: int,
    target_sig_bits: int,
    min_exp: int,
    max_exp: int,
    flush_subnormals: bool = True,
    ceiling_exp: int | None = None,
) -> FpVal:
    """Normalize (sig * 2^(exp - frac_bits)) and round-half-to-even to `target_sig_bits`."""
    if sig == 0:
        return FpVal.zero(0)

    target_frac_bits = target_sig_bits - 1
    bit_len = sig.bit_length()
    e_lsb = exp - frac_bits
    norm_exp = e_lsb + (bit_len - 1)

    if norm_exp < min_exp:
        if flush_subnormals:
            return FpVal.zero(sign)
        shift = (min_exp - target_frac_bits) - e_lsb
        rounded = _rshift_rne(sig, shift) if shift > 0 else (sig << (-shift))
        if rounded == 0:
            return FpVal.zero(sign)
        return FpVal(sign=sign, exp=min_exp, sig=rounded, frac_bits=target_frac_bits)

    shift = (bit_len - 1) - target_frac_bits
    if shift <= 0:
        rounded = sig << (-shift)
    else:
        rounded = _rshift_rne(sig, shift)
        if rounded >= (1 << target_sig_bits):
            rounded >>= 1
            norm_exp += 1

    if ceiling_exp is not None and norm_exp >= ceiling_exp:
        return FpVal.inf(sign)
    if norm_exp > max_exp:
        return FpVal.inf(sign)

    return FpVal(sign=sign, exp=norm_exp, sig=rounded, frac_bits=target_frac_bits)


def fpval_to_fp16_bits(v: FpVal, ceiling_exp: int | None = 15) -> int:
    """Round an FpVal to 16-bit fp16 bits (with optional ANE MAC output ceiling at 2^15)."""
    if v.is_inf:
        return FP16_NEG_INF if v.sign else FP16_POS_INF
    if v.is_zero or v.sig == 0:
        return FP16_NEG_ZERO if v.sign else FP16_POS_ZERO

    r = _normalize_and_round(
        sign=v.sign,
        exp=v.exp,
        sig=v.sig,
        frac_bits=v.frac_bits,
        target_sig_bits=11,
        min_exp=-14,
        max_exp=15,
        flush_subnormals=True,
        ceiling_exp=ceiling_exp,
    )
    if r.is_inf:
        return FP16_NEG_INF if r.sign else FP16_POS_INF
    if r.is_zero or r.sig == 0:
        return FP16_NEG_ZERO if r.sign else FP16_POS_ZERO
    exp_biased = r.exp + 15
    frac = r.sig & 0x3FF
    return ((r.sign & 1) << 15) | ((exp_biased & 0x1F) << 10) | frac


def fpval_to_fp32_bits(v: FpVal) -> int:
    """Convert an FpVal to IEEE-754 binary32 (32-bit int), flushing subnormals."""
    if v.is_inf:
        return ((v.sign & 1) << 31) | (0xFF << 23)
    if v.is_zero or v.sig == 0:
        return (v.sign & 1) << 31
    r = _normalize_and_round(
        sign=v.sign,
        exp=v.exp,
        sig=v.sig,
        frac_bits=v.frac_bits,
        target_sig_bits=24,
        min_exp=-126,
        max_exp=127,
        flush_subnormals=True,
        ceiling_exp=None,
    )
    if r.is_inf:
        return ((r.sign & 1) << 31) | (0xFF << 23)
    if r.is_zero or r.sig == 0:
        return (r.sign & 1) << 31
    exp_biased = r.exp + 127
    frac = r.sig & 0x7FFFFF
    return ((r.sign & 1) << 31) | ((exp_biased & 0xFF) << 23) | frac


def fp32_bits_to_fpval(bits: int) -> FpVal:
    """Decode IEEE-754 binary32 (32-bit int) to FpVal (subnormals treated as 0)."""
    sign = (bits >> 31) & 1
    exp = (bits >> 23) & 0xFF
    frac = bits & 0x7FFFFF
    if exp == 0xFF:
        return FpVal.inf(sign) if frac == 0 else FpVal.inf(0)
    if exp == 0:
        return FpVal.zero(sign)
    return FpVal(sign=sign, exp=exp - 127, sig=(1 << 23) | frac, frac_bits=23)


def ane_fp16_mul_exact(a_bits: int, b_bits: int) -> FpVal:
    """Unrounded fp16 * fp16 product with ANE §3.6 0 * Inf -> +0.0 rule."""
    a = fp16_bits_to_fpval(a_bits)
    b = fp16_bits_to_fpval(b_bits)

    if (a.is_zero and b.is_inf) or (a.is_inf and b.is_zero):
        return FpVal.zero(0)
    if a.is_inf or b.is_inf:
        return FpVal.inf(a.sign ^ b.sign)
    if a.is_zero or b.is_zero:
        return FpVal.zero(a.sign ^ b.sign)

    return FpVal(
        sign=a.sign ^ b.sign,
        exp=a.exp + b.exp,
        sig=a.sig * b.sig,
        frac_bits=a.frac_bits + b.frac_bits,
    )


def ane_fp16_mul(a_bits: int, b_bits: int) -> int:
    """Rounded fp16 * fp16 -> 16-bit fp16 (MAC mode: flush subnormals, 0 * Inf -> +0.0)."""
    prod = ane_fp16_mul_exact(a_bits, b_bits)
    return fpval_to_fp16_bits(prod, ceiling_exp=None)


def ane_fp_add(
    a: FpVal,
    b: FpVal,
    target_sig_bits: int | None,
    min_exp: int = -126,
    max_exp: int = 127,
    flush_subnormals: bool = True,
    align_sig_bits: int | None = None,
) -> FpVal:
    """Add two FpVals; Inf - Inf -> +0.0 (§3.6).
    If `target_sig_bits` is None, returns exact sum.
    If `align_sig_bits` is set, aligns the smaller operand into a fixed-width
    `align_sig_bits` register relative to the larger operand's exponent (truncating
    bits shifted past the LSB) before adding/normalizing.
    """
    if a.is_inf and b.is_inf:
        if a.sign != b.sign:
            return FpVal.zero(0)
        return FpVal.inf(a.sign)
    if a.is_inf:
        return a
    if b.is_inf:
        return b
    if a.is_zero and b.is_zero:
        return FpVal.zero(a.sign & b.sign)
    if a.is_zero:
        return b
    if b.is_zero:
        return a

    if align_sig_bits is not None:
        exp_max = max(a.exp, b.exp)
        lsb_exp = exp_max - (align_sig_bits - 1)
        sa = (
            (a.sig << (a.exp - a.frac_bits - lsb_exp))
            if (a.exp - a.frac_bits >= lsb_exp)
            else (a.sig >> (lsb_exp - (a.exp - a.frac_bits)))
        )
        sb = (
            (b.sig << (b.exp - b.frac_bits - lsb_exp))
            if (b.exp - b.frac_bits >= lsb_exp)
            else (b.sig >> (lsb_exp - (b.exp - b.frac_bits)))
        )
        signed_sum = (-sa if a.sign else sa) + (-sb if b.sign else sb)
        if signed_sum == 0:
            return FpVal.zero(0)
        sign = 1 if signed_sum < 0 else 0
        mag = -signed_sum if signed_sum < 0 else signed_sum
        msb = mag.bit_length() - 1
        return _normalize_and_round(
            sign=sign,
            exp=lsb_exp + msb,
            sig=mag,
            frac_bits=msb,
            target_sig_bits=target_sig_bits if target_sig_bits is not None else align_sig_bits,
            min_exp=min_exp,
            max_exp=max_exp,
            flush_subnormals=flush_subnormals,
        )

    e_lsb_a = a.exp - a.frac_bits
    e_lsb_b = b.exp - b.frac_bits
    common_lsb = min(e_lsb_a, e_lsb_b)
    sa = a.sig << (e_lsb_a - common_lsb)
    sb = b.sig << (e_lsb_b - common_lsb)

    signed_sum = (-sa if a.sign else sa) + (-sb if b.sign else sb)
    if signed_sum == 0:
        return FpVal.zero(0)

    sign = 1 if signed_sum < 0 else 0
    mag = -signed_sum if signed_sum < 0 else signed_sum
    msb = mag.bit_length() - 1

    if target_sig_bits is None:
        return FpVal(sign=sign, exp=common_lsb + msb, sig=mag, frac_bits=msb)

    return _normalize_and_round(
        sign=sign,
        exp=common_lsb + msb,
        sig=mag,
        frac_bits=msb,
        target_sig_bits=target_sig_bits,
        min_exp=min_exp,
        max_exp=max_exp,
        flush_subnormals=flush_subnormals,
    )


def ane_tile4(
    lanes: list[FpVal],
    order: str = "ltr",
    tile_sig_bits: int = 12,
    min_exp: int = -14,
    max_exp: int = 15,
    align_sig_bits: int | None = 12,
) -> FpVal:
    """Reduce 4 product lanes into one tile output rounded to `tile_sig_bits`."""
    assert len(lanes) == 4
    l0, l1, l2, l3 = lanes
    if order == "tree":
        s01 = ane_fp_add(l0, l1, tile_sig_bits, min_exp=min_exp, max_exp=max_exp, align_sig_bits=align_sig_bits)
        s23 = ane_fp_add(l2, l3, tile_sig_bits, min_exp=min_exp, max_exp=max_exp, align_sig_bits=align_sig_bits)
        return ane_fp_add(s01, s23, tile_sig_bits, min_exp=min_exp, max_exp=max_exp, align_sig_bits=align_sig_bits)
    elif order == "ltr":
        s = ane_fp_add(l0, l1, tile_sig_bits, min_exp=min_exp, max_exp=max_exp, align_sig_bits=align_sig_bits)
        s = ane_fp_add(s, l2, tile_sig_bits, min_exp=min_exp, max_exp=max_exp, align_sig_bits=align_sig_bits)
        return ane_fp_add(s, l3, tile_sig_bits, min_exp=min_exp, max_exp=max_exp, align_sig_bits=align_sig_bits)
    elif order == "exact4":
        s = ane_fp_add(l0, l1, None)
        s = ane_fp_add(s, l2, None)
        s = ane_fp_add(s, l3, tile_sig_bits, min_exp=min_exp, max_exp=max_exp)
        return s
    else:
        raise ValueError(f"Unknown tile order: {order}")


def ane_dot_product(
    x_bits_list: list[int],
    w_bits_list: list[int],
    order: str = "ltr",
    tile_sig_bits: int = 12,
    acc_sig_bits: int = 24,
    ceiling_exp: int | None = 15,
    align_sig_bits: int | None = 12,
) -> int:
    """Full ANE MAC dot product over N (x, w) fp16 pairs."""
    assert len(x_bits_list) == len(w_bits_list)
    prods: list[FpVal] = []
    for xb, wb in zip(x_bits_list, w_bits_list):
        xc = clean_fp16_input(xb, op_is_mac=1)
        wc = clean_fp16_input(wb, op_is_mac=1)
        prods.append(fp16_bits_to_fpval(ane_fp16_mul(xc, wc)))

    while len(prods) % 4 != 0:
        prods.append(FpVal.zero(0))

    acc = FpVal.zero(0)
    for i in range(0, len(prods), 4):
        t = ane_tile4(
            prods[i : i + 4],
            order=order,
            tile_sig_bits=tile_sig_bits,
            align_sig_bits=align_sig_bits,
        )
        acc = ane_fp_add(acc, t, target_sig_bits=acc_sig_bits, min_exp=-126, max_exp=127, align_sig_bits=acc_sig_bits)

    return fpval_to_fp16_bits(acc, ceiling_exp=ceiling_exp)


def ane_post_op(acc_fp16_bits: int, scale_bits: int, bias_bits: int, relu: bool = False) -> int:
    """Post-accumulation GOC (§20.8): fp16 * scale + bias, then optional ReLU."""
    xc = clean_fp16_input(acc_fp16_bits, op_is_mac=0)
    sc = clean_fp16_input(scale_bits, op_is_mac=0)
    bc = clean_fp16_input(bias_bits, op_is_mac=0)
    prod = ane_fp16_mul_exact(xc, sc)
    prod_r = (
        _normalize_and_round(
            sign=prod.sign,
            exp=prod.exp,
            sig=prod.sig,
            frac_bits=prod.frac_bits,
            target_sig_bits=11,
            min_exp=-14,
            max_exp=15,
            flush_subnormals=False,
        )
        if (not prod.is_zero and not prod.is_inf)
        else prod
    )
    b_val = fp16_bits_to_fpval(bc)
    res = ane_fp_add(prod_r, b_val, target_sig_bits=11, min_exp=-14, max_exp=15, flush_subnormals=False)
    out_bits = fpval_to_fp16_bits(res, ceiling_exp=None)
    if relu and ((out_bits >> 15) & 1) and (out_bits & 0x7FFF) != 0:
        return FP16_POS_ZERO
    return out_bits


if __name__ == "__main__":
    ones_x = [float_to_fp16_bits(1.0)]
    for B in (1024.0, 3000.0, 4090.0, 4096.0, 8000.0, 16000.0, 30000.0):
        v1 = [float_to_fp16_bits(B), float_to_fp16_bits(-B), float_to_fp16_bits(1.0)] * 16
        v2 = [float_to_fp16_bits(B), float_to_fp16_bits(1.0), float_to_fp16_bits(-B)] * 16
        o1 = fp16_bits_to_float(ane_dot_product(v1, ones_x * len(v1)))
        o2 = fp16_bits_to_float(ane_dot_product(v2, ones_x * len(v2)))
        print(f"B={B:7.1f}: [B,-B,1]={o1:5.1f}  [B,1,-B]={o2:5.1f}")
    v5116 = [float_to_fp16_bits(4096.0)] + [float_to_fp16_bits(1.0)] * 1024
    print("5116 probe:", fp16_bits_to_float(ane_dot_product(v5116, ones_x * len(v5116))))

