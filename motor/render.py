"""Renderiza cenas do roteiro em vídeo.

Uso:
    python3 -m motor.render --cena 03                 # baixa, média e alta
    python3 -m motor.render --cena 03 --qualidades baixa
    python3 -m motor.render --cena 03 --quadro 42.5   # só uma imagem PNG (para conferir)
    python3 -m motor.render --verificar               # lista o que o motor ainda não conhece

O quadro mestre é desenhado uma vez em 1920x1080 e o ffmpeg grava as três
qualidades ao mesmo tempo. Os quadros nunca vão para o disco.
"""
import argparse
import math
import multiprocessing as mp
import subprocess
import sys
import time
import wave
import numpy as np
import cairo
from .config import W, H, FPS, SR, CHAO, SAIDA, QUALIDADES, instalar_fontes
from .roteiro import ler_roteiro, achar_cena
from .diretor import planejar_cena, estado_em, NO_CARRO, CENARIOS_EM_MOVIMENTO
from .cenarios import desenhar_cenario, CENARIOS
from .personagens import desenhar_personagem, Pose
from .efeitos import EFEITOS, _espinhos
from .desenho import quadro as passo_quadro, texto, retangulo, elipse, PRETO, BRANCO, cor
from . import audio

_plano = None


# ---------------------------------------------------------------- objetos de cena
def _plateia(ctx, t, festa):
    cores = ["#e57373", "#64b5f6", "#81c784", "#ffd54f", "#ba68c8", "#4db6ac", "#ff8a65", "#a1887f"]
    peles = ["#f6c79a", "#c68642", "#8d5524", "#ffdbac", "#e0ac69"]
    for fila in range(2):
        for i in range(-3, 22):
            x = i * 105 + (52 if fila else 0) - 60
            pul = abs(math.sin(t * 7 + i * 1.3)) * 30 * festa
            y = 1090 + fila * 70 - pul
            k = i + fila * 7
            retangulo(ctx, x - 52, y - 40, 104, 160, cores[k % len(cores)], PRETO, 4, 600 + k, raio=30)
            elipse(ctx, x, y - 90, 48, 52, peles[k % len(peles)], PRETO, 4, 640 + k)
            if festa > 0.3:
                ang = 150 + 20 * math.sin(t * 10 + i)
                for lado in (-1, 1):
                    xx = x + lado * 50
                    ctx.save()
                    ctx.translate(xx, y - 20)
                    ctx.rotate(math.radians(ang) * (1 if lado < 0 else -1))
                    retangulo(ctx, -13, 0, 26, 110, cores[k % len(cores)], PRETO, 3, 680 + k, raio=12)
                    ctx.restore()


def _mesa(ctx, t):
    retangulo(ctx, 100, 800, 1720, 60, "#ffffff", PRETO, 4, 700)
    retangulo(ctx, 130, 855, 1660, 300, "#fafafa", PRETO, 4, 701)
    for k in range(8):
        x = 260 + k * 200
        elipse(ctx, x, 815, 70, 18, "#eeeeee", PRETO, 3, 710 + k)
        elipse(ctx, x, 805, 34, 14, ("#e0a050", "#8bc34a", "#e57373", "#ffd54f")[k % 4], PRETO, 2.5, 720 + k)
    retangulo(ctx, 900, 700, 120, 110, "#8d6e63", PRETO, 4, 730, raio=20)
    elipse(ctx, 960, 700, 60, 18, "#a1887f", PRETO, 3, 731)


