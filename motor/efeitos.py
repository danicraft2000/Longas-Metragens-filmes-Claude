"""Efeitos visuais. Cada efeito tem duração, se fica na tela até ser encerrado,
em que camada aparece e uma função de desenho.

Camadas: "fundo" (atrás dos personagens), "frente" (na frente, no mundo) e
"tela" (por cima de tudo, sem câmera). Alguns efeitos só mudam o estado do cenário.
"""
import math
import random
import cairo
from .config import W, H, CHAO
from .desenho import (PRETO, BRANCO, cor, escurece, retangulo, elipse, poligono, linha, arco, texto,
                      brilho_radial, estrela, gradiente_vertical)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


def _fade(u, a=0.12, b=0.25):
    """Entra em `a` e sai nos últimos `b` do tempo."""
    if u < a:
        return u / a
    if u > 1 - b:
        return max(0.0, (1 - u) / b)
    return 1.0


# ---------------------------------------------------------------- famílias
def brilho(c="#fff59d", n=9, raio=170):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.1, 0.5)
        brilho_radial(ctx, x, y, raio * (0.6 + u), c, 0.55 * a)
        for i in range(n):
            ang = i * 2 * math.pi / n + i * 0.37
            d = raio * (0.2 + 0.9 * _ease(u * 1.4)) * (0.7 + 0.3 * ((i * 7) % 3))
            r = 22 * a * (1 + 0.4 * math.sin(tl * 12 + i))
            if r > 1:
                estrela(ctx, x + math.cos(ang) * d, y + math.sin(ang) * d, r, c, PRETO, 2, 4, seed=40 + i, interno=0.35)
    return f


def explosao(c="#ff7043", c2="#ffee58", raio=330, n=14):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.05, 0.6)
        r = raio * (0.3 + 0.9 * _ease(u * 2.2))
        if a <= 0:
            return
        pts = [(x + math.cos(i * math.pi / n) * (r if i % 2 == 0 else r * 0.55),
                y + math.sin(i * math.pi / n) * (r if i % 2 == 0 else r * 0.55)) for i in range(2 * n)]
        ctx.push_group()
        poligono(ctx, pts, c, PRETO, 5, 60, 4)
        pts2 = [(x + (px - x) * 0.6, y + (py - y) * 0.6) for px, py in pts]
        poligono(ctx, pts2, c2, PRETO, 4, 61, 3)
        for i in range(7):
            ang = i * 0.9
            d = r * 1.05 * _ease(u * 1.5)
            elipse(ctx, x + math.cos(ang) * d, y + math.sin(ang) * d * 0.7, 55 * (1 - u * 0.5), 45 * (1 - u * 0.5),
                   "#9e9e9e", PRETO, 3, 62 + i)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a)
    return f


def impacto(palavra="POW!", c="#ffeb3b", raio=200):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.04, 0.4)
        if a <= 0:
            return
        s = 0.6 + 0.5 * _ease(u * 4)
        ctx.push_group()
        pts = [(x + math.cos(i * math.pi / 9) * raio * s * (1 if i % 2 == 0 else 0.6),
                y + math.sin(i * math.pi / 9) * raio * s * (1 if i % 2 == 0 else 0.6)) for i in range(18)]
        poligono(ctx, pts, c, PRETO, 6, 70, 3)
        if palavra:
            texto(ctx, palavra, x, y, 90 * s, "#e53935", contorno=PRETO, lw_cont=10)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a)
    return f


def fumaca(c="#bdbdbd", n=9, raio=200, sobe=True):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.05, 0.6)
        if a <= 0:
            return
        ctx.push_group()
        for i in range(n):
            ang = i * 2 * math.pi / n
            d = raio * _ease(u * 1.3)
            r = 70 * (0.6 + u) * (0.8 + 0.2 * (i % 3))
            elipse(ctx, x + math.cos(ang) * d, y + math.sin(ang) * d * 0.5 - (120 * u if sobe else 0), r, r * 0.85,
                   c, escurece(c, 0.6), 3, 80 + i)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a * 0.9)
    return f


def raio_(c="#ffee58", n=3):
    def f(ctx, u, tl, x, y, t):
        if int(tl * 14) % 3 == 2 and u < 0.85:
            return
        a = _fade(u, 0.02, 0.3)
        rnd = random.Random(int(tl * 14) + n)
        for k in range(n):
            pts = [(x + rnd.uniform(-300, 300), y - 900)]
            for j in range(7):
                px, py = pts[-1]
                pts.append((px + rnd.uniform(-90, 90), py + 130))
            brilho_radial(ctx, pts[-1][0], pts[-1][1], 220, c, 0.4 * a)
            linha(ctx, pts, 22, PRETO, 90 + k, 0.5, suave=False)
            linha(ctx, pts, 14, c, 91 + k, 0.5, suave=False)
            linha(ctx, pts, 5, BRANCO, 92 + k, 0.5, suave=False)
    return f


def faiscas(c="#ffd54f", n=16):
    def f(ctx, u, tl, x, y, t):
        rnd = random.Random(int(tl * 18))
        for k in range(n):
            ang = rnd.uniform(0, 2 * math.pi)
            d = rnd.uniform(20, 160)
            x1, y1 = x + math.cos(ang) * d, y + math.sin(ang) * d
            linha(ctx, [(x + math.cos(ang) * d * 0.5, y + math.sin(ang) * d * 0.5), (x1, y1)], 5, c, 100 + k, 0.3, suave=False)
    return f


