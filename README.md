# Cufar TTS

Narațiune în limba română, generată pe calculatorul tău: gratuit, fără cote și, după instalare, fără internet.
Primește un scenariu împărțit în scene și produce WAV și MP3 pentru fiecare scenă, plus episodul întreg.

## Motoare

| Motor | Când îl folosești | Voci | Licența modelului |
|---|---|---|---|
| `zonos` (ZONOS3-Mini, implicit) | narațiune expresivă, cu vocea ta clonată | 27 incluse + clonare | Apache 2.0 |
| `supertonic` (Supertonic 3) | rapid, pe calculatoare slabe | 10 incluse | OpenRAIL-M |

Vocile incluse la ZONOS nu sunt înregistrate în română. Pentru cel mai bun accent, clonează o voce românească.

## Cerințe

- Python 3.11, 3.12 sau 3.13, pe 64 de biți
- 16 GB de memorie pentru `zonos`; pentru `supertonic` ajung 4 GB
- circa 12 GB liberi pe disc
- placa video NVIDIA e opțională

## Instalare pe Windows

1. Instalează [Python 3.12](https://www.python.org/downloads/) și bifează „Add python.exe to PATH”.
2. Descarcă proiectul (Code → Download ZIP) și dezarhivează-l într-un folder cu nume scurt, de exemplu `C:\cufar-tts`.
3. Dublu clic pe `instaleaza.bat`. Descarcă bibliotecile și modelele (circa 9 GB). Dacă se întrerupe rețeaua, reia singur descărcarea; poți rula scriptul din nou oricând.

La fiecare folosire, deschide un terminal în folderul proiectului și activează mediul:

```bat
.venv\Scripts\activate.bat
```

## Instalare pe Linux

```bash
sudo apt install python3-venv
bash instaleaza.sh
source .venv/bin/activate
```

`instaleaza.sh` pune varianta PyTorch pentru procesor. Pentru NVIDIA, urmează instrucțiunile de pe [pytorch.org](https://pytorch.org/get-started/locally/).

## Descărcarea modelelor de voce

Instalarea o face automat. Separat, rulezi:

```bash
python descarca_modele.py                      # tot
python descarca_modele.py --motor supertonic   # doar motorul rapid
python descarca_modele.py --fara-verificare    # fără Whisper
```

## Folosire

```bash
# voce inclusă
python narator.py exemple/scenariu.txt --voce Lorenzo

# vocea ta, cu verificare automată a pronunției
python narator.py exemple/scenariu.txt --voce voci/povestitor.wav --verifica

# mai lent (reglaj aproximativ la zonos)
python narator.py exemple/scenariu.txt --viteza 0.75

# refă doar scenele 3 și 7, cu altă interpretare
python narator.py exemple/scenariu.txt --scene 3,7 --samanta 2

# un singur episod dintr-un fișier cu mai multe
python narator.py episoade.txt --episod 8

# motorul rapid
python narator.py exemple/scenariu.txt --motor supertonic --voce F1

# lista vocilor
python narator.py --voci
```

Când refaci câteva scene, păstrează aceleași opțiuni `--motor`, `--voce` și `--viteza`.

Rezultatul:

```
out/scenariu/episod_01/scena_01.wav
out/scenariu/episod_01/scena_01.mp3
out/scenariu/episod_01_complet.wav
out/scenariu/episod_01_complet.mp3
```

## Formatul scenariului

Fișier text în UTF-8:

```
## EPISODUL 7

**Scena 1**
*Imagine: indicația de imagine nu se citește.*

Textul narațiunii. [pauza 1.5] Restul textului.
```

- Se citește doar textul de sub „Scena N”. Titlul, descrierea și liniile „Imagine:” sunt sărite.
- `[pauza 1.5]` adaugă o pauză de 1,5 secunde.
- Un fișier fără „Scena N” devine o singură scenă.
- Numerele și prescurtările sunt scrise automat în cuvinte.

## Clonarea vocii

Înregistrează 20-40 de secunde într-o cameră liniștită, citind cu tonul de povestitor dorit, și salvează fișierul în `voci/`.
Folosește doar vocea ta sau vocea cuiva care ți-a dat acordul scris.

## Cum obții o narațiune mai expresivă

- Înregistrarea de referință contează cel mai mult: vocea clonată copiază tonul și ritmul din ea.
- Punctuația dă intonația: folosește `!`, `?`, `…` și propoziții scurte.
- Dacă o scenă sună plat, schimbă `--samanta` și păstrează varianta preferată.
- `--verifica` prinde cuvintele greșite, dar nu și accentul greșit. Ascultă episodul înainte de publicare.

## Licențe

Codul: MIT. Modelele se descarcă separat și își păstrează licențele: ZONOS3-Mini și ZAC-1, Apache 2.0; Supertonic 3, OpenRAIL-M; Whisper, MIT.
Licența Supertonic cere să precizezi că vocea este generată de calculator.
