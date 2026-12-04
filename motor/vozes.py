"""Vozes sintéticas (Piper, pt-BR) com elenco, cache e envelope para sincronia labial."""
import hashlib
import re
import subprocess
import urllib.request
import wave
import numpy as np
from .config import VOZES_DIR, FALAS_DIR, MODELOS_VOZ, URL_VOZES, SR, FPS

# Elenco: voz base, tom (pitch), velocidade e efeito.
# pitch > 1 = mais agudo. formant=True muda o timbre (vozes femininas/infantis).
ELENCO = {
    "dani":         dict(voz="faber", pitch=1.00, vel=1.00),
    "dani_crianca": dict(voz="jeff", pitch=1.55, vel=1.05, formant=True),
    "samu":         dict(voz="jeff", pitch=1.06, vel=1.05),
    "rafa":         dict(voz="cadu", pitch=1.12, vel=1.03),
    "lc":           dict(voz="jeff", pitch=1.22, vel=1.06),
    "leo":          dict(voz="cadu", pitch=1.28, vel=1.08),
    "chalao":       dict(voz="faber", pitch=0.86, vel=0.92),
    "pai":          dict(voz="cadu", pitch=0.92, vel=0.97),
    "mae":          dict(voz="faber", pitch=1.42, vel=1.0, formant=True),
    "prefeito":     dict(voz="faber", pitch=0.78, vel=0.95),
    "xerife":       dict(voz="jeff", pitch=1.10, vel=1.08, efeito="nasal"),
    "saulo":        dict(voz="cadu", pitch=0.88, vel=0.98),
    "saule":        dict(voz="cadu", pitch=1.08, vel=1.04),
    "agente":       dict(voz="cadu", pitch=1.04, vel=1.0),
    "amongo":       dict(voz="cadu", pitch=1.24, vel=1.08, efeito="nasal"),
    "iguilda":      dict(voz="jeff", pitch=1.45, vel=1.04, formant=True),
    "seguranca":    dict(voz="cadu", pitch=0.72, vel=0.95),
    "jornalista":   dict(voz="cadu", pitch=1.45, vel=1.02, formant=True),
    "cinegrafista": dict(voz="jeff", pitch=1.15, vel=1.05),
    "locutor":      dict(voz="faber", pitch=0.95, vel=1.05),
    "misteriosa":   dict(voz="jeff", pitch=1.35, vel=0.9, formant=True),
    "morador1":     dict(voz="cadu", pitch=1.0, vel=1.1),
    "morador2":     dict(voz="faber", pitch=1.4, vel=1.1, formant=True),
    "sistema":      dict(voz="faber", pitch=1.0, vel=0.95, efeito="robo"),
}
# Coros: várias vozes juntas
COROS = {"todos": ["dani", "samu", "rafa", "chalao", "mae", "leo"], "trio": ["samu", "rafa", "dani"]}

# Ajustes por emoção: (velocidade, tom, volume)
EMOCAO_AJUSTE = {
    "furioso": (1.08, 1.02, 1.25), "bravo": (1.05, 1.0, 1.12), "assustado": (1.12, 1.05, 1.1),
    "triste": (0.88, 0.97, 0.85), "chorando": (0.85, 1.03, 0.9), "cansado": (0.85, 0.97, 0.85),
    "sonolento": (0.8, 0.96, 0.75), "feliz": (1.03, 1.02, 1.05), "surpreso": (1.05, 1.04, 1.1),
    "emocionado": (0.92, 1.0, 0.95), "malvado": (0.97, 0.98, 1.1), "determinado": (1.0, 1.0, 1.1),
}

PRONUNCIA = [
    (r"DANICRAFT2000", "Dânicráft dois mil"), (r"SAMU_GAMER", "Samu Gueimer"),
    (r"RAFA_PRO_REI", "Rafa Pro Rei"), (r"LCJUNIOR2", "Élecê Júnior Dois"),
    (r"\bLC\b", "Élecê"), (r"Hotel's", "Hotéls"), (r"Hohoho", "Rô, rô, rô"),
    (r"Muahahaha", "Muá rá rá rá rá"), (r"Hahaha", "Rá, rá, rá"), (r"Hihihi", "Rí, rí, rí"),
    (r"AUU+", "Auuuuuu"), (r"\bCof\b", "Cóf"), (r"\bUHUU+", "Uhúúú"), (r"Bzzt", "Bzz"),
    (r"\bDani\b", "Dâni"), (r"Psiu", "Psiu"), (r"\bTá\b", "Tá"), (r"Ufa", "Úfa"),
]

_modelos = {}


