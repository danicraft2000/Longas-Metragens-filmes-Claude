"""Configurações gerais do motor."""
import os
import shutil
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
ROTEIRO_DIR = RAIZ / "roteiro"
CACHE = RAIZ / ".cache"
VOZES_DIR = CACHE / "vozes"
FALAS_DIR = CACHE / "falas"
SAIDA = RAIZ / "saida"
FONTES = Path(__file__).resolve().parent / "fontes"

W, H = 1920, 1080          # resolução master (Full HD)
FPS = 24
SR = 44100                 # taxa de amostragem do áudio
CHAO = 1000                # altura (px) onde ficam os pés dos personagens
BOIL = True                # traço "tremidinho" de desenho à mão

# As 3 versões para tablet. Teto de bitrate (vídeo chapado costuma ficar bem abaixo).
QUALIDADES = {
    "baixa": dict(w=854, h=480, crf=26, maxrate="900k", bufsize="1800k", audio="96k"),
    "media": dict(w=1280, h=720, crf=23, maxrate="2000k", bufsize="4000k", audio="128k"),
    "alta": dict(w=1920, h=1080, crf=20, maxrate="5000k", bufsize="10000k", audio="192k"),
}

# Modelos de voz Piper (pt-BR). cadu/faber/jeff: datasets CC0.
MODELOS_VOZ = {
    "cadu": "pt/pt_BR/cadu/medium/pt_BR-cadu-medium",
    "faber": "pt/pt_BR/faber/medium/pt_BR-faber-medium",
    "jeff": "pt/pt_BR/jeff/medium/pt_BR-jeff-medium",
}
URL_VOZES = "https://huggingface.co/rhasspy/piper-voices/resolve/main/"


def instalar_fontes():
    """Copia as fontes Comic Neue (OFL) para ~/.fonts para o cairo encontrar."""
    destino = Path.home() / ".fonts"
    destino.mkdir(exist_ok=True)
    novo = False
    for f in FONTES.glob("*.ttf"):
        alvo = destino / f.name
        if not alvo.exists():
            shutil.copy(f, alvo)
            novo = True
    if novo:
        os.system("fc-cache -f >/dev/null 2>&1")


for _d in (CACHE, VOZES_DIR, FALAS_DIR, SAIDA):
    _d.mkdir(parents=True, exist_ok=True)