def particulas(tipo, n=80):
    """Coisas caindo pela tela (camada de tela, fica até a troca de cenário)."""
    def f(ctx, u, tl, x, y, t):
        for i in range(n):
            vel = {"chuva": 1400, "neve": 120, "confete": 220, "moeda": 500, "flor": 160, "pao": 450}[tipo] * (0.8 + 0.4 * ((i * 37) % 10) / 10)
            px = (i * 197.3 + math.sin(tl * 0.7 + i) * (40 if tipo != "chuva" else 0)) % (W + 200) - 100
            py = ((i * 131.7) % (H + 200) + tl * vel) % (H + 200) - 100
            if tipo == "chuva":
                linha(ctx, [(px, py), (px - 12, py + 46)], 3, (0.75, 0.85, 1.0), 110 + i % 9, 0.2, suave=False)
            elif tipo == "neve":
                elipse(ctx, px, py, 7, 7, BRANCO, None, 0, 120 + i % 9, 0.5, n=8)
            elif tipo == "confete":
                retangulo(ctx, px, py, 16, 10, ("#e53935", "#fdd835", "#1e88e5", "#43a047", "#ab47bc")[i % 5], None, 0, 130 + i % 9, 0.5)
            elif tipo == "moeda":
                elipse(ctx, px, py, 18 * abs(math.cos(tl * 6 + i)) + 3, 18, "#ffca28", PRETO, 2.5, 140 + i % 9)
            elif tipo == "flor":
                for k in range(5):
                    a = k * 2 * math.pi / 5 + tl
                    elipse(ctx, px + math.cos(a) * 10, py + math.sin(a) * 10, 8, 8, "#f48fb1", None, 0, 150 + k)
                elipse(ctx, px, py, 6, 6, "#fff176", None, 0, 156)
            elif tipo == "pao":
                elipse(ctx, px, py, 34, 18, "#e0a050", PRETO, 3, 160 + i % 9)
                linha(ctx, [(px - 12, py - 8), (px - 4, py + 8)], 2.5, seed=170)
                linha(ctx, [(px + 4, py - 8), (px + 12, py + 8)], 2.5, seed=171)
    return f


def _pao_cai(ctx, u, tl, x, y, t):
    """Um único pão francês cai do céu, quica e fica no chão (some no fim)."""
    if tl < 0.7:
        yy = y - 900 * (1 - (tl / 0.7) ** 2)
        rot = tl * 9
    else:
        k = tl - 0.7
        yy = y - abs(math.sin(k * 9)) * 60 * math.exp(-k * 5)
        rot = 0.15 * math.sin(k * 12) * math.exp(-k * 4)
    a = 1.0 if u < 0.85 else max(0.0, (1 - u) / 0.15)
    if tl > 0.7:
        brilho_radial(ctx, x, yy - 20, 120, "#fff59d", 0.35 * a)
    ctx.save()
    ctx.translate(x, yy - 18)
    ctx.rotate(rot)
    ctx.push_group()
    elipse(ctx, 0, 0, 58, 26, "#e0a050", PRETO, 3.5, 160)
    for k in (-24, 0, 24):
        linha(ctx, [(k - 9, -12), (k + 5, 10)], 3, "#b8732a", seed=170 + k)
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a)
    ctx.restore()


def tinta(c, a=0.35, pulso=0.0, alterna=None):
    """Cobre a tela com uma cor (camada de tela)."""
    def f(ctx, u, tl, x, y, t):
        cc = c
        if alterna and int(tl * 3) % 2:
            cc = alterna
        al = a * (1 - pulso + pulso * (0.5 + 0.5 * math.sin(tl * 8)))
        ctx.rectangle(0, 0, W, H)
        ctx.set_source_rgba(*cor(cc)[:3], al * min(1.0, tl * 3))
        ctx.fill()
    return f


def flash(c="#ffffff"):
    def f(ctx, u, tl, x, y, t):
        ctx.rectangle(0, 0, W, H)
        ctx.set_source_rgba(*cor(c)[:3], max(0.0, 1 - u) ** 1.5)
        ctx.fill()
    return f


def linhas_vel(c=BRANCO, centro=True):
    def f(ctx, u, tl, x, y, t):
        rnd = random.Random(int(tl * 12))
        a = _fade(u, 0.1, 0.3)
        for k in range(40):
            ang = rnd.uniform(0, 2 * math.pi)
            r0 = rnd.uniform(380, 560)
            r1 = 1300
            if centro:
                pts = [(W / 2 + math.cos(ang) * r0, H / 2 + math.sin(ang) * r0 * 0.7),
                       (W / 2 + math.cos(ang + 0.02) * r1, H / 2 + math.sin(ang + 0.02) * r1 * 0.7),
                       (W / 2 + math.cos(ang - 0.02) * r1, H / 2 + math.sin(ang - 0.02) * r1 * 0.7)]
                ctx.move_to(*pts[0]); ctx.line_to(*pts[1]); ctx.line_to(*pts[2]); ctx.close_path()
                ctx.set_source_rgba(*cor(c)[:3], 0.8 * a)
                ctx.fill()
            else:
                yy = rnd.uniform(0, H)
                xx = rnd.uniform(-200, W)
                linha(ctx, [(xx, yy), (xx + rnd.uniform(300, 700), yy)], rnd.uniform(3, 9), cor(c), 180 + k, 0.3, suave=False)
    return f


def rastro(cores, altura=0.5):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.05, 0.4)
        for i, c in enumerate(cores):
            yy = H * altura + (i - len(cores) / 2) * 40
            x1 = -400 + (W + 800) * _ease(u * 1.3)
            ctx.move_to(x1 - 900, yy)
            ctx.line_to(x1, yy - 14)
            ctx.line_to(x1 + 40, yy)
            ctx.line_to(x1, yy + 14)
            ctx.close_path()
            ctx.set_source_rgba(*cor(c)[:3], 0.85 * a)
            ctx.fill()
    return f


