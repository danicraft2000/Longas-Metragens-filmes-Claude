"""Cenários do filme, desenhados em vetor no estilo dos desenhos originais.

Coordenadas do mundo: o palco visível é 1920x1080; os cenários se estendem além
das bordas para permitir movimentos de câmera (zoom para fora, panorâmicas).
`est` guarda estados que mudam durante a cena (alavanca, cofre, estúdio revelado...).
"""
import math
import cairo
from .config import RAIZ, CHAO
from .desenho import (PRETO, BRANCO, cor, escurece, retangulo, elipse, poligono, linha, arco, texto,
                      gradiente_vertical, brilho_radial, estrela)

X0, X1, Y0, Y1 = -1400, 3320, -800, 1800      # área total desenhada
LINHA = 760                                     # onde a parede encontra o chão
CENARIOS = {}
_imagens = {}


def cenario(*nomes):
    def reg(f):
        for n in nomes:
            CENARIOS[n] = f
        return f
    return reg


def desenhar_cenario(ctx, nome, t, est):
    f = CENARIOS.get(nome)
    if f is None:
        f = _generico(nome)
    f(ctx, t, est)


# ---------------------------------------------------------------- utilitários
def fundo(ctx, c):
    ctx.rectangle(X0, Y0, X1 - X0, Y1 - Y0)
    ctx.set_source_rgb(*cor(c)[:3])
    ctx.fill()


def ceu(ctx, c1, c2, ate=LINHA):
    gradiente_vertical(ctx, X0, Y0, X1 - X0, ate - Y0 + 5, c1, c2)


def parede(ctx, c, linha_=LINHA):
    ctx.rectangle(X0, Y0, X1 - X0, linha_ - Y0)
    ctx.set_source_rgb(*cor(c)[:3])
    ctx.fill()


def chao(ctx, c, linha_=LINHA, tabuas=True, seed=5):
    ctx.rectangle(X0, linha_, X1 - X0, Y1 - linha_)
    ctx.set_source_rgb(*cor(c)[:3])
    ctx.fill()
    linha(ctx, [(X0, linha_), (X1, linha_)], 4, seed=seed, amp=1.0, suave=False)
    if tabuas:
        esc = escurece(c, 0.82)
        for i, y in enumerate((linha_ + 70, linha_ + 170, linha_ + 300, linha_ + 470)):
            linha(ctx, [(X0, y), (X1, y)], 2.5, esc, seed + i, 1.0, suave=False)


def janela(ctx, x, y, w, h, ceu_c="#9fe3ff", moldura="#ffffff", seed=10, noite=False):
    retangulo(ctx, x, y, w, h, "#1c2541" if noite else ceu_c, PRETO, 4, seed)
    if noite:
        for k in range(5):
            elipse(ctx, x + 20 + (k * 53) % (w - 30), y + 20 + (k * 37) % (h - 30), 3, 3, "#fff6b0", None, 0, seed + k)
    linha(ctx, [(x + w / 2, y), (x + w / 2, y + h)], 8, moldura, seed + 1, 0.6, suave=False)
    linha(ctx, [(x, y + h / 2), (x + w, y + h / 2)], 8, moldura, seed + 2, 0.6, suave=False)
    retangulo(ctx, x, y, w, h, None, PRETO, 4, seed + 3)


def porta(ctx, x, y, w, h, c="#8b5a2b", seed=20):
    retangulo(ctx, x, y, w, h, c, PRETO, 4, seed)
    elipse(ctx, x + w * 0.82, y + h * 0.55, 8, 8, "#f2c21b", PRETO, 2.5, seed + 1)


def quadro(ctx, x, y, w, h, c="#ffcc80", seed=30, moldura="#8b5a2b"):
    retangulo(ctx, x - 10, y - 10, w + 20, h + 20, moldura, PRETO, 4, seed)
    retangulo(ctx, x, y, w, h, c, PRETO, 3, seed + 1)


def coluna(ctx, x, y0, y1, w=90, c="#efe6d6", seed=40):
    retangulo(ctx, x - w / 2, y0, w, y1 - y0, c, PRETO, 4, seed)
    for k in range(3):
        xx = x - w / 2 + w * (k + 1) / 4
        linha(ctx, [(xx, y0 + 30), (xx, y1 - 30)], 2, escurece(c, 0.8), seed + k, 0.8, suave=False)
    retangulo(ctx, x - w / 2 - 18, y0 - 10, w + 36, 30, c, PRETO, 4, seed + 5)
    retangulo(ctx, x - w / 2 - 18, y1 - 22, w + 36, 30, c, PRETO, 4, seed + 6)


def nuvem(ctx, x, y, s=1.0, seed=50, c="#ffffff"):
    for i, (dx, dy, r) in enumerate(((0, 0, 60), (60, -25, 70), (130, 0, 60), (65, 20, 60))):
        elipse(ctx, x + dx * s, y + dy * s, r * s, r * 0.75 * s, c, None, 0, seed + i)
    for i, (dx, dy, r) in enumerate(((0, 0, 60), (60, -25, 70), (130, 0, 60))):
        arco(ctx, x + dx * s, y + dy * s, r * s, r * 0.75 * s, math.pi * 0.95, math.pi * 2.05, 3, seed=seed + 5 + i)


def montanhas(ctx, base, c, picos, seed=60, neve=False):
    for i, (x, w, h) in enumerate(picos):
        pts = [(x - w / 2, base), (x - w * 0.1, base - h * 0.85), (x, base - h), (x + w * 0.12, base - h * 0.9), (x + w / 2, base)]
        poligono(ctx, pts, c, PRETO, 4, seed + i)
        if neve:
            poligono(ctx, [(x - w * 0.16, base - h * 0.72), (x - w * 0.1, base - h * 0.85), (x, base - h), (x + w * 0.12, base - h * 0.9),
                           (x + w * 0.18, base - h * 0.74), (x + w * 0.05, base - h * 0.8), (x - w * 0.05, base - h * 0.7)],
                     BRANCO, PRETO, 3, seed + 20 + i)


