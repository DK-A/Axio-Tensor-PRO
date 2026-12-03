# Axio-Tensor PRO — Complete Beginner's Guide (0% Prior Knowledge Needed)

**Board Used:** Digilent Arty S7-50 (Xilinx Spartan-7 `xc7s50csga324-1`)  
**Host Connection:** Laptop / Raspberry Pi via Micro-USB (`COM7` at `2,000,000` baud)  
**Verified Status:** 100% Bit-Exact on Physical FPGA Silicon (`1,000 / 1,000` tests passed)

---

## 1. What Is This Project in One Sentence?
Instead of making a power-hungry laptop or Raspberry Pi CPU do thousands of repetitive AI math steps one by one, **Axio-Tensor PRO** sends the AI math to a custom **`4×4` grid of 16 hardware multipliers** built inside an **Arty S7-50 FPGA chip**, which finishes an entire math block in **11 clock ticks (`110 nanoseconds`)** using only **`0.147 Watts`**.

---

## 2. Why Do We Need This? (The Problem & The Simple Analogy)

### What AI / CNNs Actually Do
When an AI model (like a camera object detector or a voice wake-word recognizer) runs, over **90% of its work** is multiplying two tables (matrices) of numbers together and adding them up:
- **Table A (Input):** Image pixels or audio features.
- **Table B (Weights):** Learned AI filter numbers.

To save memory and power, modern edge AI converts these numbers into small whole numbers called **`INT8`** (signed 8-bit integers from **`-128` to `+127`**).

### Why a Normal PC/CPU Wastes Energy
A normal CPU is like **one very fast chef** working in a giant kitchen (`~15 Watts`):
- It spends most of its time reading instructions, checking caches, and running the operating system (Windows/Linux).
- For every multiplication, it fetches numbers from memory, calculates, and writes back to memory.

### How Our FPGA Solves It
An **FPGA (Field-Programmable Gate Array)** has no Windows or Linux inside it. We wire the silicon directly into a **factory assembly line** (called a **Systolic Array**) of **16 specialized workers (Processing Elements / PEs)** arranged in a **`4×4` grid**:
- All 16 workers multiply and add **at the exact same time**.
- Numbers pass directly from neighbor to neighbor ("pass-the-parcel"), so there is no wasted trip back to RAM.

---

## 3. What Are We Giving as Input? (With an Example)

We give the FPGA **two `4×4` tables of `INT8` numbers** (each number fits in `1 byte`, values `-128` to `+127`):

- **Matrix `A` (`4×4` = `16 bytes`):** Input numbers (for example, row 0 is `[42, 121, -110, 90]`).
- **Matrix `B` (`4×4` = `16 bytes`):** Weight numbers (for example, col 0 is `[106, 101, -13, -33]`).

### How It Travels Over the USB Cable
Python on the PC (`sw/protocol.py`) wraps those `32` data bytes into a **`39`-byte packet**:

| Part of Packet | Size | Meaning in Plain English |
| :--- | :---: | :--- |
| **Start Byte (`0xAA`)** | `1 B` | "Wake up FPGA, a new message is starting!" |
| **Command (`CMD`)** | `1 B` | Tells the FPGA what to do (`0x01` = Compute, `0x02` = Benchmark, `0x03` = Reset). |
| **Size (`N`)** | `1 B` | Matrix grid size (`4` for `4×4`). |
| **Flags (`acc_keep`)** | `1 B` | `0` = Start fresh; `1` = Keep adding onto the previous answer (for big AI layers!). |
| **Length (`LEN`)** | `2 B` | How many data bytes are coming (`32` bytes). |
| **Payload (`A` + `B`)** | `32 B` | The `16` bytes of Matrix `A` followed by `16` bytes of Matrix `B`. |
| **Checksum (`CRC-8`)** | `1 B` | Error-check code (`0x07` polynomial) so corrupted USB data is caught immediately. |

---

## 4. What Process Happens Inside the FPGA Step-by-Step?

Once those `39` bytes arrive on the Arty S7-50 USB port (`COM7` at `2,000,000` bits/sec):

1. **Receiving Bytes (`uart_rx.sv`):**  
   The UART receiver listens to the serial wire (`uart_rx`, pin `V12`) and converts electrical pulses back into `8`-bit bytes.
2. **Checking for Errors (`crc8.sv`):**  
   A hardware math checker calculates the `CRC-8` checksum as bytes arrive. If even 1 bit got corrupted on the cable, the FPGA flags an error and refuses to compute garbage.
3. **Storing the Tables (`matrix_buffer.sv`):**  
   Matrix `A` and Matrix `B` are saved into fast on-chip memory (`Bank 0` or `Bank 1` in ping-pong mode, so the next tile can load while the current tile computes).
