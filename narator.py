"""Transformă un scenariu în narațiune: WAV și MP3 pentru fiecare scenă și pentru episod."""

import argparse
import logging
import os
import sys
import time
from pathlib import Path

# narațiunea rulează fără internet; doar descarca_modele.py are voie să descarce
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("TRANSFORMERS_VERBOSITY", "error")

logging.getLogger("kernels").setLevel(logging.ERROR)

import numpy as np

from cufar_tts.motoare import MOTOARE, VOCI_SUPERTONIC, VOCI_ZONOS
from cufar_tts.scenariu import citeste_scenariu
from cufar_tts.sunet import FragmentGol, citeste_wav, finiseaza, liniste, salveaza
from cufar_tts.verificare import Verificator, normalizeaza

EROARE_ACCEPTATA = 0.02


def citeste_argumente():
    a = argparse.ArgumentParser(description=__doc__)
    a.add_argument("scenariu", nargs="?", help="fișierul text cu scenariul")
    a.add_argument("--motor", choices=list(MOTOARE), default="zonos")
    a.add_argument("--voce", help="o voce inclusă sau un fișier audio de clonat")
    a.add_argument("--viteza", type=float, default=1.0, help="aproximativ: 0.75 = mai lent, 1.2 = mai rapid")
    a.add_argument("--iesire", default="out", help="folderul pentru rezultate")
    a.add_argument("--episod", type=int, help="doar acest episod din fișier")
    a.add_argument("--scene", help="doar aceste scene, de exemplu 2,5")
    a.add_argument("--samanta", type=int, default=1, help="alt număr = altă interpretare")
    a.add_argument("--verifica", action="store_true", help="ascultă și reface fragmentele greșite")
    a.add_argument("--incercari", type=int, default=3, help="încercări per fragment la --verifica")
    a.add_argument("--pauza-scena", type=float, default=1.2, help="secunde între scene")
    a.add_argument("--voci", action="store_true", help="arată vocile incluse")
    optiuni = a.parse_args()
    if not optiuni.voci and not optiuni.scenariu:
        a.error("lipsește fișierul cu scenariul")
    if not 0.5 <= optiuni.viteza <= 1.8:
        a.error("--viteza trebuie să fie între 0.5 și 1.8")
    if optiuni.incercari < 1:
        a.error("--incercari trebuie să fie cel puțin 1")
    return optiuni


def rosteste(motor, verificator, text, samanta, incercari):
    """Generează un fragment; cu verificare, păstrează cea mai corectă încercare."""
    rostit = normalizeaza(text)
    cel_mai_bun = None
    for incercare in range(max(incercari, 3)):
        try:
            sunet = finiseaza(motor.sintetizeaza(rostit, samanta + 1000 * incercare), motor.rata)
        except FragmentGol:
            continue  # generare ratată: încearcă altă sămânță
        if not verificator:
            return sunet, None, ""
        eroare, auzit = verificator.eroare(sunet, motor.rata, rostit)
        if cel_mai_bun is None or eroare < cel_mai_bun[1]:
            cel_mai_bun = (sunet, eroare, auzit)
        if eroare <= EROARE_ACCEPTATA or incercare + 1 >= incercari:
            break
    if cel_mai_bun is None:
        raise FragmentGol(f"Motorul nu a produs sunet pentru: {text}")
    return cel_mai_bun


def main():
    for flux in (sys.stdout, sys.stderr):
        flux.reconfigure(encoding="utf-8", errors="replace")
    optiuni = citeste_argumente()
    if optiuni.voci:
        print("zonos:      " + ", ".join(VOCI_ZONOS))
        print("supertonic: " + ", ".join(VOCI_SUPERTONIC))
        return

    toate = citeste_scenariu(optiuni.scenariu)
    if optiuni.episod is not None:
        toate = [s for s in toate if s.episod == optiuni.episod]
    de_generat = toate
    if optiuni.scene:
        alese = {int(n) for n in optiuni.scene.split(",")}
        de_generat = [s for s in toate if s.numar in alese]
    if not de_generat:
        sys.exit("Niciun episod sau nicio scenă nu se potrivește cu alegerea ta.")

    clasa = MOTOARE[optiuni.motor]
    voce = optiuni.voce or clasa.voce_implicita
    print(f"Pornesc motorul {clasa.nume}, vocea {voce}…", flush=True)
    motor = clasa(voce, optiuni.viteza)
    verificator = Verificator() if optiuni.verifica else None

    radacina = Path(optiuni.iesire) / Path(optiuni.scenariu).stem
    de_ascultat = []
    start, durata = time.time(), 0.0

    def cale_scena(scena):
        return radacina / f"episod_{scena.episod:02d}" / f"scena_{scena.numar:02d}"

    for scena in de_generat:
        bucati = []
        for i, fragment in enumerate(scena.fragmente, 1):
            samanta = optiuni.samanta + 100 * scena.numar + i
            sunet, eroare, auzit = rosteste(
                motor, verificator, fragment.text, samanta, optiuni.incercari
            )
            if eroare is not None and eroare > EROARE_ACCEPTATA:
                de_ascultat.append((scena, fragment.text, auzit))
            bucati.append(sunet)
            if i < len(scena.fragmente):
                bucati.append(liniste(fragment.pauza, motor.rata))
        intreg = np.concatenate(bucati)
        cale = cale_scena(scena)
        cale.parent.mkdir(parents=True, exist_ok=True)
        salveaza(cale, intreg, motor.rata)
        durata += len(intreg) / motor.rata
        print(
            f"Episodul {scena.episod}, scena {scena.numar}: "
            f"{len(intreg) / motor.rata:.1f} s de sunet",
            flush=True,
        )

    # episodul întreg se reface din toate scenele existente pe disc
    for episod in sorted({s.episod for s in de_generat}):
        scene = [s for s in toate if s.episod == episod]
        lipsa = [s.numar for s in scene if not cale_scena(s).with_suffix(".wav").exists()]
        if lipsa:
            print(f"Episodul {episod}: nu l-am unit, lipsesc scenele {lipsa}.")
            continue
        bucati = []
        for scena in scene:
            sunet, rata = citeste_wav(cale_scena(scena).with_suffix(".wav"))
            if rata != motor.rata:
                sys.exit(
                    f"Scena {scena.numar} a fost făcută cu alt motor. "
                    "Generează din nou tot episodul."
                )
            if bucati:
                bucati.append(liniste(optiuni.pauza_scena, rata))
            bucati.append(sunet)
        final = radacina / f"episod_{episod:02d}_complet"
        salveaza(final, np.concatenate(bucati), motor.rata)
        print(f"Episod complet: {final}.wav și {final}.mp3")

    if de_ascultat:
        print("\nAscultă cu atenție aceste fragmente:")
        for scena, text, auzit in de_ascultat:
            print(f"- episodul {scena.episod}, scena {scena.numar}")
            print(f"  text:  {text}\n  auzit: {auzit}")
    trecut = time.time() - start
    print(f"\nGata: {durata:.0f} s de sunet în {trecut:.0f} s.")


if __name__ == "__main__":
    main()
