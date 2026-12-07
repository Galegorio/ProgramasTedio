"""
Gato de Desktop (pixel art)
===========================
Um gatinho em pixel art que vive em cima da barra de tarefas: anda, dorme,
come, brinca, persegue o mouse e reage quando você mexe com ele.

Como brincar
------------
- Clique no gato ............ ele pula e mia
- Clique muitas vezes ........ ele fica bravo
- Passe o mouse em cima ...... carinho (ele ronrona)
- Arraste com o botão esq. ... pega ele no colo; ao soltar, ele cai
- Botão direito .............. menu: comida, novelo, caçar o mouse, dormir
                               e "Personalizar" (nome, pelagem, personalidade,
                               tamanho). O que você escolher fica salvo.

Executar sem terminal:  dê dois cliques em gerar_exe.bat (uma vez só) e use o
GatoDesktop.exe que aparece na pasta "dist". Para testar direto:
pythonw gato_desktop.py

Só usa a biblioteca padrão (tkinter).
"""

import json
import math
import os
import random
import time
import tkinter as tk
from tkinter import colorchooser, messagebox, simpledialog

# =============================================================================
#  PERSONALIZAÇÃO POR CÓDIGO
#  Estes são os valores da primeira vez que o gato abre. Depois disso, o que
#  for escolhido no menu (botão direito > Personalizar) fica salvo e vale mais.
#  Para voltar a estes valores: menu > Personalizar > Restaurar padrão.
# =============================================================================

NOME = "Mingau"
PELAGEM = "cinza"            # nome de uma pelagem abaixo, "aleatoria" ou um dict de cores
PERSONALIDADE = "Equilibrado"
ESCALA = 5                   # tamanho de cada pixel na tela
VELOCIDADE = 2               # pixels por quadro ao andar (multiplicado pela personalidade)
INTERVALO_MS = 50            # 50 ms = 20 quadros por segundo

# Opções de tamanho que aparecem no menu (nome: escala)
TAMANHOS = {"Pequeno": 3, "Médio": 4, "Normal": 5, "Grande": 6, "Enorme": 8}

# Pelagens. Cada cor tem um papel no desenho:
#   contorno  linha preta em volta do gato
#   pelo      cor principal (a única obrigatória)
#   listras   listras e sombras
#   claro     peito e focinho
#   claro2    borda do peito (transição entre pelo e claro)
#   detalhe   dedinhos das patas
#   olho      metade de cima do olho      olho2  metade de baixo
#   nariz, bochecha, boca                 (opcionais)
PELAGENS = {
    "cinza": {
        "contorno": "#08020C", "pelo": "#B1B6B2", "listras": "#868883",
        "claro": "#FFFFFF", "claro2": "#DDE0DD", "detalhe": "#262626",
        "olho": "#712A26",
    },
    "marrom": {
        "contorno": "#08020C", "pelo": "#714C2F", "listras": "#483224",
        "claro": "#F9EBD1", "claro2": "#F8D49A", "detalhe": "#483224",
        "olho": "#1190D3",
    },
    "preto": {
        "contorno": "#08020C", "pelo": "#3E3C41", "listras": "#27242B",
        "detalhe": "#27242B", "olho": "#DAA70D", "olho2": "#F6C733",
        "nariz": "#6B5A60",
    },
    "laranja": {
        "contorno": "#3A2410", "pelo": "#F2A541", "listras": "#C9771F",
        "claro": "#FDE3B8", "claro2": "#F7C98A", "detalhe": "#C9771F",
        "olho": "#2B2B2B",
    },
    "branco": {
        "contorno": "#08020C", "pelo": "#F4F4F4", "listras": "#D6D6D6",
        "claro": "#FFFFFF", "detalhe": "#C2C2C2", "olho": "#4A90D9",
    },
}

# Personalidades. Uma personalidade nova só precisa ter o que muda em relação
# ao "Equilibrado"; o resto é copiado dele.
#   pesos          chance de cada atividade quando ele escolhe o que fazer
#                  (andar, parado, brincar, dormir, perseguir = caçar o mouse)
#   velocidade     multiplica a velocidade de andar
#   gasto_energia  quanto mais alto, mais rápido ele fica com sono
#   gasto_fome     quanto mais alto, mais rápido ele fica com fome
#   limite_sono    abaixo dessa energia ele vai dormir sozinho
#   limite_fome    abaixo dessa barriga ele vai comer sozinho
#   limite_pedir   abaixo dessa barriga ele começa a pedir comida
#   paciencia      quantos cliques seguidos ele aguenta antes de ficar bravo
#   gosta_carinho  quanto mais alto, menos carinho precisa para ronronar
#   irrita_carinho chance (0 a 1) de ficar bravo em vez de ronronar
#   sons           troca os sons de SONS só para essa personalidade
PERSONALIDADES = {
    "Equilibrado": {
        "descricao": "um pouco de tudo",
        "pesos": {"andar": 50, "parado": 30, "brincar": 4, "dormir": 1, "perseguir": 0},
        "velocidade": 1.0, "gasto_energia": 1.0, "gasto_fome": 1.0,
        "limite_sono": 20, "limite_fome": 15, "limite_pedir": 35,
        "paciencia": 5, "gosta_carinho": 1.0, "irrita_carinho": 0.0,
        "sons": {},
    },
    "Preguiçoso": {
        "descricao": "dorme muito e anda devagar",
        "pesos": {"andar": 20, "parado": 45, "brincar": 1, "dormir": 12},
        "velocidade": 0.6, "gasto_energia": 1.8, "limite_sono": 40,
        "sons": {"clique": ["Mrr...", "Miau...", "Mrrp."], "pousar": ["Mrr..."]},
    },
    "Brincalhão": {
        "descricao": "vive querendo brincar e caçar o mouse",
        "pesos": {"andar": 45, "parado": 15, "brincar": 20, "dormir": 1, "perseguir": 8},
        "velocidade": 1.4, "gasto_energia": 0.8,
        "sons": {"clique": ["Miau!!", "Mrrp!", "Prrr!", "Mrau!"]},
    },
    "Carinhoso": {
        "descricao": "adora carinho e quase nunca fica bravo",
        "pesos": {"andar": 40, "parado": 40, "brincar": 4, "dormir": 2},
        "paciencia": 9, "gosta_carinho": 2.0,
        "sons": {"clique": ["Mrrp~", "Miau~", "Prrr~"],
                 "carinho": ["Purrrrr~", "Rrrrrr~", "Prrrr~"]},
    },
    "Rabugento": {
        "descricao": "fica bravo fácil e nem sempre quer carinho",
        "pesos": {"andar": 35, "parado": 45, "brincar": 2, "dormir": 4},
        "paciencia": 3, "gosta_carinho": 0.6, "irrita_carinho": 0.35,
        "sons": {"clique": ["Mrrau.", "Fss.", "Mrr."], "carinho": ["Rr.", "Mrr."],
                 "pousar": ["Mrrau!"]},
    },
    "Guloso": {
        "descricao": "sempre com fome, pede comida o tempo todo",
        "gasto_fome": 2.2, "limite_fome": 40, "limite_pedir": 70,
        "sons": {"clique": ["Miau?", "Mrrp?", "Miaau?"]},
    },
    "Curioso": {
        "descricao": "explora a tela e vai atrás do mouse",
        "pesos": {"andar": 60, "parado": 15, "brincar": 6, "dormir": 1, "perseguir": 10},
        "velocidade": 1.2,
        "sons": {"clique": ["Mrrp?", "Prrp?", "Miau?"]},
    },
}