4. **Lining Up the Data Diagonally (`skew_buffer.sv`):**  
   Because data flows across the `4×4` grid like a wave, Row 0 enters immediately, Row 1 waits `1` tick, Row 2 waits `2` ticks, and Row 3 waits `3` ticks (same for Columns 0–3). This guarantees the right numbers collide at the exact right PE!
5. **Parallel Multiply & Add (`systolic_array.sv` + `pe.sv`):**  
   - Matrix `A` flows **Left → Right**; Matrix `B` flows **Top → Bottom**.
   - Each of the `16` PEs uses a hardened Xilinx **`DSP48E1`** multiplier to compute `A × B` (which stays safely in `[-16,256, +16,384]`) and adds it into its own **32-bit `INT32` accumulator** (`acc_reg`).
   - A special signal **`acc_en`** travels through the grid alongside the data so every PE adds **exactly `4` times** (`K = 4`) and never adds invalid zeros while the wave drains.
   - An on-chip **`cycle_timer`** counts the exact hardware clock ticks: **`11` cycles = `110 nanoseconds`** (`10` compute/wave cycles + `1` latch cycle).
6. **Packaging & Sending Back (`output_fifo.sv` + `uart_tx.sv`):**  
   The `16` finished `INT32` answers (`4` bytes each = `64 bytes`) are latched into a queue (`output_fifo`) and sent back to the PC inside a **`73`-byte response packet**:
   `[0x55] + [Status] + [Hardware Cycle Count (4 B)] + [Length (2 B)] + [64 B Result Matrix C] + [CRC-8]`

### What About Big CNN Layers (Like MobileNetV2 `16×9×16`)?
Real AI layers are bigger than `4×4`. So Python (`sw/live_judge_demo.py`) chops a big layer into `4×4` tiles (`48` tiles for MobileNetV2, `128` tiles for Keyword Spotting). On tiles along the `K` dimension, it sets **`acc_keep = 1`**, telling the FPGA: *"Do not clear your accumulators—keep adding this new chunk onto your running total!"*

---

## 5. Every Signal & Variable Explained Simply

### A. Physical Board Signals & Pins (`constrs/arty_s7.xdc`)

| Signal Name | Board Pin | Direction | What It Means in Plain English |
| :--- | :---: | :---: | :--- |
| **`clk`** | `R2` | Input | The `100 MHz` heartbeat clock (`100,000,000` ticks per second; `1` tick = `10 ns`). |
| **`rst_n`** | `C18` | Input | Active-low reset wired to the **`RESET` (`CK_RST`)** button (`1` = normal run, `0` = reset). |
| **`uart_rx`** | `V12` | Input | Serial wire carrying data **from PC → FPGA**. |
| **`uart_tx`** | `R12` | Output | Serial wire carrying results **from FPGA → PC**. |
| **`led[3:0]`** | `E18, F13, E13, H14` | Output | 4 green LEDs showing the current FSM step (`0000` when idle). |
| **`rgb_led_g`** | `G17` | Output | Green part of `LD0`: glows **Green** when FPGA is ready with no errors. |
| **`rgb_led_b`** | `F15` | Output | Blue part of `LD0`: pulses **Blue** during the `110 ns` compute burst (`sa_en = 1`). |
| **`rgb_led_r`** | `J15` | Output | Red part of `LD0`: turns **Red** only if an arithmetic overflow ever happens. |

### B. Hardware Parameters (Compile-Time Settings)

| Parameter | Value | Meaning |
| :--- | :---: | :--- |
| **`N`** | `4` | Grid width/height (`4×4 = 16` PEs on board; supports `2, 4, 8`). |
| **`K`** | `4` | Number of multiply-add steps per tile (`4`). |
| **`DATA_WIDTH`** | `8` | Each input number is `8` bits (`INT8`). |
| **`ACC_WIDTH`** | `32` | Each output accumulator is `32` bits (`INT32`) so it doesn't overflow. |
| **`CLOCKS_PER_BIT`** | `50` (`10` in sim) | `100 MHz / 2,000,000 baud = 50` clock ticks per UART bit. |
| **`DOUBLE_BUFFER_EN`** | `1` | Turns on dual-bank (`Bank 0` / `Bank 1`) ping-pong memory. |

### C. Key Internal Variables (`fsm_controller.sv`, `pe.sv`, `axio_tensor_top.sv`)