def ondas(c="#ffffff", n=4, lw=8):
    def f(ctx, u, tl, x, y, t):
        for k in range(n):
            fase = (tl * 0.9 + k / n) % 1.0
            r = 60 + fase * 520
            arco(ctx, x, y, r, r * 0.8, 0, 2 * math.pi, lw * (1 - fase) + 1, cor(c), 190 + k, 0.5, n=20)
    return f


def anel(c="#82b1ff", raio=700):
    def f(ctx, u, tl, x, y, t):
        r = raio * _ease(u)
        a = 1 - u
        ctx.set_line_width(40 * a + 2)
        ctx.arc(x, y, max(1, r), 0, 2 * math.pi)
        ctx.set_source_rgba(*cor(c)[:3], 0.7 * a)
        ctx.stroke()
    return f


def espiral(c1="#ab47bc", c2="#ffffff", raio=260):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.1, 0.2)
        ctx.save()
        ctx.translate(x, y)
        ctx.rotate(tl * 4)
        for k in range(2):
            pts = [(math.cos(th + k * math.pi) * th * raio / 12, math.sin(th + k * math.pi) * th * raio / 12)
                   for th in [i * 0.25 for i in range(48)]]
            linha(ctx, pts, 14, (c1, c2)[k], 200 + k, 0.3)
        ctx.restore()
    return f


def objeto_queda(desenho, de_cima=True):
    def f(ctx, u, tl, x, y, t):
        yy = -200 + (y + 200) * _ease(min(1.0, u * 1.6)) if de_cima else y
        desenho(ctx, x, yy, tl)
    return f


def _zzz(ctx, u, tl, x, y, t):
    for k in range(3):
        fase = (tl * 0.5 + k / 3) % 1.0
        texto(ctx, "Z", x + 40 + fase * 90, y - 80 - fase * 180, 40 + fase * 40, (0.2, 0.2, 0.5, 1 - fase))


def _veias(ctx, u, tl, x, y, t):
    s = 1 + 0.15 * math.sin(tl * 14)
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        arco(ctx, x + 70 + math.cos(a) * 26 * s, y - 70 + math.sin(a) * 26 * s, 20 * s, 20 * s, a + 2.2, a + 4.1, 7, "#e53935", 210 + k)


def _espinhos(ctx, u, tl, x, y, t, recolhe=None):
    h = 130 * _ease(tl / 0.15)
    if recolhe is not None:
        h *= 1 - _ease((t - recolhe) / 0.4)
    if h <= 1:
        return
    base = CHAO - 6
    for i in range(-7, 8):
        px = x + i * 58
        poligono(ctx, [(px - 26, base), (px, base - h * (0.85 + 0.15 * (i % 2))), (px + 26, base)],
                 "#b0bec5", PRETO, 4, 220 + i, 0.6)
        linha(ctx, [(px - 4, base - 10), (px, base - h * 0.7)], 3, BRANCO, 240 + i, 0.3, suave=False)
    retangulo(ctx, x - 440, base - 4, 880, 18, "#78909c", PRETO, 4, 260)


def _esmeralda(ctx, u, tl, x, y, t):
    s = _ease(tl / 1.2)
    yy = y - 40 * s + math.sin(tl * 2.5) * 10
    brilho_radial(ctx, x, yy, 260 * s, "#69f0ae", 0.55)
    for k in range(6):
        a = tl * 1.5 + k * math.pi / 3
        estrela(ctx, x + math.cos(a) * 150 * s, yy + math.sin(a) * 90 * s, 12 + 6 * math.sin(tl * 6 + k), "#e8fff1", PRETO, 2, 4,
                seed=270 + k, interno=0.35)
    ctx.save()
    ctx.translate(x, yy)
    ctx.scale(1.7 * s + 0.01, 1.7 * s + 0.01)
    poligono(ctx, [(0, -70), (40, -38), (28, 10), (-28, 10), (-40, -38)], "#1fc46a", PRETO, 3, 280)
    poligono(ctx, [(0, -70), (14, -38), (0, 10), (-14, -38)], "#5fe39a", None, 0, 281)
    linha(ctx, [(-40, -38), (40, -38)], 2.5, seed=282, suave=False)
    ctx.restore()


def _pedra_azul(ctx, u, tl, x, y, t):
    brilho_radial(ctx, x, y - 40, 200, "#40c4ff", 0.45 + 0.15 * math.sin(tl * 3))
    poligono(ctx, [(x - 50, y), (x - 34, y - 60), (x + 10, y - 82), (x + 48, y - 40), (x + 40, y)], "#2979ff", PRETO, 4, 290)
    poligono(ctx, [(x - 20, y - 50), (x + 10, y - 70), (x + 20, y - 40)], "#82b1ff", None, 0, 291)


def _rede(ctx, u, tl, x, y, t):
    yy = -300 + (CHAO - 420 + 300) * _ease(min(1.0, tl / 0.6))
    for k in range(9):
        linha(ctx, [(x - 260 + k * 65, yy), (x - 300 + k * 75, yy + 480)], 4, "#5d4037", 300 + k, 1.5)
    for k in range(7):
        linha(ctx, [(x - 270, yy + k * 70), (x + 270, yy + k * 70)], 4, "#5d4037", 310 + k, 1.5)


