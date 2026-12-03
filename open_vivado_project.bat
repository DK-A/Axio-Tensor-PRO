@echo off
title Axio-Tensor PRO - Vivado Project Launcher
cd /d f:\HACKATHONS\Vconnect

if not exist "vivado\axio_tensor_pro_proj\axio_tensor_pro.xpr" (
    echo Creating Vivado Project for Digilent Arty S7...
    call "G:\Xilinx\Vivado\2023.1\bin\vivado.bat" -mode batch -source vivado\create_vivado_project.tcl
)

echo Opening Vivado GUI Project...
start "" "G:\Xilinx\Vivado\2023.1\bin\vivado.bat" "f:\HACKATHONS\Vconnect\vivado\axio_tensor_pro_proj\axio_tensor_pro.xpr"
exit
