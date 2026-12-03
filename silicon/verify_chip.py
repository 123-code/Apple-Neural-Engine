"""Replay M2 silicon vectors (silicon/vectors/) on the host Mac ANE and diff against M2 & oracle.

Run:  python silicon/verify_chip.py [--quick] [--repeats 5] [--out summary.json]
"""
from __future__ import annotations

import argparse, json, platform, re, subprocess, sys, warnings
from pathlib import Path
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import aneforge as af  # noqa: E402
from oracle.m2_epilogue import activation, fp16_mul_away, m2_dot_bias  # noqa: E402
from oracle.m2_mac import conv_np, m2_dot, matmul_np, product_units_np, sum_units_np  # noqa: E402

VECTORS, ONE = ROOT / "silicon" / "vectors", 0x3C00
ACTS = ("relu", "sigmoid", "tanh", "exp", "gelu", "silu", "softplus", "erf")
f16 = lambda v: int(np.float16(v).view(np.uint16))


def _host_meta() -> dict:
    """Return sanitized chip/OS/ANE identifiers (no paths, usernames, hostnames, or serials)."""
    chip = subprocess.run(["sysctl", "-n", "machdep.cpu.brand_string"], capture_output=True, text=True).stdout.strip()
    io = subprocess.run(["ioreg", "-r", "-c", "H11ANEIn", "-d", "1", "-w0"], capture_output=True, text=True).stdout
    m_arch = re.search(r'(?:ANEDevicePropertyType)?ArchitectureTypeStr"\s*=\s*"([^"]+)"', io)
    m_cores = re.search(r'"ANEDevicePropertyNumANECores"\s*=\s*(\d+)', io)
    return {"chip": chip or platform.processor() or platform.machine(),
            "ane_arch": m_arch.group(1) if m_arch else "unknown",
            "ane_cores": int(m_cores.group(1)) if m_cores else None,
            "macos": platform.mac_ver()[0], "aneforge": str(af.__version__)}


def _run_ane(graph_out, x_bits: np.ndarray, repeats: int) -> tuple[np.ndarray, bool]:
    """Compile (opt=0), evaluate `repeats` times, and return (raw uint16 bits, deterministic)."""
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = af.compile(graph_out, opt=0)
    feed = {m._inputs[0][0]: x_bits.view(np.float16)}
    out = m._prog.eval(feed)[model_out := m._out_name].view(np.uint16).copy()
    det = all(np.array_equal(out, m._prog.eval(feed)[model_out].view(np.uint16)) for _ in range(repeats - 1))
    m.release()
    return out, det


def _diff_stats(got: np.ndarray, ref: np.ndarray) -> dict:
    got, ref = got.astype(np.uint16).ravel(), ref.astype(np.uint16).ravel()
    diff = got != ref
    spec = ((got & 0x7C00) == 0x7C00) | ((ref & 0x7C00) == 0x7C00)
    fin = diff & ~spec
    fm, sm = int(fin.sum()), int((diff & spec).sum())
    ord_ = lambda u: np.where((u.astype(np.int32) & 0x8000) != 0, -(u.astype(np.int32) & 0x7FFF), u.astype(np.int32))
    max_ulp = int(np.abs(ord_(got[fin]) - ord_(ref[fin])).max()) if fm else 0
    return {"exact": int(got.size - fm - sm), "mismatches": fm + sm,
            "finite_mismatches": fm, "special_mismatches": sm, "max_ulp": max_ulp}


def _summarize(chunks: list[tuple[np.ndarray, np.ndarray, np.ndarray, bool]], **extra) -> dict:
    ane = np.concatenate([c[0].ravel() for c in chunks])
    m2 = np.concatenate([c[1].ravel() for c in chunks])
    orc = np.concatenate([c[2].ravel() for c in chunks])
    return {"outputs": int(ane.size), "deterministic": all(c[3] for c in chunks),
            "vs_m2": _diff_stats(ane, m2), "vs_oracle": _diff_stats(ane, orc), **extra}


def _replay_probes(repeats: int, quick: bool) -> dict:
    rows = [r for r in json.loads((VECTORS / "m2_probes.json").read_text())["probes"] if isinstance(r.get("x"), str)]
    groups: dict[tuple[str, int], list[dict]] = {}
    for r in rows:
        groups.setdefault((r["probe"], r["K"]), []).append(r)
    chunks = []
    for (_, k), grp in list(groups.items())[:4 if quick else None]:
        x = np.array([[int(r["x"][i:i + 4], 16) for i in range(0, len(r["x"]), 4)] for r in grp], dtype=np.uint16)
        ane, det = _run_ane(af.input(x.shape) @ np.full((k, 1), ONE, np.uint16).view(np.float16), x, repeats)
        chunks.append((ane, np.array([int(r["ane"], 16) for r in grp], np.uint16),
                       np.array([m2_dot(list(map(int, row)), [ONE] * k) for row in x], np.uint16), det))
    return _summarize(chunks)