def _baixar_modelo(nome):
    base = VOZES_DIR / MODELOS_VOZ[nome].split("/")[-1]
    for ext in (".onnx", ".onnx.json"):
        arq = base.with_name(base.name + ext)
        if not arq.exists():
            print(f"  baixando voz {nome}{ext}...")
            urllib.request.urlretrieve(URL_VOZES + MODELOS_VOZ[nome] + ext, arq)
    return str(base) + ".onnx"


def _modelo(nome):
    if nome not in _modelos:
        from piper_tts import PiperVoice
        _modelos[nome] = PiperVoice.load(_baixar_modelo(nome))
    return _modelos[nome]


def texto_para_fala(texto):
    t = texto
    for a, b in PRONUNCIA:
        t = re.sub(a, b, t)
    t = t.replace('"', "").replace("“", "").replace("”", "")
    # Palavras em CAIXA ALTA -> minúsculas (evita soletrar), mantendo pontuação
    t = re.sub(r"\b([A-ZÁÉÍÓÚÃÕÇÂÊÔ]{2,})\b", lambda m: m.group(1).lower(), t)
    return t


def _filtros(cfg, emocao, fala):
    vel, tom, vol = EMOCAO_AJUSTE.get(emocao, (1.0, 1.0, 1.0))
    pitch = cfg.get("pitch", 1.0) * tom
    filtros = []
    forma = fala.voz_forma if fala else ""
    if forma == "lobisomem":
        pitch *= 0.72
    if abs(pitch - 1.0) > 0.01:
        fm = "shifted" if cfg.get("formant") else "preserved"
        filtros.append(f"rubberband=pitch={pitch:.3f}:formant={fm}")
    efeito = cfg.get("efeito", "")
    if forma == "robo" or efeito == "robo":
        filtros.append("afftfilt=real='hypot(re,im)*cos(0)':imag='hypot(re,im)*sin(0)':win_size=512:overlap=0.75")
        filtros.append("aecho=0.8:0.6:12:0.5")
    if efeito == "nasal":
        filtros.append("equalizer=f=1500:t=q:w=1.2:g=6")
    if forma == "lobisomem":
        filtros.append("aecho=0.8:0.5:25:0.35")
    if fala is not None and fala.narrando:
        filtros.append("aecho=0.8:0.4:60|120:0.25|0.15")
    if fala is not None and fala.sussurro:
        filtros.append("highpass=f=300")
        vol *= 0.6
    filtros.append(f"volume={vol:.2f}")
    filtros.append(f"aresample={SR}")
    return vel * cfg.get("vel", 1.0), ",".join(filtros)


def sintetizar(quem, texto, emocao="normal", fala=None):
    """Gera (ou pega do cache) o áudio de uma fala. Devolve (amostras float32 mono, duração)."""
    if quem in COROS:
        partes = [sintetizar(q, texto, emocao, fala)[0] for q in COROS[quem]]
        n = max(len(p) for p in partes)
        mix = np.zeros(n, np.float32)
        for i, p in enumerate(partes):
            atraso = int(0.02 * i * SR)
            mix[atraso:atraso + len(p)] += p[: n - atraso] * 0.45
        return mix, len(mix) / SR
    cfg = ELENCO.get(quem, ELENCO["dani"])
    vel, filtros = _filtros(cfg, emocao, fala)
    chave = hashlib.md5(f"{quem}|{texto}|{emocao}|{vel:.3f}|{filtros}|{cfg['voz']}".encode()).hexdigest()[:16]
    final = FALAS_DIR / f"{quem}_{chave}.wav"
    if not final.exists():
        from piper_tts import SynthesisConfig
        bruto = FALAS_DIR / f"tmp_{chave}.wav"
        with wave.open(str(bruto), "wb") as w:
            _modelo(cfg["voz"]).synthesize_wav(
                texto_para_fala(texto), w,
                syn_config=SynthesisConfig(length_scale=1.0 / vel, noise_scale=0.6, noise_w_scale=0.7))
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(bruto), "-af", filtros,
                        "-ac", "1", "-ar", str(SR), str(final)], check=True)
        bruto.unlink()
    with wave.open(str(final)) as w:
        dados = np.frombuffer(w.readframes(w.getnframes()), dtype=np.int16).astype(np.float32) / 32768
    return dados, len(dados) / SR


def envelope(amostras):
    """Abertura da boca (0..1) por quadro, para a sincronia labial."""
    passo = SR // FPS
    n = max(1, len(amostras) // passo)
    rms = np.array([np.sqrt(np.mean(amostras[i * passo:(i + 1) * passo] ** 2) + 1e-9) for i in range(n)])
    ref = np.percentile(rms, 90) + 1e-6
    env = np.clip(rms / ref, 0, 1.2)
    env[env < 0.12] = 0
    # suaviza e cria "batidas" de sílaba
    out = np.copy(env)
    for i in range(1, n):
        out[i] = 0.55 * env[i] + 0.45 * out[i - 1]
    return np.clip(out, 0, 1)