| Variable | Plain-English Role |
| :--- | :--- |
| **`state`** | Tracks which step the controller is on (`ST_IDLE`, `ST_PARSE_HDR`, `ST_LOAD_PAYLOAD`, `ST_CHECK_CRC`, `ST_START_COMP`, `ST_COMPUTE`, `ST_LATCH_DRAIN`, `ST_SEND_RESP_HDR`, `ST_DRAIN_FIFO`, `ST_SEND_CRC`). |
| **`rx_byte` / `rx_valid`** | Holds the latest incoming byte from USB and pulses `1` for one clock tick when ready. |
| **`tx_byte` / `tx_valid` / `tx_ready`** | Holds the outgoing byte to USB and coordinates handshaking so no byte is dropped. |
| **`calculated_crc` / `rx_crc_reg`** | Hardware-computed checksum vs. the checksum sent by the PC. |
| **`comp_cycle_cnt`** | Counts active compute ticks (`0` to `9` for `N=4, K=4`). |
| **`cycle_timer` (`hw_cycle_count`)** | Counts total compute ticks (`11`) and sends this number back to the PC. |
| **`sa_en`** | Master "Go!" signal that shifts data through the skew buffers and systolic grid. |
| **`sa_acc_en`** | `4`-tick valid gate that travels through the grid so every PE adds only valid pairs. |
| **`sa_clr_acc` / `sa_acc_keep`** | `1` clears old totals before starting; `acc_keep=1` keeps old totals for multi-tile layers. |
| **`skewed_a` / `skewed_b`** | Diagonally staggered input wires entering the top and left edges of the `4×4` grid. |
| **`mult_reg`** | Inside each PE: stores the `16`-bit result of `in_a × in_b`. |
| **`acc_reg`** | Inside each PE: stores the `32`-bit running total `C[row][col]`. |
| **`fifo_dout` / `fifo_empty`** | Streams the `64` result bytes out of the queue one by one to `uart_tx`. |

---

## 6. What Results Did We Get from the Physical Arty S7-50 Board?

All numbers below were measured **live** on your **Digilent Arty S7-50 (`xc7s50_0`, `COM7`)**:

### A. Real FPGA Silicon Utilization & Power (`vivado/build_output/`)
- **Slice LUTs (Logic):** `1,474 / 32,600` (**`4.52%`**)
- **Slice Registers (Flip-Flops):** `1,459 / 65,200` (**`2.24%`**)
- **DSP48E1 Math Slices:** `64 / 120` (**`53.33%`**)
- **I/O Pins:** `11 / 210` (**`5.24%`**)
- **Timing Margin (WNS):** **`+1.082 ns`** (positive slack = runs cleanly at `100 MHz`)
- **Total On-Chip Power:** **`0.147 W`** (`0.075 W` dynamic + `0.072 W` static)

### B. Live PC vs. Physical FPGA Benchmark (`sw/live_judge_demo.py`)

| Task | `4×4` Tiles | PC (Pure Python) | PC (NumPy C-Code) | FPGA Core (`100 MHz`) | FPGA + USB UART | Energy Efficiency Gain |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| **Micro-GEMM (`4×4×4`)** | `1` | `46.20 µs` | `2.14 µs` | **`110.0 ns`** (`11` ticks) | `12.46 ms` | **`2,052.8×`** |
| **MobileNetV2 Conv2D (`16×9×16`)** | `48` | `893.60 µs` | `3.78 µs` | **`5.28 µs`** | `764.82 ms` | **`75.6×`** |
| **Keyword Spotting FC (`32×16×16`)** | `128` | `11.19 ms` | `8.73 µs` | **`14.08 µs`** | `2,128.15 ms` | **`65.5×`** |

### C. Bit-Exact Verification (`sw/hardware_validator.py`)
- **8/8 Directed Corner Tests** (`0×0`, Identity, `+127×+127`, `-128×-128`, `-128×+127`, etc.): **ALL PASS** (`11` cycles each).
- **1,000 Random `4×4` Matrices on Physical FPGA (`COM7`):** Completed in `16.012 s` (`62.5` inferences/sec), **100% Bit-Exact**:
  - **NumPy Golden SHA-256:** `c3ebfbf45504d012ce5bf11f98a207b343a102e528dee88545b199961e97565f`
  - **Physical FPGA SHA-256:** `c3ebfbf45504d012ce5bf11f98a207b343a102e528dee88545b199961e97565f`

### Key Honest Takeaway
- Over a slow `2 Mbaud` USB-UART cable, sending bytes back and forth takes `~12–16 ms` per tile—so **single tiny matrices** are faster on a PC CPU.
- Inside the FPGA silicon, however, the accelerator finishes a `4×4` tile in **`110 ns`** using **`0.147 W`** instead of **`15 W`** on a PC—giving **`65.5×` to `75.6×` better energy efficiency (`GOPS/Watt`)** on real TinyML layers.
