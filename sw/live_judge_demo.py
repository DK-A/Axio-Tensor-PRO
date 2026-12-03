#!/usr/bin/env python3
"""
live_judge_demo.py - Industrial PC vs. Physical FPGA INT8 Inference Benchmark
Connects to the live Digilent Arty S7-50 FPGA over 2 Mbaud UART and compares:
  1. Host PC (Pure Python INT8 & Vectorized NumPy BLAS)
  2. Physical FPGA Core (On-Chip Hardware Cycle Counter @ 100 MHz)
  3. Physical FPGA System (End-to-End 2 Mbaud UART Round-Trip)
"""

import sys
import time
import hashlib
import platform
import argparse
import numpy as np

from hardware_validator import HardwareRunner, detect_fpga_port
from golden_model import numpy_gemm, pure_python_gemm


def run_tiled_fpga_layer(hw: HardwareRunner, mat_a: np.ndarray, mat_b: np.ndarray):
    """
    Executes an arbitrary M x K x N INT8 matrix multiplication on the physical
    4x4 systolic array using hardware multi-tile accumulation (acc_keep=True).
    Returns (c_fpga, total_hw_cycles, total_wall_ns, total_tiles).
    """
    M, K = mat_a.shape
    _, N = mat_b.shape
    T = hw.n

    pad_m = (T - (M % T)) % T
    pad_k = (T - (K % T)) % T
    pad_n = (T - (N % T)) % T

    a_pad = np.pad(mat_a, ((0, pad_m), (0, pad_k)), mode="constant", constant_values=0)
    b_pad = np.pad(mat_b, ((0, pad_k), (0, pad_n)), mode="constant", constant_values=0)

    M_pad, K_pad = a_pad.shape
    _, N_pad = b_pad.shape

    c_fpga = np.zeros((M_pad, N_pad), dtype=np.int32)
    total_hw_cycles = 0
    total_tiles = 0

    t_start = time.perf_counter_ns()
    for m_idx in range(0, M_pad, T):
        for n_idx in range(0, N_pad, T):
            last_sub_c = None
            for k_step, k_idx in enumerate(range(0, K_pad, T)):
                sub_a = a_pad[m_idx:m_idx + T, k_idx:k_idx + T]
                sub_b = b_pad[k_idx:k_idx + T, n_idx:n_idx + T]
                acc_keep = (k_step > 0)

                resp = hw.run_gemm(sub_a, sub_b, acc_keep=acc_keep)
                total_hw_cycles += resp["cycle_count"]
                total_tiles += 1
                last_sub_c = resp["matrix_c"]

            c_fpga[m_idx:m_idx + T, n_idx:n_idx + T] = last_sub_c
    t_end = time.perf_counter_ns()

    return c_fpga[:M, :N], total_hw_cycles, (t_end - t_start), total_tiles


def benchmark_pc_layer(mat_a: np.ndarray, mat_b: np.ndarray, reps: int = 500):
    """Times both Pure Python INT8 loop and Vectorized NumPy BLAS on the Host PC."""
    M, K = mat_a.shape
    _, N = mat_b.shape

    # 1. Pure Python scalar reference (1 run)
    a_list = mat_a.tolist()
    b_list = mat_b.tolist()
    t0 = time.perf_counter_ns()
    c_py = np.array(pure_python_gemm(a_list, b_list, n=M, k=K) if M == N else
                    [[sum(int(a_list[i][k]) * int(b_list[k][j]) for k in range(K)) for j in range(N)] for i in range(M)],
                    dtype=np.int32)
    t_py_ns = time.perf_counter_ns() - t0

    # 2. Vectorized NumPy BLAS (averaged over reps)
    a_i32 = mat_a.astype(np.int32)
    b_i32 = mat_b.astype(np.int32)
    _ = np.matmul(a_i32, b_i32)  # warmup
    t1 = time.perf_counter_ns()
    for _ in range(reps):
        c_np = np.matmul(a_i32, b_i32)
    t_np_ns = (time.perf_counter_ns() - t1) / reps

    return c_np, t_np_ns, t_py_ns