# Sons que o gato faz em cada situação (ele é um gato, então só mia!).
# Um é sorteado a cada vez. Quando ele quer algo, mostra um ícone no balão:
# peixe = fome, zzz = sono, novelo = quer brincar.
SONS = {
    "clique":  ["Miau!", "Mrrp?", "Miau~", "Prrr!"],
    "carinho": ["Rrrr...", "Purrr~", "Rrrrrr"],
    "bravo":   ["Fsss!", "Hsss!"],
    "susto":   ["Miau!?", "Mrrau!"],
    "acordar": ["Mrrr...", "Mrrp?"],
    "bocejo":  ["Miaaau~"],
    "pousar":  ["Mrrp!", "Miau!"],
    "pegou":   ["Miau!!", "Mrrrp!"],
    "cansado": ["Mrr..."],
    "cheio":   ["Mrr."],
}

# Cores dos acessórios
ACESSORIOS = {
    "T": "#4A90D9",   # tigela
    "F": "#8B5A2B",   # ração
    "Y": "#E84A5F",   # novelo
    "y": "#A3243A",   # fio do novelo
    "H": "#FF4D6D",   # coração
    "Z": "#4F6BD8",   # zzz
    "W": "#FFFFFF",   # branco (brilho no olho, faixa da tigela)
    "P": "#8FB8DE",   # peixe (ícone de fome)
    "V": "#D62828",   # marca de raiva
}

# =============================================================================
#  PIXEL ART  —  cada letra é um pixel. Dá para redesenhar o gato aqui!
#  Todas as linhas de um sprite precisam ter o mesmo tamanho.
#
#   .  transparente      O  contorno     B  pelo        S  listras
#   L  claro             C  claro2       D  detalhe     N  nariz
#   E  olho (cima)       e  olho (baixo) R  bochecha    M  boca aberta
#   W  branco            T  tigela       F  ração       Y/y novelo
#   H  coração           Z  zzz          P  peixe       V  raiva
# =============================================================================

# Sentado, de frente (18x17) — o rabo fica do lado para onde ele está virado
FRENTE = [
    ".OO.......OO......",
    ".OBOOOOOOOBO......",
    ".OBBSBSBSBBO......",
    "OBBBBSBSBBBBO.....",
    "OSBBBBBBBBBSO.....",
    "OBBBEBBBEBBBO.....",
    "OSBBeBLBeBBSO.....",
    "OBBBBLNLBBBBO.....",
    ".OBBLLLLLBBO......",
    ".OBBCLLLCBBO...OO.",
    "OBBCLLLLLCBBO.OBBO",
    "OSBCLLLLLCBSO.OSBO",
    "OBBCLLLLLCBBO.OBSO",
    "OSBBCLLLCBBSOOOSBO",
    "OBBBBLLLBBBBBBBSBO",
    "OBDBBDBDBBDBBBSBO.",
    ".OOOOOOOOOOOOOOO..",
]

# Expressões: trocam alguns pixels do sprite FRENTE.  (linha, coluna): letra
EXPRESSOES = {
    "normal": {},
    "piscando": {(5, 4): "B", (5, 8): "B", (6, 3): "O", (6, 4): "O",
                 (6, 8): "O", (6, 9): "O"},
    "feliz": {(5, 4): "O", (6, 4): "B", (6, 3): "O", (6, 5): "O",
              (5, 8): "O", (6, 8): "B", (6, 7): "O", (6, 9): "O",
              (7, 2): "R", (7, 10): "R"},
    "bravo": {(4, 3): "O", (5, 4): "O", (5, 5): "O", (6, 4): "E",
              (4, 9): "O", (5, 8): "O", (5, 7): "O", (6, 8): "E",
              (8, 6): "M"},
    "surpreso": {(5, 3): "E", (5, 4): "W", (6, 3): "e", (6, 4): "e",
                 (5, 8): "E", (5, 9): "W", (6, 8): "e", (6, 9): "e",
                 (8, 6): "M"},
}

