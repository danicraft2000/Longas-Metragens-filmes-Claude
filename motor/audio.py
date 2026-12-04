"""Áudio do filme: músicas e efeitos sonoros sintetizados, mixagem com as vozes.

As músicas são geradas por estilo (andamento, escala, progressão de acordes,
timbres e bateria) e guardadas em cache. Os efeitos sonoros são sintetizados.
"""
import hashlib
import math
import numpy as np
from .config import SR, CACHE

MUSICA_DIR = CACHE / "musica"
MUSICA_DIR.mkdir(parents=True, exist_ok=True)

# ---------------------------------------------------------------- utilitários
def _t(d):
    return np.arange(int(d * SR)) / SR


def _env(n, a=0.005, r=0.2, sustain=1.0):
    """Envelope simples: ataque linear e queda exponencial."""
    e = np.ones(n, np.float32) * sustain
    na = max(1, int(a * SR))
    e[:na] = np.linspace(0, 1, na)
    if r > 0:
        e[na:] *= np.exp(-np.arange(n - na) / (r * SR))
    return e


def _nota(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def _osc(tipo, f, d, fase=0.0):
    t = _t(d)
    ph = 2 * np.pi * f * t + fase
    if tipo == "sen":
        return np.sin(ph)
    if tipo == "tri":
        return 2 / np.pi * np.arcsin(np.sin(ph))
    if tipo == "qua":
        return np.tanh(np.sin(ph) * 4) * 0.7
    if tipo == "saw":
        # dente de serra suave (poucos harmônicos)
        return sum(np.sin(ph * k) / k for k in range(1, 7)) * 0.55
    if tipo == "org":
        return (np.sin(ph) + 0.5 * np.sin(2 * ph) + 0.25 * np.sin(3 * ph)) * 0.6
    if tipo == "sino":
        return np.sin(ph + 2.0 * np.exp(-t * 3) * np.sin(ph * 3.5))
    if tipo == "corda":
        vib = 1 + 0.004 * np.sin(2 * np.pi * 5.5 * t)
        ph = 2 * np.pi * f * np.cumsum(vib) / SR
        return sum(np.sin(ph * k) / (k ** 1.2) for k in range(1, 6)) * 0.5
    if tipo == "koto":
        return np.sin(ph + 1.2 * np.exp(-t * 8) * np.sin(ph * 2))
    return np.sin(ph)


def _ruido(d, seed=0):
    return np.random.default_rng(seed).uniform(-1, 1, int(d * SR)).astype(np.float32)


def _passa_baixa(x, corte):
    a = math.exp(-2 * math.pi * corte / SR)
    from scipy.signal import lfilter
    return lfilter([1 - a], [1, -a], x).astype(np.float32)


def _passa_alta(x, corte):
    return (x - _passa_baixa(x, corte)).astype(np.float32)


def _soma(dest, src, pos, ganho=1.0):
    pos = int(pos)
    if pos >= len(dest) or len(src) == 0:
        return
    if pos < 0:
        src = src[-pos:]
        pos = 0
    n = min(len(src), len(dest) - pos)
    dest[pos:pos + n] += src[:n] * ganho


# ---------------------------------------------------------------- instrumentos de bateria
def _bumbo():
    d = 0.35
    t = _t(d)
    f = 50 + 90 * np.exp(-t * 30)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 9)).astype(np.float32)


def _caixa():
    d = 0.22
    t = _t(d)
    return (_passa_alta(_ruido(d, 1), 1200) * np.exp(-t * 18) * 0.8 + np.sin(2 * np.pi * 190 * t) * np.exp(-t * 25) * 0.4).astype(np.float32)


def _chimbal():
    d = 0.06
    return (_passa_alta(_ruido(d, 2), 6000) * np.exp(-_t(d) * 70) * 0.5).astype(np.float32)


def _taiko():
    d = 0.6
    t = _t(d)
    f = 70 + 40 * np.exp(-t * 15)
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 5) + _passa_baixa(_ruido(d, 3), 400) * np.exp(-t * 20) * 0.6).astype(np.float32)


# ---------------------------------------------------------------- estilos
ESCALAS = {"maior": [0, 2, 4, 5, 7, 9, 11], "menor": [0, 2, 3, 5, 7, 8, 10], "penta": [0, 3, 5, 7, 10, 12, 15],
           "japonesa": [0, 1, 5, 7, 8, 12, 13], "dorico": [0, 2, 3, 5, 7, 9, 10]}

