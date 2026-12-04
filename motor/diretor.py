"""O diretor: transforma uma cena do roteiro numa linha do tempo e decide, para
cada instante, onde está cada personagem, que pose ele faz, para onde a câmera
olha e quais efeitos aparecem."""
import math
import hashlib
import random
from dataclasses import dataclass, field
import numpy as np
from .config import FPS, W, H, CHAO
from .roteiro import Fala, Direcao, NOMES, sem_acento
from .vozes import sintetizar, envelope, COROS
from .efeitos import EFEITOS, ENCERRA, POS_PADRAO
from .personagens import Pose, altura_cabeca

VEL_ANDA = 480.0       # px/s
CENARIOS_EM_MOVIMENTO = {"montagem_corrida", "estrada", "rodovia_bandeirantes", "velho_oeste", "montanhas_oeste"}
VEL_CORRE = 1150.0
INTERVALO = 0.5       # silêncio entre falas
OBJETOS = {"plateia", "mesa_jantar", "carro", "caixa_metalica"}
VOZES = {"sistema"}                       # só voz, nunca aparece
NO_CARRO = {"motorista": 70, "passageiro": -75}   # posição dentro do carro
SEM_ROSTO = OBJETOS


def _h(s):
    return int(hashlib.md5(s.encode()).hexdigest()[:6], 16)


def _ease(u):
    u = max(0.0, min(1.0, u))
    return u * u * (3 - 2 * u)


class Trilha:
    """Valores que mudam em degraus ao longo do tempo."""

    def __init__(self, inicial=None):
        self.pts = []
        self.inicial = inicial

    def poe(self, t, v):
        self.pts.append((t, v))
        self.pts.sort(key=lambda a: a[0])

    def em(self, t, padrao=None):
        v = self.inicial if padrao is None else padrao
        for tt, vv in self.pts:
            if tt <= t:
                v = vv
            else:
                break
        return v

    def desde(self, t):
        """Instante da última mudança até t."""
        r = None
        for tt, _ in self.pts:
            if tt <= t:
                r = tt
        return r


@dataclass
class Ator:
    pid: str
    vis: list = field(default_factory=list)        # [t0, t1]
    mov: list = field(default_factory=list)        # (t0, t1, x0, x1, tipo)
    emocao: Trilha = field(default_factory=lambda: Trilha("normal"))
    forma: Trilha = field(default_factory=lambda: Trilha("normal"))
    prop: Trilha = field(default_factory=lambda: Trilha(""))
    estrela: Trilha = field(default_factory=lambda: Trilha(False))
    estado: Trilha = field(default_factory=lambda: Trilha(""))
    acoes: list = field(default_factory=list)      # (t0, dur, nome)
    ordem: int = 0

    def visivel(self, t):
        return any(a <= t < b for a, b in self.vis)

    def x(self, t):
        """(x, andando 0..1, correndo?, direção)"""
        x, anda, corre, dirc = W / 2, 0.0, False, 0
        for t0, t1, x0, x1, tipo in self.mov:
            if t0 > t:
                break
            if t < t1 and t1 > t0:
                u = (t - t0) / (t1 - t0)
                return x0 + (x1 - x0) * u, 1.0, tipo == "corre", (1 if x1 > x0 else -1)
            x = x1
        return x, anda, corre, dirc

    def x_final(self):
        return self.mov[-1][3] if self.mov else W / 2


@dataclass
class FalaTL:
    t0: float
    t1: float
    quem: str
    membros: list
    env: np.ndarray
    emocao: str
    indice: int


@dataclass
class Plano:
    numero: str
    titulo: str
    dur: float = 0.0
    atores: dict = field(default_factory=dict)
    falas: list = field(default_factory=list)
    falas_audio: list = field(default_factory=list)
    cenarios: list = field(default_factory=list)   # (t, nome, est)
    planos: list = field(default_factory=list)     # (t, tipo, alvos, suave, extra)
    tremores: list = field(default_factory=list)   # (t, amp, dur)
    efeitos: list = field(default_factory=list)    # dicts
    letreiros: list = field(default_factory=list)  # (t0, t1, texto)
    transicoes: list = field(default_factory=list) # (t, tipo)
    memorias: list = field(default_factory=list)   # [t0, t1] trechos de flashback
    sons: list = field(default_factory=list)       # (t, nome)
    musicas: list = field(default_factory=list)    # [t0, t1, nome]
    avisos: list = field(default_factory=list)
    continua_de: bool = False      # começa onde a cena anterior parou (sem escurecer)
    continua: bool = False         # a próxima cena continua desta (sem escurecer no fim)
    final: object = None           # estado final, para a próxima cena


# ---------------------------------------------------------------- ações
# nome: duração. As poses são aplicadas em `aplicar_acao`.
ACOES = {
    "abraca": 1.6, "agacha": 1.0, "ajoelha": 1.5, "alavanca": 1.0, "algema": 1.2, "aperta_botao": 0.7, "ataca": 0.7,
    "bate_pe": 1.0, "bebe": 1.6, "cai": 0.7, "coloca_estrela": 1.2, "coloca_pedra": 1.2, "come": 1.6,
    "comemora": 1.6, "comemoram": 1.6, "corre": 1.2, "correm": 1.2, "desmaia": 0.9, "desvia": 0.6, "dorme": 0.8,
    "empurra": 1.0, "entrega": 1.2, "entrega_cachecol": 1.4, "escorrega": 1.2, "foge": 0.0, "gira": 1.0,
    "guarda_garrafa": 0.8, "joga": 0.8, "levanta": 0.7, "levanta_pulso": 1.2, "mostra_chave": 1.6,
    "mostra_estrela": 1.6, "mostra_garrafa": 1.6, "pega_esmeralda": 1.0, "pega_estrela": 1.0, "pega_garrafa": 1.0,
    "pega_pedra": 1.0, "pega_relogio": 1.0, "pega_saco": 1.0, "pensa": 1.4, "pisca": 0.6, "pula": 0.8,
    "radio": 1.6, "rasteja": 1.6, "reverencia": 1.4, "salta": 1.0, "senta": 0.7, "super_golpe": 1.1,
    "treme": 1.4, "voa": 1.6,
}
PROP_DE = {"pega_esmeralda": "esmeralda", "pega_estrela": "estrela", "pega_garrafa": "garrafa", "pega_pedra": "pedra",
           "pega_saco": "saco", "mostra_chave": "chave", "mostra_estrela": "estrela", "mostra_garrafa": "garrafa",
           "radio": "radio", "bebe": "garrafa"}
