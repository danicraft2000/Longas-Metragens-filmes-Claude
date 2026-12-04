"""Bonecos vetoriais dos personagens (animação de recorte / cut-out).

Origem local = entre os pés; y para cima é negativo. Altura típica ~560 px.
Cada personagem é desenhado de frente, como nos desenhos originais.
"""
import math
from dataclasses import dataclass
from .desenho import (PRETO, BRANCO, cor, escurece, retangulo, elipse, poligono, linha, arco,
                      estrela, brilho_radial, texto)

PELE = "#f6c79a"
PELE_ESC = "#8d5a34"
SAPATO = "#4a4a4f"


@dataclass
class Pose:
    t: float = 0.0
    emocao: str = "normal"
    boca: float = 0.0          # abertura da boca (fala)
    piscar: float = 0.0        # 1 = olho fechado
    olhar: float = 0.0         # -1 esquerda .. 1 direita
    braco_e: float = 6.0       # graus a partir de "pendurado"
    braco_d: float = 6.0
    passo: float = 0.0         # fase da caminhada
    andando: float = 0.0       # 0..1
    corpo_y: float = 0.0
    rot: float = 0.0
    sx: float = 1.0
    sy: float = 1.0
    forma: str = "normal"
    prop: str = ""
    agachado: float = 0.0
    tremor: float = 0.0
    brilho: float = 0.0        # aura / estrela brilhando
    estrela: bool = False      # usa a estrela de xerife no peito
    seed: int = 1


# ---------------------------------------------------------------- expressões
EXPR = {
    "normal":       dict(sob=(0, 0), boca="sorriso", olho=1.0, pup=1.0),
    "feliz":        dict(sob=(-6, -6), boca="sorrisao", olho=0.92, pup=1.0),
    "triste":       dict(sob=(-10, 8), boca="triste", olho=0.9, pup=1.0),
    "bravo":        dict(sob=(12, -6), boca="reto", olho=0.85, pup=0.9),
    "furioso":      dict(sob=(18, -10), boca="dentes", olho=0.8, pup=0.75),
    "assustado":    dict(sob=(-14, -14), boca="o", olho=1.12, pup=0.6),
    "surpreso":     dict(sob=(-12, -12), boca="o", olho=1.1, pup=0.85),
    "malvado":      dict(sob=(14, -8), boca="malvado", olho=0.75, pup=0.9),
    "cansado":      dict(sob=(-4, 6), boca="reto", olho=0.5, pup=1.0),
    "curioso":      dict(sob=(4, -12), boca="pequeno", olho=1.0, pup=1.0),
    "chorando":     dict(sob=(-12, 10), boca="choro", olho=0.75, pup=1.0, lagrima=1.0),
    "sonolento":    dict(sob=(0, 4), boca="reto", olho=0.25, pup=1.0),
    "envergonhado": dict(sob=(-8, 6), boca="torto", olho=0.9, pup=0.9, rubor=True),
    "determinado":  dict(sob=(8, -4), boca="firme", olho=0.9, pup=0.95),
    "emocionado":   dict(sob=(-10, 6), boca="sorriso", olho=0.95, pup=1.1, lagrima=0.5),
    "irônico":      dict(sob=(6, -10), boca="torto", olho=0.8, pup=1.0),
}


def expr(nome):
    return EXPR.get(nome, EXPR["normal"])


def desenha_boca(ctx, mx, my, mw, estilo, abertura, seed, lw=3.5, labio=None):
    """Boca genérica. abertura>0.08 = falando (boca aberta)."""
    if abertura > 0.08:
        h = 6 + abertura * mw * 0.55
        w = mw * (0.55 + 0.25 * abertura)
        topo = my - h * 0.35
        pts = [(mx - w / 2, topo), (mx + w / 2, topo), (mx + w * 0.38, topo + h * 0.8),
               (mx, topo + h), (mx - w * 0.38, topo + h * 0.8)]
        poligono(ctx, pts, "#5b1414", PRETO, lw, seed, amp=0.6, suave=True)
        if abertura > 0.35:
            elipse(ctx, mx, topo + h * 0.78, w * 0.22, h * 0.18, "#e0525a", None, 0, seed + 1, 0.3, n=10)
        if estilo in ("dentes", "malvado"):
            ctx.rectangle(mx - w * 0.4, topo + 1, w * 0.8, h * 0.18)
            ctx.set_source_rgb(1, 1, 1)
            ctx.fill()
        return
    if estilo == "sorriso":
        arco(ctx, mx, my - mw * 0.25, mw * 0.5, mw * 0.32, 0.35, math.pi - 0.35, lw, seed=seed)
    elif estilo == "sorrisao":
        arco(ctx, mx, my - mw * 0.3, mw * 0.55, mw * 0.45, 0.15, math.pi - 0.15, lw, seed=seed, preench="#5b1414")
    elif estilo == "triste":
        arco(ctx, mx, my + mw * 0.25, mw * 0.4, mw * 0.25, math.pi + 0.4, 2 * math.pi - 0.4, lw, seed=seed)
    elif estilo == "choro":
        arco(ctx, mx, my + mw * 0.3, mw * 0.42, mw * 0.32, math.pi + 0.3, 2 * math.pi - 0.3, lw, seed=seed, preench="#5b1414")
    elif estilo == "o":
        elipse(ctx, mx, my, mw * 0.18, mw * 0.24, "#5b1414", PRETO, lw, seed, 0.4, n=10)
    elif estilo == "pequeno":
        elipse(ctx, mx, my, mw * 0.12, mw * 0.12, "#5b1414", PRETO, lw * 0.8, seed, 0.3, n=8)
    elif estilo == "reto":
        linha(ctx, [(mx - mw * 0.3, my), (mx, my + 1), (mx + mw * 0.3, my)], lw, seed=seed, amp=0.5)
    elif estilo == "firme":
        linha(ctx, [(mx - mw * 0.32, my + 2), (mx, my - 2), (mx + mw * 0.32, my + 1)], lw, seed=seed, amp=0.5)
    elif estilo == "torto":
        linha(ctx, [(mx - mw * 0.3, my + 4), (mx, my + 2), (mx + mw * 0.32, my - 8)], lw, seed=seed, amp=0.5)
    elif estilo == "dentes":
        w, h = mw * 0.8, mw * 0.32
        retangulo(ctx, mx - w / 2, my - h / 2, w, h, BRANCO, PRETO, lw, seed, amp=0.6, raio=6)
        for i in range(1, 5):
            x = mx - w / 2 + w * i / 5
            linha(ctx, [(x, my - h / 2), (x, my + h / 2)], lw * 0.6, seed=seed + i, amp=0.3, suave=False)
    elif estilo == "malvado":
        pts = [(mx - mw * 0.5, my - mw * 0.12), (mx + mw * 0.55, my - mw * 0.2), (mx + mw * 0.35, my + mw * 0.25),
               (mx - mw * 0.3, my + mw * 0.2)]
        poligono(ctx, pts, BRANCO, PRETO, lw, seed, amp=0.5, suave=True)
        linha(ctx, [(mx - mw * 0.45, my + mw * 0.02), (mx + mw * 0.45, my - mw * 0.02)], lw * 0.6, seed=seed + 2, amp=0.3)


# ---------------------------------------------------------------- base
class Boneco:
    nome = "?"
    altura = 560
    escala = 1.0
    lw = 4.0
    contorno = PRETO

    def __init__(self, **kw):
        for k, v in kw.items():
            setattr(self, k, v)

    # -- utilitários de membros
    def braco(self, ctx, ombro, ang, lado, comp, larg, cor_manga, cor_mao, seed, redondo=False, mao_r=None):
        """Desenha um braço girando no ombro. Devolve a posição da mão."""
        phi = math.radians(ang) * (1 if lado < 0 else -1)
        ctx.save()
        ctx.translate(*ombro)
        ctx.rotate(phi)
        if redondo:
            retangulo(ctx, -larg / 2, -larg * 0.3, larg, comp, cor_manga, self.contorno, self.lw, seed, raio=larg / 2)
            elipse(ctx, 0, comp + (mao_r or larg * 0.6) * 0.5, mao_r or larg * 0.65, mao_r or larg * 0.65,
                   cor_mao, self.contorno, self.lw, seed + 1)
        else:
            retangulo(ctx, -larg / 2, 0, larg, comp, cor_manga, self.contorno, self.lw, seed)
            retangulo(ctx, -larg / 2 + 1, comp - 2, larg - 2, larg * 0.85, cor_mao, self.contorno, self.lw, seed + 1)
        ctx.restore()
        d = comp + larg * 0.5
        return (ombro[0] - math.sin(phi) * d, ombro[1] + math.cos(phi) * d)

    def pernas(self, ctx, p, quadril_y, larg, comp, sep, cor_calca, cor_sapato, sapato_w, sapato_h, seed, redondo=False):
        for i, lado in enumerate((-1, 1)):
            fase = p.passo + (0 if lado < 0 else math.pi)
            lift = max(0.0, math.sin(fase)) * 26 * p.andando
            dx = math.cos(fase) * 10 * p.andando
            x = lado * sep + dx
            alt = comp - lift - p.agachado * comp * 0.45
            if redondo:
                retangulo(ctx, x - larg / 2, quadril_y, larg, alt, cor_calca, self.contorno, self.lw, seed + i, raio=larg * 0.3)
            else:
                retangulo(ctx, x - larg / 2, quadril_y, larg, alt, cor_calca, self.contorno, self.lw, seed + i)
            sy = quadril_y + alt
            elipse(ctx, x + lado * sapato_w * 0.15, sy + sapato_h * 0.35, sapato_w / 2, sapato_h / 2,
                   cor_sapato, self.contorno, self.lw, seed + 5 + i)

    def prop(self, ctx, nome, mao, p):
        if not nome:
            return
        desenha_prop(ctx, nome, mao[0], mao[1], p)

    def desenhar(self, ctx, p):
        raise NotImplementedError


