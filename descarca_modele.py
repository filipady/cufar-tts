"""Descarcă modelele. Se rulează o singură dată, cu internet."""

import argparse
import sys


def main():
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8", errors="replace")
    argumente = argparse.ArgumentParser(description="Descarcă modelele de voce.")
    argumente.add_argument("--motor", choices=["zonos", "supertonic", "toate"], default="toate")
    argumente.add_argument(
        "--fara-verificare", action="store_true", help="nu descărca modelul Whisper (1,6 GB)"
    )
    optiuni = argumente.parse_args()

    if optiuni.motor in ("zonos", "toate"):
        from huggingface_hub import snapshot_download

        from cufar_tts.motoare import CODOR_ZONOS, MODEL_ZONOS, VERSIUNE_ZONOS

        print("ZONOS3-Mini: circa 7 GB…", flush=True)
        snapshot_download(
            MODEL_ZONOS,
            revision=VERSIUNE_ZONOS,
            allow_patterns=["*.json", "*.jinja", "model.safetensors", "voices/*"],
            ignore_patterns=["gguf/*", "web/*", "lm/*", "autoencoder/*", "registries/*"],
        )
        # codorul audio, pe care ZONOS îl încarcă la pornire
        snapshot_download(CODOR_ZONOS, allow_patterns=["*.json", "model.safetensors"])

    if optiuni.motor in ("supertonic", "toate"):
        from supertonic import TTS

        print("Supertonic 3: circa 400 MB…", flush=True)
        TTS(auto_download=True)

    if not optiuni.fara_verificare:
        from faster_whisper import download_model

        from cufar_tts.verificare import MODEL_WHISPER

        print("Whisper: circa 1,6 GB…", flush=True)
        download_model(MODEL_WHISPER)

    print("Gata. De acum narațiunea merge fără internet.")


if __name__ == "__main__":
    main()
