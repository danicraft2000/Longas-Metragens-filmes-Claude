"""Gera a folha de personagens (model sheet) para aprovação."""
import sys
import cairo
from .config import SAIDA, instalar_fontes
from .desenho import texto, quadro, PRETO
from .personagens import Pose, desenhar_personagem

LINHAS = [
    [("dani", "normal", "DANICRAFT2000", {}), ("samu", "normal", "SAMU_GAMER", {}), ("rafa", "normal", "RAFA_PRO_REI", {}),
     ("lc", "normal", "LCJUNIOR2", {}), ("leo", "normal", "LÉO", {}), ("chalao", "normal", "CHALÃO (anime)", {})],
    [("pai", "xerife", "PAI (xerife)", {}), ("mae", "normal", "MÃE", {}), ("dani_crianca", "com_cachecol", "DANI CRIANÇA", {}),
     ("prefeito", "normal", "PREFEITO FAKE", {"prop": "martelo"}), ("xerife", "normal", "XERIFE MAL", {}),
     ("saulo", "normal", "SAULO", {}), ("saule", "normal", "SAULE", {"emocao": "feliz"})],
    [("amongo", "normal", "AMONGO (novo)", {"emocao": "malvado"}), ("iguilda", "normal", "DONA IGUILDA", {"emocao": "bravo"}),
     ("agente", "agente", "AGENTE SECRETO", {}), ("seguranca", "normal", "SEGURANÇA", {}),
     ("jornalista", "normal", "JORNALISTA", {"prop": "microfone"}), ("cinegrafista", "normal", "CINEGRAFISTA", {})],
    [("dani", "mutante", "DANI mutante", {}), ("samu", "mutante", "SAMU mutante", {}), ("rafa", "mutante", "RAFA mutante", {}),
     ("lc", "mutante", "LC mutante", {}), ("leo", "mutante", "LÉO mutante", {})],
    [("dani", "lobisomem", "DANI lobisomem", {"emocao": "furioso"}), ("amongo", "lobisomem", "AMONGO lobisomem", {"emocao": "furioso"}),
     ("iguilda", "robo", "IGUILDA ROBÔ", {"emocao": "furioso"})],
]


def gerar(caminho=None, escala_folha=0.5):
    instalar_fontes()
    W, H = 3200, 5000
    sup = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(sup)
    ctx.set_source_rgb(0.98, 0.97, 0.95)
    ctx.paint()
    quadro(0)
    texto(ctx, "AS AVENTURAS DE DANICRAFT2000 — PERSONAGENS", W / 2, 110, 96, PRETO)
    alturas = [820, 860, 860, 800, 1150]
    y = 240
    for li, (linha_, alt) in enumerate(zip(LINHAS, alturas)):
        n = len(linha_)
        for i, (pid, forma, nome, extra) in enumerate(linha_):
            x = W * (i + 0.5) / n
            p = Pose(forma=forma, seed=7 + i * 13 + li * 101, estrela=pid == "dani" and forma != "mutante", **extra)
            ctx.save()
            ctx.translate(x, y + alt - 90)
            esc = 0.62 if li == 4 else 1.0
            ctx.scale(esc, esc)
            desenhar_personagem(ctx, pid, p)
            ctx.restore()
            texto(ctx, nome, x, y + alt - 40, 44, PRETO)
        y += alt + 20
    caminho = caminho or (SAIDA / "folha_personagens.png")
    sup.write_to_png(str(caminho))
    return caminho


if __name__ == "__main__":
    print(gerar(sys.argv[1] if len(sys.argv) > 1 else None))