PROP_SOME = {"entrega", "entrega_cachecol", "coloca_pedra", "joga", "guarda_garrafa", "coloca_estrela"}
ESTADO_DE = {"senta": "sentado", "cai": "caido", "desmaia": "caido", "dorme": "dormindo", "levanta": ""}


def aplicar_acao(p, nome, u, tl, d):
    """Modifica a pose `p` durante a ação (u = 0..1)."""
    s = math.sin(math.pi * u)
    if nome == "alavanca":
        ang = 160 if u < 0.35 else 160 - 110 * _ease((u - 0.35) / 0.3)
        p.braco_d = ang
        p.braco_e = 20
    elif nome in ("pula", "salta"):
        alt = 190 if nome == "pula" else 320
        p.corpo_y -= alt * s
        p.agachado = max(p.agachado, 0.4 * (1 - s) if u < 0.15 or u > 0.85 else 0)
        p.braco_e = p.braco_d = 40 + 110 * s
    elif nome in ("comemora", "comemoram"):
        p.braco_e = 150 + 25 * math.sin(tl * 14)
        p.braco_d = 150 + 25 * math.sin(tl * 14 + 1.5)
        p.corpo_y -= abs(math.sin(tl * 7)) * 40
        p.emocao = "feliz"
    elif nome == "bate_pe":
        p.corpo_y -= abs(math.sin(tl * 12)) * 25
        p.tremor = 0.6
        p.braco_e = p.braco_d = 40
        p.emocao = "furioso"
    elif nome == "treme":
        p.tremor = 1.0
        p.braco_e = p.braco_d = 30
    elif nome in ("abraca", "empurra"):
        p.braco_e = p.braco_d = 95 + 10 * math.sin(tl * 4)
    elif nome in ("agacha", "ajoelha", "rasteja"):
        p.agachado = 0.7 * s if nome == "agacha" else 0.6 * min(1, u * 4) * (1 if u < 0.85 else (1 - u) / 0.15)
    elif nome in ("algema", "aperta_botao", "entrega", "entrega_cachecol", "coloca_pedra", "coloca_estrela"):
        p.braco_d = 30 + 70 * s
    elif nome == "ataca":
        p.braco_d = 170 - 140 * _ease(u * 2)
        p.braco_e = 40
    elif nome == "super_golpe":
        p.braco_d = 175 if u < 0.5 else 175 - 150 * _ease((u - 0.5) * 4)
        p.braco_e = 60
        p.brilho = max(p.brilho, s)
    elif nome in ("bebe", "come"):
        p.braco_d = 150 - 15 * math.sin(tl * 6)
        p.boca = 0.3 + 0.3 * abs(math.sin(tl * 8))
    elif nome in ("cai", "desmaia"):
        p.rot = 90 * _ease(u)
        if nome == "desmaia":
            p.piscar = 1.0
    elif nome == "desvia":
        p.rot = -18 * s
    elif nome == "escorrega":
        p.rot = 25 * math.sin(tl * 9) * (1 - u) + (60 * _ease((u - 0.6) / 0.4) if u > 0.6 else 0)
        p.braco_e = p.braco_d = 120
    elif nome == "gira":
        p.sx = math.cos(u * 4 * math.pi)
        if abs(p.sx) < 0.05:
            p.sx = 0.05
    elif nome in ("joga", "guarda_garrafa"):
        p.braco_d = 160 * s
    elif nome == "levanta_pulso":
        p.braco_d = 125 * min(1, u * 3)
    elif nome.startswith("mostra_") or nome == "radio":
        p.braco_d = 140 * min(1, u * 3) if nome != "radio" else 165
    elif nome.startswith("pega_"):
        p.braco_d = 90 * s + 10
        p.agachado = 0.25 * s
    elif nome == "pensa":
        p.braco_d = 150
        p.emocao = "curioso"
    elif nome == "pisca":
        p.piscar = 1.0 if 0.2 < u < 0.6 else p.piscar
    elif nome == "reverencia":
        p.sy = 1 - 0.12 * s
        p.agachado = 0.3 * s
        p.braco_e = p.braco_d = 30
    elif nome == "voa":
        p.corpo_y -= 520 * s
        p.braco_e = p.braco_d = 170
    elif nome in ("corre", "correm"):
        p.andando = 1.0
        p.passo = tl * 14
        p.braco_e = 40 + 30 * math.sin(tl * 14)
        p.braco_d = 40 - 30 * math.sin(tl * 14)
    elif nome == "senta":
        p.agachado = 0.6 * _ease(u)
    elif nome == "levanta":
        p.agachado = 0.6 * (1 - _ease(u))
    elif nome == "dorme":
        p.piscar = _ease(u)


# braços por emoção (enquanto fala e logo depois)
BRACOS = {"normal": (10, 10), "feliz": (18, 18), "bravo": (38, 38), "furioso": (45, 45), "assustado": (145, 145),
          "surpreso": (115, 115), "malvado": (55, 55), "triste": (4, 4), "chorando": (4, 4), "determinado": (10, 125),
          "curioso": (10, 150), "envergonhado": (24, 24), "cansado": (3, 3), "sonolento": (3, 3),
          "emocionado": (85, 85), "irônico": (10, 40)}