# bpm, escala, tônica (MIDI), progressão (graus), pad, melodia, baixo, bateria, densidade da melodia, volume
ESTILOS = {
    "suspense":  dict(bpm=72, esc="menor", ton=50, prog=[0, 5, 3, 4], pad="corda", mel="sino", baixo="sen", bat="pulso", dens=0.25, vol=0.8),
    "misterio":  dict(bpm=80, esc="menor", ton=52, prog=[0, 3, 5, 4], pad="org", mel="sino", baixo="tri", bat="leve", dens=0.35, vol=0.8),
    "triunfo":   dict(bpm=112, esc="maior", ton=55, prog=[0, 3, 4, 0], pad="corda", mel="saw", baixo="tri", bat="marcha", dens=0.7, vol=1.0),
    "comedia":   dict(bpm=128, esc="maior", ton=60, prog=[0, 5, 1, 4], pad="org", mel="qua", baixo="tri", bat="pop", dens=0.75, vol=0.85),
    "aventura":  dict(bpm=118, esc="dorico", ton=57, prog=[0, 6, 3, 4], pad="corda", mel="saw", baixo="tri", bat="rock", dens=0.6, vol=0.9),
    "acao":      dict(bpm=150, esc="menor", ton=52, prog=[0, 5, 6, 4], pad="saw", mel="qua", baixo="saw", bat="rapido", dens=0.8, vol=0.9),
    "calma":     dict(bpm=76, esc="maior", ton=60, prog=[0, 4, 5, 3], pad="corda", mel="sino", baixo="sen", bat="nenhuma", dens=0.35, vol=0.75),
    "triste":    dict(bpm=66, esc="menor", ton=57, prog=[0, 3, 6, 4], pad="corda", mel="sen", baixo="sen", bat="nenhuma", dens=0.3, vol=0.75),
    "oeste":     dict(bpm=100, esc="menor", ton=52, prog=[0, 6, 5, 4], pad="org", mel="saw", baixo="tri", bat="galope", dens=0.55, vol=0.85),
    "japonesa":  dict(bpm=96, esc="japonesa", ton=57, prog=[0, 1, 4, 0], pad="corda", mel="koto", baixo="sen", bat="taiko", dens=0.5, vol=0.85),
    "medieval":  dict(bpm=104, esc="dorico", ton=55, prog=[0, 6, 0, 4], pad="org", mel="tri", baixo="tri", bat="marcha", dens=0.6, vol=0.85),
    "festa":     dict(bpm=124, esc="maior", ton=62, prog=[0, 3, 4, 4], pad="org", mel="qua", baixo="tri", bat="pop", dens=0.8, vol=0.9),
    "jornal":    dict(bpm=120, esc="maior", ton=55, prog=[0, 4, 5, 3], pad="saw", mel="sino", baixo="tri", bat="pulso", dens=0.5, vol=0.8),
    "espaco":    dict(bpm=70, esc="penta", ton=55, prog=[0, 3, 0, 4], pad="corda", mel="sino", baixo="sen", bat="nenhuma", dens=0.3, vol=0.8),
    "vilao":     dict(bpm=90, esc="menor", ton=45, prog=[0, 1, 0, 5], pad="org", mel="saw", baixo="saw", bat="pulso", dens=0.45, vol=0.9),
    "epica":     dict(bpm=96, esc="menor", ton=50, prog=[0, 5, 2, 6], pad="corda", mel="corda", baixo="saw", bat="taiko", dens=0.55, vol=1.0),
}

MUSICAS = {
    "suspense": "suspense", "tensao": "suspense", "tema_tenso": "suspense", "perigo": "suspense", "escadas": "suspense",
    "caverna": "misterio", "misterio": "misterio", "noite": "misterio", "hipnose": "misterio", "misterio_japones": "japonesa",
    "triunfo": "triunfo", "vitoria": "triunfo", "fanfarra": "triunfo", "heroica": "triunfo", "tema_principal": "triunfo",
    "creditos": "triunfo",
    "comedia": "comedia", "feliz": "comedia", "shopping": "comedia", "jantar": "festa", "festa": "festa",
    "aventura": "aventura", "viagem": "aventura", "vista": "aventura", "floresta": "aventura", "treino": "aventura",
    "despertar": "aventura", "magia": "espaco", "transformacao": "epica", "espaco": "espaco",
    "acao": "acao", "luta": "acao", "batalha": "acao", "perseguicao": "acao", "perseguicao_final": "acao", "fuga": "acao",
    "acao_japonesa": "japonesa", "acao_epica": "epica", "batalha_final": "epica", "epica_emocao": "epica",
    "chefao": "vilao", "viloes": "vilao", "oeste_vilao": "oeste",
    "calma": "calma", "hotel": "calma", "memoria": "calma", "saudade": "triste", "reencontro": "calma",
    "emocao": "calma", "triste": "triste", "solidao": "triste",
    "medieval": "medieval", "medieval_rei": "medieval", "jornal": "jornal", "silencio": None, "parar": None,
}


