# Axio-Tensor PRO — Complete Testbench Verification, FPGA Implementation & Output Validation Report

**Target Hardware:** Digilent Arty S7-50 (Xilinx Spartan-7 `xc7s50csga324-1`) @ `100 MHz`  
**Host Link:** USB-UART (`COM7` @ `2,000,000` baud, `CRC-8` protected)  
**Repository:** [https://github.com/DK-A/Axio-Tensor-PRO](https://github.com/DK-A/Axio-Tensor-PRO)

---

## Part 1: Testbench & Verification Architecture

To avoid circular verification (where a script only checks itself), **Axio-Tensor PRO** uses a **4-layer verification flow** combining independent software golden models, black-box UART-driven RTL simulation, embedded RTL assertions, and 6-class mutation fault injection.

### 1.1 Dual Golden Reference Models (`sw/golden_model.py`)
Before testing any hardware, two independent `INT8 → INT32` reference implementations are cross-checked:
1. **`pure_python_gemm()`**: Explicit triple-nested scalar integer loops (`r`, `c`, `step_k`), enforcing signed `INT8` operand bounds `[-128, +127]`, exact product bounds `[-16,256, +16,384]`, and 32-bit two's-complement wrap-around (`acc & 0xFFFFFFFF`).
2. **`numpy_gemm()`**: Vectorized `np.matmul(..., dtype=np.int32)`.
3. **Result:** `500 / 500` random `4×4` matrices (`seed = 42`) match **100% bit-for-bit**.

### 1.2 Full-Chip UART-Driven RTL Testbench (`tb/tb_systolic_top.sv`)
Instantiates the complete top-level DUT (`axio_tensor_top`, `N=4, K=4, CLOCKS_PER_BIT=10`) and stimulates it **strictly through its serial pins (`uart_rx`, `uart_tx`)**—identical to physical board operation:
- **Packet Framing Verified:**
  - **Command IN (`39` bytes):** `1 B` `SOF (0xAA)` + `5 B` Header (`CMD`, `N`, `FLAGS`, `LEN_H`, `LEN_L`) + `32 B` Payload (`16 B` Matrix `A` + `16 B` Matrix `B`) + `1 B` `CRC-8 (0x07)`.
  - **Response OUT (`73` bytes):** `8 B` Header (`SOF = 0x55`, `STATUS`, `4 B` `cycle_timer`, `2 B` `LEN`) + `64 B` Payload (`16 × INT32`) + `1 B` `CRC-8 (0x07)`.
- **Test 1 — Identity Matrix (`A × I = A`):**
  - Sends `a[r][c] = r*15 - c*8 + 10` and `4×4` Identity matrix `B = I`.
  - Verifies hardware cycle counter `cycles == K + 2N - 1 = 11` (`110 ns` at `100 MHz`) and `c_hw == c_exp` bit-for-bit across all `16` elements (`[PASS]`).
- **Test 2 — Two's-Complement Asymmetry (`-128 × -128`):**
  - Fills `A` and `B` with `-128` (minimum signed `INT8`).
  - Each step yields `(-128) × (-128) = +16,384`; across `K = 4` steps, verifies `c_hw[0][0] == 65,536` (`[PASS]`).
- **Simulation Output:** `VERIFICATION RESULT: 2/2 Tests Passed Bit-Exactly without SVA Errors` (waveform saved in `tb_sim.wdb` and exported to `axio_tensor_pro.vcd`).

### 1.3 PE Unit & Assertion Testbench (`tb/tb_mutation_test.sv`)
Directly exercises `pe.sv` to verify:
- **Mutation Test 1:** Synchronous accumulator clear (`clr_acc = 1` zeroes `acc_out` in `1` cycle).
- **Mutation Test 2:** Extreme signed `INT8` product bounds (`-128 × -128 = +16,384` and `-128 × +127 = -16,256`).

### 1.4 Embedded Assertion-Based Verification (ABV)
Seven continuous assertions are embedded inside the RTL guarded by `` `ifndef SYNTHESIS `` (stripped during Vivado synthesis for **zero LUT/FF area overhead**):

| Module | Assertion / Check | Condition Enforced |
| :--- | :--- | :--- |
| `rtl/pe.sv` | Product Bound Check | `(mult_reg >= -16256) && (mult_reg <= 16384)` |
| `rtl/pe.sv` | Synchronous Clear Check | `acc_reg == 0` 1 cycle after `clr_acc && !acc_keep` |
| `rtl/pe.sv` | Pipeline Forwarding Check | `reg_a == $past(in_a)` and `reg_b == $past(in_b)` when `en=1` |
| `rtl/fsm_controller.sv` | UART TX Handshake | `tx_valid` never drops before `tx_ready` |
| `rtl/fsm_controller.sv` | Compute Window Timing | FSM enters `ST_LATCH_DRAIN` at exact cycle `K + 2N - 2` |
| `rtl/output_fifo.sv` | FIFO Underflow Guard | `!(rd_en && empty)` |
| `rtl/output_fifo.sv` | FIFO Pointer Bound | `rd_ptr <= TOTAL_BYTES` |

### 1.5 6-Class Mutation Testing (`sw/verification_engine.py`)
Proves the verification suite actually traps real hardware faults (`6/6 = 100%` caught):

| Class | Injected Fault | Detection Mechanism | Status |
| :---: | :--- | :--- | :---: |
| **M1** | Multiplier sign bit (bit 15) inverted | Directed Boundary Suite | **CAUGHT** |
| **M2** | Multiplier lower 2 LSBs zeroed (`& ~0x03`) | 1,000-Matrix Seeded Regression | **CAUGHT** |
| **M3** | Accumulator reset suppressed (`clr_acc` ignored) | ABV `assert_clr_acc` | **CAUGHT** |
| **M4** | Skew buffer row 1 timing off by 1 cycle | Matrix Output Diff | **CAUGHT** |
| **M5** | `tx_valid` dropped before `tx_ready` | ABV `assert_tx_handshake` | **CAUGHT** |
| **M6** | Output FIFO read while empty | ABV `assert_no_underflow` | **CAUGHT** |

### 1.6 Real RTL Timing Bug Caught During Verification
During initial `tb_systolic_top.sv` runs, Test 2 (`-128 × -128`) passed while Test 1 (Identity Matrix) failed with Column 0 = `0`. The testbench exposed two bugs:
1. PEs were accumulating during all `10` active/drain cycles instead of only `K = 4` valid inner products → fixed by propagating an `acc_en` valid token through the systolic mesh (`systolic_array.sv`, `pe.sv`).
2. `sa_acc_en` was registered inside `ST_COMPUTE`, arriving 1 cycle late at `PE[0][0]` → fixed by pre-asserting `sa_acc_en` in `ST_START_COMP` (`fsm_controller.sv`).

---

## Part 2: FPGA Implementation (Digilent Arty S7-50)

### 2.1 Constraints & Pin Mapping (`constrs/arty_s7.xdc`)
| Signal | Package Pin | I/O Standard | Purpose |
| :--- | :---: | :---: | :--- |
| `clk` | `R2` | `SSTL135` | `100 MHz` system clock (`10.0 ns` period) |
| `rst_n` | `C18` | `LVCMOS33` | Active-low `RESET` (`CK_RST`) push-button |
| `uart_rx` | `V12` | `LVCMOS33` | FTDI USB-UART Host TX → FPGA RX (`2 Mbaud`, `50` clks/bit) |
| `uart_tx` | `R12` | `LVCMOS33` | FTDI USB-UART FPGA TX → Host RX |
| `led[3:0]` | `E18, F13, E13, H14` | `LVCMOS33` | FSM state monitor (`0000` in `ST_IDLE`) |
| `rgb_led_r/g/b` | `J15, G17, F15` | `LVCMOS33` | `LD0` status: Green = Ready, Blue = Compute (`sa_en`), Red = Overflow |

### 2.2 Vivado 2023.1 Build & Flashing Flow
- **GUI Project (`vivado/create_vivado_project.tcl`):** Generates `vivado/axio_tensor_pro_proj/axio_tensor_pro.xpr` for `xc7s50csga324-1` (`N=4, K=4`).
- **Bitstream Build (`vivado/build_bitstream.tcl`):** Runs non-project `synth_design`, `opt_design`, `place_design`, `route_design`, timing/utilization/power reporting, and `write_bitstream` → outputs `vivado/build_output/axio_tensor_top.bit` (`2,192,123` bytes, `0` DRC errors).
- **JTAG Programming (`vivado/program_fpga.tcl`):** Connects to `hw_server`, detects `xc7s50_0`, and flashes `axio_tensor_top.bit` (`End of startup status: HIGH`).

### 2.3 Measured Post-Route Utilization, Timing & Power (`xc7s50csga324-1`, `4×4`)
From `vivado/build_output/utilization.rpt`, `timing_summary.rpt`, and `power.rpt`:

| Resource / Metric | Used | Available | Utilization / Value |
| :--- | :---: | :---: | :--- |
| **Slice LUTs** | `1,474` | `32,600` | **`4.52%`** |
| **Slice Registers (Flip-Flops)** | `1,459` | `65,200` | **`2.24%`** |
| **DSP48E1 Slices** | `64` | `120` | **`53.33%`** |
| **Block RAM Tiles** | `0` | `75` | **`0.00%`** (distributed/reg storage) |
| **Bonded IOBs** | `11` | `210` | **`5.24%`** |
| **Worst Negative Slack (WNS)** | — | — | **`+1.082 ns`** (Timing Closed @ `100 MHz`) |
| **Total On-Chip Power (XPE)** | — | — | **`0.147 W`** (`0.075 W` Dynamic + `0.072 W` Static) |

---

## Part 3: Live Physical Output Validation (`COM7` @ `2,000,000` Baud)

### 3.1 1,000-Matrix Physical Silicon SHA-256 Proof (`sw/hardware_validator.py`)
Executed live against the programmed `xc7s50_0` over `COM7`:
- **Directed Boundary Suite:** `8 / 8` corner cases (`0×0`, Identity, `+127×+127`, `-128×-128`, `-128×+127`, checkerboard `+127/-128`, sparse impulse, zero-cancellation) all **`[PASS]`** with hardware cycle count = **`11` cycles** (`110 ns`).
- **1,000 Seeded Random Regressions (`seed = 42`):**
  - Elapsed time: **`16.012 s`** (`62.5` inferences/sec over 2 Mbaud UART).
  - **NumPy Golden SHA-256:** `c3ebfbf45504d012ce5bf11f98a207b343a102e528dee88545b199961e97565f`
  - **Physical FPGA SHA-256:** `c3ebfbf45504d012ce5bf11f98a207b343a102e528dee88545b199961e97565f`
  - **Verdict:** **`[FINAL VERDICT] BIT-EXACT HARDWARE MATCH CONFIRMED!`**

### 3.2 Live PC vs. Physical FPGA TinyML Benchmark (`sw/live_judge_demo.py`)
Executes full multi-tile CNN and FC layers on physical silicon using hardware `acc_keep=True`:

| Workload (`M×K×N`) | `4×4` Tiles | PC (Python) | PC (NumPy) | FPGA Core (`100 MHz`) | FPGA + UART (`2 Mbaud`) | FPGA `GOPS/W` | Eff. Gain vs. PC | Match |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| **Micro-GEMM (`4×4×4`)** | `1` | `46.20 µs` | `2.14 µs` | **`110.0 ns`** (`11` cyc) | `12.46 ms` | `8.19` | **`2,052.8×`** | **PASS** |
| **MobileNetV2 Conv2D (`16×9×16`)** | `48` | `893.60 µs` | `3.78 µs` | **`5.28 µs`** (`528` cyc) | `764.82 ms` | `6.15` | **`75.6×`** | **PASS** |
| **Keyword Spotting FC (`32×16×16`)** | `128` | `11.19 ms` | `8.73 µs` | **`14.08 µs`** (`1,408` cyc) | `2,128.15 ms` | `8.19` | **`65.5×`** | **PASS** |

### 3.3 Non-Hardcoded Hardware Proof
- **Pre-Flash Timeout Check:** Running `hardware_validator.py` before flashing `axio_tensor_top.bit` fails with `TimeoutError: Hardware response timed out! Received 0/73 bytes.`
- **Live Reset (`CK_RST`, pin `C18`) Check:** Holding `RESET` on the Arty S7-50 during `live_judge_demo.py` immediately halts responses (`0/73 bytes`); releasing `RESET` restores `100%` bit-exact operation.
- **USB Disconnect Check:** Unplugging micro-USB `J10` immediately reports `[ERROR] No Arty S7 FPGA serial port detected.`