# De lado, andando (20x14), virado para a direita — dois quadros
LADO_1 = [
    ".............OO..OO.",
    ".O...........OBOOBO.",
    "OBO.........OBBBBBBO",
    "OSO.........OBEBBEBO",
    "OBO.........OBeBBeBO",
    "OSOOOOOOOOOOOSBLNLBO",
    "OBBBSBBSBBBBBBLLLBO.",
    ".OBBSBBSBBBBBBOOOO..",
    ".OBBBBBBBBBBLLLBO...",
    ".OBBBBBBBBBLLLLBO...",
    ".OBBBBBBBBBBLLLBO...",
    ".OBOOBOOOOOBOOBO....",
    ".OBOOBO...OBOOBO....",
    ".OOOOOO...OOOOOO....",
]
LADO_2 = LADO_1[:12] + [
    "OBO..OBO.OBO..OBO...",
    "OOO..OOO.OOO..OOO...",
]

# Dormindo enroladinho (18x11)
DORMINDO = [
    "..OO......OO......",
    "..OBOOOOOOBO......",
    ".OBBBSBBSBBBO.....",
    "OBBBBBBBBBBBBO....",
    "OSBOOOBBOOOBSO....",
    "OBBBBLNNLBBBBOOOO.",
    "OBBBBLLLLBBBBBSBBO",
    "OBBBBBLLBBBBBSBBSO",
    "OBDBBDBBOOOOOOOOBO",
    "OBBBBBBOSBSBSBSBBO",
    ".OOOOOOOOOOOOOOOO.",
]

TIGELA = [
    "..FFFFFFFFFF..",
    "OOOOOOOOOOOOOO",
    "OTTTWWWWWWTTTO",
    ".OTTTTTTTTTTO.",
    "..OOOOOOOOOO..",
]

NOVELO = [
    ".OOOO.",
    "OYYyYO",
    "OYyYYO",
    "OyYYyO",
    "OYYyYO",
    ".OOOO.",
]

CORACAO = [
    ".H.H.",
    "HHHHH",
    ".HHH.",
    "..H..",
]

ZZZ = [
    "ZZZZZ",
    "...Z.",
    "..Z..",
    ".Z...",
    "ZZZZZ",
]

# Ícones que aparecem no balão (fome, bravo...)
PEIXE = [
    "..OOOO..OO",
    ".OPPPPOOPO",
    "OPOPPPPPPO",
    ".OPPPPOOPO",
    "..OOOO..OO",
]

RAIVA = [
    ".V.V.",
    "VV.VV",
    ".....",
    "VV.VV",
    ".V.V.",
]

ICONES = ("peixe", "zzz", "novelo", "coracao", "raiva")

# Onde fica o centro da cabeça em cada sprite (coluna), para posicionar
# balões, corações e a tigela.
COLUNA_CABECA = {"frente": 6.5, "lado": 16, "dormindo": 6.5}


# =============================================================================
#  A partir daqui é o funcionamento do gato
# =============================================================================

TRANSPARENTE = "#FF00FE"
FONTE = ("Consolas", 9, "bold")

DURACOES = {
    "andar": (60, 220), "parado": (40, 140), "brincar": (120, 220),
    "dormir": (400, 900), "comer": (90, 90), "reagir": (30, 30),
    "bravo": (60, 60), "carinho": (40, 40), "perseguir": (200, 300),
}

# Medidas que dependem da escala (recalculadas quando o tamanho muda)
E = LARGURA = ALTURA = CHAO = CX = 0


def definir_escala(escala):
    global E, LARGURA, ALTURA, CHAO, CX
    E = escala
    LARGURA = 40 * E
    ALTURA = 22 * E + 36
    CHAO = ALTURA - 2
    CX = LARGURA // 2


definir_escala(ESCALA)


# ----------------------------------------------------------- configuração salva
def caminho_config():
    base = os.environ.get("APPDATA") or os.path.expanduser("~")
    pasta = os.path.join(base, "GatoDesktop")
    os.makedirs(pasta, exist_ok=True)
    return os.path.join(pasta, "config.json")


def config_padrao():
    return {"nome": NOME, "pelagem": PELAGEM, "personalidade": PERSONALIDADE, "escala": ESCALA}


def carregar_config():
    cfg = config_padrao()
    try:
        with open(caminho_config(), encoding="utf-8") as f:
            salvo = json.load(f)
        cfg.update({k: v for k, v in salvo.items() if k in cfg})
    except (OSError, ValueError):
        pass
    # corrige valores inválidos (ex.: pelagem apagada do código)
    if cfg["personalidade"] not in PERSONALIDADES:
        cfg["personalidade"] = PERSONALIDADE if PERSONALIDADE in PERSONALIDADES else next(iter(PERSONALIDADES))
    pel = cfg["pelagem"]
    if not ((isinstance(pel, str) and (pel in PELAGENS or pel == "aleatoria"))
            or (isinstance(pel, dict) and "pelo" in pel)):
        cfg["pelagem"] = next(iter(PELAGENS))
    if not isinstance(cfg["escala"], int) or not 2 <= cfg["escala"] <= 12:
        cfg["escala"] = ESCALA
    if not isinstance(cfg["nome"], str) or not cfg["nome"].strip():
        cfg["nome"] = NOME
    return cfg