# ---------------------------------------------------------------- um quadro
def desenhar_quadro(ctx, plano, n):
    t = n / FPS
    passo_quadro(n)
    st = estado_em(plano, t)
    cx, cy, z = st.camera
    ctx.save()
    ctx.translate(W / 2, H / 2)
    ctx.scale(z, z)
    ctx.translate(-cx, -cy)
    desenhar_cenario(ctx, st.cenario, t, st.est)
    _efeitos(ctx, st, t, "fundo")
    festa = 0.0
    objetos = []
    carro_x = None
    no_carro = []
    for pid, x, p in st.atores:
        if pid in ("plateia", "mesa_jantar"):
            objetos.append((pid, p))
            continue
        if p.forma in NO_CARRO:
            no_carro.append((pid, p))
            continue
        if pid == "carro":
            carro_x = x
            if st.cenario in CENARIOS_EM_MOVIMENTO and t < st.est.get("parado", 1e9):
                p.andando, p.passo = 1.0, t * 6
        ctx.save()
        ctx.translate(x, CHAO - abs(math.sin(math.radians(p.rot))) * 85)
        desenhar_personagem(ctx, pid, p)
        ctx.restore()
    for pid, p in no_carro:
        if carro_x is None:
            continue
        # dentro do carro: só a cabeça e os ombros aparecem nas janelas
        ctx.save()
        ctx.rectangle(carro_x - 122, CHAO - 300, 282, 106)
        ctx.clip()
        q = Pose(**{**p.__dict__, "forma": "normal", "andando": 0.0, "braco_e": 4, "braco_d": 4})
        ctx.translate(carro_x + NO_CARRO[p.forma], CHAO - 20 + math.sin(t * 9) * 2)
        ctx.scale(0.5, 0.5)
        desenhar_personagem(ctx, pid, q)
        ctx.restore()
    for pid, p in objetos:
        if pid == "plateia":
            pl = plano.atores["plateia"]
            festa = 1.0 if any(t0 <= t < t0 + d for t0, d, nome in pl.acoes if nome.startswith("comemora")) else 0.0
            _plateia(ctx, t, festa)
        else:
            _mesa(ctx, t)
    _efeitos(ctx, st, t, "frente")
    ctx.restore()
    _efeitos(ctx, st, t, "tela")
    for txt, a in st.letreiros:
        ctx.select_font_face("Comic Neue", cairo.FONT_SLANT_NORMAL, cairo.FONT_WEIGHT_BOLD)
        ctx.set_font_size(54)
        lw = ctx.text_extents(txt).width + 80
        ctx.push_group()
        retangulo(ctx, W / 2 - lw / 2, 50, lw, 96, (0.08, 0.08, 0.12, 0.82), "#ffd400", 4, 900, raio=20)
        texto(ctx, txt, W / 2, 98, 54, BRANCO)
        ctx.pop_group_to_source()
        ctx.paint_with_alpha(a)
    if st.memoria > 0:
        g = cairo.RadialGradient(W / 2, H / 2, H * 0.35, W / 2, H / 2, W * 0.62)
        g.add_color_stop_rgba(0, 1.0, 0.85, 0.6, 0.10 * st.memoria)
        g.add_color_stop_rgba(1, 0.55, 0.35, 0.15, 0.55 * st.memoria)
        ctx.rectangle(0, 0, W, H)
        ctx.set_source(g)
        ctx.fill()
    # vinheta leve
    g = cairo.RadialGradient(W / 2, H / 2, H * 0.55, W / 2, H / 2, W * 0.65)
    g.add_color_stop_rgba(0, 0, 0, 0, 0)
    g.add_color_stop_rgba(1, 0, 0, 0, 0.16)
    ctx.rectangle(0, 0, W, H)
    ctx.set_source(g)
    ctx.fill()
    if st.branco > 0:
        ctx.rectangle(0, 0, W, H)
        ctx.set_source_rgba(1, 1, 1, min(1.0, st.branco))
        ctx.fill()
    if st.iris > 0:
        ctx.rectangle(0, 0, W, H)
        ctx.arc_negative(W / 2, H / 2, max(1.0, (1 - st.iris) * 1150), 2 * math.pi, 0)
        ctx.set_source_rgb(0, 0, 0)
        ctx.fill()
    if st.escuro > 0:
        ctx.rectangle(0, 0, W, H)
        ctx.set_source_rgba(0, 0, 0, min(1.0, st.escuro))
        ctx.fill()


