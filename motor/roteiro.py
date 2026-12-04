"""Leitor do roteiro: transforma os arquivos .md em cenas e "batidas" (beats)."""
import re
import unicodedata
from dataclasses import dataclass, field
from .config import ROTEIRO_DIR

NOMES = {
    "DANICRAFT2000": "dani", "DANI CRIANÇA": "dani_crianca", "SAMU_GAMER": "samu",
    "RAFA_PRO_REI": "rafa", "LCJUNIOR2": "lc", "LÉO": "leo", "CHALÃO": "chalao",
    "PAI": "pai", "MÃE": "mae", "PREFEITO FAKE": "prefeito", "XERIFE MAL": "xerife",
    "SAULO": "saulo", "SAULE": "saule", "AMONGO": "amongo", "DONA IGUILDA": "iguilda",
    "AGENTE SECRETO": "agente", "SEGURANÇA": "seguranca", "JORNALISTA": "jornalista",
    "CINEGRAFISTA": "cinegrafista", "LOCUTOR": "locutor", "FIGURA MISTERIOSA": "misteriosa",
    "MORADOR": "morador1", "MORADORA": "morador2", "SISTEMA": "sistema",
    "TODOS": "todos", "SAMU, RAFA E DANI": "trio",
}

EMOCOES = {"normal", "feliz", "triste", "bravo", "furioso", "assustado", "surpreso", "malvado",
           "cansado", "curioso", "chorando", "sonolento", "envergonhado", "determinado",
           "emocionado", "irônico"}
SINONIMOS_EMOCAO = {"assustada": "assustado", "furiosa": "furioso", "brava": "bravo",
                    "cansada": "cansado", "emocionada": "emocionado", "ironico": "irônico",
                    "preocupado": "assustado", "pensativo": "curioso", "curiosa": "curioso",
                    "surpresa": "surpreso", "envergonhada": "envergonhado", "determinada": "determinado",
                    "sonolenta": "sonolento"}


def sem_acento(s):
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


@dataclass
class Fala:
    quem: str            # id do personagem
    nome: str            # nome como escrito
    texto: str
    emocao: str = "normal"
    fora: bool = False   # fora de cena
    narrando: bool = False
    sussurro: bool = False
    voz_forma: str = ""  # "lobisomem", "robo"
    linha: int = 0


@dataclass
class Direcao:
    chave: str
    valor: str
    linha: int = 0


@dataclass
class Batida:
    itens: list          # lista de Direcao (simultâneas) ou [Fala]
    linha: int = 0


@dataclass
class Cena:
    numero: str
    titulo: str
    duracao_alvo: float = 0.0
    batidas: list = field(default_factory=list)


RE_CENA = re.compile(r"^##\s+(CENA\s+(\d+)|CRÉDITOS FINAIS|CENA PÓS-CRÉDITOS)\s*(?:—\s*(.*))?$")
RE_FALA = re.compile(r"^([A-ZÁÉÍÓÚÃÕÇÂÊÔ0-9_ ,]+?)\s*(?:\(([^)]*)\))?:\s*(.+)$")
RE_DUR = re.compile(r"Duração alvo:\s*(\d+):(\d+)")


def _parse_fala(m, n):
    nome = m.group(1).strip()
    quem = NOMES.get(nome)
    if quem is None:
        return None
    f = Fala(quem=quem, nome=nome, texto=m.group(3).strip(), linha=n)
    if m.group(2):
        for tok in [t.strip().lower() for t in m.group(2).split(",")]:
            tok = SINONIMOS_EMOCAO.get(tok, tok)
            if tok == "fora de cena":
                f.fora = True
            elif tok == "narrando":
                f.narrando = True
            elif tok == "sussurro":
                f.sussurro = True
            elif tok in ("lobisomem", "voz de lobisomem"):
                f.voz_forma = "lobisomem"
            elif tok in ("robô", "robo"):
                f.voz_forma = "robo"
            elif tok in EMOCOES:
                f.emocao = tok
    return f


def _parse_direcoes(texto, n):
    itens = []
    for parte in texto.split("|"):
        parte = parte.strip()
        if not parte:
            continue
        if ":" in parte:
            k, v = parte.split(":", 1)
        else:
            k, v = parte, ""
        k = sem_acento(k.strip().lower())
        itens.append(Direcao(chave=k, valor=v.strip(), linha=n))
    return itens


def ler_roteiro(arquivos=None):
    """Lê ato1..ato3 e devolve a lista de cenas na ordem."""
    arquivos = arquivos or sorted(ROTEIRO_DIR.glob("ato*.md"))
    cenas = []
    atual = None
    for arq in arquivos:
        for n, linha in enumerate(arq.read_text(encoding="utf-8").splitlines(), 1):
            s = linha.strip()
            if not s:
                continue
            m = RE_CENA.match(s)
            if m:
                if m.group(2):
                    numero = m.group(2)
                elif "PÓS" in m.group(1):
                    numero = "pos"
                else:
                    numero = "creditos"
                atual = Cena(numero=numero, titulo=(m.group(3) or m.group(1)).strip())
                cenas.append(atual)
                continue
            if atual is None:
                continue
            md = RE_DUR.search(s)
            if md:
                atual.duracao_alvo = int(md.group(1)) * 60 + int(md.group(2))
                continue
            if s.startswith(">"):
                itens = _parse_direcoes(s[1:], n)
                if itens:
                    atual.batidas.append(Batida(itens=itens, linha=n))
                continue
            if s.startswith("*") or s.startswith("#") or s.startswith("-") or s.startswith("|"):
                continue
            mf = RE_FALA.match(s)
            if mf:
                f = _parse_fala(mf, n)
                if f:
                    atual.batidas.append(Batida(itens=[f], linha=n))
    return cenas


def achar_cena(cenas, numero):
    alvo = str(numero).lstrip("0") or "0"
    for c in cenas:
        if c.numero.lstrip("0") == alvo or c.numero == str(numero):
            return c
    raise KeyError(f"Cena {numero} não encontrada")