# ---------------------------------------------------------------- o diretor
class Diretor:
    def __init__(self, cena, cont=None):
        self.cena = cena
        self.p = Plano(cena.numero, cena.titulo)
        self.t = 0.0
        self.presentes = []
        self.manual = 0
        self.k = 0
        self.ultimo = None
        self.mesmo = 0
        self.musica_aberta = None
        self.flashback = None
        self.ordem = 0
        self.indice_fala = 0
        self.est = {}
        self._cenario("preto")
        if cont is not None:
            self._continuar(cont)

    def _continuar(self, c):
        """Começa a cena exatamente onde a anterior terminou."""
        self.p.continua_de = True
        self._cenario(c["cenario"])
        self.est.update({k: -100.0 for k in c["est"]})
        for pid, x, forma, emocao, prop, estrela, estado in c["atores"]:
            self._aparece(pid, 0.0, x)
            a = self.ator(pid)
            a.forma.poe(0.0, forma)
            a.emocao.poe(0.0, emocao)
            a.prop.poe(0.0, prop)
            a.estrela.poe(0.0, estrela)
            a.estado.poe(0.0, estado)
        if c["musica"]:
            self.musica_aberta = [0.0, None, c["musica"]]
            self.p.musicas.append(self.musica_aberta)
        for e in c["efeitos"]:
            self.p.efeitos.append(dict(e, t0=-e["dur"], fim=None))
        self.manual = 0

    def _final(self):
        t = self.t
        atores = []
        for pid in self.presentes:
            a = self.ator(pid)
            if not a.visivel(t - 0.01):
                continue
            atores.append((pid, a.x(t)[0], a.forma.em(t), a.emocao.em(t), a.prop.em(t), a.estrela.em(t), a.estado.em(t)))
        efs = [dict(nome=e["nome"], persiste=True, x=e["x"], y=e["y"], camada=e["camada"], dur=e["dur"])
               for e in self.p.efeitos if e["persiste"] and e["fim"] is None]
        return dict(cenario=self.p.cenarios[-1][1], est=dict(self.est), atores=atores,
                    musica=self.musica_aberta[2] if self.musica_aberta else None, efeitos=efs)

    # -- auxiliares
    def ator(self, pid):
        if pid not in self.p.atores:
            self.p.atores[pid] = Ator(pid)
        return self.p.atores[pid]

    def _aparece(self, pid, t, x):
        a = self.ator(pid)
        if not a.vis or a.vis[-1][1] < 1e8:
            a.vis.append([t, 1e9])
        a.mov.append((t, t, x, x, "parado"))
        if pid not in self.presentes:
            self.presentes.append(pid)
            self.ordem += 1
            a.ordem = self.ordem

    def _some(self, pid, t):
        a = self.ator(pid)
        if a.vis and a.vis[-1][1] > 1e8:
            a.vis[-1][1] = t
        if pid in self.presentes:
            self.presentes.remove(pid)

    def _pid(self, nome):
        nome = nome.strip()
        if nome.upper() in NOMES:
            return NOMES[nome.upper()]
        return sem_acento(nome.lower())

    def _pos(self, s, padrao=0.5):
        try:
            return float(s) * W
        except (TypeError, ValueError):
            return padrao * W

    def _plano(self, tipo, alvos=(), suave=0.0, extra=None, t=None):
        self.p.planos.append((self.t if t is None else t, tipo, tuple(alvos), suave, extra or {}))
        self.p.planos.sort(key=lambda pl: pl[0])

    def _cenario(self, nome):
        for pid in list(self.presentes):
            self._some(pid, self.t)
        self.est = {}
        self.p.cenarios.append((self.t, nome, self.est))
        for a in self.p.atores.values():          # ninguém continua "dentro do carro" no cenário novo
            if a.forma.em(self.t) in NO_CARRO:
                a.forma.poe(self.t, "normal")
        for e in self.p.efeitos:
            if e["fim"] is None and e["persiste"]:
                e["fim"] = self.t
        self._plano("geral")
        self.manual = 1
        self.k = 0
        self.ultimo = None

    def atores_em_cena(self):
        return [p for p in self.presentes if p not in OBJETOS]

    # -- execução
    def dirigir(self):
        for b in self.cena.batidas:
            primeiro = b.itens[0]
            if isinstance(primeiro, Fala):
                self.fala(primeiro)
                continue
            dur = 0.0
            for d in b.itens:
                try:
                    dur = max(dur, self.direcao(d) or 0.0)
                except Exception as ex:  # noqa: BLE001 - uma direção ruim não pode parar o filme
                    self.p.avisos.append(f"linha {d.linha}: {d.chave}: {d.valor} -> {ex}")
            self.t += dur
        self.t += 0.6
        p = self.p
        p.final = self._final()
        p.dur = self.t
        if self.musica_aberta:
            self.musica_aberta[1] = self.t
        for e in p.efeitos:
            if e["fim"] is None:
                e["fim"] = self.t
        for a in p.atores.values():
            for v in a.vis:
                v[1] = min(v[1], self.t + 1)
        if self.flashback is not None:
            p.memorias.append([self.flashback, self.t])
        return p

    def fala(self, f):
        self.t = max(self.t, 0.7)
        audio, d = sintetizar(f.quem, f.texto, f.emocao, f)
        env = envelope(audio)
        if f.quem == "todos":
            membros = self.atores_em_cena()
        elif f.quem in COROS:
            membros = [m for m in COROS[f.quem] if m in self.presentes]
        else:
            membros = [f.quem] if f.quem in self.presentes else []
        if f.fora:
            membros = []
        if not membros and not f.fora and not f.narrando and f.quem not in COROS and f.quem not in VOZES \
                and self.atores_em_cena():
            self.p.avisos.append(f"linha {f.linha}: {f.nome} fala sem estar em cena")
        for m in membros:
            if f.emocao:
                self.ator(m).emocao.poe(self.t, f.emocao)
        self.p.falas.append(FalaTL(self.t, self.t + d, f.quem, membros, env, f.emocao, self.indice_fala))
        self.p.falas_audio.append((self.t, audio))
        self.indice_fala += 1
        self._camera_auto(membros)
        if membros:
            self.ultimo = membros[0]
        pausa = INTERVALO + (0.25 if f.texto.rstrip().endswith(("...", "?", "!")) else 0.0)
        if f.texto.rstrip().endswith("..."):
            pausa = 0.12        # fala interrompida ou continuada
        self.t += d + pausa

    def _camera_auto(self, membros):
        if self.manual > 0:
            self.manual -= 1
            return
        atores = self.atores_em_cena()
        if not membros or not atores:
            return
        s = membros[0]
        if s == self.ultimo:
            self.mesmo += 1
            if self.mesmo % 2 == 1:
                return
            self._plano("medio" if self.k % 2 else "close", [s])
            self.k += 1
            return
        self.mesmo = 0
        k = self.k
        self.k += 1
        if len(membros) > 1:
            self._plano("geral")
        elif len(atores) == 1:
            self._plano(["medio", "close"][k % 2], [s])
        else:
            outro = self.ultimo if (self.ultimo in atores and self.ultimo != s) else None
            if outro is None:
                xs = self.ator(s).x_final()
                outros = sorted((abs(self.ator(o).x_final() - xs), o) for o in atores if o != s)
                outro = outros[0][1]
            tipo = ["close", "dupla", "close", "geral", "dupla", "close", "medio"][k % 7]
            self._plano(tipo, [s, outro] if tipo == "dupla" else [s])

    def _movimento_auto(self):
        if self.manual <= 0:
            self._plano("geral")

    def direcao(self, d):
        ch, v = d.chave, d.valor.strip()
        partes = v.split()
        t = self.t
        if ch == "cenario":
            self._cenario(v)
            return 0.0
        if ch == "em cena":
            for item in v.split(","):
                ps = item.split()
                if not ps:
                    continue
                pid = self._pid(ps[0])
                self._aparece(pid, t, self._pos(ps[1] if len(ps) > 1 else None))
            return 0.0
        if ch in ("entra", "sai", "anda", "corre"):
            pid = self._pid(partes[0])
            a = self.ator(pid)
            vel = VEL_CORRE if ch == "corre" else VEL_ANDA
            if ch == "entra":
                lado = partes[1] if len(partes) > 1 else "esquerda"
                x1 = self._pos(partes[2] if len(partes) > 2 else None)
                x0 = min(-0.14 * W, x1 - 0.25 * W) if lado.startswith("esq") else max(1.14 * W, x1 + 0.25 * W)
                self._aparece(pid, t, x0)
            elif ch == "sai":
                lado = partes[1] if len(partes) > 1 else "direita"
                x0 = a.x_final()
                x1 = min(-0.3 * W, x0 - 0.3 * W) if lado.startswith("esq") else max(1.3 * W, x0 + 0.3 * W)
            else:
                if pid not in self.presentes:
                    self._aparece(pid, t, -0.14 * W)
                x0 = a.x_final()
                x1 = self._pos(partes[1] if len(partes) > 1 else None)
            dur = min(4.0, max(0.5, abs(x1 - x0) / vel))
            a.mov.append((t, t + dur, x0, x1, "corre" if ch == "corre" else "anda"))
            if ch == "sai":
                self._some(pid, t + dur)
            self._movimento_auto()
            return dur * (0.85 if ch == "sai" else 1.0)
        if ch == "expressao":
            pid = self._pid(partes[0])
            em = partes[1] if len(partes) > 1 else "normal"
            from .roteiro import SINONIMOS_EMOCAO
            self.ator(pid).emocao.poe(t, SINONIMOS_EMOCAO.get(em, em))
            return 0.0
        if ch == "acao":
            pid = self._pid(partes[0])
            nome = partes[1] if len(partes) > 1 else "comemora"
            alvos = self.atores_em_cena() if pid in ("todos", "trio") else [pid]
            if pid == "trio":
                alvos = [m for m in COROS["trio"] if m in self.presentes]
            dur = ACOES.get(nome, 1.0)
            if nome not in ACOES:
                self.p.avisos.append(f"linha {d.linha}: ação desconhecida '{nome}'")
            for a_id in alvos:
                self._acao(a_id, nome, t, dur)
            return dur
        if ch == "forma":
            pid = self._pid(partes[0])
            f = partes[1] if len(partes) > 1 else "normal"
            a = self.ator(pid)
            if f == "com_estrela":
                a.estrela.poe(t, True)
            else:
                a.forma.poe(t, f)
                if f in NO_CARRO and pid not in self.presentes and "carro" in self.p.atores:
                    self._aparece(pid, t, self.ator("carro").x_final() + NO_CARRO[f])
            return 0.0
        if ch == "camera":
            return self._camera(partes)
        if ch == "efeito":
            return self._efeito(partes, d)
        if ch == "som":
            self.p.sons.append((t, partes[0]))
            return 0.0
        if ch == "musica":
            if self.musica_aberta:
                self.musica_aberta[1] = t + 1.0
                self.musica_aberta = None
            if partes[0] not in ("parar", "silencio"):
                self.musica_aberta = [t, None, partes[0]]
                self.p.musicas.append(self.musica_aberta)
            return 0.0
        if ch == "letreiro":
            self.p.letreiros.append((t, t + 4.0, v))
            return 1.2
        if ch == "transicao":
            tipo = partes[0]
            self.p.transicoes.append((t, tipo))
            if tipo == "flashback":
                if self.flashback is None:
                    self.flashback = t + 0.6
                else:
                    self.p.memorias.append([self.flashback, t])
                    self.flashback = None
            elif self.flashback is not None and tipo in ("fade", "escuro", "branco", "iris"):
                # uma transição comum depois de um flashback encerra a lembrança
                pass
            return 0.0 if tipo == "corte" else 0.6
        if ch == "luta":
            return self._luta(partes)
        if ch == "perseguicao":
            return self._perseguicao(partes)
        if ch == "danca":
            return self._danca(partes)
        if ch == "pausa":
            try:
                return float(partes[0])
            except ValueError:
                return 1.0
        self.p.avisos.append(f"linha {d.linha}: direção desconhecida '{ch}'")
        return 0.0

    # -- coreografias: uma linha do roteiro vira uma sequência inteira
    def _segundos(self, partes, padrao):
        return next((float(x) for x in partes if _num(x)), padrao)

    def _luta(self, partes):
        """luta: a b segundos — golpes, esquivas e impactos alternados."""
        a, b = self._pid(partes[0]), self._pid(partes[1])
        dur = self._segundos(partes[2:], 8.0)
        rnd = random.Random(int(self.t * 997) + len(a) * 31 + len(b))
        for pid in (a, b):
            if pid not in self.presentes:
                self._aparece(pid, self.t, W * (0.35 if pid == a else 0.65))
        pos = {a: self.ator(a).x_final(), b: self.ator(b).x_final()}
        gigante = any(self.ator(q).forma.em(self.t).startswith(("lobisomem", "robo")) for q in (a, b))
        dist = 440 if gigante else 280
        if abs(pos[a] - pos[b]) < dist - 20:
            novo = pos[a] + (dist if pos[b] >= pos[a] else -dist)
            self.ator(b).mov.append((self.t, self.t + 0.4, pos[b], novo, "anda"))
            pos[b] = novo
        self._plano("dupla", [a, b], 0.3, t=self.t)
        t, fim, k = self.t, self.t + dur - 0.8, 0
        while t < fim:
            atk, dfn = (a, b) if (k % 2 == 0) != (rnd.random() < 0.25) else (b, a)
            golpe = rnd.choice(["ataca", "ataca", "ataca", "super_golpe", "salta"])
            dg = {"ataca": 0.7, "super_golpe": 1.1, "salta": 1.0}[golpe]
            lado = 1 if pos[dfn] > pos[atk] else -1
            self.ator(atk).acoes.append((t, dg, golpe))
            novo = min(max(pos[atk] + lado * 70, 0.12 * W), 0.88 * W)
            self.ator(atk).mov.append((t, t + 0.25, pos[atk], novo, "anda"))
            pos[atk] = novo
            th = t + dg * 0.55
            if rnd.random() < 0.45:
                self.ator(dfn).acoes.append((th - 0.15, 0.6, "desvia"))
                self.p.sons.append((th - 0.15, "whoosh"))
            else:
                y = CHAO - 0.6 * altura_cabeca(dfn, self.ator(dfn).forma.em(t))
                self.p.efeitos.append(dict(nome="impacto", t0=th, fim=th + 0.6, persiste=False, x=pos[dfn], y=y,
                                           camada="frente", dur=0.6))
                self.p.sons.append((th, "impacto_forte" if golpe == "super_golpe" else "impacto"))
                self.p.tremores.append((th, 0.7 if golpe == "super_golpe" else 0.35, 0.5))
                novo = min(max(pos[dfn] + lado * 110, 0.1 * W), 0.9 * W)
                self.ator(dfn).mov.append((th, th + 0.3, pos[dfn], novo, "anda"))
                pos[dfn] = novo
                self.ator(dfn).acoes.append((th, 0.5, "treme"))
            if golpe == "super_golpe":
                self.p.efeitos.append(dict(nome="linhas_velocidade", t0=t, fim=t + 1.0, persiste=False, x=W / 2, y=H / 2,
                                           camada="tela", dur=1.0))
                self._plano("anime", [atk], 0.25, t=t)
                self._plano("dupla", [a, b], 0.4, t=t + dg + 0.05)
            t += dg + 0.15 + rnd.random() * 0.35
            k += 1
        self.manual = 1
        return dur

    def _perseguicao(self, partes):
        """perseguição: quem_corre_atras fugitivo segundos — correm de um lado para o outro."""
        a, b = self._pid(partes[0]), self._pid(partes[1])
        dur = self._segundos(partes[2:], 8.0)
        for pid in (b, a):
            if pid not in self.presentes:
                self._aparece(pid, self.t, W * (0.3 if pid == a else 0.5))
        t, fim = self.t, self.t + dur
        xb, xa = self.ator(b).x_final(), self.ator(a).x_final()
        alvo = 0.88 * W if xb < W / 2 else 0.12 * W
        self._plano("geral", t=t)
        while t < fim - 0.3:
            d = max(0.5, abs(alvo - xb) / VEL_CORRE)
            d = min(d, fim - t)
            self.ator(b).mov.append((t, t + d, xb, alvo, "corre"))
            lado = 1 if alvo > xb else -1
            alvo_a = alvo - lado * (420 if self.ator(a).forma.em(t).startswith(("lobisomem", "robo")) else 280)
            self.ator(a).mov.append((t + 0.25, t + 0.25 + d, xa, alvo_a, "corre"))
            self.p.sons.append((t, "passos_rapidos"))
            self.p.efeitos.append(dict(nome="fumaca", t0=t, fim=t + 0.8, persiste=False, x=xb, y=CHAO - 40,
                                       camada="fundo", dur=0.8))
            xb, xa = alvo, alvo_a
            alvo = 0.12 * W if alvo > W / 2 else 0.88 * W
            t += d + 0.35
        self.manual = 1
        return dur

    def _danca(self, partes):
        """dança: ids... segundos (ou 'todos') — braços para cima, giros e pulinhos."""
        dur = self._segundos(partes, 6.0)
        ids = [self._pid(x) for x in partes if not _num(x)]
        if not ids or ids == ["todos"]:
            ids = self.atores_em_cena()
        passos = ["comemora", "gira", "pula", "comemora", "abraca"]
        for i, pid in enumerate(ids):
            t = self.t + 0.12 * i
            k = i
            if self.ator(pid).estado.em(t) in ("caido", "sentado", "dormindo"):
                self._acao(pid, "levanta", t, ACOES["levanta"])
                t += ACOES["levanta"]
            while t < self.t + dur - 0.6:
                nome = passos[k % len(passos)]
                d = ACOES[nome]
                self.ator(pid).acoes.append((t, d, nome))
                t += d
                k += 1
        self._plano("geral")
        self.manual = 1
        return dur

    def _acao(self, pid, nome, t, dur):
        a = self.ator(pid)
        a.acoes.append((t, dur, nome))
        if nome in PROP_DE:
            a.prop.poe(t + dur * 0.4, PROP_DE[nome])
            if nome.startswith("mostra_") or nome == "radio":
                a.prop.poe(t + dur, "")
        if nome in PROP_SOME:
            a.prop.poe(t + dur * 0.6, "")
        if nome == "coloca_estrela":
            a.estrela.poe(t + dur * 0.6, True)
        if nome in ESTADO_DE:
            a.estado.poe(t + dur, ESTADO_DE[nome])
        if nome in ("corre", "correm") and self.p.cenarios[-1][1] in CENARIOS_EM_MOVIMENTO:
            a.estado.poe(t, "correndo")
        if nome == "alavanca":
            self.est["alavanca"] = t + 0.4
        if nome in ("pega_esmeralda", "pega_pedra"):
            alvo = "esmeralda" if nome == "pega_esmeralda" else "pedra_azul_chao"
            for e in self.p.efeitos:
                if e["nome"] == alvo and e["fim"] is None:
                    e["fim"] = t + dur * 0.4
                    e["fim_suave"] = False
        if nome == "foge":
            x0 = a.x_final()
            x1 = -0.3 * W if x0 > W / 2 else 1.3 * W
            d = abs(x1 - x0) / VEL_CORRE
            a.mov.append((t, t + d, x0, x1, "corre"))
            self._some(pid, t + d)

    def _camera(self, partes):
        tipo = partes[0]
        alvos = [self._pid(x) for x in partes[1:] if not _num(x)]
        num = next((float(x) for x in partes[1:] if _num(x)), None)
        if tipo == "tremor":
            amp = num or 1.0
            self.p.tremores.append((self.t, amp, 0.6 + 0.4 * amp))
            return 0.0
        if tipo == "auto":
            self.manual = 0
            return 0.0
        suave = 0.6
        if tipo == "revela":
            suave = 3.0
        elif tipo == "zoom_lento":
            suave = 6.0
        elif tipo == "avanca":
            suave = 1.5
        elif tipo in ("anime",):
            suave = 0.25
            if not alvos and self.ultimo:
                alvos = [self.ultimo]
            self.p.efeitos.append(dict(nome="linhas_velocidade", t0=self.t, fim=self.t + 1.2, persiste=False,
                                       x=W / 2, y=H / 2, camada="tela", dur=1.2))
        elif tipo in ("close", "dupla", "medio", "geral"):
            suave = 0.0 if tipo != "geral" else 0.6
        self._plano(tipo, alvos, suave, {"z": num} if num else None)
        self.manual = {"geral": 2, "revela": 1}.get(tipo, 3)
        return 0.0

    def _efeito(self, partes, d):
        nome = partes[0]
        arg = partes[1] if len(partes) > 1 else None
        if nome in ENCERRA:
            alvo = ENCERRA[nome]
            for e in self.p.efeitos:
                if e["nome"] == alvo and e["fim"] is None:
                    e["fim"] = self.t + 0.45
                    e["recolhe"] = self.t
        info = EFEITOS.get(nome)
        if info is None:
            self.p.avisos.append(f"linha {d.linha}: efeito desconhecido '{nome}'")
            return 0.5
        dur, persiste, camada, fn, estado = info
        vida = dur
        if isinstance(dur, tuple):         # (duração da batida, tempo na tela)
            dur, vida = dur
        if estado:
            self.est[estado] = self.t
        if fn is None:
            return dur
        px, py = POS_PADRAO.get(nome, (0.5, CHAO - 320 if camada != "tela" else H / 2))
        x = px * W
        y = py
        if arg is not None:
            if _num(arg):
                x = float(arg) * W
            else:
                pid = self._pid(arg)
                if pid in self.p.atores:
                    a = self.p.atores[pid]
                    x = a.x_final()
                    y = CHAO - altura_cabeca(pid, a.forma.em(self.t))
        self.p.efeitos.append(dict(nome=nome, t0=self.t, fim=None if persiste else self.t + max(vida, 0.6),
                                   persiste=persiste, x=x, y=y, camada=camada, dur=max(vida, 0.6)))
        return dur