# ---------------------------------------------------------------- props
def desenha_prop(ctx, nome, x, y, p):
    if nome == "esmeralda":
        brilho_radial(ctx, x, y - 30, 70, "#7dffb0", 0.35)
        poligono(ctx, [(x, y - 70), (x + 34, y - 40), (x + 22, y), (x - 22, y), (x - 34, y - 40)], "#1fc46a", PRETO, 3.5, 11)
        poligono(ctx, [(x, y - 70), (x + 12, y - 40), (x, y - 5), (x - 12, y - 40)], "#7df0a8", None, 0, 12)
    elif nome == "estrela":
        brilho_radial(ctx, x, y - 20, 60, "#ffe27a", 0.4)
        estrela(ctx, x, y - 20, 26)
    elif nome == "garrafa":
        brilho_radial(ctx, x, y - 35, 60, "#ff9ad5", 0.3)
        retangulo(ctx, x - 18, y - 60, 36, 52, "#f4f0ff", PRETO, 3, 21, raio=10)
        retangulo(ctx, x - 16, y - 40, 32, 30, "#ff8fd0", None, 0, 22, raio=8)
        retangulo(ctx, x - 7, y - 80, 14, 22, "#c9a36b", PRETO, 3, 23)
    elif nome == "pedra":
        brilho_radial(ctx, x, y - 25, 80, "#4fc3ff", 0.5)
        poligono(ctx, [(x - 25, y - 30), (x - 5, y - 55), (x + 25, y - 40), (x + 22, y - 5), (x - 15, y)], "#1e7cff", PRETO, 3.5, 31)
        poligono(ctx, [(x - 8, y - 45), (x + 8, y - 42), (x, y - 25)], "#a9e4ff", None, 0, 32)
    elif nome == "chave":
        linha(ctx, [(x, y - 10), (x, y - 50)], 7, "#d9a520", seed=41, amp=0.3)
        elipse(ctx, x, y - 60, 14, 14, None, "#d9a520", 7, 42)
        linha(ctx, [(x, y - 18), (x + 12, y - 18)], 6, "#d9a520", seed=43, amp=0.3)
    elif nome == "martelo":
        ctx.save()
        ctx.translate(x, y - 10)
        ctx.rotate(-0.5)
        retangulo(ctx, -6, -10, 12, 70, "#8b5a2b", PRETO, 3, 51)
        retangulo(ctx, -28, -32, 56, 28, "#7a4a22", PRETO, 3, 52, raio=4)
        ctx.restore()
    elif nome == "megafone":
        poligono(ctx, [(x - 10, y - 10), (x + 50, y - 35), (x + 50, y + 25), (x - 10, y + 5)], "#f2f2f2", PRETO, 3, 61)
    elif nome == "radio":
        retangulo(ctx, x - 16, y - 40, 32, 50, "#333", PRETO, 3, 71, raio=5)
        linha(ctx, [(x + 8, y - 40), (x + 12, y - 70)], 3, seed=72, amp=0.2)
    elif nome == "saco":
        elipse(ctx, x, y + 20, 48, 52, "#c9a46b", PRETO, 3.5, 81)
        texto(ctx, "$", x, y + 24, 46, PRETO)
    elif nome == "microfone":
        linha(ctx, [(x, y), (x, y - 35)], 7, "#222", seed=91, amp=0.2)
        elipse(ctx, x, y - 45, 13, 15, "#555", PRETO, 3, 92)


# ---------------------------------------------------------------- estilo "cabeça quadrada"
class Quadrado(Boneco):
    """DANICRAFT2000, SAMU_GAMER, RAFA_PRO_REI, pais: estilo blocos."""
    camisa = "#8a2be2"
    manga = None
    calca = "#2741d8"
    sapato = SAPATO
    pele = PELE
    pupila = "#1f3cff"
    cabelo = "#6b3a12"
    cab_w = 176
    cab_h = 168
    tronco_w = 172
    tronco_h = 190
    perna_h = 150
    braco_l = 172

    def geometria(self):
        g = {}
        g["pe"] = 0
        g["quadril"] = -40 - self.perna_h
        g["tronco_topo"] = g["quadril"] - self.tronco_h
        g["cab_topo"] = g["tronco_topo"] - self.cab_h + 4
        return g

    def desenhar(self, ctx, p):
        ctx.save()
        s = self.escala
        ctx.scale(s * p.sx, s * p.sy)
        ctx.rotate(math.radians(p.rot))
        ctx.translate(math.sin(p.t * 40) * p.tremor * 4, p.corpo_y)
        g = self.geometria()
        seed = p.seed
        bob = abs(math.sin(p.passo)) * 8 * p.andando + math.sin(p.t * 2.4) * 1.5
        ag = p.agachado * self.perna_h * 0.45
        # pernas
        self.pernas(ctx, p, g["quadril"] + ag, 58, self.perna_h + 6, 32, self.calca, self.sapato, 96, 44, seed + 10)
        ctx.translate(0, -bob + ag)
        # braços atrás? (desenhados depois do tronco para ficarem à frente)
        tt = g["tronco_topo"]
        tw = self.tronco_w
        self.desenha_tronco(ctx, p, tt, tw, seed)
        manga = self.manga or self.camisa
        mao_e = self.braco(ctx, (-tw / 2 - 14, tt + 14), p.braco_e, -1, self.braco_l, 44, manga, self.pele, seed + 30)
        mao_d = self.braco(ctx, (tw / 2 + 14, tt + 14), p.braco_d, 1, self.braco_l, 44, manga, self.pele, seed + 33)
        self.desenha_pescoco(ctx, p, tt, tw, seed)
        # cabeça
        ctx.save()
        inc = math.sin(p.t * 9) * p.boca * 1.5
        ctx.translate(0, -p.boca * 3)
        ctx.rotate(math.radians(inc * 0.5))
        self.desenha_cabeca(ctx, p, g, seed)
        ctx.restore()
        self.prop(ctx, p.prop, mao_d, p)
        self.extra_frente(ctx, p, g, seed)
        ctx.restore()
        return mao_d

    def desenha_tronco(self, ctx, p, tt, tw, seed):
        retangulo(ctx, -tw / 2, tt, tw, self.tronco_h + 8, self.camisa, self.contorno, self.lw, seed + 20)
        if p.estrela:
            if p.brilho > 0:
                brilho_radial(ctx, -tw * 0.24, tt + 75, 60 + 60 * p.brilho, "#ffe27a", 0.6 * p.brilho)
            estrela(ctx, -tw * 0.24, tt + 75, 22, seed=seed + 21)

    def desenha_pescoco(self, ctx, p, tt, tw, seed):
        pass

    def extra_frente(self, ctx, p, g, seed):
        pass

    def olhos(self, ctx, p, x0, y0, ew, eh, seed, pupila=None, cilios=False):
        e = expr(p.emocao)
        aberto = e["olho"] * (1 - p.piscar)
        pupila = pupila or self.pupila
        for i, lado in enumerate((-1, 1)):
            x = x0 + (0 if lado < 0 else ew - 3)
            retangulo(ctx, x, y0, ew, eh, BRANCO, self.contorno, self.lw, seed + 40 + i)
            if aberto > 0.12:
                pr = 9 * e["pup"]
                px = x + ew / 2 + p.olhar * ew * 0.25 + (3 if lado < 0 else -3)
                py = y0 + eh * 0.58
                elipse(ctx, px, py, pr * 1.0, pr * 1.3, pupila, self.contorno, 2.2, seed + 42 + i, 0.3, n=10)
                elipse(ctx, px - pr * 0.35, py - pr * 0.5, pr * 0.3, pr * 0.3, BRANCO, None, 0, seed, 0.1, n=6)
            # pálpebra (pele) cobrindo de cima
            fech = 1 - min(1.0, aberto)
            if fech > 0.02:
                retangulo(ctx, x + 2, y0 + 2, ew - 4, (eh - 4) * fech, self.pele, None, 0, seed, amp=0.3)
                linha(ctx, [(x, y0 + (eh - 2) * fech), (x + ew, y0 + (eh - 2) * fech)], self.lw * 0.8, seed=seed + 44 + i, amp=0.4)
            if cilios:
                for k in range(3):
                    xx = x + (6 + k * 8 if lado < 0 else ew - 6 - k * 8)
                    linha(ctx, [(xx, y0 + eh), (xx + lado * 6, y0 + eh + 12)], 2.5, seed=seed + 60 + k + i * 3, amp=0.3)
            if e.get("lagrima", 0) > 0:
                ty = y0 + eh + 6 + (p.t * 60 % 40)
                elipse(ctx, x + ew / 2, ty, 6, 9, "#7ec8ff", self.contorno, 2, seed + 50 + i, 0.2, n=8)
        # sobrancelhas
        si, so = e["sob"]
        for i, lado in enumerate((-1, 1)):
            x = x0 + (0 if lado < 0 else ew - 3)
            ix, ox = (x + ew - 8, x + 8) if lado < 0 else (x + 8, x + ew - 8)
            linha(ctx, [(ox, y0 - 12 + so), ((ox + ix) / 2, y0 - 18 + (so + si) / 2), (ix, y0 - 12 + si)], self.lw,
                  seed=seed + 55 + i, amp=0.5)
        if e.get("rubor"):
            for lado in (-1, 1):
                elipse(ctx, x0 + ew + lado * ew * 0.75, y0 + eh + 22, 18, 9, "#ff8a9a", None, 0, seed, 0.3)

    def desenha_cabeca(self, ctx, p, g, seed):
        w, h = self.cab_w, self.cab_h
        top = g["cab_topo"]
        retangulo(ctx, -w / 2, top, w, h, self.pele, self.contorno, self.lw, seed + 35)
        self.rosto(ctx, p, -w / 2, top, w, h, seed)

    def rosto(self, ctx, p, x, y, w, h, seed):
        ew, eh = 72, 50
        self.olhos(ctx, p, -ew + 1.5, y + 46, ew, eh, seed)
        desenha_boca(ctx, 0, y + h - 38, 60, expr(p.emocao)["boca"], p.boca, seed + 70)


class Dani(Quadrado):
    nome = "DANICRAFT2000"
    camisa = "#8b2fe0"
    calca = "#2546e0"
    pupila = "#1e3cff"

    def rosto(self, ctx, p, x, y, w, h, seed):
        # cabelo (faixa) + barba castanha
        retangulo(ctx, x, y, w, 30, self.cabelo, self.contorno, self.lw, seed + 80)
        barba = [(x, y + 100), (x + 30, y + 100), (x + 36, y + h - 40), (x + w / 2, y + h - 18),
                 (x + w - 36, y + h - 40), (x + w - 30, y + 100), (x + w, y + 100), (x + w, y + h), (x, y + h)]
        poligono(ctx, barba, self.cabelo, self.contorno, self.lw, seed + 81)
        super().rosto(ctx, p, x, y, w, h, seed)

    def desenha_cabeca(self, ctx, p, g, seed):
        super().desenha_cabeca(ctx, p, g, seed)
        top = g["cab_topo"]
        # chapéu cinza
        retangulo(ctx, -72, top - 74, 144, 82, "#8c8c8c", self.contorno, self.lw, seed + 90, raio=10)
        retangulo(ctx, -72, top - 14, 144, 12, "#6c6c6c", None, 0, seed + 93)
        poligono(ctx, [(-128, top + 4), (-90, top - 18), (90, top - 18), (130, top - 2), (118, top + 12), (-118, top + 14)],
                 "#9a9a9a", self.contorno, self.lw, seed + 91, suave=True)

    def desenha_pescoco(self, ctx, p, tt, tw, seed):
        # cachecol de arco-íris
        cores = ["#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa"]
        x0 = -tw / 2 + 8
        larg = (tw - 16) / len(cores)
        for i, c in enumerate(cores):
            retangulo(ctx, x0 + i * larg, tt - 6, larg + 1, 34, c, None, 0, seed + 100 + i, amp=0.6)
        retangulo(ctx, x0, tt - 6, tw - 16, 34, None, self.contorno, self.lw, seed + 107)
        ponta = ["#43a047", "#26c6da", "#43a047"]
        for i, c in enumerate(ponta):
            retangulo(ctx, tw / 2 - 52, tt + 26 + i * 34, 30, 34, c, self.contorno, self.lw * 0.8, seed + 110 + i)


class DaniCrianca(Quadrado):
    nome = "DANI CRIANÇA"
    escala = 0.62
    camisa = "#ffd23f"
    calca = "#2546e0"
    pupila = "#1e3cff"
    cachecol = True

    def rosto(self, ctx, p, x, y, w, h, seed):
        retangulo(ctx, x, y, w, 40, self.cabelo, self.contorno, self.lw, seed + 80)
        super().rosto(ctx, p, x, y, w, h, seed)

    def desenha_pescoco(self, ctx, p, tt, tw, seed):
        if p.forma in ("com_cachecol", "normal"):
            Dani.desenha_pescoco(self, ctx, p, tt, tw, seed)