def _efeitos(ctx, st, t, camada):
    for e, u, tl in st.efeitos:
        if e["camada"] != camada:
            continue
        info = EFEITOS.get(e["nome"])
        if not info or info[3] is None:
            continue
        fn = info[3]
        if e["nome"] == "espinhos":
            _espinhos(ctx, u, tl, e["x"], e["y"], t, recolhe=e.get("recolhe"))
            continue
        fim = e["fim"]
        if e["persiste"] and fim is not None and e.get("fim_suave", True) and fim - t < 0.4:
            ctx.push_group()
            fn(ctx, u, tl, e["x"], e["y"], t)
            ctx.pop_group_to_source()
            ctx.paint_with_alpha(max(0.0, (fim - t) / 0.4))
        else:
            fn(ctx, u, tl, e["x"], e["y"], t)


# ---------------------------------------------------------------- trabalho em paralelo
def _iniciar(plano):
    global _plano, _sup, _ctx
    _plano = plano
    _sup = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    _ctx = cairo.Context(_sup)


def _render(n):
    _ctx.save()
    _ctx.set_source_rgb(0, 0, 0)
    _ctx.paint()
    desenhar_quadro(_ctx, _plano, n)
    _ctx.restore()
    _sup.flush()
    return bytes(_sup.get_data())