def _num(s):
    try:
        float(s)
        return True
    except ValueError:
        return False


# ---------------------------------------------------------------- estado de cada quadro
@dataclass
class EstadoQuadro:
    cenario: str
    est: dict
    camera: tuple
    atores: list          # (pid, x, Pose)
    efeitos: list         # (dict, u, tl)
    letreiros: list       # (texto, alfa)
    escuro: float         # 0..1 transição para preto
    branco: float
    iris: float
    memoria: float


def _camera_alvo(plano, tipo, alvos, extra, t, prev):
    def cabeca(pid):
        a = plano.atores.get(pid)
        if a is None:
            return W / 2, CHAO - 380
        x = a.x(t)[0]
        if a.forma.em(t) in NO_CARRO:          # dentro do carro: enquadra a janela
            return x, CHAO - 300
        return x, CHAO - altura_cabeca(pid, a.forma.em(t))

    if tipo in ("close", "medio", "anime", "zoom_lento", "acompanha") and alvos:
        x, hy = cabeca(alvos[0])
        z = {"close": 1.9, "medio": 1.35, "anime": 2.3, "zoom_lento": 1.55, "acompanha": 1.25}[tipo]
        V = H / z
        topo = {"close": 0.38, "medio": 0.3, "anime": 0.42, "zoom_lento": 0.36, "acompanha": 0.3}[tipo]
        return x, hy + (0.5 - topo) * V, z
    if tipo == "dupla" and len(alvos) >= 2:
        xa, ha = cabeca(alvos[0])
        xb, hb = cabeca(alvos[1])
        span = abs(xa - xb) + 820
        z = max(1.0, min(1.6, W / span))
        V = H / z
        return (xa + xb) / 2, min(ha, hb) + (0.5 - 0.32) * V, z
    if tipo == "revela":
        return W / 2, 560, 0.55
    if tipo == "afasta":
        return W / 2, 560, 0.8
    if tipo == "avanca":
        return W / 2, 540, 1.2
    if tipo == "contra_plongee":
        if alvos and alvos[0] in plano.atores:
            x, hy = cabeca(alvos[0])
        else:
            x, hy = W / 2, CHAO - 380
            for a in plano.atores.values():
                if a.pid in OBJETOS or not a.visivel(t):
                    continue
                ax, ay = cabeca(a.pid)
                if ay < hy:
                    x, hy = ax, ay
        z = 1.25 if hy > 250 else 0.95
        return x, max(hy + 0.2 * H / z, 620 if z > 1 else 0), z
    if tipo == "zoom":
        z = (extra or {}).get("z") or 1.5
        cx, cy, _ = prev
        return cx, cy, z
    # plano geral: enquadra todo mundo que está no palco (abre se tiver muita gente ou alguém gigante)
    passos = 7
    soma = [0.0, 0.0, 0.0]
    for k in range(passos):                  # média de 0,7 s: sem saltos quando alguém entra
        cx, cy, z = _geral(plano, t - 0.12 * k, cabeca)
        soma[0] += cx
        soma[1] += cy
        soma[2] += z
    return soma[0] / passos, soma[1] / passos, soma[2] / passos