def _algemas(ctx, u, tl, x, y, t):
    for dx in (-40, 40):
        elipse(ctx, x + dx, y, 34, 34, None, "#9e9e9e", 10, 320 + dx)
    linha(ctx, [(x - 8, y), (x + 8, y)], 6, "#757575", 322, 0.2, suave=False)


def _portal(ctx, u, tl, x, y, t):
    s = _ease(tl / 0.6) * (1 - _ease((u - 0.85) / 0.15)) if u < 1 else 1
    for k in range(5):
        r = (260 - k * 45) * s
        if r > 2:
            elipse(ctx, x, y, r * 0.75, r, ("#7c4dff", "#448aff", "#18ffff", "#b388ff", "#ffffff")[k], PRETO, 3, 330 + k)
    espiral("#ffffff", "#b388ff", 160 * s)(ctx, u, tl, x, y, t)


def _meteoro(c="#ffb74d"):
    def f(ctx, u, tl, x, y, t):
        p = _ease(u * 1.2)
        mx, my = W * 1.2 - (W * 1.2 - x) * p, -300 + (y + 300) * p
        ctx.move_to(mx, my)
        ctx.line_to(mx + 600, my - 420)
        ctx.line_to(mx + 640, my - 360)
        ctx.close_path()
        ctx.set_source_rgba(*cor(c)[:3], 0.6)
        ctx.fill()
        brilho_radial(ctx, mx, my, 160, c, 0.7)
        elipse(ctx, mx, my, 60, 60, c, PRETO, 4, 340)
    return f


def _trem(tunel=False):
    def f(ctx, u, tl, x, y, t):
        u = (tl % 7.0) / 7.0          # o trem passa de novo a cada 7 segundos
        x0 = 2600 - 4800 * u
        for k in range(4):
            cx = x0 + k * 560
            retangulo(ctx, cx, CHAO - 380, 520, 300, ("#c62828", "#1565c0", "#2e7d32", "#f9a825")[k], PRETO, 5, 350 + k, raio=20)
            for j in range(3):
                janela_x = cx + 40 + j * 160
                retangulo(ctx, janela_x, CHAO - 340, 110, 90, "#fff9c4" if tunel else "#bbdefb", PRETO, 3, 360 + k * 3 + j)
            for j in (90, 430):
                elipse(ctx, cx + j, CHAO - 70, 46, 46, "#333", PRETO, 4, 370 + k)
        retangulo(ctx, x0 - 120, CHAO - 470, 140, 390, "#424242", PRETO, 5, 380, raio=30)
        fumaca("#eeeeee", 6, 120)(ctx, (tl % 1.0), tl, x0 - 50, CHAO - 520, t)
    return f


def _sem_sinal(ctx, u, tl, x, y, t):
    rnd = random.Random(int(tl * 24))
    cores = ["#ffffff", "#ffeb3b", "#00e5ff", "#76ff03", "#ff4081", "#3d5afe", "#ff1744"]
    for k, c in enumerate(cores):
        ctx.rectangle(k * W / 7, 0, W / 7 + 1, H * 0.75)
        ctx.set_source_rgb(*cor(c)[:3])
        ctx.fill()
    for k in range(400):
        ctx.rectangle(rnd.uniform(0, W), rnd.uniform(0, H), 6, 3)
        v = rnd.random()
        ctx.set_source_rgba(v, v, v, 0.6)
        ctx.fill()
    texto(ctx, "SEM SINAL", W / 2, H * 0.87, 80, BRANCO, contorno=PRETO, lw_cont=8)


def _ao_vivo(ctx, u, tl, x, y, t):
    retangulo(ctx, 60, 50, 250, 80, "#d32f2f", PRETO, 4, 390, raio=12)
    if int(tl * 2) % 2 == 0:
        elipse(ctx, 100, 90, 16, 16, BRANCO, None, 0, 391)
    texto(ctx, "AO VIVO", 205, 90, 44, BRANCO)


def _audiencia(ctx, u, tl, x, y, t):
    a = _fade(u)
    pts = [(1300 + k * 90, 900 - (k ** 1.6) * 30 * _ease(u * 1.5)) for k in range(7)]
    retangulo(ctx, 1250, 450, 620, 500, (1, 1, 1, 0.85 * a), PRETO, 4, 392, raio=16)
    linha(ctx, pts, 14, "#43a047", 393, 0.5, suave=False)
    texto(ctx, "AUDIÊNCIA", 1560, 500, 44, "#1b5e20")


def _holograma(ctx, u, tl, x, y, t):
    a = _fade(u, 0.15, 0.2)
    ctx.push_group()
    elipse(ctx, x, y, 420, 240, (0.3, 0.8, 1.0, 0.25), "#80d8ff", 4, 400)
    for k in range(6):
        linha(ctx, [(x - 380, y - 200 + k * 80), (x + 380, y - 200 + k * 80)], 2, "#80d8ff", 401 + k, 1.2)
    estrela(ctx, x + 180 * math.cos(tl), y + 60, 30, "#ff5252", PRETO, 2, seed=410)
    texto(ctx, "LABORATÓRIO DO MAL", x + 180 * math.cos(tl), y + 120, 28, "#ffffff")
    ctx.pop_group_to_source()
    ctx.paint_with_alpha(a * (0.8 + 0.2 * math.sin(tl * 20)))