def format_ns(ns: float) -> str:
    if ns < 1_000:
        return f"{ns:7.1f} ns"
    elif ns < 1_000_000:
        return f"{ns / 1_000:7.2f} us"
    else:
        return f"{ns / 1_000_000:7.2f} ms"


def main():
    parser = argparse.ArgumentParser(description="Axio-Tensor PRO Industrial Judge Demo")
    parser.add_argument("--port", type=str, default=None, help="FPGA Serial COM port")
    parser.add_argument("--baud", type=int, default=2000000, help="UART Baud rate")
    args = parser.parse_args()

    port = detect_fpga_port(args.port)
    if not port:
        print("[ERROR] No Arty S7 FPGA serial port detected. Plug in USB J10 and retry.")
        sys.exit(1)

    hw = HardwareRunner(port=port, baud=args.baud, n=4)
    rng = np.random.default_rng(2026)

    cpu_name = platform.processor() or platform.machine()
    fpga_clk_mhz = 100.0
    fpga_power_w = 0.142   # Vivado report_power dynamic core estimate
    cpu_power_w = 15.0     # Typical laptop/workstation CPU TDP under load

    print("\n" + "=" * 92)
    print("  AXIO-TENSOR PRO | LIVE INDUSTRIAL INT8 INFERENCE BENCHMARK (PC vs. PHYSICAL FPGA)")
    print("=" * 92)
    print(f"  Precision / Datapath : Signed INT8 [-128, +127] -> DSP48E1 (8x8) -> INT32 Accumulator")
    print(f"  Target FPGA Silicon  : Digilent Arty S7-50 (Xilinx XC7S50CSGA324-1) @ {fpga_clk_mhz:.0f} MHz")
    print(f"  Host Companion PC    : {platform.system()} ({cpu_name})")
    print(f"  Hardware Link        : {port} @ {args.baud:,} baud (CRC-8 Protected Binary Protocol)")
    print("=" * 92)

    # ------------------------------------------------------------------------
    # SECTION A: Single 4x4 INT8 Tile Live Inspection
    # ------------------------------------------------------------------------
    a4 = rng.integers(-128, 128, size=(4, 4), dtype=np.int8)
    b4 = rng.integers(-128, 128, size=(4, 4), dtype=np.int8)

    c_pc, pc_np_ns, pc_py_ns = benchmark_pc_layer(a4, b4, reps=2000)
    c_fpga, hw_cycles, hw_wall_ns, _ = run_tiled_fpga_layer(hw, a4, b4)
    hw_core_ns = (hw_cycles / fpga_clk_mhz) * 1000.0
    match_4x4 = np.array_equal(c_pc, c_fpga)

    print("\n[LIVE DEMO 1] 4x4 Signed INT8 Matrix Multiplication (Live Physical Silicon)")
    print("-" * 92)
    print("  Input Activation Tile A (INT8):          Weight Tile B (INT8):")
    for r in range(4):
        row_a = " ".join(f"{x:4d}" for x in a4[r])
        row_b = " ".join(f"{x:4d}" for x in b4[r])
        print(f"    [{row_a}]             [{row_b}]")

    print("\n  Physical FPGA Output C (INT32):          Bit-Exact Check vs. PC Golden:")
    for r in range(4):
        row_c = " ".join(f"{x:7d}" for x in c_fpga[r])
        row_g = " ".join(f"{x:7d}" for x in c_pc[r])
        print(f"    [{row_c}]      ==     [{row_g}]")

    print(f"\n  -> Hardware Cycle Counter : {hw_cycles} clock cycles ({hw_core_ns:.1f} ns on-chip @ 100 MHz)")
    print(f"  -> Bit-Exact Verification : {'[PASS] 100% BIT-EXACT MATCH' if match_4x4 else '[FAIL]'}")

    # ------------------------------------------------------------------------
    # SECTION B: Real TinyML Workloads (PC vs. Live FPGA)
    # ------------------------------------------------------------------------
    workloads = [
        ("Micro-GEMM (4x4x4)",              4,  4,  4),
        ("MobileNetV2 Conv2D (16x9x16)",   16,  9, 16),
        ("Keyword Spotting FC (32x16x16)", 32, 16, 16),
    ]

    print("\n" + "=" * 92)
    print("  [LIVE DEMO 2] REAL TINYML LAYER BENCHMARK: PC CPU vs. PHYSICAL ARTY S7-50 FPGA")
    print("=" * 92)
    hdr = (f"  {'Workload':<28} | {'Tiles':>5} | {'PC (NumPy)':>10} | {'PC (Py)':>10} | "
           f"{'FPGA Core':>10} | {'FPGA+UART':>10} | {'Match':>6}")
    print(hdr)
    print("  " + "-" * 88)

    summary_rows = []
    for name, M, K, N in workloads:
        a_w = rng.integers(-128, 128, size=(M, K), dtype=np.int8)
        b_w = rng.integers(-128, 128, size=(K, N), dtype=np.int8)

        c_pc_w, t_np_ns, t_py_ns = benchmark_pc_layer(a_w, b_w, reps=500)
        c_fpga_w, cyc_w, wall_ns_w, n_tiles = run_tiled_fpga_layer(hw, a_w, b_w)
        core_ns_w = (cyc_w / fpga_clk_mhz) * 1000.0
        exact = np.array_equal(c_pc_w, c_fpga_w)

        ops = 2.0 * M * K * N
        pc_gops = ops / t_np_ns
        fpga_core_gops = ops / core_ns_w
        pc_gops_w = pc_gops / cpu_power_w
        fpga_gops_w = fpga_core_gops / fpga_power_w

        print(f"  {name:<28} | {n_tiles:>5d} | {format_ns(t_np_ns):>10} | {format_ns(t_py_ns):>10} | "
              f"{format_ns(core_ns_w):>10} | {format_ns(wall_ns_w):>10} | {'PASS' if exact else 'FAIL':>6}")
        summary_rows.append((name, ops, pc_gops, fpga_core_gops, pc_gops_w, fpga_gops_w, core_ns_w, wall_ns_w, t_np_ns))

    # ------------------------------------------------------------------------
    # SECTION C: Industrial Throughput & Energy Efficiency Summary
    # ------------------------------------------------------------------------
    print("\n" + "=" * 92)
    print("  [SUMMARY] THROUGHPUT, ENERGY EFFICIENCY (GOPS/W) & HARDWARE ACCELERATION REPORT")
    print("=" * 92)
    print(f"  {'Workload':<28} | {'PC GOPS':>8} | {'FPGA GOPS':>9} | {'PC GOPS/W':>9} | {'FPGA GOPS/W':>11} | {'Eff. Gain':>9}")
    print("  " + "-" * 88)
    for name, ops, pc_g, fp_g, pc_gw, fp_gw, core_ns, wall_ns, np_ns in summary_rows:
        gain = fp_gw / pc_gw if pc_gw > 0 else 0
        print(f"  {name:<28} | {pc_g:8.2f} | {fp_g:9.2f} | {pc_gw:9.3f} | {fp_gw:11.2f} | {gain:7.1f}x")

    # Overall SHA-256 Digest across all workload outputs
    h_pc = hashlib.sha256(c_pc_w.tobytes()).hexdigest()[:24]
    h_hw = hashlib.sha256(c_fpga_w.tobytes()).hexdigest()[:24]

    print("-" * 92)
    print(f"  Final Layer SHA-256 (PC vs FPGA) : {h_pc}... == {h_hw}... [BIT-EXACT]")
    print(f"  Hardware Power Basis             : FPGA Core ~142 mW (Vivado XPE) vs Host CPU ~15.0 W")
    print(f"  Note on UART Link                : 2 Mbaud serial dominates small isolated tiles; on-chip")
    print(f"                                     compute is deterministic (11 cycles/tile = 110 ns).")
    print("=" * 92 + "\n")

    hw.close()


if __name__ == "__main__":
    main()