def _x_estavel(a, t):
    """Onde o ator vai ficar: o destino da caminhada atual (None se está saindo de cena)."""
    for t0, t1, x0, x1, tipo in a.mov:
        if t0 <= t < t1:
            return x1 if a.visivel(t1 + 0.05) else None
    return a.x(t)[0]


def _geral(plano, t, cabeca):
    topo = CHAO - 380
    xs = []
    for a in plano.atores.values():
        if a.pid in OBJETOS or not a.visivel(t):
            continue
        xe = _x_estavel(a, t)
        if xe is None:
            continue
        xs.append(xe)
        topo = min(topo, cabeca(a.pid)[1])
    z, cx = 1.0, W / 2
    if xs:
        lo, hi = min(xs) - 240, max(xs) + 240
        if hi - lo > W:
            z = W / (hi - lo)
            cx = (lo + hi) / 2
        elif lo < 0 or hi > W:
            cx = min(max(W / 2, hi - W / 2), lo + W / 2)
    if topo - 190 < 0:
        z = min(z, H / (CHAO + 70 - (topo - 290)))
    z = max(0.6, z)
    if z >= 0.999:
        return cx, H / 2, 1.0
    return cx, CHAO + 70 - H / (2 * z), z


def _limites(plano, t):
    """Até onde a câmera pode ir na horizontal (o cenário do banco é um set fechado até o estúdio ser revelado)."""
    cen = plano.cenarios[0]
    for c in plano.cenarios:
        if c[0] <= t:
            cen = c
    if cen[1] == "banco_central":
        rv = cen[2].get("revela")
        if rv is None or t < rv:
            return -90, 2010
    return -1000, 2920