def estilo_de(nome):
    if nome in MUSICAS:
        return MUSICAS[nome]
    for chave in MUSICAS:
        if nome.startswith(chave):
            return MUSICAS[chave]
    return "aventura"


def _acorde(cfg, grau):
    esc = ESCALAS[cfg["esc"]]
    n = len(esc)

    def nota(g):
        return cfg["ton"] + esc[g % n] + 12 * (g // n)
    return [nota(grau), nota(grau + 2), nota(grau + 4)]


def gerar_musica(nome, compassos=16):
    """Gera um trecho em loop (cache em .cache/musica)."""
    est = estilo_de(nome)
    if est is None:
        return np.zeros(SR, np.float32)
    cfg = ESTILOS[est]
    seed = int(hashlib.md5(nome.encode()).hexdigest()[:8], 16)
    arq = MUSICA_DIR / f"{nome}_{seed:08x}_v2.npy"
    if arq.exists():
        return np.load(arq)
    rng = np.random.default_rng(seed)
    bat = 60 / cfg["bpm"]
    comp = 4 * bat
    total = compassos * comp
    out = np.zeros(int(total * SR) + SR * 2, np.float32)
    prog = list(cfg["prog"])
    if rng.random() < 0.5:
        prog = prog[:2] + prog[2:][::-1]
    esc = ESCALAS[cfg["esc"]]
    bumbo, caixa, chimbal, taiko = _bumbo(), _caixa(), _chimbal(), _taiko()
    # melodia: motivo de 2 compassos repetido com variação
    motivo = []
    g = 7
    for k in range(8):
        if rng.random() < cfg["dens"]:
            g = int(np.clip(g + rng.choice([-2, -1, 1, 2, 0, 3, -3]), 3, 13))
            motivo.append((k, g, rng.choice([1, 1, 2])))
    for c in range(compassos):
        t0 = c * comp
        grau = prog[c % len(prog)]
        ac = _acorde(cfg, grau)
        # pad
        for m in ac:
            s = _osc(cfg["pad"], _nota(m), comp * 1.02, rng.random() * 6)
            e = np.minimum(1, _t(comp * 1.02) / 0.25) * np.minimum(1, (comp * 1.02 - _t(comp * 1.02)) / 0.2)
            _soma(out, (s * e * 0.09).astype(np.float32), t0 * SR)
        # baixo
        padrao_baixo = {"marcha": [0, 2], "galope": [0, 1.5, 2, 3.5], "rapido": [0, 0.5, 1, 1.5, 2, 2.5, 3, 3.5],
                        "rock": [0, 1.5, 2, 3], "pop": [0, 1, 2, 3]}.get(cfg["bat"], [0, 2])
        for b in padrao_baixo:
            d = bat * 0.9
            s = _osc(cfg["baixo"], _nota(ac[0] - 12), d) * _env(int(d * SR), 0.01, 0.35)
            _soma(out, (s * 0.22).astype(np.float32), (t0 + b * bat) * SR)
        # arpejo nos estilos mais calmos
        if cfg["bat"] in ("nenhuma", "leve", "pulso"):
            for k in range(8):
                m = ac[k % 3] + (12 if k >= 4 else 0)
                d = bat * 0.5
                s = _osc("sino" if cfg["mel"] != "koto" else "koto", _nota(m), d * 2) * _env(int(d * 2 * SR), 0.005, 0.4)
                _soma(out, (s * 0.05).astype(np.float32), (t0 + k * bat * 0.5) * SR)
        # melodia (entra a partir do 3º compasso, repete o motivo com variação na 2ª metade)
        if c >= 2:
            meio = (c // 2) % 2
            for (k, gg, durb) in motivo:
                if c % 2 != (k // 4):
                    continue
                gx = gg + (2 if meio and k % 3 == 0 else 0)
                m = cfg["ton"] + 12 + esc[gx % len(esc)] + 12 * (gx // len(esc))
                d = bat * durb
                s = _osc(cfg["mel"], _nota(m), d * 1.2) * _env(int(d * 1.2 * SR), 0.02, d * 0.8)
                _soma(out, (s * 0.11).astype(np.float32), (t0 + (k % 4) * bat) * SR)
        # bateria
        tipo = cfg["bat"]
        for b in range(8):
            tb = t0 + b * bat / 2
            if tipo in ("pop", "rock", "rapido", "marcha", "galope"):
                if b % 4 == 0 or (tipo == "rapido" and b % 2 == 0):
                    _soma(out, bumbo, tb * SR, 0.55)
                if b % 4 == 2:
                    _soma(out, caixa, tb * SR, 0.35)
                _soma(out, chimbal, tb * SR, 0.25 if tipo != "marcha" else 0.12)
            elif tipo == "pulso" and b % 2 == 0:
                _soma(out, bumbo, tb * SR, 0.35)
            elif tipo == "leve" and b % 4 == 0:
                _soma(out, chimbal, tb * SR, 0.2)
            elif tipo == "taiko" and b in (0, 3, 4):
                _soma(out, taiko, tb * SR, 0.5)
    out = out[: int(total * SR)]
    # emenda suave do loop
    nf = int(0.05 * SR)
    out[:nf] *= np.linspace(0, 1, nf)
    out[-nf:] *= np.linspace(1, 0, nf)
    pico = np.max(np.abs(out)) + 1e-6
    out = (out / pico * 0.8 * cfg["vol"]).astype(np.float32)
    np.save(arq, out)
    return out


# ---------------------------------------------------------------- efeitos sonoros
def _sfx_passos(n=4, intervalo=0.42, pesado=False):
    d = n * intervalo + 0.3
    out = np.zeros(int(d * SR), np.float32)
    for k in range(n):
        dd = 0.12
        t = _t(dd)
        s = _passa_baixa(_ruido(dd, 10 + k), 900 if not pesado else 300) * np.exp(-t * 40) * (1.4 if pesado else 1.0)
        s += np.sin(2 * np.pi * (90 if pesado else 140) * t) * np.exp(-t * 30) * 0.5
        _soma(out, s.astype(np.float32), k * intervalo * SR, 0.7)
    return out


def _sfx_clunk():
    d = 0.4
    t = _t(d)
    return (np.sin(2 * np.pi * 120 * t) * np.exp(-t * 14) + _passa_baixa(_ruido(d, 4), 1500) * np.exp(-t * 30) * 0.6 +
            np.sin(2 * np.pi * 640 * t) * np.exp(-t * 20) * 0.2).astype(np.float32)


def _sfx_catraca(d=1.5, taxa=14):
    out = np.zeros(int(d * SR), np.float32)
    for k in range(int(d * taxa)):
        dd = 0.03
        s = _passa_alta(_ruido(dd, 20 + k % 5), 2000) * np.exp(-_t(dd) * 120)
        _soma(out, s, k / taxa * SR, 0.6)
    t = _t(d)
    out += (np.sin(2 * np.pi * 55 * t) * 0.15 * np.minimum(1, (d - t) * 4)).astype(np.float32)
    return out


def _sfx_shing():
    d = 0.9
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) / (i + 1) for i, f in enumerate((2100, 3150, 4320, 5600)))
    return (s * np.exp(-t * 5) * 0.4 + _passa_alta(_ruido(d, 5), 3000) * np.exp(-t * 25) * 0.5).astype(np.float32)


def _sfx_rangido(d=1.6):
    t = _t(d)
    f = 180 + 60 * np.sin(2 * np.pi * 0.7 * t) + 20 * np.sin(2 * np.pi * 7 * t)
    s = np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)) * 0.3
    s = _passa_baixa(s.astype(np.float32), 1800)
    return (s * np.minimum(1, t * 5) * np.minimum(1, (d - t) * 3)).astype(np.float32)