def _telao(conteudo):
    def f(ctx, u, tl, x, y, t):
        a = _fade(u, 0.1, 0.1)
        ctx.push_group()
        retangulo(ctx, x - 340, y - 200, 680, 400, "#0b1a24", PRETO, 6, 420, raio=10)
        if conteudo == "cometa":
            px = x - 300 + ((tl * 160) % 600)
            brilho_radial(ctx, px, y, 70, "#40c4ff", 0.7)
            linha(ctx, [(px - 160, y - 60), (px, y)], 10, "#40c4ff", 421, 0.3, suave=False)
            texto(ctx, "COMETA AZUL DETECTADO", x, y + 150, 30, "#76ff03")
        elif conteudo == "sinais":
            for k in range(5):
                on = k < 5 - int(tl / 1.2) % 6
                elipse(ctx, x - 240 + k * 120, y, 34, 34, "#76ff03" if on else "#424242", PRETO, 3, 422 + k)
            texto(ctx, "SINAIS DOS RELÓGIOS", x, y - 140, 30, "#76ff03")
            texto(ctx, "SINAL PERDIDO" if int(tl * 2) % 2 else "", x, y + 140, 36, "#ff5252")
        elif conteudo == "lobisomem":
            from .personagens import desenha_lobisomem, Pose
            ctx.save()
            ctx.rectangle(x - 330, y - 190, 660, 380)
            ctx.clip()
            ctx.translate(x, y + 190)
            ctx.scale(0.3, 0.3)
            desenha_lobisomem(ctx, Pose(t=tl, seed=5), "#fbfbf8", "#dddddd")
            ctx.restore()
            texto(ctx, "REC", x - 260, y - 160, 30, "#ff1744")
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a)
    return f


def _scanner(ctx, u, tl, x, y, t):
    yy = CHAO - 600 + 560 * (0.5 + 0.5 * math.sin(tl * 3))
    ctx.move_to(x, CHAO - 700)
    ctx.line_to(x - 300, yy)
    ctx.line_to(x + 300, yy)
    ctx.close_path()
    ctx.set_source_rgba(1, 0.1, 0.1, 0.18)
    ctx.fill()
    linha(ctx, [(x - 300, yy), (x + 300, yy)], 6, "#ff1744", 430, 0.3, suave=False)


def _rachaduras(c=PRETO, n=5):
    def f(ctx, u, tl, x, y, t):
        p = _ease(tl / 0.4)
        rnd = random.Random(7)
        for k in range(n):
            ang = rnd.uniform(0, 2 * math.pi)
            pts = [(x, y)]
            for j in range(4):
                ang += rnd.uniform(-0.6, 0.6)
                px, py = pts[-1]
                pts.append((px + math.cos(ang) * 60 * p, py + math.sin(ang) * 60 * p))
            linha(ctx, pts, 5, c, 440 + k, 0.4, suave=False)
    return f


def _cacos(c="#b3e5fc"):
    def f(ctx, u, tl, x, y, t):
        rnd = random.Random(3)
        for k in range(14):
            vx, vy = rnd.uniform(-500, 500), rnd.uniform(-600, -100)
            px, py = x + vx * tl, y + vy * tl + 900 * tl * tl
            if py < CHAO:
                poligono(ctx, [(px, py - 20), (px + 18, py + 12), (px - 14, py + 16)], c, PRETO, 2.5, 450 + k)
    return f


def _onda_choque(ctx, u, tl, x, y, t):
    anel("#ffffff", 1400)(ctx, u, tl, x, y, t)
    anel("#82b1ff", 1100)(ctx, min(1.0, u * 1.2), tl, x, y, t)


def _logo_estrela(ctx, u, tl, x, y, t):
    gradiente_vertical(ctx, 0, 0, W, H, "#1a0d33", "#c25b1b")
    for i in range(12):
        ang = i * math.pi / 6 + tl * 0.15
        ctx.move_to(W / 2, H * 0.42)
        ctx.line_to(W / 2 + math.cos(ang) * 1400, H * 0.42 + math.sin(ang) * 1400)
        ctx.line_to(W / 2 + math.cos(ang + 0.12) * 1400, H * 0.42 + math.sin(ang + 0.12) * 1400)
        ctx.close_path()
        ctx.set_source_rgba(1, 0.85, 0.4, 0.12)
        ctx.fill()
    s = _ease(tl / 1.5)
    gira = math.cos(tl * 2.2) if tl < 3 else 1.0
    ctx.save()
    ctx.translate(W / 2, H * 0.42)
    ctx.scale(abs(gira) * s + 0.01, s + 0.01)
    brilho_radial(ctx, 0, 0, 330, "#ffe082", 0.6)
    estrela(ctx, 0, 0, 230, "#f2c21b", PRETO, 8, seed=460)
    estrela(ctx, 0, 0, 120, "#ffe57f", None, 0, seed=461)
    for k in range(5):
        a = math.radians(-90 + k * 72)
        elipse(ctx, math.cos(a) * 230, math.sin(a) * 230, 22, 22, "#f2c21b", PRETO, 4, 462 + k)
    ctx.restore()
    al = _ease((tl - 1.5) / 1.0)
    texto(ctx, "ESTRELA DO OESTE", W / 2, H * 0.78, 110, (1, 0.93, 0.7, al), contorno=None)
    texto(ctx, "P I C T U R E S", W / 2, H * 0.88, 50, (1, 0.93, 0.7, al))