def _limita(cx, cy, z, lim=(0, W)):
    if z >= 1.0:
        mx, my = W / (2 * z), H / (2 * z)
        cx = min(max(cx, lim[0] + mx), lim[1] - mx)
        cy = min(max(cy, my), H - my)
    return cx, cy, z


def camera_em(plano, t):
    planos = [pl for pl in plano.planos if pl[0] <= t]
    if not planos:
        return W / 2, H / 2, 1.0
    estado = (W / 2, H / 2, 1.0)
    lim = _limites(plano, t)
    for i, (t0, tipo, alvos, suave, extra) in enumerate(planos[-4:]):
        novo = _limita(*_camera_alvo(plano, tipo, alvos, extra, t, estado), lim)
        if suave > 0 and t - t0 < suave:
            u = _ease((t - t0) / suave)
            estado = tuple(a + (b - a) * u for a, b in zip(estado, novo))
        else:
            estado = novo
    cx, cy, z = estado
    # tremor
    for t0, amp, dur in plano.tremores:
        if t0 <= t < t0 + dur:
            f = (1 - (t - t0) / dur) * amp * 22
            n = int(t * FPS)
            cx += math.sin(n * 12.9898) * f
            cy += math.sin(n * 78.233) * f
    return cx, cy, z


def _fala_em(plano, t):
    for f in plano.falas:
        if f.t0 <= t < f.t1:
            return f
    return None