def _sfx_sinos(notas=(84, 88, 91, 96, 100), intervalo=0.07):
    d = len(notas) * intervalo + 1.2
    out = np.zeros(int(d * SR), np.float32)
    for k, m in enumerate(notas):
        dd = 1.2
        s = _osc("sino", _nota(m), dd) * _env(int(dd * SR), 0.002, 0.35)
        _soma(out, s.astype(np.float32), k * intervalo * SR, 0.3)
    return out


def _sfx_palma(n=1, seed=30):
    d = 0.08
    out = np.zeros(int((n * 0.06 + 0.2) * SR), np.float32)
    for k in range(n):
        s = _passa_alta(_ruido(d, seed + k), 800) * np.exp(-_t(d) * 60)
        _soma(out, s, k * 0.06 * SR, 0.9)
    return out


def _sfx_aplausos(d=3.0):
    rng = np.random.default_rng(31)
    out = np.zeros(int(d * SR), np.float32)
    for k in range(int(d * 90)):
        s = _sfx_palma(1, 40 + k % 13)
        _soma(out, s, rng.uniform(0, d - 0.1) * SR, rng.uniform(0.15, 0.4))
    t = _t(d)
    return (out * np.minimum(1, t * 3) * np.minimum(1, (d - t) * 1.5)).astype(np.float32)