class Samu(Quadrado):
    nome = "SAMU_GAMER"
    camisa = "#ffffff"
    calca = "#e3242b"
    pupila = "#e0201b"

    def desenha_tronco(self, ctx, p, tt, tw, seed):
        super().desenha_tronco(ctx, p, tt, tw, seed)
        linha(ctx, [(-tw / 2 + 18, tt + 12), (tw / 2 - 18, tt + self.tronco_h - 4)], 13, "#e3242b", seed + 120, 0.8, suave=False)
        linha(ctx, [(tw / 2 - 18, tt + 12), (-tw / 2 + 18, tt + self.tronco_h - 4)], 13, "#e3242b", seed + 121, 0.8, suave=False)

    def pernas(self, ctx, p, quadril_y, larg, comp, sep, cor_calca, cor_sapato, sapato_w, sapato_h, seed, redondo=False):
        # shorts vermelhos + perna de pele
        super().pernas(ctx, p, quadril_y, larg, comp, sep, self.pele, cor_sapato, sapato_w, sapato_h, seed)
        retangulo(ctx, -sep - larg / 2 - 4, quadril_y - 2, 2 * sep + larg + 8, comp * 0.42, "#e3242b", self.contorno, self.lw, seed + 9)

    def desenha_cabeca(self, ctx, p, g, seed):
        w, h = self.cab_w, self.cab_h
        top = g["cab_topo"]
        # fita/rabo cinza do capuz
        poligono(ctx, [(-40, top + 8), (-110, top - 50), (-175, top - 40), (-210, top + 10), (-170, top - 10),
                       (-120, top - 18), (-60, top + 26)], "#5c5c5c", self.contorno, self.lw, seed + 130, suave=True)
        retangulo(ctx, -w / 2, top, w, h, self.pele, self.contorno, self.lw, seed + 35)
        retangulo(ctx, -w / 2, top, w, 40, "#2b2b2b", self.contorno, self.lw, seed + 131)
        # máscara na parte de baixo (mexe com a fala)
        mh = h - 104 + p.boca * 8
        retangulo(ctx, -w / 2, top + h - mh, w, mh, "#2b2b2b", self.contorno, self.lw, seed + 132)
        self.olhos(ctx, p, -71, top + 52, 72, 46, seed)


class Rafa(Quadrado):
    nome = "RAFA_PRO_REI"
    camisa = "#ff2fc8"
    calca = "#26307e"
    pupila = "#e0201b"

    def desenha_tronco(self, ctx, p, tt, tw, seed):
        retangulo(ctx, -tw / 2, tt, tw, self.tronco_h + 8, self.camisa, self.contorno, self.lw, seed + 20)
        retangulo(ctx, -tw * 0.2, tt, tw * 0.4, self.tronco_h + 8, "#3fd8f2", self.contorno, self.lw, seed + 22)
        linha(ctx, [(-tw * 0.2, tt), (0, tt + 40), (tw * 0.2, tt)], self.lw, seed=seed + 23, amp=0.5)
        if p.estrela:
            estrela(ctx, tw * 0.3, tt + 70, 20, seed=seed + 21)

    def desenha_cabeca(self, ctx, p, g, seed):
        super().desenha_cabeca(ctx, p, g, seed)
        w = self.cab_w
        top = g["cab_topo"]
        # coroa
        pts = [(-w / 2 + 4, top + 6), (-w / 2 + 4, top - 50), (-w / 4, top - 24), (0, top - 62), (w / 4, top - 24),
               (w / 2 - 4, top - 50), (w / 2 - 4, top + 6)]
        poligono(ctx, pts, "#ffd400", self.contorno, self.lw, seed + 140)
        for i, (gx, c) in enumerate(((-w / 3, "#ff2020"), (0, "#14c814"), (w / 3, "#ff2020"))):
            elipse(ctx, gx, top - 12, 11, 9, c, self.contorno, 2.5, seed + 141 + i, 0.3, n=10)

    def rosto(self, ctx, p, x, y, w, h, seed):
        retangulo(ctx, x, y, w, 28, self.cabelo, self.contorno, self.lw, seed + 80)
        super().rosto(ctx, p, x, y, w, h, seed)


class Pai(Quadrado):
    nome = "PAI"
    camisa = "#d4f000"
    calca = "#2e6b47"
    pupila = "#22c55e"

    def rosto(self, ctx, p, x, y, w, h, seed):
        retangulo(ctx, x, y, w, 44, self.cabelo, self.contorno, self.lw, seed + 80)
        self.olhos(ctx, p, -71, y + 56, 72, 46, seed)
        linha(ctx, [(-14, y + h - 62), (0, y + h - 54), (12, y + h - 62)], 3, seed=seed + 85, amp=0.3)
        desenha_boca(ctx, 0, y + h - 32, 58, expr(p.emocao)["boca"], p.boca, seed + 70)

    def desenha_tronco(self, ctx, p, tt, tw, seed):
        super().desenha_tronco(ctx, p, tt, tw, seed)
        if p.forma == "xerife":
            # colete de xerife + estrela
            retangulo(ctx, -tw / 2, tt, tw * 0.3, self.tronco_h + 8, "#8d5a2b", self.contorno, self.lw, seed + 24)
            retangulo(ctx, tw * 0.2, tt, tw * 0.3, self.tronco_h + 8, "#8d5a2b", self.contorno, self.lw, seed + 25)
            if p.prop != "estrela":
                estrela(ctx, -tw * 0.33, tt + 60, 22, seed=seed + 26)

    def desenha_cabeca(self, ctx, p, g, seed):
        super().desenha_cabeca(ctx, p, g, seed)
        if p.forma == "xerife":
            top = g["cab_topo"]
            retangulo(ctx, -70, top - 70, 140, 76, "#9b6a35", self.contorno, self.lw, seed + 150, raio=22)
            poligono(ctx, [(-140, top - 6), (-100, top + 10), (100, top + 10), (140, top - 6), (110, top - 22), (-110, top - 22)],
                     "#a87540", self.contorno, self.lw, seed + 151, suave=True)
            estrela(ctx, 0, top - 36, 15, seed=seed + 152)


class Mae(Quadrado):
    nome = "MÃE"
    camisa = "#ff1fa8"
    calca = "#d79cff"
    pupila = "#d62bd6"

    def desenha_cabeca(self, ctx, p, g, seed):
        w, h = self.cab_w, self.cab_h
        top = g["cab_topo"]
        # cabelo comprido atrás: duas mechas laterais + topo (nada embaixo do queixo)
        for lado in (-1, 1):
            x_in = lado * (w / 2 - 6)
            x_out = lado * (w / 2 + 40)
            pts = [(x_in, top - 4), (x_out, top + 10), (lado * (w / 2 + 54), top + h + 50), (lado * (w / 2 + 30), top + h + 20),
                   (lado * (w / 2 + 34), top + h + 78), (lado * (w / 2 + 8), top + h + 36), (lado * (w / 2 - 2), top + h + 70),
                   (x_in, top + h - 10)]
            poligono(ctx, pts, self.cabelo, self.contorno, self.lw, seed + 160 + lado)
        poligono(ctx, [(-w / 2 - 20, top + 14), (-w / 2, top - 16), (w / 2, top - 16), (w / 2 + 70, top - 30), (w / 2 + 30, top + 10)],
                 self.cabelo, self.contorno, self.lw, seed + 162)
        retangulo(ctx, -w / 2, top, w, h, self.pele, self.contorno, self.lw, seed + 35)
        franja = [(-w / 2, top), (w / 2, top), (w / 2, top + 30), (w / 4, top + 22), (0, top + 34), (-w / 4, top + 22), (-w / 2, top + 30)]
        poligono(ctx, franja, self.cabelo, self.contorno, self.lw, seed + 161)
        self.olhos(ctx, p, -71, top + 52, 72, 48, seed, cilios=True)
        desenha_boca(ctx, 0, top + h - 36, 56, expr(p.emocao)["boca"], p.boca, seed + 70)


