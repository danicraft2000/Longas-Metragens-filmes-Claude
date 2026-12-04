"""Junta as cenas renderizadas no filme completo, uma versão por qualidade, com capítulos.

Uso:
    python3 -m motor.montar                       # baixa, média e alta
    python3 -m motor.montar --qualidades baixa
"""
import argparse
import json
import subprocess
import sys
from pathlib import Path

from .config import RAIZ
from .roteiro import ler_roteiro

TITULO = "As Aventuras de DANICRAFT2000 — O Filme"
NOME = "AS_AVENTURAS_DE_DANICRAFT2000_O_FILME"


def duracao(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(arq)],
                       capture_output=True, text=True, check=True)
    return float(json.loads(r.stdout)["format"]["duration"])


MINUSCULAS = {"a", "o", "as", "os", "e", "de", "do", "da", "dos", "das", "em", "no", "na", "nos", "nas",
              "com", "por", "para", "um", "uma", "ao", "à"}


def titulo_bonito(t):
    """'O MEDO DE CHALÃO' -> 'O Medo de Chalão'."""
    def uma(i, p):
        if any(c.isdigit() or c == "_" for c in p):   # apelidos: DANICRAFT2000, SAMU_GAMER
            return p.upper()
        return p if i and p in MINUSCULAS else p[:1].upper() + p[1:]
    return " ".join(uma(i, p) for i, p in enumerate(t.lower().split()))


def titulo_capitulo(cena):
    if cena.numero.isdigit():
        return f"Cena {cena.numero} — {titulo_bonito(cena.titulo)}" if cena.titulo else f"Cena {cena.numero}"
    return {"creditos": "Créditos finais", "pos": "Cena pós-créditos"}.get(cena.numero, cena.numero)


def montar(qualidade):
    pasta = RAIZ / "saida" / "cenas" / qualidade
    cenas = ler_roteiro()
    faltam = [c.numero for c in cenas if not (pasta / f"cena_{c.numero}.mp4").exists()]
    if faltam:
        print(f"[{qualidade}] faltam cenas: {', '.join(faltam)}")
        return None
    destino = RAIZ / "saida" / "filme"
    destino.mkdir(parents=True, exist_ok=True)
    lista = destino / f"lista_{qualidade}.txt"
    meta = destino / f"capitulos_{qualidade}.txt"
    linhas, cap, t = [], [";FFMETADATA1", f"title={TITULO}", "artist=DANICRAFT2000 Studios", ""], 0.0
    for c in cenas:
        arq = pasta / f"cena_{c.numero}.mp4"
        d = duracao(arq)
        linhas.append(f"file '{arq}'")
        cap += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t * 1000)}", f"END={int((t + d) * 1000)}",
                f"title={titulo_capitulo(c)}", ""]
        t += d
    lista.write_text("\n".join(linhas) + "\n")
    meta.write_text("\n".join(cap) + "\n")
    saida = destino / f"{NOME}_{qualidade}.mp4"
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-i", str(meta),
           "-map", "0", "-map_metadata", "1", "-map_chapters", "1", "-c", "copy", "-movflags", "+faststart", str(saida)]
    subprocess.run(cmd, check=True)
    print(f"[{qualidade}] {saida} — {t / 60:.1f} min, {saida.stat().st_size / 1e6:.0f} MB")
    return saida


def main():
    ap = argparse.ArgumentParser(description="Monta o filme completo a partir das cenas.")
    ap.add_argument("--qualidades", default="baixa,media,alta")
    a = ap.parse_args()
    ok = [montar(q.strip()) for q in a.qualidades.split(",")]
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
