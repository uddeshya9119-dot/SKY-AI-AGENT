@echo off
title SKY AI AGENT
cd /d "%~dp0"

echo Starting SKY AI AGENT...

python -m pip install -r requirements.txt

python agent.py

pause