# ---------------------------------------------------------------- estilo "cabeça redonda"
class Redondo(Boneco):
    pele = PELE
    camisa = "#2ee62e"
    calca = "#1f7f86"
    sapato = "#5a5a5a"
    cab_r = 112
    tronco_w = 120
    tronco_h = 160
    perna_h = 120
    braco_l = 140
    manga_curta = True
    olho_r = 40
    nariz = None

    def geometria(self):
        g = {}
        g["quadril"] = -34 - self.perna_h
        g["tronco_topo"] = g["quadril"] - self.tronco_h
        g["cab_cy"] = g["tronco_topo"] - self.cab_r * 0.82
        return g

    def desenhar(self, ctx, p):
        ctx.save()
        ctx.scale(self.escala * p.sx, self.escala * p.sy)
        ctx.rotate(math.radians(p.rot))
        ctx.translate(math.sin(p.t * 40) * p.tremor * 4, p.corpo_y)
        g = self.geometria()
        seed = p.seed
        bob = abs(math.sin(p.passo)) * 8 * p.andando + math.sin(p.t * 2.4) * 1.5
        ag = p.agachado * self.perna_h * 0.45
        self.desenha_pernas(ctx, p, g, seed, ag)
        ctx.translate(0, -bob + ag)
        self.atras(ctx, p, g, seed)
        tt = g["tronco_topo"]
        self.desenha_tronco(ctx, p, g, seed)
        manga = self.camisa
        mao_cor = self.pele
        if self.manga_curta:
            mao_e = self.braco(ctx, (-self.tronco_w / 2 + 6, tt + 16), p.braco_e, -1, self.braco_l, 30, mao_cor, mao_cor, seed + 30, True, 20)
            mao_d = self.braco(ctx, (self.tronco_w / 2 - 6, tt + 16), p.braco_d, 1, self.braco_l, 30, mao_cor, mao_cor, seed + 33, True, 20)
            for lado, ang in ((-1, p.braco_e), (1, p.braco_d)):
                ctx.save()
                ctx.translate(lado * (self.tronco_w / 2 - 6), tt + 16)
                ctx.rotate(math.radians(ang) * (1 if lado < 0 else -1))
                retangulo(ctx, -22, -14, 44, 52, self.camisa, self.contorno, self.lw, seed + 36 + lado, raio=10)
                ctx.restore()
        else:
            mao_e = self.braco(ctx, (-self.tronco_w / 2 + 6, tt + 16), p.braco_e, -1, self.braco_l, 34, self.manga_cor(), mao_cor, seed + 30, True, 20)
            mao_d = self.braco(ctx, (self.tronco_w / 2 - 6, tt + 16), p.braco_d, 1, self.braco_l, 34, self.manga_cor(), mao_cor, seed + 33, True, 20)
        ctx.save()
        ctx.translate(0, -p.boca * 3)
        self.desenha_cabeca(ctx, p, g, seed)
        ctx.restore()
        self.prop(ctx, p.prop, mao_d, p)
        self.frente(ctx, p, g, seed)
        ctx.restore()

    def manga_cor(self):
        return self.camisa

    def atras(self, ctx, p, g, seed):
        pass

    def frente(self, ctx, p, g, seed):
        pass

    def desenha_pernas(self, ctx, p, g, seed, ag):
        self.pernas(ctx, p, g["quadril"] + ag, 44, self.perna_h + 6, 26, self.calca, self.sapato, 78, 38, seed + 10, True)

    def desenha_tronco(self, ctx, p, g, seed):
        tt = g["tronco_topo"]
        retangulo(ctx, -self.tronco_w / 2, tt, self.tronco_w, self.tronco_h + 8, self.camisa, self.contorno, self.lw, seed + 20, raio=18)
        if p.estrela:
            estrela(ctx, self.tronco_w * 0.2, tt + 55, 18, seed=seed + 21)

    def cabelo_atras(self, ctx, p, cx, cy, r, seed):
        pass

    def cabelo_frente(self, ctx, p, cx, cy, r, seed):
        pass

    def desenha_cabeca(self, ctx, p, g, seed):
        r = self.cab_r
        cy = g["cab_cy"]
        self.cabelo_atras(ctx, p, 0, cy, r, seed)
        elipse(ctx, 0, cy, r, r * 0.98, self.pele, self.contorno, self.lw, seed + 35, n=22)
        self.cabelo_frente(ctx, p, 0, cy, r, seed)
        self.rosto(ctx, p, 0, cy, r, seed)

    def olhos_redondos(self, ctx, p, cx, cy, r, seed, oy=-0.12, sep=0.36):
        e = expr(p.emocao)
        orr = self.olho_r
        aberto = e["olho"] * (1 - p.piscar)
        for i, lado in enumerate((-1, 1)):
            ex = cx + lado * r * sep
            ey = cy + r * oy
            elipse(ctx, ex, ey, orr, orr * 1.05, BRANCO, self.contorno, self.lw, seed + 40 + i, n=16)
            if aberto > 0.12:
                pr = orr * 0.26 * e["pup"]
                px = ex + p.olhar * orr * 0.4 - lado * orr * 0.12
                elipse(ctx, px, ey + orr * 0.15, pr, pr * 1.2, PRETO, None, 0, seed + 42 + i, 0.2, n=10)
                elipse(ctx, px - pr * 0.3, ey + orr * 0.15 - pr * 0.45, pr * 0.3, pr * 0.3, BRANCO, None, 0, seed, 0.1, n=6)
            fech = 1 - min(1.0, aberto)
            if fech > 0.02:
                ctx.save()
                ctx.arc(ex, ey, orr - 1.5, 0, 2 * math.pi)
                ctx.clip()
                ctx.rectangle(ex - orr, ey - orr, orr * 2, orr * 2 * fech)
                ctx.set_source_rgb(*cor(self.pele)[:3])
                ctx.fill()
                ctx.restore()
                linha(ctx, [(ex - orr, ey - orr + orr * 2 * fech), (ex + orr, ey - orr + orr * 2 * fech)], self.lw * 0.8,
                      seed=seed + 44 + i, amp=0.4)
            if e.get("lagrima", 0) > 0:
                ty = ey + orr + 8 + (p.t * 60 % 40)
                elipse(ctx, ex, ty, 6, 9, "#7ec8ff", self.contorno, 2, seed + 50 + i, 0.2, n=8)
        si, so = e["sob"]
        for i, lado in enumerate((-1, 1)):
            ex = cx + lado * r * sep
            ey = cy + r * oy - orr - 10
            ix, ox = ex - lado * orr * 0.7, ex + lado * orr * 0.8
            linha(ctx, [(ox, ey + so), (ex, ey - 4 + (so + si) / 2), (ix, ey + si)], self.lw * 1.3, seed=seed + 55 + i, amp=0.5)
        if e.get("rubor"):
            for lado in (-1, 1):
                elipse(ctx, cx + lado * r * 0.6, cy + r * 0.3, 18, 9, "#ff8a9a", None, 0, seed, 0.3)

    def rosto(self, ctx, p, cx, cy, r, seed):
        self.olhos_redondos(ctx, p, cx, cy, r, seed)
        if self.nariz:
            elipse(ctx, cx, cy + r * 0.28, r * 0.16, r * 0.11, self.nariz, self.contorno, self.lw, seed + 66, n=10)
        desenha_boca(ctx, cx, cy + r * 0.55, r * 0.6, expr(p.emocao)["boca"], p.boca, seed + 70)


class LC(Redondo):
    nome = "LCJUNIOR2"
    camisa = "#35e835"
    calca = "#1d7a82"

    def cabelo_atras(self, ctx, p, cx, cy, r, seed):
        pts = []
        for i in range(19):
            a = math.radians(160 + i * 12)
            rr = r * (1.32 if i % 2 == 0 else 1.02)
            pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
        pts += [(cx + r * 0.95, cy + r * 0.2), (cx - r * 0.95, cy + r * 0.2)]
        poligono(ctx, pts, "#6b3a12", self.contorno, self.lw, seed + 170)


class Leo(Redondo):
    nome = "LÉO"
    pele = "#9a6a3d"
    camisa = "#8f8f93"
    calca = "#1d7a82"
    manga_curta = False

    def cabelo_frente(self, ctx, p, cx, cy, r, seed):
        pts = [(cx + math.cos(math.radians(a)) * r * 1.02, cy + math.sin(math.radians(a)) * r * 1.02) for a in range(185, 360, 12)]
        pts.append((cx + r * 0.98, cy - r * 0.15))
        zig = []
        for i in range(8):
            x = cx + r * 0.98 - i * r * 0.28
            zig.append((x, cy - r * (0.42 if i % 2 == 0 else 0.25)))
        pts += zig + [(cx - r * 0.98, cy - r * 0.15)]
        poligono(ctx, pts, "#262626", self.contorno, self.lw, seed + 175)


class Prefeito(Redondo):
    nome = "PREFEITO FAKE"
    camisa = "#36f0f0"
    calca = "#0d1840"
    sapato = "#4a2b12"
    cab_r = 100
    tronco_w = 300
    tronco_h = 260
    perna_h = 90
    braco_l = 150
    olho_r = 40

    def desenha_tronco(self, ctx, p, g, seed):
        tt = g["tronco_topo"]
        cx, cy = 0, tt + self.tronco_h * 0.6
        elipse(ctx, cx, cy, self.tronco_w * 0.62, self.tronco_h * 0.68, self.calca, self.contorno, self.lw, seed + 20, n=24)
        ctx.save()
        ctx.rectangle(-400, tt - 200, 800, self.tronco_h * 0.62 + 200)
        ctx.clip()
        elipse(ctx, cx, cy, self.tronco_w * 0.62, self.tronco_h * 0.68, self.camisa, self.contorno, self.lw, seed + 21, n=24)
        ctx.restore()
        if p.estrela:
            estrela(ctx, 60, tt + 60, 20, seed=seed + 22)

    def desenha_pernas(self, ctx, p, g, seed, ag):
        self.pernas(ctx, p, g["quadril"] + ag, 70, self.perna_h + 6, 70, self.calca, self.sapato, 120, 46, seed + 10, True)

    def desenhar(self, ctx, p):
        if p.forma == "cavalo":
            desenha_cavalo(ctx, p, "#8b5a2b", seed=p.seed + 300)
            ctx.save()
            ctx.translate(0, -170)
            q = Pose(**{**p.__dict__, "andando": 0.0})
            super().desenhar(ctx, q)
            ctx.restore()
            return
        super().desenhar(ctx, p)

    def cabelo_frente(self, ctx, p, cx, cy, r, seed):
        ctx.save()
        ctx.arc(cx, cy, r - 2, 0, 2 * math.pi)
        ctx.clip()
        elipse(ctx, cx + r * 0.45, cy - r * 0.85, r * 0.55, r * 0.42, "#3a2210", None, 0, seed + 180)
        ctx.restore()
        arco(ctx, cx, cy, r, r * 0.98, -1.25, -0.2, self.lw, seed=seed + 181)

    def rosto(self, ctx, p, cx, cy, r, seed):
        self.olhos_redondos(ctx, p, cx + 8, cy + 6, r, seed, oy=-0.05, sep=0.4)
        desenha_boca(ctx, cx + 10, cy + r * 0.6, r * 0.55, expr(p.emocao)["boca"], p.boca, seed + 70)


class Xerife(Redondo):
    nome = "XERIFE MAL"
    camisa = "#8a3a10"
    calca = "#8a3a10"
    sapato = "#5d5d62"
    cab_r = 92
    tronco_w = 96
    tronco_h = 170
    perna_h = 130
    braco_l = 150
    manga_curta = False

    def desenhar(self, ctx, p):
        if p.forma == "cavalo":
            desenha_cavalo(ctx, p, "#3d2b1f", seed=p.seed + 300)
            ctx.save()
            ctx.translate(0, -170)
            q = Pose(**{**p.__dict__, "andando": 0.0})
            super().desenhar(ctx, q)
            ctx.restore()
            return
        super().desenhar(ctx, p)

    def rosto(self, ctx, p, cx, cy, r, seed):
        e = expr(p.emocao)
        si, so = e["sob"]
        aberto = 1 - p.piscar
        # olhos estreitos de vilão (meia-lua) + óculos em linha
        for i, lado in enumerate((-1, 1)):
            ex = cx + lado * r * 0.36
            ey = cy - r * 0.15
            if p.emocao in ("assustado", "surpreso") and aberto > 0.3:
                elipse(ctx, ex, ey, 26, 28, BRANCO, self.contorno, self.lw, seed + 40 + i)
                elipse(ctx, ex, ey + 4, 6, 7, PRETO, None, 0, seed + 42 + i)
            else:
                arco(ctx, ex, ey + 6, 24, 20 * max(0.2, aberto), math.pi, 2 * math.pi, self.lw, seed=seed + 40 + i)
                arco(ctx, ex, ey - 2, 28, 26, math.pi, 2 * math.pi, self.lw * 0.9, seed=seed + 44 + i)
            linha(ctx, [(ex - lado * 30, ey - 34 + so), (ex + lado * 26, ey - 30 + si)], self.lw * 1.2, seed=seed + 46 + i)
        linha(ctx, [(cx - r * 0.95, cy - r * 0.4), (cx - r * 0.65, cy - r * 0.15)], self.lw * 0.8, seed=seed + 48)
        b = e["boca"] if p.emocao not in ("normal", "feliz", "malvado") else "sorrisao_dentes"
        if b == "sorrisao_dentes" and p.boca < 0.08:
            pts = [(cx - r * 0.5, cy + r * 0.28), (cx + r * 0.55, cy + r * 0.2), (cx + r * 0.35, cy + r * 0.7), (cx - r * 0.35, cy + r * 0.72)]
            poligono(ctx, pts, BRANCO, self.contorno, self.lw, seed + 70, amp=0.5, suave=True)
            linha(ctx, [(cx - r * 0.42, cy + r * 0.45), (cx + r * 0.45, cy + r * 0.42)], 2.5, seed=seed + 71)
            elipse(ctx, cx - r * 0.05, cy + r * 0.78, r * 0.1, r * 0.14, "#e02020", self.contorno, 2.5, seed + 72, n=10)
        else:
            desenha_boca(ctx, cx, cy + r * 0.5, r * 0.6, e["boca"], p.boca, seed + 70)

    def desenha_cabeca(self, ctx, p, g, seed):
        super().desenha_cabeca(ctx, p, g, seed)
        r = self.cab_r
        cy = g["cab_cy"]
        # cartola marrom
        if p.forma != "pijama":
            retangulo(ctx, -r * 0.62, cy - r * 2.0, r * 1.24, r * 1.15, "#6b3410", self.contorno, self.lw, seed + 190)
            retangulo(ctx, -r * 0.62, cy - r * 1.05, r * 1.24, r * 0.2, "#8a4a1c", None, 0, seed + 192)
            poligono(ctx, [(-r * 1.15, cy - r * 0.8), (r * 1.15, cy - r * 0.8), (r * 1.0, cy - r * 0.95), (-r * 1.0, cy - r * 0.95)],
                     "#7a3c12", self.contorno, self.lw, seed + 191)
        else:
            poligono(ctx, [(-r * 0.95, cy - r * 0.45), (r * 0.95, cy - r * 0.45), (r * 0.2, cy - r * 1.7), (r * 0.9, cy - r * 1.4)],
                     "#5b8fd6", self.contorno, self.lw, seed + 193, suave=True)