def _sfx_baque(f=70, d=0.5):
    t = _t(d)
    return (np.sin(2 * np.pi * (f + 60 * np.exp(-t * 25)) * t) * np.exp(-t * 9) +
            _passa_baixa(_ruido(d, 6), 500) * np.exp(-t * 15) * 0.8).astype(np.float32)


def _sfx_whoosh(d=0.6, alto=False):
    t = _t(d)
    s = _passa_baixa(_ruido(d, 7), 2500 if alto else 1200)
    env = np.sin(np.pi * t / d) ** 2
    return (s * env * 1.4).astype(np.float32)


def _sfx_explosao(d=1.8, forte=1.0):
    t = _t(d)
    s = _passa_baixa(_ruido(d, 8), 600) * np.exp(-t * 2.5) * 1.6 + np.sin(2 * np.pi * 45 * t) * np.exp(-t * 4) * 0.8
    return (np.tanh(s * forte * 1.5) * 0.9).astype(np.float32)


def _sfx_rugido(d=1.8, f=90):
    t = _t(d)
    fm = f + 25 * np.sin(2 * np.pi * 3 * t)
    s = np.tanh(3 * np.sin(2 * np.pi * np.cumsum(fm) / SR)) * 0.5 + _passa_baixa(_ruido(d, 9), 800) * 0.6
    return (s * np.minimum(1, t * 4) * np.minimum(1, (d - t) * 2)).astype(np.float32)


def _sfx_gongo():
    d = 3.0
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) * a for f, a in ((110, 1), (166, 0.6), (231, 0.5), (297, 0.35), (380, 0.25)))
    return (s * np.exp(-t * 1.1) * 0.35 * (1 + 0.2 * np.sin(2 * np.pi * 4 * t))).astype(np.float32)


def _sfx_bip(f=1200, n=1, d=0.12):
    out = np.zeros(int((n * d * 2 + 0.1) * SR), np.float32)
    for k in range(n):
        _soma(out, (np.sin(2 * np.pi * f * _t(d)) * 0.35).astype(np.float32), k * d * 2 * SR)
    return out


def _sfx_sirene(d=3.0, f0=650, f1=950, taxa=1.0):
    t = _t(d)
    f = f0 + (f1 - f0) * (0.5 + 0.5 * np.sin(2 * np.pi * taxa * t))
    return (np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 * np.minimum(1, (d - t) * 3)).astype(np.float32)


def _sfx_motor(d=2.0, f=45, engasga=False):
    t = _t(d)
    am = 0.6 + 0.4 * np.sin(2 * np.pi * f / 3 * t)
    if engasga:
        am *= (np.sin(2 * np.pi * 2.5 * t) > -0.3)
    s = np.tanh(2 * np.sin(2 * np.pi * f * t)) * am * 0.4 + _passa_baixa(_ruido(d, 11), 300) * 0.3
    return s.astype(np.float32)


def _sfx_vidro():
    d = 1.0
    t = _t(d)
    out = _passa_alta(_ruido(d, 12), 3000) * np.exp(-t * 6) * 0.6
    for k, f in enumerate((2900, 3700, 4600, 5400)):
        out += np.sin(2 * np.pi * f * t) * np.exp(-t * (6 + k * 2)) * 0.12
    return out.astype(np.float32)


def _sfx_magia(sobe=True):
    notas = [72, 76, 79, 84, 88, 91] if sobe else [91, 88, 84, 79, 76, 72]
    return _sfx_sinos(notas, 0.06)