def predios(ctx, base, seed=70, noite=False, escala=1.0, cores=None):
    cores = cores or ["#5e544c", "#5f9ea6", "#6c7a7d", "#6aa864", "#4d6150", "#7f8fa6", "#a68f6c"]
    x = X0
    i = 0
    while x < X1:
        w = (180 + (i * 97) % 160) * escala
        h = (300 + (i * 173) % 420) * escala
        c = cores[i % len(cores)]
        retangulo(ctx, x, base - h, w, h + 40, c, PRETO, 4, seed + i)
        for k in range(int(h // 90)):
            for j in range(int(w // 70)):
                if (i + k + j) % 3:
                    retangulo(ctx, x + 20 + j * 70, base - h + 30 + k * 90, 34, 44,
                              ("#ffe27a" if (i + k * j) % 4 else "#2b3346") if noite else "#d7f3ff", PRETO, 2, seed + i * 10 + k + j, amp=0.6)
        x += w - 6
        i += 1


def arvore(ctx, x, base, s=1.0, copa="#3fa34d", seed=80, pinheiro=False, neve=False):
    retangulo(ctx, x - 18 * s, base - 160 * s, 36 * s, 160 * s, "#7a4a22", PRETO, 4, seed)
    if pinheiro:
        for k in range(3):
            y = base - 140 * s - k * 90 * s
            poligono(ctx, [(x - (150 - k * 35) * s, y), (x, y - 150 * s), (x + (150 - k * 35) * s, y)], copa, PRETO, 4, seed + k + 1)
            if neve:
                poligono(ctx, [(x - 40 * s, y - 100 * s), (x, y - 150 * s), (x + 40 * s, y - 100 * s)], BRANCO, PRETO, 2.5, seed + 9 + k)
    else:
        for k, (dx, dy, r) in enumerate(((-60, -220, 90), (60, -230, 95), (0, -300, 110))):
            elipse(ctx, x + dx * s, base + dy * s, r * s, r * 0.9 * s, copa, PRETO, 4, seed + 1 + k)


def estrelas_ceu(ctx, n=60, seed=90, ate=700):
    for i in range(n):
        x = X0 + ((i * 7919) % 4700)
        y = Y0 + ((i * 104729) % (ate - Y0))
        r = 2 + (i % 3)
        elipse(ctx, x, y, r, r, "#fffbe0", None, 0, seed + i, 0.2, n=6)


def imagem(ctx, caminho, x, y, w, h):
    if caminho not in _imagens:
        _imagens[caminho] = cairo.ImageSurface.create_from_png(str(caminho))
    img = _imagens[caminho]
    ctx.save()
    ctx.translate(x, y)
    ctx.scale(w / img.get_width(), h / img.get_height())
    ctx.set_source_surface(img, 0, 0)
    ctx.get_source().set_filter(cairo.FILTER_GOOD)
    ctx.paint()
    ctx.restore()


def holofote(ctx, x, y, alvo_x, alvo_y, ligado=True, seed=100):
    if ligado:
        ctx.move_to(x, y)
        ctx.line_to(alvo_x - 380, alvo_y)
        ctx.line_to(alvo_x + 380, alvo_y)
        ctx.close_path()
        g = cairo.LinearGradient(x, y, alvo_x, alvo_y)
        g.add_color_stop_rgba(0, 1, 0.98, 0.8, 0.35)
        g.add_color_stop_rgba(1, 1, 0.98, 0.8, 0.0)
        ctx.set_source(g)
        ctx.fill()
    linha(ctx, [(x, y), (x, y + 900)], 10, "#333", seed, 0.6, suave=False)
    for dx in (-90, 90):
        linha(ctx, [(x, y + 860), (x + dx, y + 960)], 8, "#333", seed + 1, 0.6, suave=False)
    retangulo(ctx, x - 70, y - 60, 140, 110, "#2b2b2b", PRETO, 4, seed + 2, raio=10)
    elipse(ctx, x, y + 10, 46, 30, "#fff6c9" if ligado else "#777", PRETO, 3, seed + 3)


# ---------------------------------------------------------------- cenários
@cenario("preto")
def _preto(ctx, t, est):
    fundo(ctx, "#000000")


@cenario("banco_central")
def _banco_central(ctx, t, est):
    """Set de filmagem do Banco Central abandonado (Cena 03). Revela o estúdio no CORTA!"""
    revela = est.get("revela")
    # estúdio em volta (só aparece quando a câmera se afasta)
    fundo(ctx, "#3b3d44")
    ctx.rectangle(X0, 980, X1 - X0, Y1 - 980)
    ctx.set_source_rgb(*cor("#55575f"))
    ctx.fill()
    for i, x in enumerate(range(-1300, 3300, 260)):
        linha(ctx, [(x, 980), (x - 200, 1800)], 2, "#4a4c54", 200 + i, 0.5, suave=False)
    # set: parede de "mármore" envelhecido
    sx0, sx1, sy0 = -90, 2010, -60
    ctx.rectangle(sx0, sy0, sx1 - sx0, LINHA - sy0)
    ctx.set_source_rgb(*cor("#d8c9a8"))
    ctx.fill()
    for i in range(14):
        x = sx0 + 40 + i * 150
        linha(ctx, [(x, sy0), (x + 30, LINHA)], 2, "#c4b38f", 300 + i, 1.2, suave=False)
    # vigas do teto
    retangulo(ctx, sx0, sy0, sx1 - sx0, 70, "#7a5230", PRETO, 4, 310)
    # placa
    retangulo(ctx, 560, 70, 800, 90, "#8b5a2b", PRETO, 4, 311, raio=8)
    texto(ctx, "BANCO CENTRAL DO OESTE", 960, 115, 54, "#ffe9b0", contorno=PRETO, lw_cont=5)
    # colunas
    for i, x in enumerate((140, 470, 1450, 1780)):
        coluna(ctx, x, 180, LINHA, 96, "#efe6d6", 320 + i * 10)
    # cofre redondo gigante no fundo
    cx, cy, r = 960, 470, 230
    elipse(ctx, cx, cy, r + 30, r + 30, "#5d6268", PRETO, 5, 360, n=26)
    ab = est.get("cofre")
    abertura = 0.0 if ab is None else min(1.0, max(0.0, (t - ab) / 1.6))
    if abertura > 0:
        elipse(ctx, cx, cy, r, r, "#1d1f24", PRETO, 4, 361, n=24)
        brilho_radial(ctx, cx, cy, r * 1.2, "#7dffb0", 0.25 * abertura)
    ctx.save()
    ctx.translate(cx - r * abertura * 1.6, cy)
    ctx.scale(1 - 0.6 * abertura, 1)
    elipse(ctx, 0, 0, r, r, "#9aa1a8", PRETO, 5, 362, n=24)
    elipse(ctx, 0, 0, r * 0.75, r * 0.75, None, "#6b7279", 4, 363, n=22)
    ang = (t - ab) * 2 if ab is not None else 0
    for k in range(4):
        a = ang + k * math.pi / 2
        linha(ctx, [(0, 0), (math.cos(a) * 95, math.sin(a) * 95)], 14, "#c9a227", 364 + k, 0.5, suave=False)
    elipse(ctx, 0, 0, 34, 34, "#c9a227", PRETO, 4, 368)
    ctx.restore()
    # balcão com grades à esquerda e à direita do cofre
    for i, x0 in enumerate((240, 1320)):
        retangulo(ctx, x0, 560, 360, 200, "#8b5a2b", PRETO, 4, 370 + i)
        retangulo(ctx, x0, 380, 360, 180, None, PRETO, 4, 372 + i)
        for k in range(9):
            linha(ctx, [(x0 + 20 + k * 40, 380), (x0 + 20 + k * 40, 560)], 4, "#4a4a4a", 380 + k + i * 10, 0.6, suave=False)
        texto(ctx, "CAIXA", x0 + 180, 600, 38, "#ffe9b0", contorno=PRETO, lw_cont=4)
    # chão de tábuas
    ctx.rectangle(sx0, LINHA, sx1 - sx0, 980 - LINHA)
    ctx.set_source_rgb(*cor("#a07a4c"))
    ctx.fill()
    linha(ctx, [(sx0, LINHA), (sx1, LINHA)], 4, seed=390, suave=False)
    for k, y in enumerate((830, 910)):
        linha(ctx, [(sx0, y), (sx1, y)], 2.5, "#86633c", 391 + k, 1.0, suave=False)
    for k in range(12):
        x = sx0 + 80 + k * 175
        linha(ctx, [(x, LINHA), (x - 40, 980)], 2, "#86633c", 395 + k, 0.8, suave=False)
    linha(ctx, [(sx0, 980), (sx1, 980)], 4, seed=399, suave=False)
    # teias de aranha nos cantos
    for i, (x, y, sgn) in enumerate(((sx0 + 70, sy0 + 70, 1), (sx1 - 70, sy0 + 70, -1))):
        for k in range(5):
            a = math.radians(5 + k * 20)
            linha(ctx, [(x, y), (x + sgn * math.cos(a) * 200, y + math.sin(a) * 200)], 1.8, "#f5f5f5", 400 + k + i * 9, 0.5, suave=False)
        for rr in (60, 110, 160):
            pts = [(x + sgn * math.cos(math.radians(5 + k * 20)) * rr, y + math.sin(math.radians(5 + k * 20)) * rr) for k in range(5)]
            linha(ctx, pts, 1.8, "#f5f5f5", 410 + rr + i, 0.5)
    # alavanca enferrujada na parede direita
    ax, ay = 1640, 560
    retangulo(ctx, ax - 40, ay - 20, 80, 130, "#7d7f85", PRETO, 4, 420, raio=8)
    pux = est.get("alavanca")
    u = 0.0 if pux is None else min(1.0, max(0.0, (t - pux) / 0.5))
    ang = math.radians(-35 + 70 * u)
    bx, by = ax + math.sin(ang) * 120, ay + 40 - math.cos(ang) * 120
    linha(ctx, [(ax, ay + 40), (bx, by)], 14, "#5a3d22", 421, 0.4, suave=False)
    elipse(ctx, bx, by, 22, 22, "#d32f2f", PRETO, 4, 422)
    # poeira no ar
    for i in range(18):
        px = (i * 211 + t * 12 * (1 + i % 3)) % 2000 - 40
        py = 200 + (i * 97 + math.sin(t + i) * 30) % 600
        elipse(ctx, px, py, 3, 3, (1, 1, 0.9, 0.5), None, 0, 430 + i, 0.2, n=6)
    # bordas do set (sarrafos de madeira) e equipamentos — visíveis ao afastar
    for i, x in enumerate((sx0 - 30, sx1 + 30)):
        retangulo(ctx, x - 30, sy0 - 40, 60, 1060, "#c8a77a", PRETO, 4, 440 + i)
        linha(ctx, [(x, 200), (x + (160 if i else -160), 980)], 16, "#b08d5d", 442 + i, 0.6, suave=False)
    retangulo(ctx, sx0 - 60, sy0 - 120, sx1 - sx0 + 120, 60, "#2b2b2b", PRETO, 4, 450)
    if revela is not None:
        holofote(ctx, -480, -350, 600, 980, True, 460)
        holofote(ctx, 2400, -350, 1300, 980, True, 470)
        desenha_camera_filmagem(ctx, -620, 1000, 480)
        desenha_cadeira_diretor(ctx, 2350, 1000, 490)
        from .personagens import Pose, desenhar_personagem
        for i, (pid, x, prop) in enumerate((("morador1", -360, ""), ("locutor", 2600, ""), ("morador2", -820, ""))):
            ctx.save()
            ctx.translate(x, 1010)
            desenhar_personagem(ctx, pid, Pose(t=t, seed=500 + i * 17, piscar=1.0 if (t * 0.7 + i) % 4 < 0.15 else 0.0,
                                                emocao="feliz", braco_e=10 + 120 * max(0, math.sin(t * 3 + i)) * (i == 1)))
            ctx.restore()
        # microfone boom
        linha(ctx, [(2200, -500), (1500, -80)], 10, "#3a3a3a", 495, 0.5, suave=False)
        elipse(ctx, 1490, -70, 50, 26, "#6b6b6b", PRETO, 4, 496)


def desenha_camera_filmagem(ctx, x, base, seed):
    for dx in (-110, 0, 110):
        linha(ctx, [(x, base - 330), (x + dx, base)], 10, "#333", seed + dx, 0.5, suave=False)
    retangulo(ctx, x - 150, base - 470, 260, 150, "#2b2b2b", PRETO, 4, seed + 1, raio=12)
    retangulo(ctx, x + 100, base - 440, 110, 90, "#3a3a3a", PRETO, 4, seed + 2)
    for k, dx in enumerate((-80, 40)):
        elipse(ctx, x + dx, base - 520, 62, 62, "#3a3a3a", PRETO, 4, seed + 3 + k)
        elipse(ctx, x + dx, base - 520, 14, 14, "#888", PRETO, 2, seed + 5 + k)
    texto(ctx, "DC2000", x - 20, base - 395, 30, "#ffd400")


def desenha_cadeira_diretor(ctx, x, base, seed):
    for dx in (-90, 90):
        linha(ctx, [(x + dx, base), (x - dx, base - 220)], 9, "#8b5a2b", seed + dx, 0.5, suave=False)
    retangulo(ctx, x - 110, base - 240, 220, 26, "#222", PRETO, 3, seed + 1)
    retangulo(ctx, x - 110, base - 420, 220, 110, "#222", PRETO, 3, seed + 2)
    texto(ctx, "DIRETOR", x, base - 365, 40, "#ffd400")
    linha(ctx, [(x - 100, base - 420), (x - 100, base - 220)], 9, "#8b5a2b", seed + 3, 0.5, suave=False)
    linha(ctx, [(x + 100, base - 420), (x + 100, base - 220)], 9, "#8b5a2b", seed + 4, 0.5, suave=False)


@cenario("sala_descanso")
def _sala_descanso(ctx, t, est):
    parede(ctx, "#f6e7c8")
    chao(ctx, "#b98a56")
    janela(ctx, 120, 180, 360, 300)
    for i, (x, c, txt) in enumerate(((760, "#ff8a65", "HERÓIS"), (1150, "#64b5f6", "O OESTE"), (1540, "#ba68c8", "AVENTURA"))):
        quadro(ctx, x, 170, 240, 320, c, 600 + i * 3)
        texto(ctx, txt, x + 120, 330, 40, BRANCO, contorno=PRETO, lw_cont=4)
    # sofá
    retangulo(ctx, 1180, 640, 700, 220, "#c0392b", PRETO, 4, 610, raio=30)
    retangulo(ctx, 1150, 720, 760, 170, "#e74c3c", PRETO, 4, 611, raio=30)
    # mesa com pão de queijo e cafeteira
    retangulo(ctx, 300, 760, 420, 40, "#8b5a2b", PRETO, 4, 612)
    for dx in (330, 690):
        retangulo(ctx, dx - 10, 800, 20, 180, "#6d4422", PRETO, 4, 613 + dx)
    elipse(ctx, 430, 745, 90, 22, BRANCO, PRETO, 3, 620)
    for k in range(6):
        elipse(ctx, 380 + k * 20, 735 - (k % 2) * 12, 16, 13, "#f3c36b", PRETO, 2.5, 621 + k)
    retangulo(ctx, 580, 640, 80, 120, "#37474f", PRETO, 4, 630, raio=10)
    retangulo(ctx, 590, 690, 60, 50, "#6d4c41", PRETO, 3, 631)


def _interior(parede_c, chao_c, extra=None, tabuas=True, noite=False):
    def f(ctx, t, est):
        parede(ctx, parede_c)
        chao(ctx, chao_c, tabuas=tabuas)
        if extra:
            extra(ctx, t, est)
        if noite:
            ctx.rectangle(X0, Y0, X1 - X0, Y1 - Y0)
            ctx.set_source_rgba(0.05, 0.08, 0.25, 0.35)
            ctx.fill()
    return f


def _exterior(c1, c2, chao_c, extra=None, linha_=LINHA, noite=False):
    def f(ctx, t, est):
        ceu(ctx, c1, c2, linha_)
        if noite:
            estrelas_ceu(ctx)
            elipse(ctx, 1600, 160, 70, 70, "#fff6c9", PRETO, 3, 700)
        if extra:
            extra(ctx, t, est)
        ctx.rectangle(X0, linha_, X1 - X0, Y1 - linha_)
        ctx.set_source_rgb(*cor(chao_c)[:3])
        ctx.fill()
        linha(ctx, [(X0, linha_), (X1, linha_)], 4, seed=701, suave=False)
    return f


# --- casas e hotel
def _casa1987_extra(ctx, t, est):
    janela(ctx, 1300, 180, 380, 300)
    retangulo(ctx, 300, 560, 360, 260, "#f8bbd0", PRETO, 4, 710)       # berço
    for k in range(8):
        linha(ctx, [(320 + k * 45, 560), (320 + k * 45, 800)], 4, seed=711 + k, suave=False)
    quadro(ctx, 820, 220, 260, 200, "#a5d6a7", 720)


def _hotel_recepcao_extra(ctx, t, est):
    retangulo(ctx, 1150, 560, 650, 220, "#1f5f3f", PRETO, 4, 730)
    retangulo(ctx, 1150, 540, 650, 40, "#d8b23a", PRETO, 4, 731)
    texto(ctx, "HOTEL'S CHALÃO", 960, 140, 80, "#d8b23a", contorno=PRETO, lw_cont=6)
    retangulo(ctx, 240, 260, 260, 500, "#9e9e9e", PRETO, 4, 732)
    retangulo(ctx, 240, 260, 130, 500, "#bdbdbd", PRETO, 4, 733)
    retangulo(ctx, 210, 200, 320, 50, "#ffeb3b", PRETO, 4, 734)
    texto(ctx, "EM MANUTENÇÃO", 370, 225, 30, PRETO)
    for i in range(5):
        retangulo(ctx, 1250 + i * 110, 300, 70, 90, "#8b5a2b", PRETO, 3, 740 + i)
        elipse(ctx, 1285 + i * 110, 330, 8, 8, "#d8b23a", PRETO, 2, 746 + i)


def _hotel_escadas_extra(ctx, t, est):
    for k in range(9):
        y = LINHA + 220 - k * 120
        x = 200 + k * 190
        retangulo(ctx, x, y, 260, 120, "#9c6b3f", PRETO, 4, 760 + k)
    linha(ctx, [(200, LINHA + 120), (1900, LINHA - 900)], 8, "#5d4037", 770, 0.8, suave=False)
    janela(ctx, 1500, 150, 220, 220)


def _apartamento_extra(noite=False, tempestade=False):
    def f(ctx, t, est):
        x, y, w, h = 200, 120, 1520, 520
        if tempestade:
            gradiente_vertical(ctx, x, y, w, h, "#1b2a8a", "#3d7bff")
        elif noite:
            gradiente_vertical(ctx, x, y, w, h, "#0d1340", "#2a3a80")
        else:
            gradiente_vertical(ctx, x, y, w, h, "#7fd9ff", "#d9f6ff")
        ctx.save()
        ctx.rectangle(x, y, w, h)
        ctx.clip()
        ctx.translate(0, 300)
        predios(ctx, y + h - 280, 780, noite or tempestade, 0.55)
        ctx.restore()
        if tempestade and int(t * 3) % 7 == 0:
            linha(ctx, [(900, y), (860, y + 160), (930, y + 200), (880, y + 380)], 8, "#bfe9ff", 790, 2, suave=False)
        retangulo(ctx, x, y, w, h, None, PRETO, 6, 791)
        for k in range(1, 4):
            linha(ctx, [(x + w * k / 4, y), (x + w * k / 4, y + h)], 10, BRANCO, 792 + k, 0.6, suave=False)
        retangulo(ctx, 1250, 700, 560, 170, "#7e57c2", PRETO, 4, 796, raio=24)
        retangulo(ctx, 1230, 770, 600, 130, "#9575cd", PRETO, 4, 797, raio=24)
    return f


def _restaurante_extra(ctx, t, est):
    for i in range(3):
        elipse(ctx, 400 + i * 560, 120, 90, 30, "#ffd54f", PRETO, 3, 800 + i)
        brilho_radial(ctx, 400 + i * 560, 140, 200, "#fff3b0", 0.35)
    for i in range(4):
        janela(ctx, 140 + i * 460, 220, 260, 300, noite=True, seed=810 + i * 4)


# --- laboratório
def _lab_extra(tipo):
    def f(ctx, t, est):
        for i in range(8):
            linha(ctx, [(X0, 100 + i * 95), (X1, 100 + i * 95)], 2, "#5a6470", 820 + i, 0.6, suave=False)
        if tipo in ("maquina", "monitores", "salao"):
            for i in range(6):
                x = 60 + i * 340
                retangulo(ctx, x, 160, 220, 140, "#102027", PRETO, 4, 830 + i, raio=8)
                for k in range(4):
                    linha(ctx, [(x + 20, 190 + k * 25), (x + 60 + ((i + k) * 37) % 140, 190 + k * 25)], 5,
                          "#00e5ff" if (k + i) % 2 else "#76ff03", 840 + i * 5 + k, 0.3, suave=False)
        if tipo == "maquina":
            cx = 1056
            retangulo(ctx, cx - 260, 300, 520, 460, "#78909c", PRETO, 5, 860, raio=20)
            elipse(ctx, cx, 470, 120, 120, "#263238", PRETO, 5, 861)
            if est.get("maquina") is not None:
                brilho_radial(ctx, cx, 470, 260, "#4fc3ff", 0.5 + 0.2 * math.sin(t * 12))
            for k in range(3):
                elipse(ctx, cx - 160 + k * 160, 680, 22, 22, ("#ff1744", "#ffea00", "#00e676")[k], PRETO, 3, 862 + k)
            texto(ctx, "MÁQUINA DO RETORNO", cx, 340, 36, "#ffd400", contorno=PRETO, lw_cont=4)
            for k in range(4):
                linha(ctx, [(cx - 260, 360 + k * 90), (cx - 520, 300 + k * 120), (X0, 300 + k * 120)], 12, "#37474f", 870 + k, 0.8)
        if tipo == "monitores":
            retangulo(ctx, 360, 120, 1200, 480, "#0b1a24", PRETO, 6, 880, raio=10)
            texto(ctx, "CÂMERA 07 — ESTACIONAMENTO", 960, 160, 34, "#76ff03")
            desenha_lobisomem_silhueta(ctx, 960, 560, 0.35)
        if tipo == "cela":
            for k in range(14):
                linha(ctx, [(980 + k * 70, 60), (980 + k * 70, 1000)], 14, "#37474f", 890 + k, 0.6, suave=False)
            linha(ctx, [(960, 80), (1950, 80)], 16, "#37474f", 905, 0.5, suave=False)
        if tipo == "corredor":
            for k in range(4):
                porta(ctx, 120 + k * 480, 300, 220, 460, "#607d8b", 910 + k)
            elipse(ctx, 1700, 200, 60, 60, "#fafafa", PRETO, 4, 915)
            linha(ctx, [(1700, 200), (1700, 160)], 4, seed=916)
            linha(ctx, [(1700, 200), (1730, 200)], 4, seed=917)
        if tipo == "portao":
            retangulo(ctx, 460, 80, 1000, 680, "#455a64", PRETO, 6, 920)
            linha(ctx, [(960, 80), (960, 760)], 6, seed=921, suave=False)
            texto(ctx, "LABORATÓRIO DO MAL", 960, 50, 60, "#ff5252", contorno=PRETO, lw_cont=6)
            retangulo(ctx, 1500, 200, 120, 90, "#263238", PRETO, 4, 922, raio=10)
            elipse(ctx, 1560, 245, 26, 26, "#ff1744", PRETO, 3, 923)
    return f


def desenha_lobisomem_silhueta(ctx, x, y, s):
    elipse(ctx, x, y - 120 * s * 4, 120 * s * 3, 140 * s * 3, (0.85, 0.85, 0.85), None, 0, 930)
    for lado in (-1, 1):
        poligono(ctx, [(x + lado * 60, y - 640 * s * 1.5), (x + lado * 140, y - 900 * s * 1.5), (x + lado * 170, y - 600 * s * 1.5)],
                 (0.85, 0.85, 0.85), None, 0, 931 + lado)


def _lab_exterior(ctx, t, est):
    fundo(ctx, "#02e3ff")
    ctx.rectangle(X0, 900, X1 - X0, Y1 - 900)
    ctx.set_source_rgb(*cor("#00ff00"))
    ctx.fill()
    imagem(ctx, RAIZ / "assets" / "cenario_laboratorio_exterior.png", 0, 0, 1920, 1080)


def _cidade_img(ctx, t, est):
    fundo(ctx, "#34eaff")
    imagem(ctx, RAIZ / "assets" / "cenario_cidade.png", 0, 0, 1920, 1080)
    ctx.rectangle(X0, 1078, X1 - X0, Y1 - 1078)
    ctx.set_source_rgb(*cor("#6c7a7d"))
    ctx.fill()


# --- exteriores
def _oeste_extra(ctx, t, est):
    montanhas(ctx, LINHA, "#d9773b", [(200, 700, 380), (900, 900, 480), (1700, 800, 420), (2500, 900, 450)], 950)
    for i, x in enumerate((300, 1500, 2100)):
        desenha_cacto(ctx, x, LINHA + 100, 1.0, 960 + i * 5)


def desenha_cacto(ctx, x, base, s, seed):
    retangulo(ctx, x - 30 * s, base - 260 * s, 60 * s, 260 * s, "#2e9e4f", PRETO, 4, seed, raio=28 * s)
    retangulo(ctx, x - 110 * s, base - 200 * s, 50 * s, 120 * s, "#2e9e4f", PRETO, 4, seed + 1, raio=24 * s)
    retangulo(ctx, x + 60 * s, base - 230 * s, 50 * s, 110 * s, "#2e9e4f", PRETO, 4, seed + 2, raio=24 * s)
    linha(ctx, [(x - 85 * s, base - 100 * s), (x - 30 * s, base - 100 * s)], 40 * s, "#2e9e4f", seed + 3, 0.3, suave=False)
    linha(ctx, [(x + 85 * s, base - 130 * s), (x + 30 * s, base - 130 * s)], 40 * s, "#2e9e4f", seed + 4, 0.3, suave=False)


def _cidade_oeste_extra(ctx, t, est):
    montanhas(ctx, LINHA, "#d9773b", [(400, 900, 300), (1600, 1100, 360)], 970)
    for i, (x, w, h, c, txt) in enumerate(((60, 420, 420, "#a1887f", "SALOON"), (560, 380, 360, "#bcaaa4", "BANCO"),
                                            (1020, 400, 400, "#d7ccc8", "XERIFE"), (1500, 420, 380, "#a1887f", "HOTEL"))):
        retangulo(ctx, x, LINHA - h, w, h + 10, c, PRETO, 4, 980 + i)
        retangulo(ctx, x + 40, LINHA - h + 30, w - 80, 70, "#6d4c41", PRETO, 4, 985 + i)
        texto(ctx, txt, x + w / 2, LINHA - h + 65, 44, "#ffe0b2")
        porta(ctx, x + w / 2 - 60, LINHA - 200, 120, 200, "#5d4037", 990 + i)
        janela(ctx, x + 30, LINHA - h + 140, 100, 100, "#ffe0b2", "#6d4c41", 995 + i)


def _praca_se_extra(noite=False):
    def f(ctx, t, est):
        # catedral (silhueta estilizada)
        retangulo(ctx, 700, 80, 520, 680, "#9e9e9e" if not noite else "#4a4f5a", PRETO, 4, 1000)
        for i, x in enumerate((640, 1160)):
            retangulo(ctx, x, -120, 120, 880, "#8d8d8d" if not noite else "#40444e", PRETO, 4, 1001 + i)
            poligono(ctx, [(x - 10, -120), (x + 60, -320), (x + 130, -120)], "#2e7d32" if not noite else "#1b3d20", PRETO, 4, 1003 + i)
        elipse(ctx, 960, 260, 80, 80, "#90caf9" if not noite else "#1c2541", PRETO, 4, 1005)
        porta(ctx, 900, 560, 120, 200, "#5d4037", 1006)
        for i, x in enumerate((150, 1700)):
            arvore(ctx, x, LINHA + 40, 1.0, "#43a047" if not noite else "#1b5e20", 1010 + i * 5)
        if not noite:
            # palanque com faixa e balões
            retangulo(ctx, 1080, 640, 760, 150, "#8b5a2b", PRETO, 4, 1020)
            retangulo(ctx, 1100, 420, 720, 80, BRANCO, PRETO, 4, 1021)
            texto(ctx, "MELHOR XERIFE DE SÃO PAULO — 1995", 1460, 460, 34, "#c62828")
            for i in range(7):
                bx = 1100 + i * 120
                by = 330 + math.sin(t * 2 + i) * 10
                linha(ctx, [(bx, by + 50), (bx + 5, 420)], 2, seed=1030 + i)
                elipse(ctx, bx, by, 34, 42, ("#e53935", "#fdd835", "#1e88e5", "#43a047")[i % 4], PRETO, 3, 1040 + i)
    return f


def _cemiterio_extra(ctx, t, est):
    for i, x in enumerate((180, 620, 1350, 1750)):
        retangulo(ctx, x, LINHA - 180, 160, 200, "#9e9e9e", PRETO, 4, 1050 + i, raio=60)
    retangulo(ctx, 880, LINHA - 280, 300, 320, "#bdbdbd", PRETO, 4, 1060, raio=120)
    linha(ctx, [(1030, LINHA - 240), (1030, LINHA - 120)], 10, "#757575", 1061, 0.5, suave=False)
    linha(ctx, [(980, LINHA - 200), (1080, LINHA - 200)], 10, "#757575", 1062, 0.5, suave=False)
    texto(ctx, "SAUDADES ETERNAS", 1030, LINHA - 70, 26, "#424242")
    arvore(ctx, 1560, LINHA + 20, 1.1, "#558b2f", 1070)
    for i in range(14):
        elipse(ctx, 300 + i * 120, LINHA + 60 + (i % 3) * 30, 14, 8, ("#ff8f00", "#a1887f", "#c0ca33")[i % 3], None, 0, 1080 + i)


def _rua_noite_extra(chuva=False):
    def f(ctx, t, est):
        predios(ctx, LINHA, 1100, True)
        for i, x in enumerate((300, 1100, 1900)):
            linha(ctx, [(x, LINHA + 40), (x, 200)], 12, "#37474f", 1120 + i, 0.4, suave=False)
            linha(ctx, [(x, 200), (x + 80, 200)], 10, "#37474f", 1123 + i, 0.4, suave=False)
            brilho_radial(ctx, x + 80, 230, 260, "#ffe082", 0.35)
            elipse(ctx, x + 80, 215, 30, 18, "#fff59d", PRETO, 3, 1126 + i)
        retangulo(ctx, 700, LINHA - 20, 520, 60, "#795548", PRETO, 4, 1130)   # banco da praça
        for dx in (740, 1180):
            linha(ctx, [(dx, LINHA + 40), (dx, LINHA + 160)], 10, seed=1131 + dx, suave=False)
    return f


def _dojo_extra(ctx, t, est):
    luz = est.get("luzes", None)
    acesa = luz is not None and t >= luz
    parede(ctx, "#5d2a1a" if acesa else "#120a08")
    if acesa:
        for i in range(5):
            x = 120 + i * 420
            retangulo(ctx, x, 120, 160, 500, "#f3e5c0", PRETO, 4, 1150 + i)
            for k in range(1, 4):
                linha(ctx, [(x, 120 + k * 125), (x + 160, 120 + k * 125)], 3, seed=1160 + i * 4 + k, suave=False)
        for i, x in enumerate((340, 1580)):
            brilho_radial(ctx, x, 200, 160, "#ff7043", 0.4)
            elipse(ctx, x, 200, 46, 64, "#e53935", PRETO, 4, 1170 + i)
        elipse(ctx, 960, 360, 190, 190, "#d4a017", PRETO, 6, 1180)
        elipse(ctx, 960, 360, 120, 120, None, "#b8860b", 6, 1181)
        linha(ctx, [(720, 120), (720, 760)], 14, "#3e2723", 1182, 0.4, suave=False)
        linha(ctx, [(1200, 120), (1200, 760)], 14, "#3e2723", 1183, 0.4, suave=False)
        linha(ctx, [(700, 130), (1220, 130)], 14, "#3e2723", 1184, 0.4, suave=False)
    chao(ctx, "#c9b37e" if acesa else "#1a140c")


def tempo_rolagem(t, est):
    """Tempo usado para rolar a paisagem: freia e para quando o carro para."""
    p = est.get("parado")
    if p is None or t <= p:
        return t
    s = min(t - p, 0.8)
    return p + s - s * s / 1.6


def _estrada_extra(ctx, t, est):
    t = tempo_rolagem(t, est)
    ctx.save()
    ctx.translate(-(t * 260) % 1400, 0)
    montanhas(ctx, LINHA, "#7cb342", [(x, 700, 260) for x in range(-1400, 4800, 600)], 1200)
    for i, x in enumerate(range(-1400, 4800, 520)):
        arvore(ctx, x, LINHA + 30, 0.8, "#2e7d32", 1210 + i % 9)
    ctx.restore()


def _estrada_chao(ctx, t, est):
    t = tempo_rolagem(t, est)
    ctx.rectangle(X0, 900, X1 - X0, 180)
    ctx.set_source_rgb(*cor("#424242"))
    ctx.fill()
    off = (t * 900) % 300
    for k in range(-5, 16):
        x = k * 300 - off
        retangulo(ctx, x, 980, 160, 16, "#fff176", None, 0, 1230 + k, amp=0.3)


def _posto_extra(ctx, t, est):
    retangulo(ctx, 300, 260, 1300, 90, "#e53935", PRETO, 4, 1240)
    texto(ctx, "POSTO ALTO DO CRISTO", 950, 305, 56, BRANCO, contorno=PRETO, lw_cont=5)
    for x in (360, 1520):
        retangulo(ctx, x, 350, 40, 420, "#bdbdbd", PRETO, 4, 1241 + x)
    for i, x in enumerate((1250, 1450)):
        retangulo(ctx, x, 560, 110, 200, "#fafafa", PRETO, 4, 1245 + i, raio=10)
        retangulo(ctx, x + 15, 590, 80, 50, "#26c6da", PRETO, 3, 1247 + i)
    montanhas(ctx, LINHA, "#81c784", [(1700, 800, 300), (2400, 800, 260)], 1250)


def _medieval_portao_extra(ctx, t, est):
    retangulo(ctx, -200, 160, 2400, 600, "#9e9e9e", PRETO, 4, 1260)
    for k in range(13):
        retangulo(ctx, -200 + k * 190, 90, 110, 90, "#9e9e9e", PRETO, 4, 1261 + k)
    retangulo(ctx, 760, 300, 400, 460, "#5d4037", PRETO, 5, 1280, raio=200)
    for k in range(5):
        linha(ctx, [(800 + k * 80, 330), (800 + k * 80, 760)], 4, "#3e2723", 1281 + k, suave=False)
    for i, x in enumerate((300, 1620)):
        linha(ctx, [(x, 160), (x, -60)], 6, seed=1290 + i, suave=False)
        poligono(ctx, [(x, -60), (x + 140, -20 + math.sin(t * 4 + i) * 10), (x, 20)], ("#e53935", "#1e88e5")[i], PRETO, 3, 1292 + i)


def _castelo_extra(ctx, t, est):
    for k in range(6):
        x = 100 + k * 340
        retangulo(ctx, x, 100, 120, 660, "#8d8d8d", PRETO, 4, 1300 + k)
        brilho_radial(ctx, x + 60, 260, 120, "#ffb74d", 0.4)
        poligono(ctx, [(x + 40, 260), (x + 60, 200 - math.sin(t * 10 + k) * 10), (x + 80, 260)], "#ff9800", PRETO, 3, 1310 + k)
    poligono(ctx, [(560, LINHA + 300), (1360, LINHA + 300), (1080, LINHA), (840, LINHA)], "#c62828", PRETO, 4, 1320)
    retangulo(ctx, 800, 300, 320, 460, "#ffd54f", PRETO, 5, 1321, raio=40)
    retangulo(ctx, 840, 340, 240, 300, "#c62828", PRETO, 4, 1322, raio=30)


def _caverna_extra(ctx, t, est):
    for i in range(9):
        x = -200 + i * 300
        poligono(ctx, [(x, -100), (x + 140, -100), (x + 70, 120 + (i % 3) * 60)], "#4e342e", PRETO, 4, 1330 + i)
    for i in range(10):
        x = 60 + i * 200
        h = 80 + (i * 37) % 90
        brilho_radial(ctx, x, LINHA - h / 2, 120, "#80deea", 0.35 + 0.15 * math.sin(t * 2 + i))
        poligono(ctx, [(x - 30, LINHA), (x, LINHA - h), (x + 30, LINHA)], "#4dd0e1", PRETO, 3, 1340 + i)
    retangulo(ctx, 1320, 160, 520, 320, "#0b1a24", PRETO, 6, 1350, raio=10)
    texto(ctx, "RADAR DOS HERÓIS", 1580, 200, 32, "#76ff03")
    for k in range(3):
        elipse(ctx, 1580, 330, 40 + k * 50, 40 + k * 50, None, "#2e7d32", 3, 1351 + k)


def _floresta_extra(ctx, t, est):
    retangulo(ctx, 900, 0, 520, 760, "#9e9e9e", PRETO, 5, 1360, raio=120)     # pedra grande
    for i, x in enumerate(range(-1200, 3300, 260)):
        arvore(ctx, x, LINHA + 40 + (i % 2) * 30, 1.0 + (i % 3) * 0.2, ("#2e7d32", "#388e3c", "#1b5e20")[i % 3], 1370 + i)


def _neve_extra(ctx, t, est):
    montanhas(ctx, LINHA, "#90a4ae", [(x, 900, 480 + (i % 2) * 120) for i, x in enumerate(range(-1200, 3600, 700))], 1400, neve=True)
    for i, x in enumerate(range(-1200, 3300, 380)):
        arvore(ctx, x, LINHA + 60, 0.9, "#1b5e20", 1420 + i, pinheiro=True, neve=True)


def _praca_azul_extra(ctx, t, est):
    """A Praça da Sé tomada pela luz azul da pedra."""
    predios(ctx, LINHA - 120, 1450, False, 0.8, ["#3949ab", "#283593", "#1e88e5", "#3f51b5"])
    _praca_se_extra(True)(ctx, t, est)
    brilho_radial(ctx, 960, 300, 620, "#4fc3ff", 0.22 + 0.06 * math.sin(t * 2))
    for i, x in enumerate((200, 1720)):
        arvore(ctx, x, LINHA + 40, 1.0, "#4fc3f7", 1460 + i)
        brilho_radial(ctx, x, LINHA - 250, 220, "#4fc3ff", 0.35)
    elipse(ctx, 1250, LINHA + 120, 260, 50, "#1a237e", PRETO, 4, 1470)


def _espaco(ctx, t, est):
    fundo(ctx, "#05051a")
    estrelas_ceu(ctx, 140, 1480, ate=1700)
    elipse(ctx, 1500, 1500, 900, 900, "#1e88e5", PRETO, 5, 1490, n=40)
    elipse(ctx, 1350, 1100, 280, 160, "#43a047", None, 0, 1491)
    elipse(ctx, 1800, 1000, 200, 120, "#43a047", None, 0, 1492)


def _estudio_tv_extra(ctx, t, est):
    parede(ctx, "#0d47a1")
    for i in range(6):
        linha(ctx, [(X0, 120 + i * 110), (X1, 120 + i * 110)], 3, "#1565c0", 1500 + i, 0.5, suave=False)
    retangulo(ctx, 1150, 160, 640, 380, "#0b1a24", PRETO, 6, 1510, raio=8)
    texto(ctx, "JORNAL DA NOITE", 1470, 210, 40, "#ffd400")
    retangulo(ctx, 400, 700, 1120, 200, "#1a237e", PRETO, 5, 1511, raio=20)
    texto(ctx, "TV PAULISTA NEWS", 960, 800, 50, BRANCO)


def _shopping_extra(ctx, t, est):
    for i in range(6):
        x = -100 + i * 380
        retangulo(ctx, x, 180, 340, 380, ("#ffcc80", "#b3e5fc", "#c5e1a5", "#f8bbd0", "#d1c4e9", "#ffe082")[i], PRETO, 4, 1520 + i)
        retangulo(ctx, x, 130, 340, 60, ("#e65100", "#0277bd", "#558b2f", "#ad1457", "#4527a0", "#ff8f00")[i], PRETO, 4, 1530 + i)
        texto(ctx, ("LANCHES", "SUCOS", "SALADAS", "DOCES", "POÇÕES", "PASTEL")[i], x + 170, 160, 34, BRANCO)
    for i in range(5):
        x = 150 + i * 400
        retangulo(ctx, x, LINHA + 40, 220, 26, "#eceff1", PRETO, 3, 1540 + i)
        linha(ctx, [(x + 110, LINHA + 66), (x + 110, LINHA + 160)], 8, seed=1546 + i, suave=False)


def _shopping_exterior(ctx, t, est):
    ceu(ctx, "#81d4fa", "#e1f5fe")
    retangulo(ctx, 200, 150, 1520, 620, "#cfd8dc", PRETO, 5, 1560)
    texto(ctx, "SHOPPING TIETÊ GIGANTE", 960, 230, 64, "#e91e63", contorno=PRETO, lw_cont=5)
    for k in range(6):
        janela(ctx, 280 + k * 240, 330, 180, 200, seed=1570 + k * 4)
    ctx.rectangle(X0, LINHA, X1 - X0, Y1 - LINHA)
    ctx.set_source_rgb(*cor("#757575"))
    ctx.fill()


def _rodovia(ctx, t, est):
    ceu(ctx, "#ffcc80", "#ffe0b2")
    montanhas(ctx, LINHA - 40, "#8d6e63", [(400, 1200, 200), (1700, 1400, 240)], 1580)
    predios(ctx, LINHA - 40, 1590, False, 0.35)
    ctx.rectangle(X0, LINHA - 40, X1 - X0, Y1)
    ctx.set_source_rgb(*cor("#616161"))
    ctx.fill()
    for k in range(-3, 14):
        retangulo(ctx, k * 260 - (t * 300) % 260, 880, 150, 14, "#fff176", None, 0, 1600 + k, amp=0.3)
    texto(ctx, "ROD. DOS BANDEIRANTES", 1500, 700, 30, BRANCO, contorno="#2e7d32", lw_cont=20)


def _portao_ferro(ctx, t, est):
    ceu(ctx, "#ffb74d", "#ffe0b2")
    montanhas(ctx, LINHA, "#d9773b", [(200, 900, 360), (1700, 900, 420)], 1620)
    ctx.rectangle(X0, LINHA, X1 - X0, Y1)
    ctx.set_source_rgb(*cor("#c58b4a"))
    ctx.fill()
    ab = est.get("portao")
    u = 0.0 if ab is None else min(1.0, (t - ab) / 3.0)
    for lado in (-1, 1):
        ctx.save()
        ctx.translate(960 + lado * 520, 0)
        ctx.scale(1 - 0.85 * u, 1)
        x0 = -520 if lado > 0 else 0
        retangulo(ctx, x0, 60, 520, 860, None, "#2b2b2b", 14, 1630 + lado)
        for k in range(9):
            linha(ctx, [(x0 + 30 + k * 58, 60), (x0 + 30 + k * 58, 920)], 12, "#2b2b2b", 1640 + k, 0.4, suave=False)
        for y in (200, 600):
            linha(ctx, [(x0, y), (x0 + 520, y)], 14, "#2b2b2b", 1650 + y, 0.4, suave=False)
        ctx.restore()
    for x in (400, 1520):
        retangulo(ctx, x - 60, 0, 120, 980, "#8d6e63", PRETO, 5, 1660 + x)
        estrela(ctx, x, 40, 60, seed=1665 + x)


def _ceu_sp(ctx, t, est):
    tempestade = est.get("tempestade") is not None and t >= est["tempestade"]
    ceu(ctx, "#1a237e" if tempestade else "#4fc3f7", "#3d5afe" if tempestade else "#e1f5fe", 900)
    if not tempestade:
        nuvem(ctx, 200 + (t * 20) % 400, 200, 1.0, 1670)
        nuvem(ctx, 1300 - (t * 15) % 300, 120, 1.3, 1675)
    predios(ctx, 1000, 1680, tempestade, 0.9)


def _paulista(ctx, t, est):
    ceu(ctx, "#4fc3f7", "#e1f5fe")
    nuvem(ctx, 300, 160, 1.0, 1700)
    predios(ctx, LINHA, 1705)
    retangulo(ctx, 1200, -500, 520, 1260, "#2e7d32", PRETO, 5, 1720)
    for k in range(18):
        for j in range(4):
            retangulo(ctx, 1240 + j * 120, -460 + k * 66, 80, 44, "#a5d6a7", PRETO, 2, 1730 + k * 4 + j, amp=0.5)
    texto(ctx, "HOTEL'S CHALÃO", 1460, 640, 46, "#ffd54f", contorno=PRETO, lw_cont=5)
    ctx.rectangle(X0, LINHA, X1 - X0, Y1)
    ctx.set_source_rgb(*cor("#9e9e9e"))
    ctx.fill()
    linha(ctx, [(X0, LINHA), (X1, LINHA)], 4, seed=1799, suave=False)


def _casa_nova(ctx, t, est):
    ceu(ctx, "#81d4fa", "#e1f5fe")
    nuvem(ctx, 1500, 150, 1.1, 1800)
    retangulo(ctx, 200, 300, 1000, 470, "#fff59d", PRETO, 5, 1810)
    poligono(ctx, [(140, 310), (700, -60), (1260, 310)], "#d84315", PRETO, 5, 1811)
    porta(ctx, 620, 540, 160, 230, "#8d6e63", 1812)
    janela(ctx, 280, 420, 220, 200, seed=1813)
    janela(ctx, 900, 420, 220, 200, seed=1817)
    retangulo(ctx, 1300, 380, 520, 390, "#b0bec5", PRETO, 5, 1820)
    if est.get("placa") is not None and t >= est["placa"]:
        retangulo(ctx, 1290, 290, 540, 90, "#212121", PRETO, 5, 1821)
        texto(ctx, "DANICRAFT2000 STUDIOS", 1560, 335, 40, "#ffd400")
    ctx.rectangle(X0, LINHA, X1 - X0, Y1)
    ctx.set_source_rgb(*cor("#66bb6a"))
    ctx.fill()
    linha(ctx, [(X0, LINHA), (X1, LINHA)], 4, seed=1830, suave=False)


def _tunel(ctx, t, est):
    fundo(ctx, "#1b1b1b")
    retangulo(ctx, -200, 300, 2400, 600, "#37474f", PRETO, 5, 1840, raio=200)
    for k in range(10):
        linha(ctx, [(k * 220, 300), (k * 220, 900)], 3, "#455a64", 1841 + k, suave=False)
    brilho_radial(ctx, 1900, 600, 400, "#fff3b0", 0.3)


def _montagem_corrida(ctx, t, est):
    fase = int(t / 6) % 3
    cores = [("#4fc3f7", "#9e9e9e"), ("#a5d6a7", "#6d4c41"), ("#e3f2fd", "#fafafa")][fase]
    ceu(ctx, cores[0], "#ffffff")
    ctx.save()
    ctx.translate(-(t * 1800) % 1400, 0)
    if fase == 0:
        predios(ctx, LINHA, 1850)
    else:
        montanhas(ctx, LINHA, "#78909c", [(x, 800, 380) for x in range(-1400, 4800, 600)], 1860, neve=fase == 2)
    ctx.restore()
    ctx.rectangle(X0, LINHA, X1 - X0, Y1)
    ctx.set_source_rgb(*cor(cores[1])[:3])
    ctx.fill()


def _velho_oeste(ctx, t, est):
    ceu(ctx, "#ffb74d", "#fff3e0")
    ctx.save()
    ctx.translate(-(t * 120) % 2000, 0)
    montanhas(ctx, LINHA, "#d9773b", [(x, 900, 400 + (i % 3) * 80) for i, x in enumerate(range(-1400, 5400, 650))], 1870)
    ctx.restore()
    ctx.rectangle(X0, LINHA, X1 - X0, Y1)
    ctx.set_source_rgb(*cor("#e0a96d"))
    ctx.fill()
    linha(ctx, [(X0, 900), (X1, 900)], 8, "#5d4037", 1880, 0.5, suave=False)
    linha(ctx, [(X0, 960), (X1, 960)], 8, "#5d4037", 1881, 0.5, suave=False)
    for k in range(-2, 40):
        x = k * 120 - (t * 600) % 120
        linha(ctx, [(x, 890), (x - 20, 975)], 10, "#8d6e63", 1882 + k, 0.4, suave=False)


CENARIOS.update({
    "casa_1987": _interior("#fde3ec", "#c49a6c", _casa1987_extra),
    "hotel_recepcao": _interior("#e8f5e9", "#8d6e63", _hotel_recepcao_extra),
    "hotel_recepcao_noite": _interior("#e8f5e9", "#8d6e63", _hotel_recepcao_extra, noite=True),
    "hotel_escadas": _interior("#c8e6c9", "#a1887f", _hotel_escadas_extra),
    "hotel_apartamento": _interior("#fff8e1", "#bc8f5f", _apartamento_extra()),
    "hotel_apartamento_noite": _interior("#e6dcc0", "#9b7448", _apartamento_extra(noite=True), noite=True),
    "hotel_apartamento_tempestade": _interior("#d6e4ff", "#8e6c4a", _apartamento_extra(tempestade=True)),
    "hotel_restaurante": _interior("#5d2a1a", "#3e2723", _restaurante_extra, tabuas=False),
    "laboratorio_maquina": _interior("#607080", "#3a434c", _lab_extra("maquina"), tabuas=False),
    "laboratorio_monitores": _interior("#5b6876", "#3a434c", _lab_extra("monitores"), tabuas=False),
    "laboratorio_salao": _interior("#d8c9a8", "#a07a4c", _lab_extra("salao")),
    "laboratorio_cela": _interior("#4f5b66", "#2f363d", _lab_extra("cela"), tabuas=False),
    "laboratorio_corredor_noite": _interior("#4f5b66", "#2f363d", _lab_extra("corredor"), tabuas=False, noite=True),
    "laboratorio_portao": _exterior("#b3e5fc", "#ffffff", "#fafafa", _lab_extra("portao")),
    "laboratorio_destruido": _exterior("#90a4ae", "#eceff1", "#9e9e9e", lambda c, t, e: montanhas(c, LINHA, "#616161", [(x, 500, 260) for x in range(-1000, 3200, 420)], 1900)),
    "laboratorio_destruido_noite": _exterior("#0d1340", "#3949ab", "#757575", lambda c, t, e: montanhas(c, LINHA, "#424242", [(x, 500, 260) for x in range(-1000, 3200, 420)], 1900), noite=True),
    "laboratorio_exterior": _lab_exterior,
    "cidade": _cidade_img,
    "montagem_sp": _cidade_img,
    "cidade_oeste": _exterior("#ffb74d", "#fff3e0", "#e0a96d", _cidade_oeste_extra),
    "montanhas_oeste": _velho_oeste,
    "velho_oeste": _velho_oeste,
    "portao_ferro": _portao_ferro,
    "praca_se_1995": _exterior("#81d4fa", "#e1f5fe", "#bdbdbd", _praca_se_extra(False)),
    "praca_se_noite": _exterior("#0d1340", "#283593", "#424242", _praca_se_extra(True), noite=True),
    "cemiterio": _exterior("#b0bec5", "#eceff1", "#7cb342", _cemiterio_extra),
    "rua_sp_noite": _exterior("#0d1340", "#283593", "#424242", _rua_noite_extra(), noite=True),
    "rua_sp_tempestade": _exterior("#1a237e", "#3d5afe", "#424242", _rua_noite_extra(True)),
    "dojo_escuro": _dojo_extra,
    "estrada": lambda c, t, e: (_exterior("#81d4fa", "#e1f5fe", "#8bc34a", _estrada_extra)(c, t, e), _estrada_chao(c, t, e)),
    "posto_alto_do_cristo": _exterior("#81d4fa", "#e1f5fe", "#9e9e9e", _posto_extra),
    "portao_medieval": _exterior("#81d4fa", "#e1f5fe", "#8bc34a", _medieval_portao_extra),
    "castelo_salao": _interior("#757575", "#5d4037", _castelo_extra),
    "shopping_praca_alimentacao": _interior("#fffde7", "#e0e0e0", _shopping_extra, tabuas=False),
    "shopping_exterior": _shopping_exterior,
    "rodovia_bandeirantes": _rodovia,
    "estudio_tv": _interior("#0d47a1", "#263238", _estudio_tv_extra, tabuas=False),
    "floresta_montanha": _exterior("#81d4fa", "#e1f5fe", "#558b2f", _floresta_extra),
    "caverna": _interior("#3e2723", "#4e342e", _caverna_extra, tabuas=False),
    "ceu_sp": _ceu_sp,
    "praca_azul": _exterior("#1a237e", "#64b5f6", "#283593", _praca_azul_extra),
    "neve_montanha": _exterior("#b3e5fc", "#ffffff", "#fafafa", _neve_extra),
    "tunel_secreto": _tunel,
    "espaco": _espaco,
    "paulista": _paulista,
    "casa_nova": _casa_nova,
    "montagem_corrida": _montagem_corrida,
})


def _generico(nome):
    def f(ctx, t, est):
        parede(ctx, "#e0e0e0")
        chao(ctx, "#9e9e9e")
        texto(ctx, f"[cenário: {nome}]", 960, 120, 40, "#757575")
    return f


def estrada_chao(ctx, t, est):
    _estrada_chao(ctx, t, est)