def pose_em(plano, a, t, fala, falante_x, ultimo_falante):
    p = Pose(t=t, seed=_h(a.pid) % 997)
    fase = (_h(a.pid) % 1000) / 159.0
    p.emocao = a.emocao.em(t)
    forma = a.forma.em(t)
    p.forma = forma
    p.prop = a.prop.em(t)
    p.estrela = bool(a.estrela.em(t))
    x, andando, corre, dirc = a.x(t)
    p.andando = andando
    p.passo = t * (15 if corre else 8.5)
    # piscar
    per = 3.2 + (_h(a.pid) % 17) / 10
    fb = (t + fase) % per
    p.piscar = 1.0 if fb < 0.12 else 0.0
    # olhar
    if andando:
        p.olhar = 0.9 * dirc
    elif fala and a.pid in fala.membros:
        alvo = ultimo_falante if ultimo_falante and ultimo_falante != a.pid else None
        ax = plano.atores[alvo].x(t)[0] if alvo in plano.atores and plano.atores[alvo].visivel(t) else None
        if ax is None:
            outros = [o for o in plano.atores.values() if o.pid != a.pid and o.visivel(t) and o.pid not in OBJETOS]
            if outros:
                ax = min(outros, key=lambda o: abs(o.x(t)[0] - x)).x(t)[0]
        p.olhar = 0.0 if ax is None else max(-0.9, min(0.9, (ax - x) / 300))
    elif falante_x is not None:
        p.olhar = max(-0.9, min(0.9, (falante_x - x) / 300))
    else:
        p.olhar = 0.5 * math.sin(t * 0.35 + fase)
    # braços: parado / falando
    p.braco_e = 8 + 3 * math.sin(t * 1.3 + fase)
    p.braco_d = 8 + 3 * math.sin(t * 1.1 + fase + 1)
    falando = fala is not None and a.pid in fala.membros
    recente = False
    if not falando:
        for f in plano.falas:
            if a.pid in f.membros and f.t1 <= t < f.t1 + 0.6:
                recente = True
                break
    if falando or recente:
        be, bd = BRACOS.get(p.emocao, (10, 10))
        if falando:
            i = min(len(fala.env) - 1, max(0, int((t - fala.t0) * FPS)))
            env = float(fala.env[i]) if len(fala.env) else 0.0
            p.boca = env
            # gesto: um dos braços acompanha a fala
            j0 = max(0, i - 6)
            suave_env = float(np.mean(fala.env[j0:i + 1])) if len(fala.env) else 0.0
            if fala.indice % 2 == 0:
                bd = bd + 18 + 40 * suave_env + 6 * math.sin(t * 5)
            else:
                be = be + 18 + 40 * suave_env + 6 * math.sin(t * 5 + 1)
            if p.emocao in ("furioso", "assustado"):
                p.tremor = 0.25
        p.braco_e, p.braco_d = be, bd
    if andando:
        p.braco_e = 14 + 22 * math.sin(p.passo)
        p.braco_d = 14 - 22 * math.sin(p.passo)
    # estados persistentes
    estado = a.estado.em(t)
    if estado == "correndo":
        p.andando = 1.0
        p.passo = t * 15
        p.braco_e = 40 + 35 * math.sin(p.passo)
        p.braco_d = 40 - 35 * math.sin(p.passo)
    if estado == "sentado":
        p.agachado = 0.6
    elif estado == "caido":
        p.rot = 90
    elif estado == "dormindo":
        p.piscar = 1.0
        p.corpo_y += 2 * math.sin(t * 1.5)
    if p.emocao in ("cansado", "sonolento"):
        p.corpo_y += 6
    # ações
    for t0, dur, nome in a.acoes:
        if t0 <= t < t0 + dur and dur > 0:
            aplicar_acao(p, nome, (t - t0) / dur, t - t0, dur)
    return p, x