def _sfx_energia(d=1.5, grande=False):
    t = _t(d)
    f = 120 + (500 if grande else 300) * t / d
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.4 + np.sin(2 * np.pi * np.cumsum(f * 1.5) / SR) * 0.2
    return (s * np.minimum(1, t * 3) * np.minimum(1, (d - t) * 4) * (1 + 0.3 * np.sin(2 * np.pi * 12 * t))).astype(np.float32)


def _sfx_trovao():
    d = 2.5
    t = _t(d)
    s = _passa_baixa(_ruido(d, 13), 350) * (np.exp(-t * 1.5) * (1 + 0.6 * np.sin(2 * np.pi * 3 * t)))
    return (np.tanh(s * 3) * 0.8).astype(np.float32)


def _sfx_chuva(d=4.0):
    t = _t(d)
    return (_passa_baixa(_ruido(d, 14), 3000) * 0.25 * np.minimum(1, t) * np.minimum(1, (d - t))).astype(np.float32)


def _sfx_grilo(d=2.0):
    t = _t(d)
    return (np.sin(2 * np.pi * 4200 * t) * (np.sin(2 * np.pi * 30 * t) > 0.3) * (np.sin(2 * np.pi * 1.2 * t) > 0) * 0.12).astype(np.float32)


def _sfx_tique(d=3.0):
    out = np.zeros(int(d * SR), np.float32)
    for k in range(int(d * 2)):
        _soma(out, _sfx_palma(1, 50 + k % 2) * 0.5, k * 0.5 * SR)
    return out


def _sfx_liquido(n=3):
    out = np.zeros(int((n * 0.35 + 0.3) * SR), np.float32)
    for k in range(n):
        d = 0.18
        t = _t(d)
        f = 300 + 500 * t / d
        _soma(out, (np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 12) * 0.4).astype(np.float32), k * 0.35 * SR)
    return out


def _sfx_tchan():
    out = np.zeros(int(2.0 * SR), np.float32)
    for k, m in enumerate((60, 64, 67, 72)):
        s = _osc("saw", _nota(m), 1.6) * _env(int(1.6 * SR), 0.01, 0.8)
        _soma(out, (s * 0.15).astype(np.float32), (0 if k < 3 else 0.18) * SR)
    return out


def _sfx_apito(d=0.8, f=1800):
    t = _t(d)
    s = np.sin(2 * np.pi * f * t + 3 * np.sin(2 * np.pi * 30 * t)) * 0.25
    return (s * np.minimum(1, t * 20) * np.minimum(1, (d - t) * 10)).astype(np.float32)


def _sfx_queda_assobio():
    d = 1.2
    t = _t(d)
    f = 1500 - 1100 * t / d
    s = np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.25
    out = np.zeros(int(1.7 * SR), np.float32)
    _soma(out, s.astype(np.float32), 0)
    _soma(out, _sfx_baque(), d * SR)
    return out


def _sfx_tosse():
    out = np.zeros(int(0.9 * SR), np.float32)
    for k in range(2):
        d = 0.2
        s = _passa_baixa(_ruido(d, 60 + k), 1400) * np.exp(-_t(d) * 14)
        _soma(out, s.astype(np.float32), k * 0.32 * SR, 0.9)
    return out


def _sfx_ronco(d=2.5):
    t = _t(d)
    s = _passa_baixa(_ruido(d, 61), 250) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.8 * t)) ** 2
    return (s * 1.5).astype(np.float32)


def _sfx_multidao(d=3.0):
    t = _t(d)
    s = _passa_baixa(_ruido(d, 62), 900) * (0.7 + 0.3 * np.sin(2 * np.pi * 0.5 * t))
    return (s * 0.6 * np.minimum(1, t) * np.minimum(1, (d - t))).astype(np.float32)


def _sfx_galope(d=2.5):
    out = np.zeros(int(d * SR), np.float32)
    for k in range(int(d / 0.5)):
        for j, dt in enumerate((0, 0.09, 0.2)):
            _soma(out, _sfx_baque(160, 0.12) * 0.5, (k * 0.5 + dt) * SR)
    return out


def _sfx_metal():
    d = 1.0
    t = _t(d)
    s = sum(np.sin(2 * np.pi * f * t) * np.exp(-t * k) for k, f in ((5, 520), (7, 1370), (9, 2210)))
    out = (s * 0.25).astype(np.float32)
    _soma(out, _sfx_clunk(), 0, 0.5)
    return out


