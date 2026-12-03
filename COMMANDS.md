# Axio-Tensor PRO — Command Reference Cheat Sheet

**Board:** Digilent Arty S7-50 (`xc7s50csga324-1`)  
**Workspace:** `f:\HACKATHONS\Vconnect`  
**Link:** USB-UART (`COM7` @ `2,000,000` baud)

---

## 1. Live Physical FPGA Demo (For Judges)

### PC vs. Physical FPGA Inference & Efficiency Comparison
Runs a live `4×4` INT8 matrix multiply, MobileNetV2 Conv2D (`16×9×16`, `48` tiles), and Keyword Spotting FC (`32×16×16`, `128` tiles) on your PC and physical Arty S7-50:
```powershell
python f:\HACKATHONS\Vconnect\sw\live_judge_demo.py
```
*Tip: Hold down the **`RESET` (`CK_RST`)** button on the Arty S7-50 while running this command to prove it freezes (`TimeoutError: Received 0/73 bytes`) and is not hardcoded.*

### 1,000-Matrix Physical Hardware SHA-256 Verification
Runs `8` directed corner cases + `1,000` random `4×4` matrices on physical silicon and verifies identical `SHA-256` digests:
```powershell
python f:\HACKATHONS\Vconnect\sw\hardware_validator.py --iterations 1000
```

---

## 2. FPGA Utilization, Power & Timing Reports

### One-Liner Hardware Utilization & Power Summary
Prints Slice LUTs (`4.52%`), Flip-Flops (`2.24%`), DSP48E1s (`53.33%`), IOs (`5.24%`), and On-Chip Power (`0.147 W`):
```powershell
python -c "u=open(r'f:\HACKATHONS\Vconnect\vivado\build_output\utilization.rpt').read().splitlines(); p=open(r'f:\HACKATHONS\Vconnect\vivado\build_output\power.rpt').read().splitlines(); keys=('| Slice LUTs  ','| Slice Registers  ','| Block RAM Tile ','| DSPs ','| Bonded IOB '); print('\n'.join([l for l in u if l.startswith(keys)] + [l for l in p if any(k in l for k in ('Total On-Chip Power','Dynamic (W)','Device Static (W)'))]))"
```

### View Full Vivado Post-Route Reports
```powershell
type f:\HACKATHONS\Vconnect\vivado\build_output\utilization.rpt
type f:\HACKATHONS\Vconnect\vivado\build_output\utilization_hierarchical.rpt
type f:\HACKATHONS\Vconnect\vivado\build_output\power.rpt
type f:\HACKATHONS\Vconnect\vivado\build_output\timing_summary.rpt
```

---

## 3. Vivado Build, Flashing & Project GUI

### Flash Bitstream onto Arty S7-50 (JTAG)
Run this if the board was unplugged/unpowered:
```powershell
G:\Xilinx\Vivado\2023.1\bin\vivado.bat -mode batch -source f:\HACKATHONS\Vconnect\vivado\program_fpga.tcl
```

### Rebuild Arty S7-50 Bitstream & Post-Route Reports
```powershell
cd f:\HACKATHONS\Vconnect
G:\Xilinx\Vivado\2023.1\bin\vivado.bat -mode batch -source vivado\build_bitstream.tcl -tclargs xc7s50csga324-1 4
```

### Open Full Vivado GUI Project (`axio_tensor_pro.xpr`)
```powershell
f:\HACKATHONS\Vconnect\open_vivado_project.bat
```

### Run 18-Point Out-of-Context Vivado P&R DSE Sweep (Optional, ~40 min)
```powershell
cd f:\HACKATHONS\Vconnect
G:\Xilinx\Vivado\2023.1\bin\vivado.bat -mode batch -source vivado\run_sweep.tcl
```

---

## 4. Simulation & Waveforms

### Open Waveform in Vivado Simulator GUI (One-Click)
```powershell
f:\HACKATHONS\Vconnect\view_waveform.bat
```

### Run RTL Simulation in Terminal (`xvlog` + `xelab` + `xsim`)
```powershell
cd f:\HACKATHONS\Vconnect
G:\Xilinx\Vivado\2023.1\bin\xvlog.bat --sv rtl\*.sv tb\tb_systolic_top.sv
G:\Xilinx\Vivado\2023.1\bin\xelab.bat -debug typical tb_systolic_top -s tb_sim
G:\Xilinx\Vivado\2023.1\bin\xsim.bat tb_sim --runall
```

### Export Standard `.vcd` Waveform File (No Vivado Needed to View)
```powershell
cd f:\HACKATHONS\Vconnect
G:\Xilinx\Vivado\2023.1\bin\xsim.bat tb_sim -tclbatch f:/HACKATHONS/Vconnect/vivado/export_vcd.tcl
```
*Output saved at `f:\HACKATHONS\Vconnect\axio_tensor_pro.vcd` (open in GTKWave or https://app.surfer-project.org).*

---

## 5. Offline Software, Mutation & DSE Verification

### Run Complete Verification, Tiling, DSE & Profiling Suite
```powershell
python f:\HACKATHONS\Vconnect\run_all.py
```

### Individual Python Modules
```powershell
python f:\HACKATHONS\Vconnect\sw\verification_engine.py
python f:\HACKATHONS\Vconnect\sw\workload_tiler.py
python f:\HACKATHONS\Vconnect\sw\optimization_engine.py --fpga Arty_S7_50 --workload tinyml_conv2d
python f:\HACKATHONS\Vconnect\sw\benchmark_cpu.py
python f:\HACKATHONS\Vconnect\sw\visual_dashboard.py
```
