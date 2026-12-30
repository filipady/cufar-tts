"""Motoarele de voce: ZONOS3-Mini (principal) și Supertonic 3 (rapid)."""

from pathlib import Path

import numpy as np

MODEL_ZONOS = "Zyphra/ZONOS3-Mini"
CODOR_ZONOS = "Zyphra/ZAC-1"
VERSIUNE_ZONOS = "8843977b1f3340c2bd8d7082692809ad5189e33c"

VOCI_ZONOS = [
    "Lorenzo", "Ginevra", "Leonor", "Thiago", "Rodrigo", "Ximena", "Gaspard",
    "Liesel", "Wolfgang", "Rupert", "Imogen", "Thaddeus", "Willow", "Savannah",
    "Wyatt", "Cillian", "Jett", "Morgana", "Sakura", "Ananya", "Arjun",
    "Minjun", "Seoyeon", "Haoran", "Meilin", "Chaitanya", "Sravya",
]
VOCI_SUPERTONIC = ["M1", "M2", "M3", "M4", "M5", "F1", "F2", "F3", "F4", "F5"]


class MotorZonos:
    """Voce expresivă, cu clonare. Rulează pe procesor sau pe o placă NVIDIA."""

    nume = "zonos"
    voce_implicita = "Lorenzo"

    def __init__(self, voce, viteza=1.0):
        import torch
        from transformers import AutoProcessor, Zonos3MiniForConditionalGeneration

        self.torch = torch
        if torch.cuda.is_available():
            self.dispozitiv, self.precizie = "cuda", torch.bfloat16
        else:
            self.dispozitiv, self.precizie = "cpu", self._precizie_procesor()
        self.procesor = AutoProcessor.from_pretrained(MODEL_ZONOS, revision=VERSIUNE_ZONOS)
        self.model = Zonos3MiniForConditionalGeneration.from_pretrained(
            MODEL_ZONOS, revision=VERSIUNE_ZONOS, dtype=self.precizie
        )
        self.model.to(self.dispozitiv).eval()
        self.rata = self.procesor.audio_tokenizer.config.sampling_rate
        self.conditii = None
        if viteza != 1.0:
            self.conditii = {"speaking_rate": 15.5 * viteza}
        self.coduri = self._incarca_voce(voce)

    def _precizie_procesor(self):
        """float32 e mai rapid pe laptopuri obișnuite, dar cere mai multă memorie."""
        import psutil

        are_bf16 = getattr(self.torch.cpu, "_is_avx512_bf16_supported", lambda: False)()
        memorie_gb = psutil.virtual_memory().total / 1024**3
        if are_bf16 or memorie_gb < 14:
            return self.torch.bfloat16
        return self.torch.float32

    def _incarca_voce(self, voce):
        from huggingface_hub import hf_hub_download
        from safetensors.torch import load_file, save_file

        if voce in VOCI_ZONOS:
            cale = hf_hub_download(
                MODEL_ZONOS, f"voices/{voce}.safetensors", revision=VERSIUNE_ZONOS
            )
            return load_file(cale)["codes"]

        inregistrare = Path(voce)
        if not inregistrare.is_file():
            raise FileNotFoundError(
                f"Vocea „{voce}” nu e nici voce inclusă, nici fișier audio existent."
            )
        # vocea se analizează o singură dată, apoi se citește din fișierul salvat
        salvata = inregistrare.with_name(inregistrare.name + ".voce.safetensors")
        if salvata.exists() and salvata.stat().st_mtime >= inregistrare.stat().st_mtime:
            return load_file(salvata)["codes"]

        import librosa

        print("Analizez vocea din înregistrare (doar prima dată, durează mai mult)…", flush=True)
        sunet, _ = librosa.load(inregistrare, sr=self.rata, mono=True, duration=60)
        if len(sunet) < 5 * self.rata:
            raise ValueError("Înregistrarea e prea scurtă. Folosește 20-40 de secunde.")
        codor = self.procesor.audio_tokenizer
        intrari = self.procesor.codec_feature_extractor(
            [sunet], sampling_rate=self.rata, return_tensors="pt"
        ).to(codor.device, dtype=codor.dtype)
        with self.torch.no_grad():
            rezultat = codor.encode(**intrari)
        masca = rezultat.audio_codes_mask[0].bool()
        coduri = rezultat.audio_codes[0][:, masca].T.contiguous().cpu()
        save_file({"codes": coduri}, salvata)
        return coduri

    def sintetizeaza(self, text, samanta):
        optiuni = {
            "text_normalization": False,
            "speaker_audio_codes": [self.coduri],
        }
        if self.conditii:
            optiuni["condition_values"] = self.conditii
        conversatie = [
            {"role": "user", "content": [{"type": "audio"}, {"type": "text", "text": text}]}
        ]
        intrari = self.procesor.apply_chat_template(
            conversatie, tokenize=True, return_dict=True, processor_kwargs=optiuni
        ).to(self.dispozitiv)
        # circa 15 cadre pe secundă; limita oprește o generare scăpată de sub control
        maxim = 90 + 2 * len(text)
        self.torch.manual_seed(samanta)
        with self.torch.inference_mode():
            iesiri = self.model.generate(
                **intrari, max_new_tokens=maxim, return_dict_in_generate=True
            )
            sunet = self.procesor.decode(iesiri.audio_sequences, iesiri.sequences)[0]
        return sunet.float().cpu().numpy()


class MotorSupertonic:
    """Voci fixe, foarte rapid pe procesor, fără clonare."""

    nume = "supertonic"
    voce_implicita = "M1"

    def __init__(self, voce, viteza=1.0):
        from supertonic import TTS

        if voce not in VOCI_SUPERTONIC:
            raise ValueError(f"Voci Supertonic disponibile: {', '.join(VOCI_SUPERTONIC)}")
        self.tts = TTS(auto_download=True)
        self.stil = self.tts.get_voice_style(voice_name=voce)
        self.viteza = viteza
        self.rata = self.tts.sample_rate

    def sintetizeaza(self, text, samanta):
        np.random.seed(samanta)
        for vechi, nou in {"„": '"', "”": '"', "«": '"', "»": '"', "…": "..."}.items():
            text = text.replace(vechi, nou)
        sunet, _ = self.tts.synthesize(
            text, voice_style=self.stil, lang="ro", speed=self.viteza
        )
        return np.asarray(sunet, dtype=np.float32).reshape(-1)


MOTOARE = {"zonos": MotorZonos, "supertonic": MotorSupertonic}