class Terno(Redondo):
    """Saulo e Saule (gêmeos)."""
    camisa = "#111111"
    calca = "#111111"
    sapato = "#111111"
    cab_r = 110
    tronco_w = 112
    tronco_h = 210
    perna_h = 150
    braco_l = 160
    manga_curta = False
    gravata = "#e41b1b"
    sorridente = False

    def desenha_tronco(self, ctx, p, g, seed):
        tt = g["tronco_topo"]
        tw = self.tronco_w
        retangulo(ctx, -tw / 2, tt, tw, self.tronco_h + 8, "#111111", self.contorno, self.lw, seed + 20, raio=12)
        poligono(ctx, [(-tw * 0.3, tt), (tw * 0.3, tt), (0, tt + self.tronco_h * 0.75)], BRANCO, self.contorno, 2.5, seed + 21)
        poligono(ctx, [(-10, tt + 4), (10, tt + 4), (14, tt + self.tronco_h * 0.55), (0, tt + self.tronco_h * 0.68),
                       (-14, tt + self.tronco_h * 0.55)], self.gravata, self.contorno, 2.5, seed + 22)
        if p.forma == "agente":
            retangulo(ctx, -tw / 2 - 10, tt, tw + 20, self.tronco_h + 60, "#c2a46d", self.contorno, self.lw, seed + 23, raio=10)
            linha(ctx, [(0, tt), (0, tt + self.tronco_h + 50)], 3, seed=seed + 24)

    def manga_cor(self):
        return "#111111"

    def desenha_cabeca(self, ctx, p, g, seed):
        r = self.cab_r
        cy = g["cab_cy"]
        elipse(ctx, 0, cy, r, r * 0.98, self.pele, self.contorno, self.lw, seed + 35, n=22)
        if p.forma == "agente":
            retangulo(ctx, -r * 0.8, cy - r * 1.45, r * 1.6, r * 0.7, "#8a6d3b", self.contorno, self.lw, seed + 199, raio=14)
            poligono(ctx, [(-r * 1.35, cy - r * 0.7), (r * 1.35, cy - r * 0.7), (r * 1.1, cy - r * 0.85), (-r * 1.1, cy - r * 0.85)],
                     "#7a5d2b", self.contorno, self.lw, seed + 198)
        else:
            pts = [(-r * 0.98, cy - r * 0.05)]
            for i in range(9):
                a = math.radians(180 + i * 22.5)
                rr = r * (1.03 if i % 2 == 0 else 0.86)
                pts.append((math.cos(a) * rr, cy + math.sin(a) * rr))
            pts += [(r * 0.98, cy - r * 0.05), (r * 0.6, cy - r * 0.55), (r * 0.3, cy - r * 0.35), (0, cy - r * 0.6),
                    (-r * 0.3, cy - r * 0.38), (-r * 0.6, cy - r * 0.58)]
            poligono(ctx, pts, "#111111", self.contorno, self.lw, seed + 195)
        # óculos escuros redondos
        e = expr(p.emocao)
        si, so = e["sob"]
        for i, lado in enumerate((-1, 1)):
            ex = lado * r * 0.33
            linha(ctx, [(ex - lado * 36, cy - r * 0.38 + so), (ex + lado * 30, cy - r * 0.4 + si)], self.lw * 1.2, seed=seed + 196 + i)
            elipse(ctx, ex, cy - r * 0.05, 40, 40, "#1a1a1a", self.contorno, self.lw, seed + 197 + i)
        linha(ctx, [(-r * 0.12, cy - r * 0.08), (r * 0.12, cy - r * 0.08)], 3, seed=seed + 199)
        b = e["boca"]
        if b in ("sorriso", "sorrisao") and self.sorridente:
            b = "sorrisao"
        elif b in ("sorriso",) and not self.sorridente:
            b = "firme"
        desenha_boca(ctx, r * 0.1, cy + r * 0.52, r * 0.55, b, p.boca, seed + 70)


class Iguilda(Redondo):
    nome = "DONA IGUILDA"
    pele = "#f7f3ee"
    camisa = "#c77dff"
    calca = "#f4f4f4"
    sapato = "#4d4d52"
    cab_r = 92
    tronco_w = 104
    tronco_h = 150
    perna_h = 140
    nariz = PRETO

    def atras(self, ctx, p, g, seed):
        if p.forma == "robo":
            tt = g["tronco_topo"]
            for i, (ang, lado) in enumerate(((-20, -1), (15, -1), (-20, 1), (15, 1))):
                x0, y0 = lado * 40, tt + 60 + i % 2 * 50
                x1, y1 = lado * 260, tt - 40 + ang * 3
                x2, y2 = lado * 420, tt + 120 + ang * 2
                linha(ctx, [(x0, y0), (x1, y1), (x2, y2)], 42, "#7a7a7e", seed + 230 + i, 1.5, suave=False)
                linha(ctx, [(x0, y0), (x1, y1), (x2, y2)], 30, "#9a9aa0", seed + 230 + i, 1.5, suave=False)
                estrela(ctx, x2, y2, 38, "#8a8a90", PRETO, 3, pontas=6, seed=seed + 240 + i, interno=0.5)

    def desenha_tronco(self, ctx, p, g, seed):
        tt = g["tronco_topo"]
        tw = self.tronco_w
        if p.forma == "pijama":
            retangulo(ctx, -tw / 2, tt, tw, self.tronco_h + 100, "#b6d7ff", self.contorno, self.lw, seed + 20, raio=16)
            return
        poligono(ctx, [(-tw / 2 - 10, tt + self.tronco_h * 0.5), (tw / 2 + 10, tt + self.tronco_h * 0.5),
                       (tw / 2 + 50, tt + self.tronco_h + 110), (-tw / 2 - 50, tt + self.tronco_h + 110)],
                 "#555559", self.contorno, self.lw, seed + 21)
        retangulo(ctx, -tw / 2, tt, tw, self.tronco_h * 0.62, self.camisa, self.contorno, self.lw, seed + 20, raio=12)
        if p.forma in ("robo", "robo_quebrada"):
            ctx.save()
            ctx.rectangle(0, tt - 10, 200, self.tronco_h + 140)
            ctx.clip()
            retangulo(ctx, -tw / 2 - 50, tt, tw + 100, self.tronco_h + 110, "#7f7f85", self.contorno, self.lw, seed + 22)
            for k in range(6):
                elipse(ctx, 20 + (k % 2) * 30, tt + 20 + k * 35, 4, 4, "#3a3a3a", None, 0, seed + 23 + k)
            ctx.restore()

    def cabelo_atras(self, ctx, p, cx, cy, r, seed):
        pts = [(cx - r * 1.05, cy - r * 0.2), (cx - r * 1.25, cy + r * 1.5), (cx - r * 1.0, cy + r * 1.1),
               (cx - r * 0.95, cy + r * 1.7), (cx - r * 0.7, cy + r * 0.9), (cx + r * 0.7, cy + r * 0.9),
               (cx + r * 0.95, cy + r * 1.7), (cx + r * 1.0, cy + r * 1.1), (cx + r * 1.25, cy + r * 1.5),
               (cx + r * 1.05, cy - r * 0.2), (cx + r * 0.6, cy - r * 1.15), (cx - r * 0.6, cy - r * 1.15)]
        poligono(ctx, pts, "#6b3a12", self.contorno, self.lw, seed + 210, suave=False)

    def cabelo_frente(self, ctx, p, cx, cy, r, seed):
        pts = [(cx - r * 0.95, cy - r * 0.35), (cx - r * 0.7, cy - r * 0.9), (cx, cy - r * 1.08), (cx + r * 0.7, cy - r * 0.9),
               (cx + r * 0.98, cy - r * 0.35), (cx + r * 0.5, cy - r * 0.6), (cx + r * 0.2, cy - r * 0.4), (cx - r * 0.1, cy - r * 0.62),
               (cx - r * 0.5, cy - r * 0.45)]
        poligono(ctx, pts, "#6b3a12", self.contorno, self.lw, seed + 211)

    def rosto(self, ctx, p, cx, cy, r, seed):
        e = expr(p.emocao)
        emo = p.emocao if p.emocao not in ("normal", "feliz") else "malvado"
        q = Pose(**{**p.__dict__, "emocao": emo if emo in EXPR else "bravo"})
        self.olhos_redondos(ctx, q, cx, cy + 6, r, seed, oy=-0.12, sep=0.38)
        if p.forma == "hipnose":
            for lado in (-1, 1):
                for k in range(3):
                    arco(ctx, cx + lado * r * 0.38, cy - r * 0.06, 8 + k * 9, 8 + k * 9, p.t * 6 + k, p.t * 6 + k + 4.5, 3,
                         "#c0207a", seed=seed + 250 + k)
        elipse(ctx, cx, cy + r * 0.3, r * 0.2, r * 0.13, PRETO, self.contorno, self.lw, seed + 66, n=10)
        # boca de dentes afiados
        mw = r * 0.75
        my = cy + r * 0.62
        h = 26 + p.boca * 30
        pts = [(cx - mw / 2, my - 8), (cx + mw / 2, my - 12), (cx + mw * 0.4, my + h * 0.6), (cx, my + h * 0.8), (cx - mw * 0.4, my + h * 0.6)]
        poligono(ctx, pts, BRANCO, "#d01818", 3.5, seed + 70, amp=0.5, suave=True)
        zz = [(cx - mw * 0.42 + i * mw * 0.12, my - 6 + (h * 0.55 if i % 2 else 0)) for i in range(8)]
        linha(ctx, zz, 2.5, seed=seed + 71, amp=0.3, suave=False)
        if p.forma in ("robo", "robo_quebrada"):
            ctx.save()
            ctx.rectangle(cx, cy - r * 1.2, r * 1.3, r * 2.4)
            ctx.clip()
            elipse(ctx, cx, cy, r, r * 0.98, "#808087", self.contorno, self.lw, seed + 260, n=22)
            for k in range(5):
                elipse(ctx, cx + r * 0.75, cy - r * 0.6 + k * r * 0.3, 4, 4, "#3a3a3a", None, 0, seed + 261 + k)
            olho_on = 0.0 if p.forma == "robo_quebrada" else 1.0
            brilho_radial(ctx, cx + r * 0.38, cy - r * 0.06, 50, "#ff2020", 0.6 * olho_on)
            elipse(ctx, cx + r * 0.38, cy - r * 0.06, 34, 34, BRANCO, self.contorno, self.lw, seed + 266)
            elipse(ctx, cx + r * 0.38, cy - r * 0.06, 16, 16, "#ff1a1a" if olho_on else "#555", None, 0, seed + 267)
            ctx.restore()
            linha(ctx, [(cx, cy - r), (cx, cy + r)], 3, seed=seed + 268)

    def desenhar(self, ctx, p):
        if p.forma in ("robo", "robo_quebrada") and self.escala < 1.4:
            antes = self.escala
            self.escala = 1.55
            super().desenhar(ctx, p)
            self.escala = antes
            return
        super().desenhar(ctx, p)