def _logo_tela_magica(ctx, u, tl, x, y, t):
    gradiente_vertical(ctx, 0, 0, W, H, "#0d1b4a", "#3a0d4a")
    s = _ease(tl / 1.0)
    retangulo(ctx, W / 2 - 420 * s, H * 0.42 - 240 * s, 840 * s + 1, 480 * s + 1, "#111", PRETO, 8, 470, raio=30)
    ctx.save()
    ctx.rectangle(W / 2 - 380 * s, H * 0.42 - 200 * s, 760 * s + 1, 400 * s + 1)
    ctx.clip()
    gradiente_vertical(ctx, 0, 0, W, H, "#7c4dff", "#18ffff")
    for k in range(5):
        a = tl * 1.5 + k * 1.256
        estrela(ctx, W / 2 + math.cos(a) * 250 * s, H * 0.42 + math.sin(a) * 120 * s, 30, "#ffffff", PRETO, 3, 4, seed=471 + k,
                interno=0.35)
    texto(ctx, "✦", W / 2, H * 0.42, 160 * s + 1, BRANCO)
    ctx.restore()
    al = _ease((tl - 1.0) / 1.0)
    texto(ctx, "TELA MÁGICA", W / 2, H * 0.83, 120, (1, 1, 1, al), contorno=None)


def _logo_dc(ctx, u, tl, x, y, t):
    gradiente_vertical(ctx, 0, 0, W, H, "#0a0a0a", "#1d1d1d")
    s = _ease(tl / 0.8)
    ctx.save()
    ctx.translate(W / 2, H * 0.4)
    ctx.scale(s + 0.01, s + 0.01)
    # quadrado com cachecol de arco-íris (marca do estúdio)
    retangulo(ctx, -180, -180, 360, 360, "#f6c79a", PRETO, 8, 480, raio=20)
    for k, c in enumerate(("#e53935", "#fb8c00", "#fdd835", "#43a047", "#1e88e5", "#8e24aa")):
        retangulo(ctx, -200, 110 + k * 16 - 50, 400, 17, c, None, 0, 481 + k)
    retangulo(ctx, -200, 60, 400, 100, None, PRETO, 6, 487)
    retangulo(ctx, -110, -100, 70, 80, BRANCO, PRETO, 5, 488)
    retangulo(ctx, 40, -100, 70, 80, BRANCO, PRETO, 5, 489)
    elipse(ctx, -70, -60, 18, 22, "#1e88e5", None, 0, 490)
    elipse(ctx, 80, -60, 18, 22, "#1e88e5", None, 0, 491)
    retangulo(ctx, -200, -260, 400, 90, "#9e9e9e", PRETO, 6, 492)
    ctx.restore()
    al = _ease((tl - 0.8) / 1.0)
    texto(ctx, "DANICRAFT2000", W / 2, H * 0.78, 120, (1, 0.83, 0.0, al), contorno=None)
    texto(ctx, "S T U D I O S", W / 2, H * 0.88, 54, (1, 1, 1, al))


def _logo_titulo(ctx, u, tl, x, y, t):
    al = _ease(tl / 1.2) * _fade(u, 0.01, 0.15)
    ctx.save()
    s = 0.85 + 0.15 * _ease(tl / 2)
    ctx.translate(W / 2, H / 2)
    ctx.scale(s, s)
    texto(ctx, "AS AVENTURAS DE", 0, -170, 90, (1, 1, 1, al), contorno=None)
    texto(ctx, "DANICRAFT2000", 0, 0, 210, (1, 0.83, 0.0, al), contorno=None)
    texto(ctx, "O FILME", 0, 170, 110, (1, 1, 1, al), contorno=None)
    ctx.restore()


CREDITOS = [
    ("AS AVENTURAS DE DANICRAFT2000", "O FILME"), ("", ""),
    ("Criação, personagens e história", "DANICRAFT2000"),
    ("Roteiro", "DANICRAFT2000, com revisão de Claude"),
    ("Direção de animação", "Motor de animação DC2000 (Python + Cairo)"),
    ("Animação e cenários", "Programados quadro a quadro"),
    ("Vozes", "Sínteses de voz Piper (pt-BR: Cadu, Faber, Jeff)"),
    ("Música e efeitos sonoros", "Sintetizados por computador"),
    ("Fonte dos letreiros", "Comic Neue (SIL Open Font License)"), ("", ""),
    ("ELENCO", ""),
    ("DANICRAFT2000", "ele mesmo"), ("SAMU_GAMER", "o melhor amigo"), ("RAFA_PRO_REI", "o rei das poções"),
    ("LCJUNIOR2 e LÉO", "os primos"), ("CHALÃO", "o dono do Hotel's"), ("PAI e MÃE", "os maiores heróis"),
    ("PREFEITO FAKE e XERIFE MAL", "os atores (ex-vilões)"), ("SAULO e SAULE", "os gêmeos"),
    ("AMONGO", "o cientista arrependido"), ("DONA IGUILDA", "a vilã"), ("", ""),
    ("Estúdios", "Estrela do Oeste Pictures"), ("", "Tela Mágica"), ("", "DANICRAFT2000 Studios"), ("", ""),
    ("AVISO", "Todos os estúdios, lugares e marcas deste filme são fictícios."), ("", ""),
    ("OBRIGADO POR ASSISTIR!", ""),
]


def _creditos(ctx, u, tl, x, y, t):
    ctx.rectangle(0, 0, W, H)
    ctx.set_source_rgb(0.03, 0.03, 0.05)
    ctx.fill()
    # rola por 88% da duração e para com a última linha no centro da tela
    vida = max(1.0, (u and tl / u) or 118)
    fim = H / 2 - (len(CREDITOS) - 1) * 110
    vel = (H + 60 - fim) / (0.88 * vida)
    y0 = max(fim, H + 60 - tl * vel)
    for i, (a, b) in enumerate(CREDITOS):
        yy = y0 + i * 110
        if -80 < yy < H + 80:
            if a == "AVISO":
                texto(ctx, b, W / 2, yy, 36, BRANCO, negrito=False)
            elif b:
                if a:
                    texto(ctx, a, W / 2 - 30, yy, 44, "#ffd400", alinh="direita")
                texto(ctx, b, W / 2 + 30, yy, 44, BRANCO, alinh="esquerda", negrito=False)
            else:
                texto(ctx, a, W / 2, yy, 64, "#ffd400")


