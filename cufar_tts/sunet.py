"""Prelucrarea și salvarea sunetului."""

import librosa
import numpy as np
import soundfile as sf


class FragmentGol(RuntimeError):
    """Motorul a întors un fragment fără sunet."""


def finiseaza(sunet, rata, nivel_db=-20.0):
    """Taie liniștea de la capete și aduce toate fragmentele la același volum."""
    sunet = np.asarray(sunet, dtype=np.float32).reshape(-1)
    if sunet.size == 0 or np.max(np.abs(sunet)) < 1e-4:
        raise FragmentGol("Motorul a produs un fragment fără sunet.")
    _, (inceput, sfarsit) = librosa.effects.trim(sunet, top_db=40)
    margine = int(0.05 * rata)
    sunet = sunet[max(0, inceput - margine) : sfarsit + margine].copy()

    cadre = librosa.feature.rms(y=sunet)[0]
    active = cadre[cadre > cadre.max() * 0.1]
    volum = float(np.sqrt(np.mean(active**2)))
    sunet *= 10 ** (nivel_db / 20) / volum
    varf = float(np.max(np.abs(sunet)))
    if varf > 0.89:
        sunet *= 0.89 / varf

    trecere = min(int(0.01 * rata), sunet.size // 2)
    if trecere:
        rampa = np.linspace(0, 1, trecere, dtype=np.float32)
        sunet[:trecere] *= rampa
        sunet[-trecere:] *= rampa[::-1]
    return sunet


def liniste(secunde, rata):
    return np.zeros(int(secunde * rata), dtype=np.float32)


def salveaza(cale, sunet, rata):
    """Scrie WAV pe 16 biți și MP3 cu același nume."""
    sf.write(cale.with_suffix(".wav"), sunet, rata, subtype="PCM_16")
    sf.write(cale.with_suffix(".mp3"), sunet, rata, format="MP3")


def citeste_wav(cale):
    return sf.read(cale, dtype="float32")
