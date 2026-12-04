#!/usr/bin/env python3
"""
record_complete_demo.py - Records a full-screen 1080p demo video combining:
  1. Live Arty S7-50 model_inference_demo.py (COM7)
  2. Live Arty S7-50 live_judge_demo.py (COM7)
  3. Live Arty S7-50 hardware_validator.py --iterations 1000 (COM7)
  4. Vivado Post-Route Utilization & Power Summary
  5. Vivado xsim RTL Simulation + Live Waveform Viewer GUI
"""

import os
import sys
import time
import threading
import subprocess
import tkinter as tk
from tkinter import scrolledtext
import numpy as np
import cv2
from PIL import ImageGrab

OUT_VIDEO = r"f:\HACKATHONS\Vconnect\Axio_Tensor_PRO_Complete_Demo.mp4"
WORKDIR   = r"f:\HACKATHONS\Vconnect"


class ScreenRecorder:
    def __init__(self, out_path: str, fps: float = 12.0):
        self.out_path = out_path
        self.fps = fps
        self.running = False
        self.frames = 0
        self.thread = None

    def start(self):
        self.running = True
        self.thread = threading.Thread(target=self._loop, daemon=True)
        self.thread.start()

    def _loop(self):
        fourcc = cv2.VideoWriter_fourcc(*"mp4v")
        writer = cv2.VideoWriter(self.out_path, fourcc, self.fps, (1920, 1080))
        period = 1.0 / self.fps
        while self.running:
            t0 = time.perf_counter()
            img = ImageGrab.grab()
            frame = cv2.cvtColor(np.array(img), cv2.COLOR_RGB2BGR)
            if frame.shape[1] != 1920 or frame.shape[0] != 1080:
                frame = cv2.resize(frame, (1920, 1080))
            writer.write(frame)
            self.frames += 1
            dt = time.perf_counter() - t0
            if dt < period:
                time.sleep(period - dt)
        writer.release()

    def stop(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=5.0)


def main():
    root = tk.Tk()
    root.title("AXIO-TENSOR PRO — Live Hardware & Vivado Verification Demo")
    root.attributes("-fullscreen", True)
    root.configure(bg="#0b0f17")

    header = tk.Label(
        root,
        text="  AXIO-TENSOR PRO  |  Digilent Arty S7-50 (XC7S50)  |  Live COM7 @ 2 Mbaud + Vivado 2023.1",
        bg="#102542",
        fg="#ffffff",
        font=("Consolas", 15, "bold"),
        anchor="w",
        pady=10,
    )
    header.pack(fill=tk.X)

    txt = scrolledtext.ScrolledText(
        root,
        bg="#0b0f17",
        fg="#d8e6f3",
        font=("Consolas", 12),
        insertbackground="#ffffff",
        borderwidth=0,
        padx=18,
        pady=12,
    )
    txt.pack(fill=tk.BOTH, expand=True)

    def append_line(line: str):
        txt.insert(tk.END, line)
        txt.see(tk.END)

    recorder = ScreenRecorder(OUT_VIDEO, fps=12.0)

    def run_sequence():
        time.sleep(1.0)
        recorder.start()

        steps = [
            (
                "[1/5] LIVE 3-LAYER INT8 MODEL INFERENCE ON ARTY S7-50 (COM7)",
                [sys.executable, r"f:\HACKATHONS\Vconnect\sw\model_inference_demo.py"],
            ),
            (
                "[2/5] LIVE TINYML BENCHMARK (MobileNetV2 16x9x16 & KWS 32x16x16)",
                [sys.executable, r"f:\HACKATHONS\Vconnect\sw\live_judge_demo.py"],
            ),
            (
                "[3/5] 1,000-MATRIX PHYSICAL SILICON SHA-256 VERIFICATION (COM7)",
                [sys.executable, r"f:\HACKATHONS\Vconnect\sw\hardware_validator.py", "--iterations", "1000"],
            ),
            (
                "[4/5] VIVADO 2023.1 POST-ROUTE UTILIZATION & POWER (XC7S50)",
                [
                    sys.executable,
                    "-c",
                    "u=open(r'f:\\HACKATHONS\\Vconnect\\vivado\\build_output\\utilization.rpt').read().splitlines(); "
                    "p=open(r'f:\\HACKATHONS\\Vconnect\\vivado\\build_output\\power.rpt').read().splitlines(); "
                    "keys=('| Slice LUTs  ','| Slice Registers  ','| Block RAM Tile ','| DSPs ','| Bonded IOB '); "
                    "print('\\n'.join([l for l in u if l.startswith(keys)] + [l for l in p if any(k in l for k in ('Total On-Chip Power','Dynamic (W)','Device Static (W)'))]))",
                ],
            ),
            (
                "[5/5] VIVADO XSIM RTL SIMULATION (2/2 BIT-EXACT + SVA CHECKS)",
                [r"G:\Xilinx\Vivado\2023.1\bin\xsim.bat", "tb_sim", "--runall"],
            ),
        ]

        for title, cmd in steps:
            root.after(0, append_line, f"\n>>> {title}\n")
            proc = subprocess.Popen(
                cmd,
                cwd=WORKDIR,
                stdout=subprocess.PIPE,
                stderr=subprocess.STDOUT,
                text=True,
                bufsize=1,
            )
            for line in proc.stdout:
                root.after(0, append_line, line)
            proc.wait()
            time.sleep(1.2)

        # Launch Vivado Waveform GUI and keep recording for 14 seconds so waveforms appear cleanly
        root.after(0, append_line, "\n>>> OPENING VIVADO SIMULATOR WAVEFORM VIEWER...\n")
        gui_proc = subprocess.Popen(
            [
                r"G:\Xilinx\Vivado\2023.1\bin\xsim.bat",
                "tb_sim",
                "-gui",
                "-tclbatch",
                "f:/HACKATHONS/Vconnect/vivado/run_gui_wave.tcl",
            ],
            cwd=WORKDIR,
        )
        time.sleep(15.0)

        recorder.stop()
        try:
            gui_proc.terminate()
        except Exception:
            pass
        root.after(0, root.destroy)

    threading.Thread(target=run_sequence, daemon=True).start()
    root.mainloop()
    print(f"[SUCCESS] Saved complete demo video: {OUT_VIDEO} ({recorder.frames} frames)")


if __name__ == "__main__":
    main()
