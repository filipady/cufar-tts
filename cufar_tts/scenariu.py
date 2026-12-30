"""Citește scenariul și îl împarte în episoade, scene și fragmente."""

import re
from dataclasses import dataclass, field
from pathlib import Path

RE_EPISOD = re.compile(r"^[\s#*_]*episodul\s+(\d+)\b", re.IGNORECASE)
RE_SCENA = re.compile(r"^[\s#*_]*scena\s+(\d+)\b[\s*_:.\-–—]*(.*)$", re.IGNORECASE)
RE_IMAGINE = re.compile(r"^[\s*_(\[]*(imagine|indicație de imagine|vizual)\s*:", re.IGNORECASE)
RE_PAUZA = re.compile(r"\[pauz[aă]\s+(\d+(?:[.,]\d+)?)\]", re.IGNORECASE)
RE_PROPOZITIE = re.compile(r"(?<=[.!?…])([”\"»]?)\s+(?=[„\"«A-ZĂÂÎȘȚ–—])")


@dataclass
class Fragment:
    text: str
    pauza: float  # secunde de liniște după fragment


@dataclass
class Scena:
    episod: int
    numar: int
    fragmente: list = field(default_factory=list)


def citeste_fisier(cale):
    date = Path(cale).read_bytes()
    for codare in ("utf-8-sig", "cp1250"):
        try:
            return date.decode(codare)
        except UnicodeDecodeError:
            continue
    raise ValueError(f"Nu pot citi {cale}. Salvează fișierul ca UTF-8.")


def curata(text):
    """Corectează diacriticele vechi (cu sedilă) și scoate marcajele Markdown."""
    text = text.translate(str.maketrans("şţŞŢ\u00a0", "șțȘȚ "))
    text = text.replace("...", "…")
    text = re.sub(r"[*_`#>]+", "", text)
    return re.sub(r"[ \t]+", " ", text).strip()


def imparte_lung(propozitie, limita):
    """Taie la virgulă sau la spațiu o propoziție mai lungă decât limita."""
    bucati, curent = [], ""
    for parte in re.split(r"(?<=[,;:])\s+", propozitie):
        while len(parte) > limita:
            taietura = parte.rfind(" ", 0, limita)
            if taietura <= 0:
                taietura = limita
            if curent:
                bucati.append(curent)
                curent = ""
            bucati.append(parte[:taietura].strip())
            parte = parte[taietura:].strip()
        if curent and len(curent) + len(parte) + 1 > limita:
            bucati.append(curent)
            curent = parte
        else:
            curent = f"{curent} {parte}".strip()
    if curent:
        bucati.append(curent)
    return bucati


def imparte_paragraf(paragraf, limita):
    """Grupează propozițiile în fragmente de cel mult `limita` caractere."""
    propozitii = RE_PROPOZITIE.sub(lambda m: m.group(1) + "\n", paragraf).split("\n")
    fragmente, curent = [], ""
    for propozitie in propozitii:
        for bucata in imparte_lung(propozitie.strip(), limita):
            if curent and len(curent) + len(bucata) + 1 > limita:
                fragmente.append(curent)
                curent = bucata
            else:
                curent = f"{curent} {bucata}".strip()
    if curent:
        fragmente.append(curent)
    return fragmente


def fragmente_din(paragrafe, limita, pauza_fragment, pauza_paragraf):
    rezultat = []
    for paragraf in paragrafe:
        # re.split pune pe pozițiile impare duratele din [pauza N]
        parti = RE_PAUZA.split(paragraf)
        for i in range(0, len(parti), 2):
            text = curata(parti[i])
            ceruta = float(parti[i + 1].replace(",", ".")) if i + 1 < len(parti) else None
            if re.search(r"\w", text):
                for bucata in imparte_paragraf(text, limita):
                    rezultat.append(Fragment(bucata, pauza_fragment))
                rezultat[-1].pauza = pauza_paragraf
            if ceruta is not None and rezultat:
                rezultat[-1].pauza = ceruta
    return rezultat


def citeste_scenariu(cale, limita=280, pauza_fragment=0.35, pauza_paragraf=0.65):
    """Întoarce lista de scene. Fără titluri „Scena N”, tot textul e o singură scenă."""
    linii = citeste_fisier(cale).splitlines()
    are_scene = any(RE_SCENA.match(linie) for linie in linii)
    episod, scena, text_scene = 1, None, []
    if not are_scene:
        scena = (1, 1, [])
        text_scene.append(scena)
    for linie in linii:
        gasit = RE_EPISOD.match(linie)
        if gasit:
            episod = int(gasit.group(1))
            if are_scene:
                scena = None
            continue
        gasit = RE_SCENA.match(linie)
        if gasit:
            scena = (episod, int(gasit.group(1)), [])
            text_scene.append(scena)
            continue
        if linie.lstrip().startswith("#"):
            if are_scene:
                scena = None  # alt titlu: narațiunea scenei s-a încheiat
            continue
        if scena is None or RE_IMAGINE.match(linie):
            continue
        if re.fullmatch(r"\s*[-*_]{3,}\s*", linie):
            continue
        if linie.strip():
            scena[2].append(linie.strip())

    scene = []
    for ep, numar, paragrafe in text_scene:
        fragmente = fragmente_din(paragrafe, limita, pauza_fragment, pauza_paragraf)
        if fragmente:
            scene.append(Scena(ep, numar, fragmente))
    if not scene:
        raise ValueError("Nu am găsit text de narat în fișier.")
    chei = [(s.episod, s.numar) for s in scene]
    if len(set(chei)) != len(chei):
        raise ValueError("Există scene cu același număr în același episod. Corectează numerotarea.")
    return scene
