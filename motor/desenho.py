"""Ferramentas de desenho no estilo dos desenhos originais: cores chapadas,
contorno preto e traço levemente tremido (como desenhado à mão)."""
import math
import cairo
from .config import BOIL

PRETO = (0.05, 0.05, 0.06)
BRANCO = (1, 1, 1)
_passo = [0]          # "boil": o traço muda levemente a cada 3 quadros


def quadro(n):
    _passo[0] = (n // 3) if BOIL else 0


def cor(h, a=None):
    """'#rrggbb' -> (r, g, b) ou (r, g, b, a)."""
    if isinstance(h, tuple):
        return h
    h = h.lstrip("#")
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    c = tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return c if a is None else c + (a,)


def mistura(c1, c2, t):
    c1, c2 = cor(c1), cor(c2)
    return tuple(a + (b - a) * t for a, b in zip(c1[:3], c2[:3]))


def escurece(c, f=0.75):
    c = cor(c)
    return tuple(v * f for v in c[:3])


def _ruido(seed, i, k=0):
    v = math.sin(seed * 12.9898 + i * 78.233 + (_passo[0] + k) * 37.719) * 43758.5453
    return (v - math.floor(v)) * 2 - 1


def tremer(pts, seed, amp):
    if amp <= 0:
        return pts
    return [(x + _ruido(seed, i) * amp, y + _ruido(seed + 7.31, i) * amp) for i, (x, y) in enumerate(pts)]


def _caminho_suave(ctx, pts, fechado=True):
    n = len(pts)
    if n < 3:
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        return
    ctx.move_to(*pts[0])
    rng = range(n) if fechado else range(n - 1)
    for i in rng:
        p0 = pts[(i - 1) % n] if (fechado or i > 0) else pts[i]
        p1 = pts[i]
        p2 = pts[(i + 1) % n]
        p3 = pts[(i + 2) % n] if (fechado or i + 2 < n) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        ctx.curve_to(*c1, *c2, *p2)
    if fechado:
        ctx.close_path()


def _pintar(ctx, preench, contorno, lw):
    if preench is not None:
        ctx.set_source_rgba(*cor(preench)) if len(cor(preench)) == 4 else ctx.set_source_rgb(*cor(preench))
        if contorno is not None and lw > 0:
            ctx.fill_preserve()
        else:
            ctx.fill()
    if contorno is not None and lw > 0:
        ctx.set_source_rgb(*cor(contorno)[:3])
        ctx.set_line_width(lw)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.set_line_cap(cairo.LINE_CAP_ROUND)
        ctx.stroke()


def poligono(ctx, pts, preench, contorno=PRETO, lw=4, seed=1, amp=1.3, suave=False):
    pts = tremer(pts, seed, amp)
    if suave:
        _caminho_suave(ctx, pts, True)
    else:
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
        ctx.close_path()
    _pintar(ctx, preench, contorno, lw)


def _subdivide(pts, partes):
    out = []
    n = len(pts)
    for i in range(n):
        a, b = pts[i], pts[(i + 1) % n]
        for k in range(partes):
            t = k / partes
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def retangulo(ctx, x, y, w, h, preench, contorno=PRETO, lw=4, seed=1, amp=1.3, raio=0):
    if raio > 0:
        r = min(raio, w / 2, h / 2)
        pts = []
        for cx, cy, a0 in ((x + w - r, y + r, -90), (x + w - r, y + h - r, 0), (x + r, y + h - r, 90), (x + r, y + r, 180)):
            for k in range(4):
                a = math.radians(a0 + k * 30)
                pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
        poligono(ctx, pts, preench, contorno, lw, seed, amp, suave=True)
    else:
        pts = _subdivide([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], 2)
        poligono(ctx, pts, preench, contorno, lw, seed, amp)


def elipse(ctx, cx, cy, rx, ry, preench, contorno=PRETO, lw=4, seed=1, amp=1.0, n=18):
    pts = [(cx + math.cos(2 * math.pi * i / n) * rx, cy + math.sin(2 * math.pi * i / n) * ry) for i in range(n)]
    pts = tremer(pts, seed, amp)
    _caminho_suave(ctx, pts, True)
    _pintar(ctx, preench, contorno, lw)


def linha(ctx, pts, lw=4, c=PRETO, seed=1, amp=1.0, suave=True):
    pts = tremer(pts, seed, amp)
    if suave and len(pts) > 2:
        _caminho_suave(ctx, pts, False)
    else:
        ctx.move_to(*pts[0])
        for p in pts[1:]:
            ctx.line_to(*p)
    _pintar(ctx, None, c, lw)


def arco(ctx, cx, cy, rx, ry, a0, a1, lw=4, c=PRETO, seed=1, amp=0.6, n=8, preench=None):
    pts = [(cx + math.cos(a0 + (a1 - a0) * i / n) * rx, cy + math.sin(a0 + (a1 - a0) * i / n) * ry) for i in range(n + 1)]
    pts = tremer(pts, seed, amp)
    _caminho_suave(ctx, pts, False)
    if preench is not None:
        ctx.close_path()
    _pintar(ctx, preench, c, lw)


def texto(ctx, s, x, y, tam=60, c=PRETO, alinh="centro", negrito=True, contorno=None, lw_cont=8):
    ctx.select_font_face("Comic Neue", cairo.FONT_SLANT_NORMAL,
                         cairo.FONT_WEIGHT_BOLD if negrito else cairo.FONT_WEIGHT_NORMAL)
    ctx.set_font_size(tam)
    ext = ctx.text_extents(s)
    if alinh == "centro":
        x0 = x - ext.width / 2 - ext.x_bearing
    elif alinh == "direita":
        x0 = x - ext.width - ext.x_bearing
    else:
        x0 = x
    y0 = y - ext.height / 2 - ext.y_bearing
    if contorno is not None:
        ctx.move_to(x0, y0)
        ctx.text_path(s)
        ctx.set_source_rgb(*cor(contorno)[:3])
        ctx.set_line_width(lw_cont)
        ctx.set_line_join(cairo.LINE_JOIN_ROUND)
        ctx.stroke()
    ctx.move_to(x0, y0)
    cc = cor(c)
    ctx.set_source_rgba(*cc) if len(cc) == 4 else ctx.set_source_rgb(*cc)
    ctx.show_text(s)
    return ext.width


def gradiente_vertical(ctx, x, y, w, h, c1, c2):
    g = cairo.LinearGradient(0, y, 0, y + h)
    g.add_color_stop_rgb(0, *cor(c1)[:3])
    g.add_color_stop_rgb(1, *cor(c2)[:3])
    ctx.rectangle(x, y, w, h)
    ctx.set_source(g)
    ctx.fill()


def brilho_radial(ctx, cx, cy, r, c, a=0.8):
    cc = cor(c)[:3]
    g = cairo.RadialGradient(cx, cy, 0, cx, cy, r)
    g.add_color_stop_rgba(0, *cc, a)
    g.add_color_stop_rgba(1, *cc, 0)
    ctx.arc(cx, cy, r, 0, 2 * math.pi)
    ctx.set_source(g)
    ctx.fill()


def estrela(ctx, cx, cy, r, preench="#f2c21b", contorno=PRETO, lw=3, pontas=5, rot=-90, seed=3, interno=0.45):
    pts = []
    for i in range(pontas * 2):
        rr = r if i % 2 == 0 else r * interno
        a = math.radians(rot + i * 180 / pontas)
        pts.append((cx + math.cos(a) * rr, cy + math.sin(a) * rr))
    poligono(ctx, pts, preench, contorno, lw, seed, amp=0.6)