# ---------------------------------------------------------------- tabela
# nome: (duração bloqueante, persiste?, camada, função, estado_do_cenário)
EFEITOS = {
    "brilho": (1.0, False, "frente", brilho(), None),
    "brilho_azul": (1.0, False, "frente", brilho("#80d8ff"), None),
    "brilho_estrela": (1.2, False, "frente", brilho("#ffd54f", 12, 220), None),
    "cristais_brilham": (1.5, False, "fundo", brilho("#80deea", 14, 600), None),
    "olhos_brilham": (0.8, False, "frente", brilho("#ff1744", 6, 90), None),
    "power_up": (1.5, False, "frente", brilho("#ffee58", 14, 260), None),
    "garrafa_magica": (1.2, False, "frente", brilho("#f48fb1", 10, 160), None),
    "relogios_entregues": (1.5, False, "frente", brilho("#ffd54f", 12, 380), None),
    "pedestal_relogio": (1.5, False, "frente", brilho("#ffd54f", 10, 200), None),
    "vitrine_pedra": (1.2, False, "frente", brilho("#40c4ff", 10, 200), None),
    "aura_azul": (1.0, True, "fundo", lambda c, u, tl, x, y, t: brilho_radial(c, x, y, 420 + 30 * math.sin(tl * 6), "#40c4ff", 0.5), None),
    "relogio_vermelho": (1.0, True, "frente", lambda c, u, tl, x, y, t: brilho_radial(c, x, y, 120, "#ff1744", 0.3 + 0.3 * (int(tl * 2) % 2)), None),
    "explosao_azul": (1.0, False, "frente", explosao("#448aff", "#80d8ff"), None),
    "explosao_rosa": (1.0, False, "frente", explosao("#ff4081", "#f8bbd0"), None),
    "impacto_gigante": (1.0, False, "frente", explosao("#ff7043", "#ffee58", 520, 18), None),
    "meteoro_impacto": (1.2, False, "frente", explosao("#ff9800", "#ffee58", 600, 18), None),
    "onda_choque": (1.0, False, "frente", _onda_choque, None),
    "buraco_teto": (1.0, False, "frente", explosao("#8d6e63", "#bcaaa4", 300), None),
    "parede_racha": (0.6, True, "fundo", _rachaduras(), None),
    "vitrine_racha": (0.6, True, "frente", _rachaduras("#e1f5fe"), None),
    "vitrine_quebra": (1.0, False, "frente", _cacos(), None),
    "pata_quebra": (1.0, False, "frente", _cacos("#9e9e9e"), None),
    "impacto": (0.6, False, "frente", impacto(), None),
    "fumaca": (1.2, False, "frente", fumaca(), None),
    "fumaca_rosa": (1.2, False, "frente", fumaca("#f8bbd0"), None),
    "fumaca_rosa_longe": (1.5, False, "fundo", fumaca("#f8bbd0", 7, 80), None),
    "poeira_cai": (1.5, False, "tela", particulas("neve", 50), None),
    "derrapagem_neve": (1.0, False, "frente", fumaca("#ffffff", 8, 260, False), None),
    "carro_trancos": (1.2, False, "frente", fumaca("#757575", 5, 120), None),
    "teletransporte": (1.2, False, "frente", lambda c, u, tl, x, y, t: (brilho_radial(c, x, y, 300, "#18ffff", 0.7 * (1 - u)),
                                                                      brilho("#e0f7fa", 12, 220)(c, u, tl, x, y, t)), None),
    "transformacao": (1.5, False, "frente", lambda c, u, tl, x, y, t: (espiral("#ffd54f", "#ffffff", 320)(c, u, tl, x, y, t),
                                                                     fumaca("#fff9c4", 10, 220)(c, max(0, u - 0.4) / 0.6, tl, x, y, t)), None),
    "transformacao_robo": (1.5, False, "frente", lambda c, u, tl, x, y, t: (faiscas()(c, u, tl, x, y, t),
                                                                          fumaca("#9e9e9e", 10, 260)(c, max(0, u - 0.5) / 0.5, tl, x, y, t)), None),
    "raio_amarelo": (0.8, False, "frente", raio_("#ffee58"), None),
    "raio_azul": (0.8, False, "frente", raio_("#40c4ff"), None),
    "raio_verde": (0.8, False, "frente", raio_("#76ff03"), None),
    "raio_vermelho": (0.8, False, "frente", raio_("#ff1744"), None),
    "faiscas": (0.8, False, "frente", faiscas(), None),
    "scanner_laser": (2.0, False, "frente", _scanner, None),
    "chuva": (0.0, True, "tela", particulas("chuva", 120), None),
    "neve_caindo": (0.0, True, "tela", particulas("neve", 90), None),
    "confete_neve": (0.0, True, "tela", particulas("confete", 90), None),
    "moedas_caindo": (1.5, True, "tela", particulas("moeda", 40), None),
    "saco_moedas": (1.0, False, "frente", brilho("#ffca28", 10, 160), None),
    "flores": (0.0, True, "tela", particulas("flor", 40), None),
    "pao_frances": ((1.0, 8.6), False, "frente", _pao_cai, None),
    "flash_branco": (0.6, False, "tela", flash(), None),
    "luz_forte": (0.8, False, "tela", flash("#fffde7"), None),
    "linhas_velocidade": (1.2, False, "tela", linhas_vel(), None),
    "supervelocidade": (1.2, False, "tela", linhas_vel(BRANCO, False), None),
    "veias_anime": (1.0, False, "frente", lambda c, u, tl, x, y, t: _veias(c, u, tl, x, y, t), None),
    "hipnose": (1.5, True, "tela", lambda c, u, tl, x, y, t: (tinta("#7b1fa2", 0.18, 0.5)(c, u, tl, x, y, t),
                                                          espiral("#ab47bc", "#ffffff", 400)(c, 0.5, tl, W / 2, H / 2, t)), None),
    "hipnose_quebra": (1.0, False, "tela", flash("#e1bee7"), None),
    "luzes_alarme": (0.0, True, "tela", tinta("#ff1744", 0.25, 0.8), None),
    "luzes_sirene": (0.0, True, "tela", tinta("#ff1744", 0.22, 0.3, "#2962ff"), None),
    "sem_sinal": (2.0, False, "tela", _sem_sinal, None),
    "ao_vivo": (0.0, True, "tela", _ao_vivo, None),
    "audiencia_sobe": (2.5, False, "tela", _audiencia, None),
    "ceu_azul": (1.0, True, "tela", tinta("#2979ff", 0.15), None),
    "tempestade_azul": (1.5, True, "tela", lambda c, u, tl, x, y, t: (tinta("#0d47a1", 0.3)(c, u, tl, x, y, t),
                                                                  flash("#bbdefb")(c, (tl % 2.3) / 0.4, tl, x, y, t) if tl % 2.3 < 0.4 else None), "tempestade"),
    "rastro_azul": (1.0, False, "tela", rastro(["#40c4ff", "#2979ff"]), None),
    "rastros_herois": (1.2, False, "tela", rastro(["#40c4ff", "#e53935", "#ffc23a"], 0.6), None),
    "sinal_viaja": (1.5, False, "tela", rastro(["#76ff03"], 0.4), None),
    "ondas_sonoras": (1.5, False, "frente", ondas(), None),
    "holograma_mapa": (3.0, False, "frente", _holograma, None),
    "telao_cometa": ((3.0, 12.0), False, "frente", _telao("cometa"), None),
    "telao_sinais": ((2.0, 16.0), False, "frente", _telao("sinais"), None),
    "tela_tv_lobisomem": (3.0, False, "frente", _telao("lobisomem"), None),
    "espinhos": (1.0, True, "fundo", _espinhos, None),
    "espinhos_recolhem": (0.5, False, None, None, None),
    "esmeralda": (1.2, True, "fundo", _esmeralda, None),
    "pedra_azul_chao": (0.5, True, "fundo", _pedra_azul, None),
    "rede": (0.8, True, "frente", _rede, None),
    "algemas": (0.8, False, "frente", _algemas, None),
    "portal": (2.0, False, "frente", _portal, None),
    "meteoro": (1.2, False, "tela", _meteoro(), None),
    "cometa_azul": (1.5, False, "tela", _meteoro("#40c4ff"), None),
    "trem_passa": (0.0, True, "frente", _trem(), None),
    "trem_tunel": (3.0, False, "frente", _trem(True), None),
    "carro_para": (0.8, False, "frente", fumaca("#9e9e9e", 5, 120, False), "parado"),
    "abastecer": (1.5, False, "frente", brilho("#ffeb3b", 5, 80), None),
    "zzz": (0.0, True, "frente", _zzz, None),
    # efeitos que mudam o cenário
    "cofre_abre": (1.6, False, None, None, "cofre"),
    "cofre_abre_escombros": (1.6, False, "frente", fumaca("#9e9e9e"), "cofre"),
    "estudio_revela": (0.0, False, None, None, "revela"),
    "luzes_acendem": (0.8, False, "tela", flash("#fff8e1"), "luzes"),
    "maquina_liga": (1.2, False, "frente", faiscas("#40c4ff", 22), "maquina"),
    "portao_abre": (3.0, False, None, None, "portao"),
    "placa_estudio": (1.0, False, "frente", brilho("#ffd400", 12, 300), "placa"),
    # aberturas e créditos (tela cheia)
    "logo_estrela_do_oeste": (5.0, False, "tela", _logo_estrela, None),
    "logo_tela_magica": (4.0, False, "tela", _logo_tela_magica, None),
    "logo_danicraft2000_studios": (4.0, False, "tela", _logo_dc, None),
    "logo_titulo": (5.0, False, "tela", _logo_titulo, None),
    "creditos": (118.0, False, "tela", _creditos, None),
}

# Efeito que termina outro efeito persistente
ENCERRA = {"espinhos_recolhem": "espinhos", "hipnose_quebra": "hipnose"}

# Posição padrão (x 0..1, y em px do mundo) quando o roteiro não diz
POS_PADRAO = {"esmeralda": (0.5, 500), "cofre_abre_escombros": (0.5, 500), "buraco_teto": (0.5, 80),
              "holograma_mapa": (0.5, 420), "telao_cometa": (0.5, 380), "telao_sinais": (0.5, 380),
              "tela_tv_lobisomem": (0.5, 380), "portal": (0.5, 640), "pedra_azul_chao": (0.5, CHAO - 10),
              "espinhos": (0.5, CHAO), "trem_passa": (0.5, CHAO), "trem_tunel": (0.5, CHAO),
              "meteoro": (0.6, 800), "pao_frances": (0.6, CHAO - 14), "cometa_azul": (0.55, 700), "maquina_liga": (0.55, 470),
              "placa_estudio": (0.81, 330), "parede_racha": (0.5, 400), "cristais_brilham": (0.5, 600)}