class Amongo(Redondo):
    """Redesenho original: cientista laranja de capacete e jaleco."""
    nome = "AMONGO"
    pele = "#ff8a12"
    camisa = "#ffffff"
    calca = "#ff8a12"
    sapato = "#2a2a2a"
    cab_r = 98
    tronco_w = 118
    tronco_h = 150
    perna_h = 100
    braco_l = 125
    manga_curta = False

    def manga_cor(self):
        return "#f4f4f4"

    def desenha_tronco(self, ctx, p, g, seed):
        tt = g["tronco_topo"]
        tw = self.tronco_w
        retangulo(ctx, -tw / 2, tt, tw, self.tronco_h + 8, "#ff8a12", self.contorno, self.lw, seed + 20, raio=16)
        # jaleco aberto
        retangulo(ctx, -tw / 2 - 6, tt, tw * 0.42, self.tronco_h + 50, "#f4f4f4", self.contorno, self.lw, seed + 21, raio=8)
        retangulo(ctx, tw / 2 + 6 - tw * 0.42, tt, tw * 0.42, self.tronco_h + 50, "#f4f4f4", self.contorno, self.lw, seed + 22, raio=8)
        retangulo(ctx, tw / 2 - tw * 0.32, tt + 50, 26, 30, "#e8e8e8", self.contorno, 2.5, seed + 23)
        linha(ctx, [(tw / 2 - tw * 0.28, tt + 50), (tw / 2 - tw * 0.28, tt + 34)], 4, "#1e88e5", seed + 24)

    def desenha_cabeca(self, ctx, p, g, seed):
        r = self.cab_r
        cy = g["cab_cy"]
        # antena + capacete laranja
        linha(ctx, [(r * 0.5, cy - r * 0.8), (r * 0.75, cy - r * 1.35)], 4, seed=seed + 270)
        elipse(ctx, r * 0.75, cy - r * 1.4, 10, 10, "#ff3030", self.contorno, 3, seed + 271)
        elipse(ctx, 0, cy, r, r * 0.98, "#ff8a12", self.contorno, self.lw, seed + 35, n=22)
        # chapeuzinho amarelo (homenagem ao desenho original)
        poligono(ctx, [(-r * 0.55, cy - r * 0.78), (-r * 0.05, cy - r * 1.05), (r * 0.05, cy - r * 1.42), (-r * 0.6, cy - r * 1.3)],
                 "#ffd21a", self.contorno, self.lw, seed + 272, suave=True)
        # viseira-óculos azul
        vx, vy, vw, vh = -r * 0.82, cy - r * 0.5, r * 1.64, r * 0.95
        retangulo(ctx, vx, vy, vw, vh, "#33c7f5", self.contorno, self.lw, seed + 273, raio=r * 0.4)
        e = expr(p.emocao)
        si, so = e["sob"]
        aberto = e["olho"] * (1 - p.piscar)
        for i, lado in enumerate((-1, 1)):
            ex = lado * r * 0.33
            ey = cy - r * 0.12
            if aberto > 0.15:
                elipse(ctx, ex + p.olhar * 6, ey, 11, 14 * min(1, aberto), PRETO, None, 0, seed + 274 + i)
            else:
                linha(ctx, [(ex - 12, ey), (ex + 12, ey)], 4, seed=seed + 274 + i)
            linha(ctx, [(ex + lado * 22, ey - 26 + so), (ex - lado * 18, ey - 22 + si)], 5, seed=seed + 276 + i)
        # boca de dentes na viseira
        mw = r * 0.9
        my = cy + r * 0.2
        h = 20 + p.boca * 26
        if p.emocao in ("triste", "envergonhado", "emocionado", "chorando") and p.boca < 0.08:
            arco(ctx, 0, my + 18, mw * 0.3, 14, math.pi + 0.3, 2 * math.pi - 0.3, 4, seed=seed + 280)
        else:
            poligono(ctx, [(-mw / 2, my - 6), (mw / 2, my - 12), (mw * 0.35, my + h), (-mw * 0.35, my + h)], BRANCO, PRETO, 3, seed + 280, suave=True)
            zz = [(-mw * 0.45 + i * mw * 0.13, my - 6 + (h * 0.8 if i % 2 else 0)) for i in range(8)]
            linha(ctx, zz, 2.2, seed=seed + 281, amp=0.3, suave=False)

    def desenhar(self, ctx, p):
        if p.forma == "lobisomem":
            desenha_lobisomem(ctx, p, "#ff8a12", "#ffd21a", olhos="#ffea00", chapeu="amongo", escala=1.25)
            return
        super().desenhar(ctx, p)


class Chalao(Redondo):
    """Estilo anime: traço mais fino, sombra em dois tons."""
    nome = "CHALÃO"
    pele = "#f7c6a3"
    camisa = "#2f6b45"
    calca = "#1f2443"
    sapato = "#7a3e22"
    contorno = (0.22, 0.14, 0.1)
    lw = 3.0
    cab_r = 82
    tronco_w = 170
    tronco_h = 175
    perna_h = 105
    braco_l = 130
    manga_curta = False

    def desenha_tronco(self, ctx, p, g, seed):
        tt = g["tronco_topo"]
        tw = self.tronco_w
        retangulo(ctx, -tw / 2, tt, tw, self.tronco_h + 20, "#2f6b45", self.contorno, self.lw, seed + 20, raio=30)
        # sombra anime (lado direito)
        retangulo(ctx, tw * 0.15, tt + 6, tw * 0.33, self.tronco_h + 8, "#245437", None, 0, seed + 25, raio=20)
        poligono(ctx, [(-28, tt), (28, tt), (0, tt + 90)], "#ffffff", self.contorno, self.lw, seed + 21)
        for lado in (-1, 1):
            linha(ctx, [(lado * 30, tt + 2), (lado * 6, tt + 96), (lado * 10, tt + self.tronco_h + 10)], 5, "#d8b23a", seed + 22 + lado)
        # gravata-borboleta vinho
        poligono(ctx, [(-32, tt + 6), (0, tt + 18), (32, tt + 6), (32, tt + 34), (0, tt + 22), (-32, tt + 34)], "#8c1c2c", self.contorno, self.lw, seed + 23)
        if p.prop != "chave":
            linha(ctx, [(0, tt + 100), (0, tt + 140)], 3, "#d8b23a", seed + 26)
            desenha_prop(ctx, "chave", 0, tt + 160, p)

    def manga_cor(self):
        return "#2f6b45"

    def desenha_cabeca(self, ctx, p, g, seed):
        r = self.cab_r
        cy = g["cab_cy"]
        for lado in (-1, 1):
            elipse(ctx, lado * r * 0.98, cy + 4, 18, 24, self.pele, self.contorno, self.lw, seed + 290 + lado)
        elipse(ctx, 0, cy, r, r * 1.02, self.pele, self.contorno, self.lw, seed + 35, n=22)
        ctx.save()
        ctx.arc(0, cy, r - 1, 0, 2 * math.pi)
        ctx.clip()
        elipse(ctx, r * 0.75, cy + r * 0.2, r * 0.5, r, "#e9ad87", None, 0, seed + 36)
        ctx.restore()
        # cabelo branco penteado
        pts = [(-r * 1.05, cy - r * 0.1), (-r * 1.1, cy - r * 0.6), (-r * 0.6, cy - r * 1.15), (r * 0.2, cy - r * 1.25),
               (r * 0.9, cy - r * 0.95), (r * 1.1, cy - r * 0.35), (r * 0.9, cy - r * 0.5), (r * 0.3, cy - r * 0.8),
               (-r * 0.5, cy - r * 0.7), (-r * 0.85, cy - r * 0.35)]
        poligono(ctx, pts, "#f4f4f6", self.contorno, self.lw, seed + 291, suave=True)
        e = expr(p.emocao)
        aberto = e["olho"] * (1 - p.piscar)
        for i, lado in enumerate((-1, 1)):
            ex, ey = lado * r * 0.38, cy - r * 0.02
            if aberto > 0.2:
                elipse(ctx, ex, ey, 17, 20 * min(1.1, aberto), BRANCO, self.contorno, 2, seed + 292 + i)
                elipse(ctx, ex + p.olhar * 4, ey + 2, 11, 14 * min(1, aberto), "#a2531c", None, 0, seed + 294 + i)
                elipse(ctx, ex + p.olhar * 4, ey + 3, 5, 7, "#3a1a08", None, 0, seed + 296 + i)
                elipse(ctx, ex + p.olhar * 4 - 4, ey - 4, 3.5, 3.5, BRANCO, None, 0, seed + 298 + i)
            else:
                arco(ctx, ex, ey, 14, 8, 0.2, math.pi - 0.2, 3, self.contorno, seed=seed + 292 + i)
            elipse(ctx, ex, ey, 30, 30, None, "#3b1f1f", 3, seed + 300 + i)
            si, so = e["sob"]
            linha(ctx, [(ex - lado * 24, ey - 34 + so * 0.6), (ex + lado * 20, ey - 30 + si * 0.6)], 7, "#f0f0f0", seed + 302 + i)
        linha(ctx, [(-r * 0.08, cy), (r * 0.08, cy)], 2.5, "#3b1f1f", seed + 304)
        for lado in (-1, 1):
            elipse(ctx, lado * r * 0.58, cy + r * 0.3, 16, 9, "#ff9a9a", None, 0, seed + 305)
        elipse(ctx, 0, cy + r * 0.22, 14, 11, "#f0a488", self.contorno, 2.5, seed + 306)
        desenha_boca(ctx, 0, cy + r * 0.62, r * 0.55, e["boca"] if p.boca > 0.08 else "sorrisao", p.boca, seed + 70, lw=3)
        # bigodão branco
        for lado in (-1, 1):
            poligono(ctx, [(0, cy + r * 0.34), (lado * r * 0.35, cy + r * 0.3), (lado * r * 0.62, cy + r * 0.48),
                           (lado * r * 0.45, cy + r * 0.52), (lado * r * 0.2, cy + r * 0.48), (0, cy + r * 0.44)],
                     "#f8f8f8", self.contorno, 2.5, seed + 307 + lado, suave=True)