def salvar_config(cfg):
    try:
        with open(caminho_config(), "w", encoding="utf-8") as f:
            json.dump(cfg, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


def personalidade(nome):
    """Personalidade completa: o que faltar vem do 'Equilibrado'."""
    base = PERSONALIDADES["Equilibrado"]
    p = dict(base)
    p.update(PERSONALIDADES.get(nome, {}))
    p["pesos"] = dict(p["pesos"])
    p["sons"] = {**SONS, **p.get("sons", {})}
    return p


# ------------------------------------------------------------------- cores
def misturar(cor1, cor2, t):
    """Mistura duas cores '#RRGGBB'. t=0 -> cor1, t=1 -> cor2."""
    a = [int(cor1[i:i + 2], 16) for i in (1, 3, 5)]
    b = [int(cor2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * t):02X}" for x, y in zip(a, b))


def pelagem_de_cor(pelo, olho):
    """Cria uma pelagem inteira a partir da cor do pelo e dos olhos."""
    return {
        "contorno": "#08020C", "pelo": pelo,
        "listras": misturar(pelo, "#000000", 0.25),
        "claro": misturar(pelo, "#FFFFFF", 0.75),
        "claro2": misturar(pelo, "#FFFFFF", 0.45),
        "detalhe": misturar(pelo, "#000000", 0.45),
        "olho": olho,
    }


def montar_paleta(pelagem):
    """Transforma a pelagem escolhida em {letra: cor}."""
    if pelagem == "aleatoria":
        pelagem = random.choice(list(PELAGENS))
    if isinstance(pelagem, str):
        if pelagem not in PELAGENS:
            raise ValueError(f"Pelagem '{pelagem}' não existe. Opções: "
                             f"{', '.join(PELAGENS)} ou 'aleatoria'.")
        p = PELAGENS[pelagem]
    else:
        p = pelagem
    if "pelo" not in p:
        raise ValueError("A pelagem precisa ter pelo menos a cor 'pelo'.")
    pelo = p["pelo"]
    claro = p.get("claro", pelo)
    listras = p.get("listras", pelo)
    olho = p.get("olho", "#2B2B2B")
    cores = dict(ACESSORIOS)
    cores.update({
        "O": p.get("contorno", "#08020C"),
        "B": pelo,
        "S": listras,
        "L": claro,
        "C": p.get("claro2", claro),
        "D": p.get("detalhe", listras),
        "E": olho,
        "e": p.get("olho2", olho),
        "N": p.get("nariz", "#E8909C"),
        "R": p.get("bochecha", "#FFB3C1"),
        "M": p.get("boca", "#8B2E3C"),
    })
    return cores


# ----------------------------------------------------------------- sprites
def construir_sprites():
    """Monta todos os sprites (aplicando as expressões no sprite FRENTE)."""
    sprites = {"lado1": LADO_1, "lado2": LADO_2, "dormindo": DORMINDO,
               "tigela": TIGELA, "novelo": NOVELO, "coracao": CORACAO, "zzz": ZZZ,
               "peixe": PEIXE, "raiva": RAIVA}
    for nome, remendos in EXPRESSOES.items():
        grade = [list(linha) for linha in FRENTE]
        for (lin, col), letra in remendos.items():
            grade[lin][col] = letra
        sprites["frente_" + nome] = ["".join(linha) for linha in grade]
    return sprites


def validar(sprites, cores):
    for nome, grade in sprites.items():
        largura = len(grade[0])
        for i, linha in enumerate(grade):
            if len(linha) != largura:
                raise ValueError(f"Sprite '{nome}', linha {i}: tem {len(linha)} "
                                 f"pixels, mas a primeira linha tem {largura}.")
            for letra in linha:
                if letra != "." and letra not in cores:
                    raise ValueError(f"Sprite '{nome}': a letra '{letra}' não tem cor definida.")


def criar_imagem(grade, cores, escala, espelhar):
    h, w = len(grade), len(grade[0])
    img = tk.PhotoImage(width=w * escala, height=h * escala)
    for y, linha in enumerate(grade):
        for x, letra in enumerate(linha):
            if letra == ".":
                continue
            xx = w - 1 - x if espelhar else x
            img.put(cores[letra], to=(xx * escala, y * escala, (xx + 1) * escala, (y + 1) * escala))
    return img


def area_de_trabalho(root):
    """(esq, topo, dir, base) da área útil da tela, sem a barra de tarefas."""
    try:
        import ctypes
        from ctypes import wintypes
        rect = wintypes.RECT()
        if ctypes.windll.user32.SystemParametersInfoW(0x0030, 0, ctypes.byref(rect), 0):
            return rect.left, rect.top, rect.right, rect.bottom
    except Exception:
        pass
    return 0, 0, root.winfo_screenwidth(), root.winfo_screenheight() - 40


COMO_BRINCAR = """\
• Clique no gato: ele pula e mia.
• Clique muitas vezes seguidas: ele fica bravo!
• Passe o mouse em cima dele: carinho (ele ronrona).
• Arraste com o botão esquerdo: você pega ele no colo.
  Quando soltar, ele cai.
• Botão direito: menu para dar comida, brincar, dormir
  e personalizar o gato.

Quando ele quer algo, aparece um ícone no balão:
peixe = fome, Z = sono, novelo = quer brincar."""


class GatoDesktop:
    def __init__(self):
        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.attributes("-topmost", True)
        self.root.config(bg=TRANSPARENTE)
        try:
            self.root.attributes("-transparentcolor", TRANSPARENTE)
        except tk.TclError:
            pass

        self.cfg = carregar_config()
        self.pers = personalidade(self.cfg["personalidade"])
        self.root.title(self.cfg["nome"])

        self.cv = tk.Canvas(self.root, bg=TRANSPARENTE, highlightthickness=0)
        self.cv.pack()
        self.sprites = construir_sprites()
        self.esq, self.topo, self.dir_tela, self.base = area_de_trabalho(self.root)

        self.x = random.randint(self.esq, max(self.esq, self.dir_tela - 40 * self.cfg["escala"]))
        self.y = self.topo
        self.vy = 0.0
        self.direcao = random.choice((-1, 1))

        self.estado = "caindo"
        self.ticks_estado = 0
        self.duracao = 0
        self.frame = 0

        self.fome = 75.0
        self.energia = 80.0
        self.diversao = 70.0

        self.balao_texto, self.balao_icone, self.balao_cor, self.balao_ticks = "", None, "#08020C", 0
        self.particulas = []
        self.cliques = []
        self.carinho = 0.0
        self.ultimo_mouse = None
        self.inicio_arrasto = None
        self.arrastou = False

        self.aplicar_aparencia()
        self._criar_menu()
        self.cv.bind("<ButtonPress-1>", self.pressionar)
        self.cv.bind("<B1-Motion>", self.arrastar)
        self.cv.bind("<ButtonRelease-1>", self.soltar)
        self.cv.bind("<Motion>", self.mouse_mexeu)
        self.cv.bind("<Leave>", lambda e: setattr(self, "ultimo_mouse", None))
        self.cv.bind("<Button-3>", self.abrir_menu)
        self.loop()

    # ------------------------------------------------------- aparência
    def aplicar_aparencia(self):
        """(Re)cria as imagens do gato com a pelagem e o tamanho atuais."""
        definir_escala(self.cfg["escala"])
        cores = montar_paleta(self.cfg["pelagem"])
        validar(self.sprites, cores)
        self.imgs = {}
        esc_part = max(2, E // 2)
        esc_icone = max(2, (E + 1) // 2)
        for nome, grade in self.sprites.items():
            esc = esc_part if nome in ("coracao", "zzz") else E
            for esp in (False, True):
                self.imgs[(nome, esp)] = criar_imagem(grade, cores, esc, esp)
            if nome in ICONES:
                self.imgs[(nome, "icone")] = criar_imagem(grade, cores, esc_icone, False)
        self.cabeca = (CX, CHAO - 17 * E)
        try:   # ícone das janelinhas (nome, cor, ajuda) = o próprio gato
            self.root.iconphoto(True, self.imgs[("frente_normal", False)])
        except tk.TclError:
            pass
        self.cv.config(width=LARGURA, height=ALTURA)
        if self.estado not in ("caindo", "arrastando"):
            self.y = self.base - ALTURA
        self.limitar(virar=False)
        self.root.geometry(f"{LARGURA}x{ALTURA}+{int(self.x)}+{int(self.y)}")

    def mudar_config(self, chave, valor):
        self.cfg[chave] = valor
        salvar_config(self.cfg)
        if chave in ("pelagem", "escala"):
            self.aplicar_aparencia()
        elif chave == "personalidade":
            self.pers = personalidade(valor)
            self.miar("clique", 30)
        elif chave == "nome":
            self.root.title(valor)
            self.menu.entryconfig(0, label=self.titulo_menu())

    # ------------------------------------------------------------------ menu
    def titulo_menu(self):
        return f"~ {self.cfg['nome']} ~  ({self.cfg['personalidade']})"

    def _criar_menu(self):
        m = tk.Menu(self.root, tearoff=0)
        m.add_command(label=self.titulo_menu(), state="disabled")
        m.add_separator()
        self.i_fome = self._add(m, "Barriga", None)
        self.i_energia = self._add(m, "Energia", None)
        self.i_diversao = self._add(m, "Diversão", None)
        m.add_separator()
        self._add(m, "Dar comida", self.dar_comida)
        self._add(m, "Brincar com novelo", self.brincar)
        self._add(m, "Caçar o mouse", self.cacar_mouse)
        self.i_sono = self._add(m, "Dormir", self.alternar_sono)
        m.add_separator()
        m.add_cascade(label="Personalizar", menu=self._criar_menu_personalizar(m))
        self._add(m, "Como brincar", lambda: self.dialogo(
            messagebox.showinfo, "Como brincar", COMO_BRINCAR))
        m.add_separator()
        self._add(m, "Sair", self.root.destroy)
        self.menu = m

    def _criar_menu_personalizar(self, pai):
        p = tk.Menu(pai, tearoff=0)
        p.add_command(label="Mudar nome...", command=self.pedir_nome)

        # pelagem
        pel = tk.Menu(p, tearoff=0)
        self.var_pelagem = tk.StringVar(value=self._valor_pelagem())
        for nome in PELAGENS:
            pel.add_radiobutton(label=nome.capitalize(), value=nome, variable=self.var_pelagem,
                                command=lambda n=nome: self.mudar_config("pelagem", n))
        pel.add_radiobutton(label="Aleatória (muda toda vez)", value="aleatoria",
                            variable=self.var_pelagem,
                            command=lambda: self.mudar_config("pelagem", "aleatoria"))
        pel.add_separator()
        pel.add_radiobutton(label="Cor personalizada...", value="personalizada",
                            variable=self.var_pelagem, command=self.escolher_cor)
        p.add_cascade(label="Pelagem", menu=pel)

        # personalidade
        per = tk.Menu(p, tearoff=0)
        self.var_pers = tk.StringVar(value=self.cfg["personalidade"])
        for nome, dados in PERSONALIDADES.items():
            desc = dados.get("descricao", "")
            per.add_radiobutton(label=f"{nome}  —  {desc}" if desc else nome, value=nome,
                                variable=self.var_pers,
                                command=lambda n=nome: self.mudar_config("personalidade", n))
        p.add_cascade(label="Personalidade", menu=per)

        # tamanho
        tam = tk.Menu(p, tearoff=0)
        self.var_escala = tk.IntVar(value=self.cfg["escala"])
        for nome, esc in TAMANHOS.items():
            tam.add_radiobutton(label=nome, value=esc, variable=self.var_escala,
                                command=lambda e=esc: self.mudar_config("escala", e))
        p.add_cascade(label="Tamanho", menu=tam)

        p.add_separator()
        p.add_command(label="Restaurar padrão", command=self.restaurar_padrao)
        return p

    def _valor_pelagem(self):
        return "personalizada" if isinstance(self.cfg["pelagem"], dict) else self.cfg["pelagem"]

    @staticmethod
    def _add(menu, rotulo, comando):
        if comando:
            menu.add_command(label=rotulo, command=comando)
        else:
            menu.add_command(label=rotulo, state="disabled")
        return menu.index("end")

    def abrir_menu(self, e):
        def barra(v):
            n = round(v / 20)
            return "■" * n + "□" * (5 - n)
        self.menu.entryconfig(self.i_fome, label=f"Barriga    {barra(self.fome)}  {int(self.fome)}%")
        self.menu.entryconfig(self.i_energia, label=f"Energia    {barra(self.energia)}  {int(self.energia)}%")
        self.menu.entryconfig(self.i_diversao, label=f"Diversão  {barra(self.diversao)}  {int(self.diversao)}%")
        self.menu.entryconfig(self.i_sono, label="Acordar" if self.estado == "dormir" else "Dormir")
        try:
            self.menu.tk_popup(e.x_root, e.y_root)
        finally:
            self.menu.grab_release()

    def dialogo(self, funcao, *args, **kwargs):
        """Abre uma janelinha (nome, cor, ajuda) sem o gato ficar na frente dela."""
        self.root.attributes("-topmost", False)
        try:
            return funcao(*args, parent=self.root, **kwargs)
        finally:
            self.root.attributes("-topmost", True)

    def pedir_nome(self):
        nome = self.dialogo(simpledialog.askstring, "Nome do gato",
                            "Como o gato se chama?", initialvalue=self.cfg["nome"])
        if nome and nome.strip():
            self.mudar_config("nome", nome.strip()[:24])

    def escolher_cor(self):
        atual = self.cfg["pelagem"]
        pelo_atual = atual["pelo"] if isinstance(atual, dict) else PELAGENS.get(atual, {}).get("pelo", "#B1B6B2")
        _, pelo = self.dialogo(colorchooser.askcolor, pelo_atual, title="Cor do pelo")
        if pelo:
            olho_atual = atual.get("olho", "#2B2B2B") if isinstance(atual, dict) else "#2B2B2B"
            _, olho = self.dialogo(colorchooser.askcolor, olho_atual, title="Cor dos olhos")
            self.mudar_config("pelagem", pelagem_de_cor(pelo.upper(), (olho or olho_atual).upper()))
        self.var_pelagem.set(self._valor_pelagem())

    def restaurar_padrao(self):
        self.cfg = config_padrao()
        salvar_config(self.cfg)
        self.pers = personalidade(self.cfg["personalidade"])
        self.var_pelagem.set(self._valor_pelagem())
        self.var_pers.set(self.cfg["personalidade"])
        self.var_escala.set(self.cfg["escala"])
        self.root.title(self.cfg["nome"])
        self.menu.entryconfig(0, label=self.titulo_menu())
        self.aplicar_aparencia()

    # ---------------------------------------------------------- ações do menu
    def dar_comida(self):
        if self.fome > 95:
            self.miar("cheio")
            return
        self.mudar("comer")
        self.balao(icone="peixe", ticks=30)

    def brincar(self):
        if self.energia < 10:
            self.balao(icone="zzz")
            return
        self.mudar("brincar")
        self.balao("!", ticks=25)

    def cacar_mouse(self):
        if self.energia < 10:
            self.balao(icone="zzz")
            return
        self.mudar("perseguir")
        self.balao("!", ticks=25)

    def alternar_sono(self):
        if self.estado == "dormir":
            self.mudar("parado", 40)
            self.miar("acordar")
        else:
            self.mudar("dormir")

    # ------------------------------------------------------------- eventos
    def pressionar(self, e):
        self.inicio_arrasto = (e.x_root, e.y_root, self.x, self.y)
        self.arrastou = False

    def arrastar(self, e):
        if not self.inicio_arrasto:
            return
        x0r, y0r, x0, y0 = self.inicio_arrasto
        dx, dy = e.x_root - x0r, e.y_root - y0r
        if not self.arrastou:
            if abs(dx) + abs(dy) < 5:
                return
            self.arrastou = True
            self.mudar("arrastando")
            self.miar("susto", 40)
        self.x = min(max(x0 + dx, self.esq - CX), self.dir_tela - CX)
        self.y = min(y0 + dy, self.base - ALTURA)

    def soltar(self, e):
        if self.arrastou:
            self.mudar("caindo")
            self.vy = 0
        else:
            self.clicado()
        self.inicio_arrasto = None
        self.arrastou = False

    def mouse_mexeu(self, e):
        if self.ultimo_mouse:
            self.carinho += math.hypot(e.x - self.ultimo_mouse[0], e.y - self.ultimo_mouse[1])
        self.ultimo_mouse = (e.x, e.y)

    def ficar_bravo(self):
        self.mudar("bravo")
        self.miar("bravo", 55, icone="raiva", cor="#D62828")
        self.diversao = max(0, self.diversao - 10)

    def clicado(self):
        if self.estado == "caindo":
            return
        if self.estado == "dormir":
            self.mudar("parado", 40)
            self.miar("acordar", 45)
            return
        agora = time.time()
        self.cliques = [t for t in self.cliques if agora - t < 2] + [agora]
        if len(self.cliques) >= self.pers["paciencia"]:
            self.cliques.clear()
            self.ficar_bravo()
            return
        if self.estado == "bravo":
            self.ticks_estado = 0
            return
        self.mudar("reagir")
        self.miar("clique", 30)
        self.diversao = min(100, self.diversao + 3)
        hx, hy = self.cabeca
        self.particula("coracao", hx, hy - 4, vy=-1.2, vida=30)

    # ------------------------------------------------------------- lógica
    def mudar(self, novo, duracao=None):
        self.estado = novo
        self.ticks_estado = 0
        a, b = DURACOES.get(novo, (60, 120))
        self.duracao = duracao or random.randint(a, b)
        if novo == "andar" and random.random() < 0.35:
            self.direcao *= -1

    def escolher_proximo(self):
        p = self.pers
        if self.energia < p["limite_sono"]:
            return "dormir"
        if self.fome < p["limite_fome"]:
            return "comer"
        pesos = dict(p["pesos"])
        if self.diversao < 70:
            pesos["brincar"] = pesos.get("brincar", 0) * 3
        if self.energia < 60:
            pesos["dormir"] = pesos.get("dormir", 0) * 4
        if self.energia < 25:
            pesos["perseguir"] = 0
        pesos = {k: v for k, v in pesos.items() if v > 0} or {"parado": 1}
        return random.choices(list(pesos), weights=list(pesos.values()))[0]

    def balao(self, texto="", icone=None, ticks=45, cor=None):
        """Mostra um balão com um som e/ou um ícone (o gato não fala!)."""
        self.balao_texto, self.balao_icone, self.balao_ticks = texto, icone, ticks
        self.balao_cor = cor or "#08020C"

    def miar(self, situacao, ticks=45, icone=None, cor=None):
        """Faz um som de gato, de acordo com a situação e a personalidade."""
        self.balao(random.choice(self.pers["sons"][situacao]), icone, ticks, cor)

    def particula(self, tipo, x, y, vx=0.0, vy=-1.0, vida=40):
        self.particulas.append({"tipo": tipo, "x": x, "y": y, "vx": vx, "vy": vy, "vida": vida})

    def limitar(self, virar):
        if self.x < self.esq:
            self.x = self.esq
            if virar:
                self.direcao = 1
        elif self.x > self.dir_tela - LARGURA:
            self.x = self.dir_tela - LARGURA
            if virar:
                self.direcao = -1

    def atualizar(self):
        self.ticks_estado += 1
        e = self.estado
        p = self.pers

        # necessidades
        if e != "comer":
            self.fome = max(0, self.fome - 0.008 * p["gasto_fome"])
        if e == "dormir":
            self.energia = min(100, self.energia + 0.09)
        else:
            gasto = 0.02 if e in ("brincar", "perseguir") else 0.006
            self.energia = max(0, self.energia - gasto * p["gasto_energia"])
        if e in ("brincar", "perseguir"):
            self.diversao = min(100, self.diversao + 0.35)
        elif e == "carinho":
            self.diversao = min(100, self.diversao + 0.25)
        else:
            self.diversao = max(0, self.diversao - 0.01)

        # carinho
        self.carinho *= 0.92
        if self.carinho > 120 / p["gosta_carinho"]:
            if e in ("andar", "parado", "brincar"):
                if random.random() < p["irrita_carinho"]:
                    self.carinho = 0
                    self.ficar_bravo()
                else:
                    self.mudar("carinho")
                    self.miar("carinho", 50)
            elif e == "carinho":
                self.duracao = max(self.duracao, self.ticks_estado + 15)
        e = self.estado
        t = self.ticks_estado
        hx, hy = self.cabeca
        vel = VELOCIDADE * p["velocidade"]

        if e == "andar":
            self.x += vel * self.direcao
            self.limitar(virar=True)

        elif e == "perseguir":
            mx = self.root.winfo_pointerx()
            centro = self.x + CX
            if abs(mx - centro) > 10:
                self.direcao = 1 if mx > centro else -1
            alvo = mx - CX - 6 * E * self.direcao   # cabeça embaixo do mouse
            d = alvo - self.x
            passo = vel * 3
            if abs(d) <= passo:
                self.mudar("reagir", 30)
                self.miar("pegou", 40)
                self.diversao = min(100, self.diversao + 15)
            else:
                self.x += max(-passo, min(passo, d))
                self.limitar(virar=False)
                if t >= self.duracao:
                    self.mudar("parado", 60)
                    self.miar("cansado")

        elif e == "caindo":
            self.vy = min(self.vy + 1.4, 28)
            self.y += self.vy
            if self.y >= self.base - ALTURA:
                self.y = self.base - ALTURA
                self.vy = 0
                self.mudar("parado", 40)
                self.miar("pousar", 35)

        elif e == "dormir":
            if t % 28 == 0:
                self.particula("zzz", hx + 5 * E * self.direcao, hy + E,
                               vx=0.5 * self.direcao, vy=-0.7, vida=45)
            if self.carinho > 60 and t % 15 == 0:
                self.particula("coracao", hx, hy, vy=-0.8, vida=30)
            if (t >= self.duracao and self.energia >= 70) or (self.energia >= 100 and t > 200):
                self.mudar("parado", 50)
                self.miar("bocejo", 40)

        elif e == "comer":
            self.fome = min(100, self.fome + 0.7)
            if t % 18 == 0:
                self.particula("nhac", hx + 7 * E * self.direcao, CHAO - 9 * E, vy=-0.8, vida=25)

        elif e == "carinho":
            if t % 10 == 0:
                self.particula("coracao", hx + random.randint(-4, 4) * E, hy,
                               vx=random.uniform(-0.4, 0.4), vy=-1.0, vida=35)

        if self.estado not in ("arrastando", "caindo", "dormir", "perseguir") \
                and self.ticks_estado >= self.duracao:
            novo = self.escolher_proximo()
            self.mudar(novo)
            if novo == "comer":
                self.balao(icone="peixe")
            elif novo == "dormir":
                self.balao(icone="zzz")
            elif novo == "perseguir":
                self.balao("!", ticks=25)

        # pede o que precisa de vez em quando
        if self.estado in ("andar", "parado") and self.balao_ticks == 0 and random.random() < 0.004:
            if self.fome < p["limite_pedir"]:
                self.balao(icone="peixe", ticks=60)
            elif self.energia < 30:
                self.balao(icone="zzz", ticks=60)
            elif self.diversao < 30:
                self.balao(icone="novelo", ticks=60)

        if self.estado not in ("arrastando", "caindo"):
            self.y = self.base - ALTURA

        for part in self.particulas:
            part["x"] += part["vx"]
            part["y"] += part["vy"]
            part["vida"] -= 1
        self.particulas = [part for part in self.particulas if part["vida"] > 0]
        if self.balao_ticks:
            self.balao_ticks -= 1

        self.root.geometry(f"+{int(self.x)}+{int(self.y)}")

    # ------------------------------------------------------------- desenho
    def sprite(self, nome, x, y_base, espelhar=False):
        """Desenha um sprite com o centro de baixo em (x, y_base)."""
        self.cv.create_image(int(x), int(y_base), image=self.imgs[(nome, espelhar)], anchor="s")

    def pose(self):
        """Escolhe o sprite do momento. Retorna (nome, deslocamento x, deslocamento y)."""
        e, f, t = self.estado, self.frame, self.ticks_estado
        if e in ("andar", "perseguir"):
            passo = 4 if e == "andar" else 2
            return ("lado1" if (f // passo) % 2 == 0 else "lado2"), 0, 0
        if e == "brincar":
            if (f // 30) % 2:   # pulinhos
                return "lado2", 0, -E * int(abs(math.sin(f * 0.21)) * 4)
            return "lado1", 0, 0
        if e == "dormir":
            return "dormindo", 0, 0
        if e == "comer":
            return "frente_feliz", 0, (-E if (f // 6) % 2 else 0)
        if e == "reagir":
            prog = min(1.0, t / max(1, self.duracao) * 2)
            oy = -E * round(math.sin(prog * math.pi) * 5)
            return ("frente_surpreso" if t < 12 else "frente_feliz"), 0, oy
        if e == "bravo":
            return "frente_bravo", random.choice((-2, 2)), 0
        if e == "carinho":
            return "frente_feliz", 0, 0
        if e in ("caindo", "arrastando"):
            return "frente_surpreso", 0, 0
        return ("frente_piscando" if f % 90 < 3 else "frente_normal"), 0, 0

    def desenhar(self):
        cv = self.cv
        cv.delete("all")
        nome, ox, oy = self.pose()
        espelhar = self.direcao < 0
        grade = self.sprites[nome]
        w, h = len(grade[0]), len(grade)
        xc, yb = CX + ox, CHAO + oy

        # posição da cabeça (para balão, partículas e tigela)
        tipo = nome.split("_")[0].rstrip("12")
        col = COLUNA_CABECA.get(tipo, w / 2)
        esquerda = xc - w * E / 2
        hx = esquerda + ((w - col) if espelhar else col) * E
        self.cabeca = (hx, yb - h * E)

        self.sprite(nome, xc, yb, espelhar)

        if self.estado == "comer":
            self.sprite("tigela", hx, CHAO)
        elif self.estado == "brincar":
            quique = E * int(abs(math.sin(self.frame * 0.18)) * 6)
            self.sprite("novelo", CX + self.direcao * 14 * E, CHAO - quique)

        for part in self.particulas:
            if part["tipo"] == "nhac":
                cv.create_text(part["x"], part["y"], text="nhac", fill="#08020C", font=("Consolas", 8, "bold"))
            else:
                self.sprite(part["tipo"], part["x"], part["y"])

        self.desenhar_balao()

    def desenhar_balao(self):
        if not self.balao_ticks:
            return
        cv = self.cv
        bx = self.cabeca[0]
        # conteúdo: som (texto) e/ou ícone, lado a lado
        x = bx
        if self.balao_texto:
            t = cv.create_text(x, 16, text=self.balao_texto, fill=self.balao_cor,
                               font=FONTE, anchor="w", tags="conteudo")
            x = cv.bbox(t)[2] + 3
        if self.balao_icone:
            cv.create_image(x, 16, image=self.imgs[(self.balao_icone, "icone")],
                            anchor="w", tags="conteudo")
        x1, y1, x2, y2 = cv.bbox("conteudo")
        centro = bx - (x1 + x2) / 2
        x1, x2 = x1 + centro, x2 + centro
        desloc = max(0, 4 - (x1 - 6)) - max(0, (x2 + 6) - (LARGURA - 4))
        cv.move("conteudo", centro + desloc, 0)
        x1, x2 = x1 + desloc, x2 + desloc
        ponta = min(max(bx, x1 + 4), x2 - 4)
        # balão quadradinho, no estilo pixel
        cv.create_rectangle(ponta - 3, y2 + 2, ponta + 3, y2 + 8, fill="white", outline="")
        cv.create_line(ponta - 4, y2 + 3, ponta - 4, y2 + 9, ponta + 4, y2 + 3, fill="#08020C", width=2)
        cv.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 3, fill="white", outline="#08020C", width=2)
        cv.tag_raise("conteudo")

    # ------------------------------------------------------------- loop
    def loop(self):
        self.frame += 1
        self.atualizar()
        self.desenhar()
        self.root.after(INTERVALO_MS, self.loop)

    def rodar(self):
        self.root.mainloop()


if __name__ == "__main__":
    GatoDesktop().rodar()