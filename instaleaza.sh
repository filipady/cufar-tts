#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
python -m pip install torch==2.16.0 torchaudio==2.11.1 --index-url https://download.pytorch.org/whl/cpu
python -m pip install -r requirements.txt
python descarca_modele.py
echo "Instalare terminată."