class Figurante(Redondo):
    """Figurantes (equipe de filmagem, moradores, jornalistas, plateia)."""
    cab_r = 88
    tronco_w = 104
    tronco_h = 150
    perna_h = 120
    braco_l = 130
    chapeu = None
    cabelo = "#3a2a1a"
    coque = False

    def cabelo_frente(self, ctx, p, cx, cy, r, seed):
        pts = [(cx - r * 0.98, cy - r * 0.15)]
        for i in range(10):
            a = math.radians(185 + i * 17)
            pts.append((cx + math.cos(a) * r * 1.04, cy + math.sin(a) * r * 1.04))
        pts += [(cx + r * 0.98, cy - r * 0.15), (cx + r * 0.3, cy - r * 0.5), (cx - r * 0.4, cy - r * 0.45)]
        poligono(ctx, pts, self.cabelo, self.contorno, self.lw, seed + 310)
        if self.coque:
            elipse(ctx, cx + r * 0.2, cy - r * 1.1, r * 0.35, r * 0.3, self.cabelo, self.contorno, self.lw, seed + 311)
        if self.chapeu == "bone":
            poligono(ctx, [(cx - r * 0.95, cy - r * 0.35), (cx + r * 0.95, cy - r * 0.35), (cx + r * 0.7, cy - r * 0.95),
                           (cx - r * 0.7, cy - r * 0.95)], "#e53935", self.contorno, self.lw, seed + 312, suave=True)
            retangulo(ctx, cx - r * 1.4, cy - r * 0.42, r * 0.6, r * 0.14, "#c62828", self.contorno, self.lw, seed + 313)
        elif self.chapeu == "cowboy":
            retangulo(ctx, cx - r * 0.6, cy - r * 1.5, r * 1.2, r * 0.75, "#a0703a", self.contorno, self.lw, seed + 314, raio=12)
            poligono(ctx, [(cx - r * 1.3, cy - r * 0.75), (cx + r * 1.3, cy - r * 0.75), (cx + r, cy - r * 0.95), (cx - r, cy - r * 0.95)],
                     "#b07d45", self.contorno, self.lw, seed + 315, suave=True)


class Seguranca(Redondo):
    nome = "SEGURANÇA"
    pele = "#7b5332"
    camisa = "#a9b1bb"
    calca = "#7d858f"
    sapato = "#4a4f57"
    escala = 1.35
    cab_r = 100
    tronco_w = 190
    tronco_h = 200
    perna_h = 120
    braco_l = 150
    manga_curta = False

    def manga_cor(self):
        return "#a9b1bb"

    def cabelo_atras(self, ctx, p, cx, cy, r, seed):
        for lado in (-1, 1):
            elipse(ctx, cx + lado * r * 0.8, cy - r * 0.8, r * 0.32, r * 0.32, self.pele, self.contorno, self.lw, seed + 320 + lado)

    def rosto(self, ctx, p, cx, cy, r, seed):
        elipse(ctx, cx, cy + r * 0.35, r * 0.55, r * 0.42, "#c9a27a", self.contorno, self.lw, seed + 322)
        self.olhos_redondos(ctx, p, cx, cy - 6, r, seed, oy=-0.2, sep=0.35)
        elipse(ctx, cx, cy + r * 0.18, r * 0.18, r * 0.12, PRETO, None, 0, seed + 323)
        desenha_boca(ctx, cx, cy + r * 0.5, r * 0.5, expr(p.emocao)["boca"], p.boca, seed + 70)
        # elmo de cavaleiro (aberto)
        arco(ctx, cx, cy, r * 1.08, r * 1.06, math.pi * 1.05, math.pi * 1.95, 14, "#9aa3ad", seed=seed + 324)


def desenha_cavalo(ctx, p, c, seed):
    """Cavalo de frente-lado simples (para o Velho Oeste)."""
    ctx.save()
    gal = math.sin(p.passo * 1.0) * p.andando
    ctx.translate(0, -abs(gal) * 10)
    for i, dx in enumerate((-110, -60, 60, 110)):
        a = gal * (1 if i % 2 else -1) * 0.4
        ctx.save()
        ctx.translate(dx, -170)
        ctx.rotate(a)
        retangulo(ctx, -14, 0, 28, 170, c, PRETO, 4, seed + i)
        retangulo(ctx, -16, 150, 32, 22, "#2a2a2a", PRETO, 4, seed + 5 + i)
        ctx.restore()
    elipse(ctx, 0, -230, 170, 80, c, PRETO, 4, seed + 10)
    poligono(ctx, [(120, -260), (190, -380), (250, -360), (230, -300), (160, -220)], c, PRETO, 4, seed + 11, suave=True)
    elipse(ctx, 215, -350, 10, 10, PRETO, None, 0, seed + 12)
    poligono(ctx, [(-170, -250), (-230, -200), (-210, -150), (-175, -210)], escurece(c, 0.6), PRETO, 4, seed + 13, suave=True)
    ctx.restore()


def desenha_lobisomem(ctx, p, pelo, detalhe, olhos="#e01010", chapeu="dani", escala=1.65, estrela_on=False):
    """Lobisomem gigante (DANICRAFT2000 branco ou Amongo laranja)."""
    ctx.save()
    ctx.scale(escala * p.sx, escala * p.sy)
    ctx.rotate(math.radians(p.rot))
    ctx.translate(math.sin(p.t * 40) * p.tremor * 4, p.corpo_y)
    seed = p.seed + 400
    bob = abs(math.sin(p.passo)) * 8 * p.andando + math.sin(p.t * 2.0) * 2.5
    if p.brilho > 0:
        brilho_radial(ctx, 0, -300, 380 * (0.8 + 0.2 * math.sin(p.t * 8)), "#6fd3ff", 0.5 * p.brilho)
    # pernas
    for i, lado in enumerate((-1, 1)):
        lift = max(0.0, math.sin(p.passo + (0 if lado < 0 else math.pi))) * 20 * p.andando
        retangulo(ctx, lado * 50 - 32, -175 - lift, 64, 150, pelo, PRETO, 4, seed + i, raio=20)
        elipse(ctx, lado * 58, -22 - lift, 56, 26, pelo, PRETO, 4, seed + 3 + i)
        for k in range(3):
            linha(ctx, [(lado * 58 - 28 + k * 22, -10 - lift), (lado * 58 - 30 + k * 22, 4 - lift)], 4, seed=seed + 5 + k)
    ctx.translate(0, -bob)
    # corpo peludo
    pts = []
    for i in range(26):
        a = 2 * math.pi * i / 26
        rr = 1.0 + (0.1 if i % 2 else -0.02)
        pts.append((math.cos(a) * 150 * rr, -300 + math.sin(a) * 160 * rr))
    poligono(ctx, pts, pelo, PRETO, 4, seed + 10)
    elipse(ctx, 0, -280, 90, 110, "#f4f1ea" if pelo != "#ff8a12" else "#ffc07a", None, 0, seed + 11)
    # braços com garras
    for i, (lado, ang) in enumerate(((-1, p.braco_e), (1, p.braco_d))):
        ctx.save()
        ctx.translate(lado * 135, -400)
        ctx.rotate(math.radians(ang + 8) * (1 if lado < 0 else -1))
        retangulo(ctx, -32, -10, 64, 220, pelo, PRETO, 4, seed + 20 + i, raio=26)
        for k in range(3):
            poligono(ctx, [(-22 + k * 20, 205), (-14 + k * 20, 205), (-18 + k * 20, 235)], "#f0f0f0", PRETO, 3, seed + 24 + k)
        ctx.restore()
    # cachecol + estrela
    if chapeu == "dani":
        cores = ["#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa"]
        for i, c in enumerate(cores):
            retangulo(ctx, -120 + i * 40, -470, 41, 40, c, None, 0, seed + 30 + i, amp=0.6)
        retangulo(ctx, -120, -470, 240, 40, None, PRETO, 4, seed + 37)
    if estrela_on or p.estrela:
        if p.brilho > 0:
            brilho_radial(ctx, 55, -360, 80 + 60 * p.brilho, "#ffe27a", 0.7 * p.brilho)
        estrela(ctx, 55, -360, 26, seed=seed + 38)
    # cabeça de lobo
    cy = -560
    for lado in (-1, 1):
        poligono(ctx, [(lado * 60, cy - 60), (lado * 120, cy - 190), (lado * 135, cy - 40)], pelo, PRETO, 4, seed + 40 + lado)
        poligono(ctx, [(lado * 80, cy - 70), (lado * 115, cy - 150), (lado * 118, cy - 60)], "#ffb3c7", None, 0, seed + 43 + lado)
    pts = []
    for i in range(22):
        a = 2 * math.pi * i / 22
        rr = 1.0 + (0.08 if i % 2 else -0.02)
        pts.append((math.cos(a) * 140 * rr, cy + math.sin(a) * 125 * rr))
    poligono(ctx, pts, pelo, PRETO, 4, seed + 45)
    elipse(ctx, 0, cy + 55, 80, 55, "#f6f2ea" if pelo != "#ff8a12" else "#ffc07a", PRETO, 4, seed + 46)
    elipse(ctx, 0, cy + 20, 26, 18, PRETO, None, 0, seed + 47)
    e = expr(p.emocao)
    for i, lado in enumerate((-1, 1)):
        ex, ey = lado * 55, cy - 30
        elipse(ctx, ex, ey, 30, 26 * (1 - p.piscar * 0.9), BRANCO, PRETO, 4, seed + 48 + i)
        if p.piscar < 0.6:
            elipse(ctx, ex + p.olhar * 6, ey + 2, 12, 14, olhos, None, 0, seed + 50 + i)
        si, so = e["sob"]
        linha(ctx, [(ex + lado * 36, ey - 34 + so), (ex - lado * 30, ey - 28 + si)], 8, seed=seed + 52 + i)
    # boca com presas
    mo = p.boca
    h = 18 + mo * 40
    poligono(ctx, [(-50, cy + 70), (50, cy + 70), (35, cy + 70 + h), (-35, cy + 70 + h)], "#5b1414", PRETO, 4, seed + 54, suave=True)
    for lado in (-1, 1):
        poligono(ctx, [(lado * 32, cy + 70), (lado * 20, cy + 70), (lado * 26, cy + 96)], BRANCO, PRETO, 3, seed + 55 + lado)
    # chapéu
    if chapeu == "dani":
        retangulo(ctx, -60, cy - 175, 120, 60, "#8c8c8c", PRETO, 4, seed + 60, raio=8)
        poligono(ctx, [(-105, cy - 112), (105, cy - 112), (90, cy - 126), (-90, cy - 126)], "#9a9a9a", PRETO, 4, seed + 61)
    elif chapeu == "amongo":
        poligono(ctx, [(-50, cy - 110), (10, cy - 140), (20, cy - 190), (-60, cy - 170)], "#ffd21a", PRETO, 4, seed + 62, suave=True)
    ctx.restore()


