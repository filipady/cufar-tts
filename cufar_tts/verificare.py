"""Verifică automat, cu Whisper, dacă vocea a rostit exact textul."""

import re

import librosa
import zyphra_textnorm

MODEL_WHISPER = "large-v3-turbo"


def normalizeaza(text):
    """Scrie în cuvinte numerele, datele și prescurtările."""
    return zyphra_textnorm.normalize(text, "ro")


def _simplifica(text):
    text = normalizeaza(text).lower().translate(str.maketrans("şţ", "șț"))
    return " ".join(re.sub(r"[^a-zăâîșț]+", " ", text).split())


class Verificator:
    def __init__(self):
        from faster_whisper import WhisperModel

        self.model = WhisperModel(MODEL_WHISPER, device="cpu", compute_type="int8")

    def eroare(self, sunet, rata, text):
        """Proporția de litere greșite: 0 înseamnă identic cu textul."""
        from jiwer import cer

        sunet = librosa.resample(sunet, orig_sr=rata, target_sr=16000)
        segmente, _ = self.model.transcribe(sunet, language="ro", beam_size=3)
        auzit = " ".join(segment.text for segment in segmente)
        return cer(_simplifica(text), _simplifica(auzit)), auzit.strip()