def estado_em(plano, t):
    # cenário
    cen = plano.cenarios[0]
    for c in plano.cenarios:
        if c[0] <= t:
            cen = c
    fala = _fala_em(plano, t)
    falante_x = None
    ultimo = None
    if fala and fala.membros:
        fa = plano.atores.get(fala.membros[0])
        if fa is not None:
            falante_x = fa.x(t)[0]
        # com quem o falante conversa: a última fala de outra pessoa
        anteriores = [f for f in plano.falas if f.t1 <= fala.t0 and f.membros and f.membros[0] != fala.membros[0]]
        ultimo = anteriores[-1].membros[0] if anteriores else None
    else:
        recentes = [f for f in plano.falas if f.t1 <= t and f.membros and t - f.t1 < 4.0]
        if recentes:
            ultimo = recentes[-1].membros[0]
            if ultimo in plano.atores and plano.atores[ultimo].visivel(t):
                falante_x = plano.atores[ultimo].x(t)[0]
    atores = []
    for a in sorted(plano.atores.values(), key=lambda a: a.ordem):
        if not a.visivel(t):
            continue
        p, x = pose_em(plano, a, t, fala, falante_x, ultimo)
        atores.append((a.pid, x, p))
    # efeitos
    efs = []
    for e in plano.efeitos:
        fim = e["fim"] if e["fim"] is not None else plano.dur
        if e["t0"] <= t < fim:
            tl = t - e["t0"]
            u = min(1.0, tl / e["dur"]) if not e["persiste"] else min(1.0, tl / max(0.01, e["dur"]))
            if not e["persiste"]:
                u = tl / max(0.01, fim - e["t0"])
            efs.append((e, u, tl))
    # letreiros
    lets = []
    for t0, t1, txt in plano.letreiros:
        if t0 <= t < t1:
            a = min(1.0, (t - t0) / 0.4, (t1 - t) / 0.6)
            lets.append((txt, a))
    # transições
    escuro = branco = iris = 0.0
    if t < 0.5 and not plano.continua_de:
        escuro = 1 - t / 0.5
    for t0, tipo in plano.transicoes:
        if tipo == "corte":
            continue
        if t0 <= t < t0 + 1.2:
            u = (t - t0) / 0.6
            a = u if u <= 1 else 2 - u
            if tipo in ("branco", "flashback"):
                branco = max(branco, a)
            elif tipo == "iris":
                iris = max(iris, a)
            else:
                escuro = max(escuro, a)
    if t > plano.dur - 0.6 and not plano.transicoes and not plano.continua:
        escuro = max(escuro, (t - (plano.dur - 0.6)) / 0.6)
    memoria = 0.0
    for t0, t1 in plano.memorias:
        if t0 <= t < t1:
            memoria = min(1.0, (t - t0) / 0.8, (t1 - t) / 0.3)
    return EstadoQuadro(cen[1], cen[2], camera_em(plano, t), atores, efs, lets, escuro, branco, iris, memoria)


def planejar(cena, cont=None):
    return Diretor(cena, cont).dirigir()


def comeca_com_cenario(cena):
    for b in cena.batidas:
        if isinstance(b.itens[0], Fala):
            return False
        if any(getattr(d, "chave", "") == "cenario" for d in b.itens):
            return True
    return False


def planejar_cena(cenas, numero):
    """Planeja a cena `numero`, herdando o estado das cenas anteriores quando ela
    continua de onde a outra parou (sem um `cenário:` no começo)."""
    i = next(k for k, c in enumerate(cenas) if c.numero == numero)
    j = i
    while j > 0 and not comeca_com_cenario(cenas[j]):
        j -= 1
    cont = None
    for k in range(j, i):
        cont = planejar(cenas[k], cont).final
    plano = planejar(cenas[i], cont)
    plano.continua = i + 1 < len(cenas) and not comeca_com_cenario(cenas[i + 1])
    return plano