class Mutante(Redondo):
    """Formas mutantes originais dos heróis (Relógio dos Heróis)."""
    orelha = "cao"
    pelo = "#ffffff"
    focinho = "#ffffff"
    acessorio = None
    pele_cor = None
    cab_r = 100
    tronco_w = 100
    tronco_h = 140
    perna_h = 110
    braco_l = 125
    manga_curta = False

    def __init__(self, **kw):
        super().__init__(**kw)
        self.pele = self.pelo
        self.camisa = self.pelo
        self.calca = self.pelo
        self.sapato = self.pes if hasattr(self, "pes") else self.pelo

    def manga_cor(self):
        return self.pelo

    def cabelo_atras(self, ctx, p, cx, cy, r, seed):
        if self.orelha == "cao":
            for lado in (-1, 1):
                poligono(ctx, [(cx + lado * r * 0.55, cy - r * 0.8), (cx + lado * r * 1.25, cy - r * 0.6),
                               (cx + lado * r * 1.15, cy + r * 0.3), (cx + lado * r * 0.85, cy - r * 0.2)],
                         escurece(self.pelo, 0.92), self.contorno, self.lw, seed + 500 + lado, suave=True)
        elif self.orelha == "gato":
            for lado in (-1, 1):
                poligono(ctx, [(cx + lado * r * 0.25, cy - r * 0.85), (cx + lado * r * 0.85, cy - r * 1.5), (cx + lado * r * 0.95, cy - r * 0.35)],
                         self.pelo, self.contorno, self.lw, seed + 500 + lado)
                poligono(ctx, [(cx + lado * r * 0.42, cy - r * 0.85), (cx + lado * r * 0.8, cy - r * 1.3), (cx + lado * r * 0.84, cy - r * 0.55)],
                         "#ffb3c7", None, 0, seed + 503 + lado)
        elif self.orelha == "redonda":
            for lado in (-1, 1):
                elipse(ctx, cx + lado * r * 0.75, cy - r * 0.8, r * 0.38, r * 0.38, self.pelo, self.contorno, self.lw, seed + 500 + lado)

    def cabelo_frente(self, ctx, p, cx, cy, r, seed):
        if self.acessorio == "moicano":
            pts = [(cx - r * 0.25, cy - r * 0.9)]
            for i in range(7):
                pts.append((cx - r * 0.2 + i * r * 0.07, cy - r * (1.35 if i % 2 == 0 else 1.05)))
            pts.append((cx + r * 0.3, cy - r * 0.9))
            poligono(ctx, pts, "#22c522", self.contorno, self.lw, seed + 510)
        elif self.acessorio == "crista":
            for k in range(3):
                elipse(ctx, cx - r * 0.2 + k * r * 0.22, cy - r * 1.05 - (k % 2) * 12, r * 0.18, r * 0.2, "#e82020", self.contorno, self.lw, seed + 511 + k)
        elif self.acessorio == "coroa":
            pts = [(cx - r * 0.55, cy - r * 0.8), (cx - r * 0.55, cy - r * 1.25), (cx - r * 0.25, cy - r * 1.05), (cx, cy - r * 1.35),
                   (cx + r * 0.25, cy - r * 1.05), (cx + r * 0.55, cy - r * 1.25), (cx + r * 0.55, cy - r * 0.8)]
            poligono(ctx, pts, "#ffd400", self.contorno, self.lw, seed + 514)
        elif self.acessorio == "chapeu":
            retangulo(ctx, cx - r * 0.55, cy - r * 1.55, r * 1.1, r * 0.6, "#8c8c8c", self.contorno, self.lw, seed + 515, raio=8)
            poligono(ctx, [(cx - r * 1.0, cy - r * 0.92), (cx + r * 1.0, cy - r * 0.92), (cx + r * 0.85, cy - r * 1.05), (cx - r * 0.85, cy - r * 1.05)],
                     "#9a9a9a", self.contorno, self.lw, seed + 516)
        elif self.acessorio == "ninja":
            retangulo(ctx, cx - r * 0.98, cy - r * 0.75, r * 1.96, r * 0.28, "#2b2b2b", self.contorno, self.lw, seed + 517)
            poligono(ctx, [(cx - r * 0.9, cy - r * 0.65), (cx - r * 1.5, cy - r * 0.9), (cx - r * 1.7, cy - r * 0.55), (cx - r * 1.2, cy - r * 0.5)],
                     "#5c5c5c", self.contorno, self.lw, seed + 518, suave=True)

    def rosto(self, ctx, p, cx, cy, r, seed):
        self.olhos_redondos(ctx, p, cx, cy, r, seed, oy=-0.18, sep=0.34)
        if self.orelha == "galinha":
            poligono(ctx, [(cx - r * 0.3, cy + r * 0.2), (cx + r * 0.3, cy + r * 0.2), (cx, cy + r * 0.62 + p.boca * 12)], "#ffd000", self.contorno, self.lw, seed + 520)
            return
        elipse(ctx, cx, cy + r * 0.45, r * 0.45, r * 0.32, self.focinho, self.contorno, self.lw, seed + 521)
        elipse(ctx, cx, cy + r * 0.28, r * 0.16, r * 0.11, PRETO, None, 0, seed + 522)
        desenha_boca(ctx, cx, cy + r * 0.6, r * 0.45, expr(p.emocao)["boca"], p.boca, seed + 70)

    def desenha_tronco(self, ctx, p, g, seed):
        super().desenha_tronco(ctx, p, g, seed)
        if self.acessorio == "chapeu":
            tt = g["tronco_topo"]
            cores = ["#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa"]
            for i, c in enumerate(cores):
                retangulo(ctx, -self.tronco_w / 2 + 6 + i * (self.tronco_w - 12) / 6, tt - 4, (self.tronco_w - 12) / 6 + 1, 26, c, None, 0, seed + 530 + i, amp=0.5)
            retangulo(ctx, -self.tronco_w / 2 + 6, tt - 4, self.tronco_w - 12, 26, None, self.contorno, self.lw, seed + 537)


# ---------------------------------------------------------------- objetos de cena
class Carro(Boneco):
    nome = "carro"

    def desenhar(self, ctx, p):
        ctx.save()
        ctx.scale(self.escala, self.escala)
        tr = math.sin(p.t * 30) * 3 * p.tremor
        ctx.translate(tr, -abs(math.sin(p.passo * 2)) * 3 * p.andando)
        retangulo(ctx, -260, -190, 520, 130, "#e53935", PRETO, 4, p.seed + 1, raio=30)
        poligono(ctx, [(-150, -190), (-100, -290), (130, -290), (190, -190)], "#e53935", PRETO, 4, p.seed + 2)
        poligono(ctx, [(-120, -195), (-85, -270), (0, -270), (0, -195)], "#bfe8ff", PRETO, 3, p.seed + 3)
        poligono(ctx, [(15, -195), (15, -270), (115, -270), (160, -195)], "#bfe8ff", PRETO, 3, p.seed + 4)
        for i, x in enumerate((-160, 160)):
            ctx.save()
            ctx.translate(x, -60)
            ctx.rotate(p.passo * 3)
            elipse(ctx, 0, 0, 52, 52, "#2a2a2a", PRETO, 4, p.seed + 5 + i)
            elipse(ctx, 0, 0, 22, 22, "#bdbdbd", PRETO, 3, p.seed + 7 + i)
            linha(ctx, [(-20, 0), (20, 0)], 3, seed=p.seed + 9)
            ctx.restore()
        elipse(ctx, 245, -150, 16, 12, "#fff59d", PRETO, 3, p.seed + 10)
        ctx.restore()


class CaixaMetalica(Boneco):
    nome = "caixa"

    def desenhar(self, ctx, p):
        retangulo(ctx, -170, -330, 340, 330, "#8f9aa6", PRETO, 4, p.seed + 1)
        for k in range(3):
            linha(ctx, [(-170, -250 + k * 90), (170, -250 + k * 90)], 3, seed=p.seed + 2 + k)
        for x in (-150, 150):
            for y in (-310, -20):
                elipse(ctx, x, y, 6, 6, "#555", None, 0, p.seed + 9)


# ---------------------------------------------------------------- registro
def _bonecos():
    B = {}
    B["dani"] = Dani()
    B["dani_crianca"] = DaniCrianca()
    B["samu"] = Samu()
    B["rafa"] = Rafa()
    B["pai"] = Pai()
    B["mae"] = Mae()
    B["lc"] = LC()
    B["leo"] = Leo()
    B["prefeito"] = Prefeito()
    B["xerife"] = Xerife()
    B["saulo"] = Terno(nome="SAULO", gravata="#e41b1b", sorridente=False)
    B["saule"] = Terno(nome="SAULE", gravata="#1b3ee4", sorridente=True)
    B["agente"] = Terno(nome="AGENTE SECRETO", gravata="#1b3ee4", sorridente=True)
    B["iguilda"] = Iguilda()
    B["amongo"] = Amongo()
    B["chalao"] = Chalao()
    B["seguranca"] = Seguranca()
    B["cinegrafista"] = Figurante(nome="CINEGRAFISTA", camisa="#3949ab", calca="#424242", chapeu="bone", cabelo="#2a1a10")
    B["jornalista"] = Figurante(nome="JORNALISTA", camisa="#d32f2f", calca="#263238", cabelo="#1a1a1a", coque=True, pele="#e8b48a")
    B["locutor"] = Figurante(nome="LOCUTOR", camisa="#1a237e", calca="#1a237e", cabelo="#555555")
    B["misteriosa"] = Figurante(nome="FIGURA MISTERIOSA", camisa="#3a2347", calca="#2a2a2a", cabelo="#2b1a0e", pele="#2b2430")
    B["morador1"] = Figurante(nome="MORADOR", camisa="#c1874a", calca="#5d4037", chapeu="cowboy")
    B["morador2"] = Figurante(nome="MORADORA", camisa="#ef9a9a", calca="#6d4c41", coque=True, cabelo="#8d5a2b")
    B["carro"] = Carro()
    B["caixa_metalica"] = CaixaMetalica()
    # mutantes (formas do Relógio dos Heróis)
    B["dani:mutante"] = Mutante(nome="DANI MUTANTE", pelo="#ffffff", focinho="#ffffff", orelha="cao", acessorio="chapeu")
    B["samu:mutante"] = Mutante(nome="SAMU MUTANTE", pelo="#e11d1d", focinho="#ff6b6b", orelha="cao", acessorio="ninja")
    B["rafa:mutante"] = Mutante(nome="RAFA MUTANTE", pelo="#ffc23a", focinho="#ffe08a", orelha="gato", acessorio="coroa")
    B["lc:mutante"] = Mutante(nome="LC MUTANTE", pelo="#a7a7ad", focinho="#d5d5da", orelha="redonda", acessorio="moicano")
    B["leo:mutante"] = Mutante(nome="LÉO MUTANTE", pelo="#b3b3b8", focinho="#b3b3b8", orelha="galinha", acessorio="crista", pes="#ffd000")
    return B


BONECOS = _bonecos()


def desenhar_personagem(ctx, pid, p):
    """Desenha o personagem `pid` com a pose `p` na origem atual (pés)."""
    if pid == "dani" and p.forma in ("lobisomem", "lobisomem_heroi"):
        q = p
        if p.forma == "lobisomem_heroi":
            q = Pose(**{**p.__dict__, "brilho": max(p.brilho, 0.8), "estrela": True})
        desenha_lobisomem(ctx, q, "#fbfbf8", "#dddddd", olhos="#e01010" if p.forma == "lobisomem" else "#1e88ff")
        return
    chave = f"{pid}:{p.forma}"
    if chave in BONECOS:
        BONECOS[chave].desenhar(ctx, p)
        return
    b = BONECOS.get(pid)
    if b is None:
        b = BONECOS["cinegrafista"]
    if pid == "agente":
        p = Pose(**{**p.__dict__, "forma": "agente"})
    b.desenhar(ctx, p)


def altura_cabeca(pid, forma="normal"):
    """Altura aproximada (px, para cima) do centro da cabeça — usada pela câmera."""
    if pid == "dani" and forma.startswith("lobisomem"):
        return 960
    if pid == "amongo" and forma == "lobisomem":
        return 680
    if pid == "iguilda" and forma.startswith("robo"):
        return 760
    b = BONECOS.get(f"{pid}:{forma}") or BONECOS.get(pid) or BONECOS["cinegrafista"]
    g = b.geometria() if hasattr(b, "geometria") else {}
    esc = getattr(b, "escala", 1.0)
    if "cab_cy" in g:
        h = -g["cab_cy"]
    elif "cab_topo" in g:
        h = -g["cab_topo"] - getattr(b, "cab_h", 160) / 2
    else:
        h = 200
    extra = 170 if forma == "cavalo" else 0
    return h * esc + extra
