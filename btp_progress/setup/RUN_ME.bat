@echo off
title BTP GNN training - setup and run
cd /d "%~dp0"
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0run_btp_gnn.ps1"
pause