def gravar_wav(caminho, amostras):
    with wave.open(str(caminho), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes((np.clip(amostras, -1, 1) * 32767).astype(np.int16).tobytes())


def comando_ffmpeg(wav, saidas):
    cmd = ["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "bgra", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-i", str(wav)]
    nomes = list(saidas)
    partes = [f"[0:v]split={len(nomes)}" + "".join(f"[s{i}]" for i in range(len(nomes)))]
    for i, q in enumerate(nomes):
        cfg = QUALIDADES[q]
        partes.append(f"[s{i}]scale={cfg['w']}:{cfg['h']}:flags=lanczos,format=yuv420p[o{i}]")
    cmd += ["-filter_complex", ";".join(partes)]
    for i, q in enumerate(nomes):
        cfg = QUALIDADES[q]
        cmd += ["-map", f"[o{i}]", "-map", "1:a", "-c:v", "libx264", "-preset", "medium", "-tune", "animation",
                "-crf", str(cfg["crf"]), "-maxrate", cfg["maxrate"], "-bufsize", cfg["bufsize"],
                "-c:a", "aac", "-b:a", cfg["audio"], "-movflags", "+faststart", str(saidas[q])]
    return cmd


def renderizar_cena(cena, qualidades, processos=3, inicio=0.0, fim=None):
    t0 = time.time()
    print(f"[cena {cena.numero}] planejando (vozes, tempos, câmera)...", flush=True)
    plano = planejar_cena(ler_roteiro(), cena.numero)
    for a in plano.avisos:
        print("  aviso:", a)
    dur = plano.dur if fim is None else min(fim, plano.dur)
    print(f"[cena {cena.numero}] duração: {plano.dur:.1f} s ({plano.dur / 60:.2f} min), alvo {cena.duracao_alvo / 60:.2f} min; "
          f"{len(plano.falas)} falas", flush=True)
    mix = audio.mixar(plano.dur, plano.falas_audio, plano.sons, plano.musicas)
    tmp = SAIDA / "tmp"
    tmp.mkdir(parents=True, exist_ok=True)
    wav = tmp / f"cena_{cena.numero}.wav"
    gravar_wav(wav, mix[int(inicio * SR):int(dur * SR)])
    saidas = {}
    for q in qualidades:
        d = SAIDA / "cenas" / q
        d.mkdir(parents=True, exist_ok=True)
        saidas[q] = d / f"cena_{cena.numero}.mp4"
    # grava em arquivos .parcial.mp4 e só troca o nome no fim, para uma cena interrompida não parecer pronta
    parciais = {q: s.with_suffix(".parcial.mp4") for q, s in saidas.items()}
    proc = subprocess.Popen(comando_ffmpeg(wav, parciais), stdin=subprocess.PIPE)
    n0, n1 = int(inicio * FPS), int(dur * FPS)
    total = n1 - n0
    ctxmp = mp.get_context("fork")
    with ctxmp.Pool(processos, initializer=_iniciar, initargs=(plano,)) as pool:
        for i, dados in enumerate(pool.imap(_render, range(n0, n1), chunksize=6)):
            proc.stdin.write(dados)
            if i % (FPS * 10) == 0:
                el = time.time() - t0
                print(f"  quadro {i}/{total} ({i / FPS:.0f} s) — {el:.0f} s decorridos", flush=True)
    proc.stdin.close()
    if proc.wait() != 0:
        raise RuntimeError(f"ffmpeg falhou na cena {cena.numero}")
    for q, s in saidas.items():
        parciais[q].replace(s)
    print(f"[cena {cena.numero}] pronta em {time.time() - t0:.0f} s: " + ", ".join(str(s) for s in saidas.values()), flush=True)
    return plano, saidas


def quadro_png(cena, tempo, arquivo):
    plano = planejar_cena(ler_roteiro(), cena.numero)
    sup = cairo.ImageSurface(cairo.FORMAT_RGB24, W, H)
    ctx = cairo.Context(sup)
    desenhar_quadro(ctx, plano, int(tempo * FPS))
    sup.write_to_png(str(arquivo))
    return plano


def verificar():
    """Lista ids do roteiro que o motor ainda não conhece."""
    from .diretor import ACOES
    from .personagens import BONECOS
    cenas = ler_roteiro()
    falta = {"cenário": set(), "efeito": set(), "ação": set(), "personagem": set(), "som": set()}
    for c in cenas:
        for b in c.batidas:
            for it in b.itens:
                ch = getattr(it, "chave", None)
                v = getattr(it, "valor", "").split()
                if not v:
                    continue
                if ch == "cenario" and it.valor.strip() not in CENARIOS:
                    falta["cenário"].add(it.valor.strip())
                if ch == "efeito" and v[0] not in EFEITOS:
                    falta["efeito"].add(v[0])
                if ch == "acao" and len(v) > 1 and v[1] not in ACOES:
                    falta["ação"].add(v[1])
                if ch in ("luta", "perseguicao", "danca"):
                    for x in v:
                        if not x.replace(".", "").isdigit() and x not in BONECOS and x != "todos":
                            falta["personagem"].add(x)
                if ch == "som" and v[0] not in audio.SONS and v[0] not in audio.SONS_VOZ:
                    falta["som"].add(v[0])
                if ch in ("em cena",):
                    for item in it.valor.split(","):
                        pid = item.split()[0] if item.split() else ""
                        if pid and pid not in BONECOS and pid not in ("plateia", "mesa_jantar"):
                            falta["personagem"].add(pid)
    for k, v in falta.items():
        print(f"{k}: {'tudo certo' if not v else ', '.join(sorted(v))}")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--cena", help="número da cena (01..32, creditos, pos)")
    ap.add_argument("--todas", action="store_true", help="renderiza todas as cenas que ainda não estão prontas")
    ap.add_argument("--refazer", action="store_true", help="com --todas: renderiza de novo mesmo as prontas")
    ap.add_argument("--qualidades", default="baixa,media,alta")
    ap.add_argument("--quadro", type=float)
    ap.add_argument("--processos", type=int, default=3)
    ap.add_argument("--inicio", type=float, default=0.0)
    ap.add_argument("--fim", type=float)
    ap.add_argument("--verificar", action="store_true")
    a = ap.parse_args()
    instalar_fontes()
    if a.verificar:
        verificar()
        return
    cenas = ler_roteiro()
    qualidades = a.qualidades.split(",")
    if a.todas:
        for c in cenas:
            prontas = all((SAIDA / "cenas" / q / f"cena_{c.numero}.mp4").exists() for q in qualidades)
            if prontas and not a.refazer:
                print(f"[cena {c.numero}] já pronta")
                continue
            renderizar_cena(c, qualidades, a.processos)
        return
    cena = achar_cena(cenas, a.cena)
    if a.quadro is not None:
        arq = SAIDA / f"quadro_{cena.numero}_{a.quadro:.1f}.png"
        quadro_png(cena, a.quadro, arq)
        print(arq)
        return
    renderizar_cena(cena, qualidades, a.processos, a.inicio, a.fim)


if __name__ == "__main__":
    main()
