"""Junta as cenas renderizadas no filme completo, uma versão por qualidade, com capítulos.

Uso:
    python3 -m motor.montar                       # baixa, média e alta
    python3 -m motor.montar --qualidades baixa
    python3 -m motor.montar --partes              # versões divididas em partes, em saida/filme/partes/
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


# Divisão em partes menores (para enviar arquivos com limite de tamanho): cena inicial de cada parte.
PARTES = {
    "baixa": ["01", "15", "24"],                       # uma parte por ato
    "media": ["01", "15", "24"],
    "alta": ["01", "08", "15", "20", "24", "28"],      # cada ato em duas partes
}


def _juntar(cenas, pasta, saida, titulo):
    lista = saida.with_suffix(".lista.txt")
    meta = saida.with_suffix(".capitulos.txt")
    linhas, cap, t = [], [";FFMETADATA1", f"title={titulo}", "artist=DANICRAFT2000 Studios", ""], 0.0
    for c in cenas:
        arq = pasta / f"cena_{c.numero}.mp4"
        d = duracao(arq)
        linhas.append(f"file '{arq}'")
        cap += ["[CHAPTER]", "TIMEBASE=1/1000", f"START={int(t * 1000)}", f"END={int((t + d) * 1000)}",
                f"title={titulo_capitulo(c)}", ""]
        t += d
    lista.write_text("\n".join(linhas) + "\n")
    meta.write_text("\n".join(cap) + "\n")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista), "-i", str(meta),
           "-map", "0", "-map_metadata", "1", "-map_chapters", "1", "-c", "copy", "-movflags", "+faststart", str(saida)]
    subprocess.run(cmd, check=True)
    lista.unlink()
    meta.unlink()
    print(f"{saida.name} — {t / 60:.1f} min, {saida.stat().st_size / 1e6:.0f} MB")
    return saida


def montar(qualidade, partes=False):
    pasta = RAIZ / "saida" / "cenas" / qualidade
    cenas = ler_roteiro()
    faltam = [c.numero for c in cenas if not (pasta / f"cena_{c.numero}.mp4").exists()]
    if faltam:
        print(f"[{qualidade}] faltam cenas: {', '.join(faltam)}")
        return None
    destino = RAIZ / "saida" / "filme"
    if not partes:
        destino.mkdir(parents=True, exist_ok=True)
        return _juntar(cenas, pasta, destino / f"{NOME}_{qualidade}.mp4", TITULO)
    destino = destino / "partes"
    destino.mkdir(parents=True, exist_ok=True)
    numeros = [c.numero for c in cenas]
    cortes = [numeros.index(n) for n in PARTES[qualidade]] + [len(cenas)]
    n = len(cortes) - 1
    saidas = []
    for i in range(n):
        saida = destino / f"{NOME}_{qualidade}_parte{i + 1}de{n}.mp4"
        saidas.append(_juntar(cenas[cortes[i]:cortes[i + 1]], pasta, saida, f"{TITULO} (parte {i + 1} de {n})"))
    return saidas


def main():
    ap = argparse.ArgumentParser(description="Monta o filme completo a partir das cenas.")
    ap.add_argument("--qualidades", default="baixa,media,alta")
    ap.add_argument("--partes", action="store_true", help="divide cada versão em partes menores (por ato)")
    a = ap.parse_args()
    ok = [montar(q.strip(), a.partes) for q in a.qualidades.split(",")]
    sys.exit(0 if all(ok) else 1)


if __name__ == "__main__":
    main()