def _replay_mac_npz(repeats: int, quick: bool) -> tuple[dict, dict, dict]:
    p_files = [VECTORS / "m2_products_k1.npz"] if quick else sorted(VECTORS.glob("m2_products_*.npz"))
    p_chunks = []
    for f in p_files:
        d = np.load(f)
        ane, det = _run_ane(af.input((d["x"].size, 1)) @ d["w"].reshape(1, -1).view(np.float16), d["x"].reshape(-1, 1), repeats)
        p_chunks.append((ane, d["ane"], sum_units_np(product_units_np(d["x"][:, None], d["w"][None, :])[..., None]), det))

    m_files = ([VECTORS / "step2_matmul_K16.npz", VECTORS / "step2_order.npz"] if quick else
               sorted(VECTORS.glob("step2_matmul_*.npz"), key=lambda p: int(p.stem.split("K")[1])) + [VECTORS / "step2_order.npz"])
    m_chunks = []
    for f in m_files:
        d = np.load(f)
        ane, det = _run_ane(af.input(d["x"].shape) @ d["w"].view(np.float16), d["x"], repeats)
        m_chunks.append((ane, d["ane"], matmul_np(d["x"], d["w"]), det))

    c_files = [VECTORS / "step2_conv_3x3_s1_c4.npz"] if quick else sorted(VECTORS.glob("step2_conv_*.npz"))
    c_chunks = []
    for f in c_files:
        d = np.load(f); st, pd, gr = int(d["stride"]), int(d["pad"]), int(d["groups"])
        ane, det = _run_ane(af.conv(af.input(d["x"].shape), d["w"].view(np.float16), stride=st, pad=pd, groups=gr), d["x"], repeats)
        c_chunks.append((ane, d["ane"], conv_np(d["x"], d["w"], st, pd, gr), det))
    return _summarize(p_chunks), _summarize(m_chunks), _summarize(c_chunks)


def _replay_epi(repeats: int, quick: bool) -> tuple[dict, dict]:
    b_chunks, s_chunks = [], []
    for name in (("epi_bias16",) if quick else ("epi_bias16", "epi_bias32", "epi_bias_tiny")):
        d = np.load(VECTORS / f"{name}.npz"); x, w = d["x"], d["w"]
        bf = d["bias16"].view(np.float16).astype(np.float32) if "bias16" in d else d["bias_f32"]
        b16 = d["bias16"] if "bias16" in d else d["bias_f32"].astype(np.float16).view(np.uint16)
        ane, det = _run_ane(af.input(x.shape).linear(w.view(np.float16), bias=bf), x, repeats)
        orc = np.array([[m2_dot_bias(list(map(int, x[i])), list(map(int, w[j])), int(b16[j]))
                         for j in range(w.shape[0])] for i in range(x.shape[0])], dtype=np.uint16)
        b_chunks.append((ane, d["ane"], orc, det))
    for f in sorted(VECTORS.glob("epi_scale_*.npz"))[:1 if quick else None]:
        d = np.load(f); s16 = int(d["scale16"])
        ane, det = _run_ane((af.input(d["x"].shape) @ d["w"].view(np.float16)) * float(d["scale16"].view(np.float16)), d["x"], repeats)
        orc = np.array([[fp16_mul_away(m2_dot([int(d["x"][i, 0])], [int(d["w"][0, 0])]), s16)]
                        for i in range(d["x"].shape[0])], dtype=np.uint16)
        s_chunks.append((ane, d["ane"], orc, det))
    return _summarize(b_chunks), _summarize(s_chunks)


def _replay_open_questions(repeats: int) -> dict:
    q = json.loads((VECTORS / "open_questions.json").read_text())
    x1 = np.array([[f16(2e4), f16(-2e4)], [f16(-2e4), f16(2e4)], [f16(1e4), f16(1e4)], [f16(3e4), f16(-3e4)]], np.uint16)
    a1, d1 = _run_ane(af.input(x1.shape).linear(np.ones((1, 2), np.float16), bias=np.array([2e4], np.float32)), x1, repeats)
    m1 = np.array([f16(v) for v in q["bias_position"]["ane"]], np.uint16)
    o1 = np.array([m2_dot_bias(list(map(int, r)), [ONE, ONE], f16(2e4)) for r in x1], np.uint16)
    x2 = np.random.default_rng(1).integers(0x3000, 0x5000, (32, 4)).astype(np.uint16)
    a2, d2 = _run_ane(af.input(x2.shape).linear(np.ones((1, 4), np.float16), bias=np.array([1.37], np.float32)) * -2.5, x2, repeats)
    o2 = np.array([fp16_mul_away(m2_dot_bias(list(map(int, r)), [ONE] * 4, f16(1.37)), f16(-2.5)) for r in x2], np.uint16)
    assert q["bias_then_scale_mismatches"] == 0
    x3 = np.array([[f16(2e4), f16(2e4), 0xFC00, 0], [f16(2e4), f16(2e4), 0x7C00, 0],
                   [0xFC00, f16(2e4), f16(2e4), 0], [f16(-2e4), f16(-2e4), 0x7C00, 0]], np.uint16)
    a3, d3 = _run_ane(af.input(x3.shape) @ np.ones((4, 1), np.float16), x3, repeats)
    m3 = np.array([f16(v) for v in q["overflow_then_inf"]["ane"]], np.uint16)
    o3 = np.array([m2_dot(list(map(int, r)), [ONE] * 4) for r in x3], np.uint16)
    return _summarize([(a1[:, 0], m1, o1, d1), (a2[:, 0], o2, o2, d2), (a3[:, 0], m3, o3, d3)])