def _sfx_chiado(d=1.5):
    return (_passa_alta(_ruido(d, 63), 2500) * 0.25).astype(np.float32)


SONS = {
    "passos": lambda: _sfx_passos(5), "passos_pesados": lambda: _sfx_passos(4, 0.6, True),
    "passos_rapidos": lambda: _sfx_passos(8, 0.18), "pisao": lambda: _sfx_baque(55, 0.6),
    "alavanca": lambda: np.concatenate([_sfx_catraca(0.35, 20), _sfx_clunk()]), "engrenagens": lambda: _sfx_catraca(1.8, 10),
    "espinhos": _sfx_shing, "cofre_abrindo": lambda: np.concatenate([_sfx_catraca(0.8, 12), _sfx_rangido(1.4), _sfx_clunk()]),
    "brilho": _sfx_sinos, "claquete": lambda: _sfx_palma(1, 70) * 1.3, "tosse": _sfx_tosse, "gongo": _sfx_gongo,
    "whoosh": _sfx_whoosh, "whoosh_longo": lambda: _sfx_whoosh(1.4), "whoosh_suave": lambda: _sfx_whoosh(0.8) * 0.5,
    "aplausos": _sfx_aplausos, "multidao": _sfx_multidao, "explosao": _sfx_explosao,
    "explosao_gigante": lambda: _sfx_explosao(3.0, 1.6), "estrondo": lambda: _sfx_explosao(2.0, 1.2),
    "impacto": lambda: _sfx_baque(80, 0.5), "impacto_forte": lambda: np.concatenate([_sfx_baque(60, 0.7)]) * 1.3,
    "impacto_longe": lambda: _sfx_baque(60, 0.6) * 0.4, "queda": lambda: _sfx_baque(70, 0.6),
    "queda_sofa": lambda: _sfx_baque(110, 0.4) * 0.7, "assobio_queda": _sfx_queda_assobio,
    "escorregao": lambda: np.concatenate([_sfx_apito(0.5, 900), _sfx_baque()]),
    "rugido": _sfx_rugido, "trovao": _sfx_trovao, "raio": lambda: np.concatenate([_sfx_vidro()[:SR // 5], _sfx_trovao()]),
    "chuva": _sfx_chuva, "grilo": _sfx_grilo, "tique_taque": _sfx_tique,
    "magia": _sfx_magia, "energia": _sfx_energia, "energia_grande": lambda: _sfx_energia(2.5, True),
    "portal": lambda: _sfx_energia(2.0) + 0, "teletransporte": lambda: np.concatenate([_sfx_magia(), _sfx_whoosh(0.5)]),
    "hipnose": lambda: _sfx_sirene(3.0, 300, 420, 0.7) * 0.6, "tchan": _sfx_tchan,
    "alarme": lambda: _sfx_sirene(3.0, 800, 1100, 2.0), "alarme_loja": lambda: _sfx_bip(1400, 6, 0.15),
    "sirenes": lambda: _sfx_sirene(4.0, 600, 900, 0.8), "alerta": lambda: _sfx_bip(900, 3, 0.18),
    "bip": lambda: _sfx_bip(1200, 1), "botao": lambda: _sfx_bip(800, 1, 0.06), "scanner": lambda: _sfx_sirene(1.5, 1500, 1700, 3) * 0.5,
    "telefones": lambda: _sfx_bip(1600, 8, 0.08), "microfonia": lambda: _sfx_apito(1.2, 3200),
    "chiado": _sfx_chiado, "chiado_radio": _sfx_chiado, "maquina": lambda: _sfx_motor(2.5, 60),
    "maquina_acelerando": lambda: _sfx_energia(2.5, True), "motor_engasgando": lambda: _sfx_motor(2.5, 40, True),
    "motor_morre": lambda: _sfx_motor(1.2, 35, True) * np.linspace(1, 0, int(1.2 * SR)),
    "bomba_gasolina": lambda: _sfx_motor(1.5, 120) * 0.4, "derrapagem": lambda: _sfx_apito(1.0, 1100) * 0.8,
    "trem": lambda: _sfx_galope(3.0), "apito_trem": lambda: _sfx_apito(1.5, 600) + _sfx_apito(1.5, 750),
    "galope": _sfx_galope, "relincho": lambda: _sfx_apito(1.0, 900) * 0.6,
    "metal": _sfx_metal, "metal_quebrando": lambda: np.concatenate([_sfx_metal(), _sfx_vidro()]), "rangido_metal": _sfx_rangido,
    "portao_rangendo": lambda: _sfx_rangido(2.5), "portas_abrindo": lambda: _sfx_whoosh(0.7), "portas_batendo": lambda: _sfx_baque(90, 0.4),
    "pedra_movendo": lambda: _passa_baixa(_ruido(2.0, 64), 400) * 0.8, "tremor": lambda: _passa_baixa(_ruido(2.0, 65), 120) * 1.5,
    "vidro_quebrando": _sfx_vidro, "vidro_rachando": lambda: _sfx_palma(5, 80) * 0.6,
    "algemas": lambda: _sfx_sinos((96, 99), 0.12) + 0, "moedas": lambda: _sfx_sinos((96, 100, 98, 103, 101, 99), 0.05),
    "tilintar_copos": lambda: _sfx_sinos((98, 103), 0.15), "goles": _sfx_liquido, "liquidificador": lambda: _sfx_motor(2.0, 180) * 0.5,
    "mordida": lambda: _sfx_palma(1, 81), "rede": lambda: _sfx_whoosh(0.6), "abraco": lambda: _sfx_whoosh(0.4) * 0.4,
    "esforco": lambda: _sfx_baque(140, 0.3) * 0.3, "ronco": _sfx_ronco, "barriga_roncando": lambda: _sfx_ronco(1.5) * 1.2,
    "chapeu_cai": lambda: _sfx_whoosh(0.4) * 0.5, "apito_cozinha": lambda: _sfx_apito(1.0, 2200),
}

# sons feitos com voz sintética: (personagem, texto, emoção)
SONS_VOZ = {
    "bebe_rindo": ("dani_crianca", "Rá rá rá! Rí rí!", "feliz"),
    "bebe_chorando": ("dani_crianca", "Uééé! Uééé!", "chorando"),
    "risada_maligna": ("prefeito", "Muá rá rá rá rá!", "malvado"),
}


def gerar_som(nome):
    if nome in SONS_VOZ:
        from .vozes import sintetizar
        quem, txt, em = SONS_VOZ[nome]
        return sintetizar(quem, txt, em)[0]
    f = SONS.get(nome)
    if f is None:
        for chave in SONS:
            if nome.startswith(chave):
                f = SONS[chave]
                break
    if f is None:
        return _sfx_whoosh(0.5)
    return np.asarray(f(), np.float32)


# ---------------------------------------------------------------- mixagem
def mixar(dur, falas, sons, musicas):
    """falas: [(t0, amostras)]; sons: [(t0, nome)]; musicas: [(t0, t1, nome)]."""
    n = int(dur * SR) + SR
    voz = np.zeros(n, np.float32)
    for t0, a in falas:
        _soma(voz, a, t0 * SR)
    efx = np.zeros(n, np.float32)
    for t0, nome in sons:
        _soma(efx, gerar_som(nome), t0 * SR, 0.55)
    mus = np.zeros(n, np.float32)
    for t0, t1, nome in musicas:
        if estilo_de(nome) is None:
            continue
        laco = gerar_musica(nome)
        i0, i1 = int(t0 * SR), min(n, int(t1 * SR))
        if i1 <= i0:
            continue
        reps = int(math.ceil((i1 - i0) / len(laco)))
        trecho = np.tile(laco, reps)[: i1 - i0].copy()
        fi, fo = min(len(trecho), int(0.8 * SR)), min(len(trecho), int(1.5 * SR))
        trecho[:fi] *= np.linspace(0, 1, fi)
        trecho[-fo:] *= np.linspace(1, 0, fo)
        mus[i0:i1] += trecho
    # "ducking": a música abaixa quando alguém fala
    from scipy.ndimage import maximum_filter1d, uniform_filter1d
    nivel = maximum_filter1d(np.abs(voz), size=int(0.25 * SR))
    fala_ativa = uniform_filter1d((nivel > 0.02).astype(np.float32), size=int(0.4 * SR))
    ganho_mus = 0.42 - 0.24 * fala_ativa
    mix = voz * 1.0 + efx + mus * ganho_mus
    mix = np.tanh(mix * 1.35) * 0.93
    return mix[: int(dur * SR)].astype(np.float32)
