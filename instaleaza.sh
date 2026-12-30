#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

# conexiuni lente: 180 s de așteptare și 15 reîncercări la fiecare descărcare
export PIP_DEFAULT_TIMEOUT=180 PIP_RETRIES=15
export HF_HUB_DOWNLOAD_TIMEOUT=60

# repetă toată comanda de cel mult 5 ori
incearca() {
    local n
    for n in 1 2 3 4 5; do
        "$@" && return 0
        echo "Încercarea $n din 5 a eșuat: $*" >&2
        sleep 10
    done
    return 1
}

PY=""
for p in python3.12 python3.13 python3.11 python3; do
    if command -v "$p" >/dev/null &&
        "$p" -c 'import sys; sys.exit(not (3, 11) <= sys.version_info[:2] <= (3, 13))'; then
        PY="$p"
        break
    fi
done
if [ -z "$PY" ]; then
    echo "Ai nevoie de Python 3.11, 3.12 sau 3.13." >&2
    exit 1
fi

"$PY" -m venv .venv
source .venv/bin/activate
incearca python -m pip install --upgrade pip
incearca python -m pip install "torch>=2.11,<3" "torchaudio>=2.11.1,<3" --index-url https://download.pytorch.org/whl/cpu
incearca python -m pip install -r requirements.txt
incearca python descarca_modele.py
echo "Instalare terminată."