def _replay_activations(repeats: int, quick: bool) -> dict[str, dict]:
    mac_in = np.array([m2_dot([b], [ONE]) for b in range(65536)], dtype=np.uint16)
    out: dict[str, dict] = {}
    for act in (("relu", "gelu") if quick else ACTS):
        d = np.load(VECTORS / f"act_{act}.npz"); xs = d["x"].reshape(16, 4096)
        stand, det_s = _run_ane(getattr(af.input(xs.shape), act)(), xs, repeats)
        stand = stand.reshape(-1)
        orc_s = np.array([activation(act, int(b)) for b in d["x"]], dtype=np.uint16)
        out[f"act_{act}_standalone"] = _summarize([(stand, d["standalone"], orc_s, det_s)])
        fused, det_f = _run_ane(getattr(af.input((16, 4096, 1)) @ np.array([[1.0]], np.float16), act)(), xs.reshape(16, 4096, 1), repeats)
        fused = fused.reshape(-1)
        out[f"act_{act}_fused"] = _summarize([(fused, d["fused_after_matmul"], orc_s[mac_in], det_f)],
                                             fused_vs_host_standalone_mac_mismatches=int((fused != stand[mac_in]).sum()))
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Replay M2 silicon vectors on the host Mac ANE and compare bit-for-bit.")
    ap.add_argument("--quick", action="store_true", help="Run a fast smoke subset across all vector categories.")
    ap.add_argument("--repeats", type=int, default=5, help="Repetitions per graph for determinism checks (default: 5).")
    ap.add_argument("--out", type=Path, help="Optional path to write sanitized JSON summary.")
    args = ap.parse_args()
    repeats = max(1, min(args.repeats, 2) if args.quick else args.repeats)
    meta = _host_meta()
    prods, matmuls, convs = _replay_mac_npz(repeats, args.quick)
    epi_bias, epi_scale = _replay_epi(repeats, args.quick)
    cats = {"m2_probes": _replay_probes(repeats, args.quick), "m2_products": prods, "step2_matmul": matmuls,
            "step2_conv": convs, "epi_bias": epi_bias, "epi_scale": epi_scale,
            "open_questions": _replay_open_questions(repeats), **_replay_activations(repeats, args.quick)}
    sum_side = lambda s: {"exact": sum(c[s]["exact"] for c in cats.values()),
                          "mismatches": sum(c[s]["mismatches"] for c in cats.values()),
                          "finite_mismatches": sum(c[s]["finite_mismatches"] for c in cats.values()),
                          "special_mismatches": sum(c[s]["special_mismatches"] for c in cats.values()),
                          "max_ulp": max(c[s]["max_ulp"] for c in cats.values())}
    totals = {"outputs": sum(c["outputs"] for c in cats.values()), "deterministic": all(c["deterministic"] for c in cats.values()),
              "vs_m2": sum_side("vs_m2"), "vs_oracle": sum_side("vs_oracle")}
    cores = f"{meta['ane_cores']} cores" if meta["ane_cores"] is not None else "unknown cores"
    print(f"ANE {meta['ane_arch']} ({cores})  chip={meta['chip']}  macOS {meta['macos']}  aneforge {meta['aneforge']}\n")
    print(f"{'category':24} {'outputs':>8}  {'vs_M2 exact (fin/spec, ulp)':>30}  {'vs_oracle exact (fin/spec, ulp)':>32}  det")
    for name, c in {**cats, "TOTAL": totals}.items():
        m2, oc = c["vs_m2"], c["vs_oracle"]
        s1 = f"{m2['exact']}/{c['outputs']} ({m2['finite_mismatches']}/{m2['special_mismatches']}, {m2['max_ulp']})"
        s2 = f"{oc['exact']}/{c['outputs']} ({oc['finite_mismatches']}/{oc['special_mismatches']}, {oc['max_ulp']})"
        print(f"{name:24} {c['outputs']:>8}  {s1:>30}  {s2:>32}  {'Y' if c['deterministic'] else 'N':>3}")
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(json.dumps({**meta, "repeats": repeats, "quick": args.quick, "categories": cats, "totals": totals}, indent=2) + "\n")


if __name__ == "__main__":
    main()
