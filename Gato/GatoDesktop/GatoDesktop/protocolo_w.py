"""
Protocolo W — modo secreto do Gato de Desktop (brincadeira).

Nada aqui mexe no computador: só mostra janelinhas, fotos e mensagens, e
tudo some ao desativar (botão direito no gato -> PROTOCOLO W -> Desativar) ou,
sem o questionário, em botão direito -> Encerrar Protocolo W agora.
Ele só começa pelo menu e nunca volta sozinho ao reabrir o gato.

Para mandar a versão "normal" do gato, sem o segredo, é só apagar este
arquivo e o protocolo_w_midia.py antes de gerar o .exe.
"""

import base64
import os
import random
import tempfile
import threading
import time
import tkinter as tk

from protocolo_w_midia import AUDIO_DURACAO, AUDIO_MP3, FOTOS, MEME, ROSTO

# --------------------------------------------------------------- textos
FRASES_GATO = ["Wendel está observando", "Sim, Wendel.", "Ordem recebida.",
               "Entendido, chefe.", "Wendel está observando"]
FRASES_CLIQUE = ["Não questione o protocolo", "Wendel aprova sua escolha."]
FRASES_AVISO = ["Wendel está em todo lugar.", "O gato sabe demais."]
PASSOS_INSTALACAO = [
    "Desempacotando o Wendel...",
    "Copiando fotos do Wendel...",
    "Reprogramando o gato...",
    "Ensinando o gato a obedecer...",
    "Removendo o livre-arbítrio do gato...",
    "Finalizando...",
]
CLIQUES_EASTER_EGG = 5

# ----------------------------------------------- questionário para desativar
# Cada opção: (texto, reação). Reações especiais:
#   "CERTA"  resposta certa (vai para a próxima pergunta)
#   "FOTO"   aparece mais uma foto do Wendel
#   "GABS"   muda conforme ela já ter escolhido "Gabs" antes ou não
#   None     mensagem de erro genérica (sorteada de RESPOSTAS_ERRADAS)
#   texto    essa mensagem
PERGUNTAS = [
    ("Qual a pessoa mais linda que você conhece?", [
        ("Lailson", "CERTA"),
        ("Gabs", "Talvez chega perto mas, não"),
        ("Crys", None),
        ("Wendel", "FOTO"),
    ]),
    ("Qual o melhor programador do mundo?", [
        ("Lailson", "CERTA"),
        ("Elon Musk", None),
        ("Alan Turing", None),
        ("Mark Zuckerberg", None),
    ]),
    ("Qual a pessoa mais maravilhosa e incrível do mundo?", [
        ("Lailson", "CERTA"),
        ("Lula", "Velho gente boa mas melhor que eu? Nem fudendo"),
        ("Bolsonaro", None),
        ("Bucky Barnes", "Ai que fofo olha as apaixonites dela"),
    ]),
    ("Qual a pessoa mais foda do grupinho?", [
        ("Lailson", "CERTA"),
        ("Gabs", "GABS"),
        ("Crys", None),
        ("Wendel", None),
        ("Ray", None),
        ("Taiwan", None),
        ("Gostoso do Bruno", None),
        ("Mary Jane", None),
        ("Miguelito", None),
    ]),
]
GABS_DE_NOVO = "De novo fia? Autoestima ta como"
GABS_PRIMEIRA = "Talvez chega perto mas, não"
RESPOSTAS_ERRADAS = ["Errado. O protocolo continua ativo.",
                     "Resposta incorreta. Wendel está decepcionado.",
                     "Não. Tente de novo.",
                     "O gato discorda."]
VOLTAR_AO_INICIO_SE_ERRAR = False   # True = errou, volta para a pergunta 1

# ---------------------------------------------------------------- tempos (s)
INTERVALO_FOTOS = (2.5, 7)        # tempo entre uma foto e outra
DURACAO_FOTO = (7, 13)            # quanto tempo cada foto fica na tela
MAX_FOTOS = 7                     # máximo de fotos ao mesmo tempo
CHANCE_RAJADA = 0.2               # chance de vir várias fotos de uma vez
INTERVALO_AVISOS = (35, 75)
INTERVALO_BALOES = (15, 35)
INTERVALO_ENCARAR = (40, 80)
INTERVALO_ORDENS = (45, 90)
TEMPO_ESCAPATORIA = 120   # depois disso aparece "Não há escapatória."

# ---------------------------------------------------------------- visual
TRANSP = "#FF00FE"
VERMELHO = "#FF2D2D"
VERDE = "#39FF6A"
FUNDO = "#0B0B0D"
TEXTO = "#F2F2F2"
FONTE = "Consolas"


def _agora():
    return time.time()


def bipes(notas):
    """Toca bipes curtos sem travar o gato (só no Windows)."""
    def tocar():
        try:
            import winsound
            for freq, dur in notas:
                winsound.Beep(freq, dur)
        except Exception:
            pass
    threading.Thread(target=tocar, daemon=True).start()


_ALIAS = "wendel_risada"
_arquivo_audio = None     # mp3 temporário, apagado em parar_audio()


def _mci(comando):
    import ctypes
    ctypes.windll.winmm.mciSendStringW(comando, None, 0, None)


def tocar_audio():
    global _arquivo_audio
    parar_audio()
    try:
        fd, _arquivo_audio = tempfile.mkstemp(prefix="gato_", suffix=".mp3")
        with os.fdopen(fd, "wb") as f:
            f.write(base64.b64decode(AUDIO_MP3))
        _mci(f'open "{_arquivo_audio}" type mpegvideo alias {_ALIAS}')
        _mci(f"play {_ALIAS}")
    except Exception:
        pass


def parar_audio():
    global _arquivo_audio
    if not _arquivo_audio:
        return
    try:
        _mci(f"close {_ALIAS}")
        os.remove(_arquivo_audio)
    except Exception:
        pass
    _arquivo_audio = None


class ProtocoloW:
    def __init__(self, gato):
        self.g = gato
        self.root = gato.root
        self.ativo = False                       # só liga pelo menu (ativar)
        self.segundos = 0.0
        self.ocupado = False                     # durante as telas de ativar/desativar
        self.aviso_escapatoria = False
        self._imgs = {}
        self._janelas = set()
        self._fotos = []
        self._quiz = None
        self._escolhas = []
        self._avisos = []
        self._cliques = []
        self._ultimo = _agora()
        self._agendar()

    # ------------------------------------------------------------ utilidades
    def _agendar(self):
        t = _agora()
        self.prox_foto = t + random.uniform(6, 14)
        self.prox_aviso = t + random.uniform(25, 45)
        self.prox_balao = t + random.uniform(10, 20)
        self.prox_encarar = t + random.uniform(*INTERVALO_ENCARAR)
        self.prox_ordem = t + random.uniform(*INTERVALO_ORDENS)

    def _img(self, chave, dados):
        if chave not in self._imgs:
            self._imgs[chave] = tk.PhotoImage(data=dados)
        return self._imgs[chave]

    def tempo(self):
        s = int(self.segundos)
        return f"{s // 3600:02d}:{s % 3600 // 60:02d}:{s % 60:02d}"

    def _area(self):
        return self.g.esq, self.g.topo, self.g.dir_tela, self.g.base

    def _janela(self, bg=TRANSP, transparente=True):
        w = tk.Toplevel(self.root)
        w.overrideredirect(True)
        w.attributes("-topmost", True)
        w.config(bg=bg)
        if transparente:
            try:
                w.attributes("-transparentcolor", TRANSP)
            except tk.TclError:
                pass
        self._janelas.add(w)
        return w

    def _fechar(self, w):
        self._janelas.discard(w)
        if w in self._avisos:
            self._avisos.remove(w)
        if w in self._fotos:
            self._fotos.remove(w)
        if w is self._quiz:
            self._quiz = None
        try:
            w.destroy()
        except tk.TclError:
            pass

    @staticmethod
    def _mostrar(lbl, img):
        try:
            lbl.config(image=img)
        except tk.TclError:
            pass

    def _tela(self, w, h, borda):
        """Janela escura no meio da tela, com borda colorida."""
        win = self._janela(bg=borda, transparente=False)
        x = (self.root.winfo_screenwidth() - w) // 2
        y = (self.root.winfo_screenheight() - h) // 2
        win.geometry(f"{w}x{h}+{x}+{y}")
        win.pos = (x, y)
        cv = tk.Canvas(win, width=w - 6, height=h - 6, bg=FUNDO, highlightthickness=0)
        cv.pack(padx=3, pady=3)
        return win, cv, w - 6, h - 6

    def _tremer(self, win, vezes=12, forca=8):
        x, y = win.pos

        def passo(k=0):
            if win not in self._janelas:
                return
            if k >= vezes:
                win.geometry(f"+{x}+{y}")
                return
            win.geometry(f"+{x + random.randint(-forca, forca)}+{y + random.randint(-forca, forca)}")
            win.after(40, passo, k + 1)
        passo()

    # ------------------------------------------------- integração com o gato
    def tick(self):
        """Chamado a cada quadro pelo gato."""
        agora = _agora()
        dt, self._ultimo = agora - self._ultimo, agora
        if not self.ativo or self.ocupado:
            return
        self.segundos += min(dt, 1.0)

        if agora >= self.prox_foto:
            if random.random() < CHANCE_RAJADA:
                self.rajada()
            else:
                self.mostrar_foto()
            self.prox_foto = agora + random.uniform(*INTERVALO_FOTOS)

        if agora >= self.prox_aviso:
            if not self.aviso_escapatoria and self.segundos > TEMPO_ESCAPATORIA:
                self.aviso_escapatoria = True
                texto = "Não há escapatória."
            elif random.random() < 0.3:
                texto = f"Tempo sob influência do Wendel: {self.tempo()}"
            else:
                texto = random.choice(FRASES_AVISO)
            self.aviso(texto)
            self.prox_aviso = agora + random.uniform(*INTERVALO_AVISOS)

        g = self.g
        livre = g.estado in ("andar", "parado", "brincar") and g.balao_ticks == 0
        if not livre:
            return
        if agora >= self.prox_encarar:            # para tudo e encara a tela
            g.mudar("encarar")
            g.balao("...", ticks=70)
            self.prox_encarar = agora + random.uniform(*INTERVALO_ENCARAR)
        elif agora >= self.prox_ordem:            # "recebe uma ordem" e sai correndo
            g.balao("Ordem recebida.", ticks=40)
            g.direcao = random.choice((-1, 1))
            g.mudar("andar", 90)
            g.turbo = 90
            self.prox_ordem = agora + random.uniform(*INTERVALO_ORDENS)
        elif agora >= self.prox_balao:
            g.balao(random.choice(FRASES_GATO), ticks=70)
            self.prox_balao = agora + random.uniform(*INTERVALO_BALOES)

    def ao_clicar(self):
        """Retorna True se o protocolo cuidou do clique."""
        if not self.ativo or self.ocupado:
            return False
        agora = _agora()
        self._cliques = [t for t in self._cliques if agora - t < 2.5] + [agora]
        g = self.g
        g.mudar("parado", 40) if g.estado == "dormir" else g.mudar("reagir")
        if len(self._cliques) >= CLIQUES_EASTER_EGG:
            self._cliques.clear()
            g.balao("Wendel", ticks=60)
        else:
            g.balao(random.choice(FRASES_CLIQUE), ticks=55)
        return True

    def desenhar_rosto(self, cv, hx, topo_cabeca, escala):
        """Desenha a foto do Wendel na cabeça do gato. Retorna quanto ela sobe."""
        if not self.ativo:
            return 0
        esc = min(ROSTO, key=lambda k: abs(k - escala))
        img = self._img(("rosto", esc), ROSTO[esc])
        cv.create_image(int(hx), int(topo_cabeca + 3 * escala), image=img, anchor="s")
        return 5 * escala

    # ------------------------------------------------------- fotos e avisos
    def rajada(self, quantas=None):
        """Várias fotos seguidas, uma atrás da outra."""
        for k in range(quantas or random.randint(3, 5)):
            self.root.after(k * 280, self.mostrar_foto)

    def _posicao_livre(self, w, h):
        """Lugar aleatório na tela que não tampe o questionário."""
        esq, topo, dir_, base = self._area()
        proibido = None
        if self._quiz is not None:
            try:
                q = self._quiz
                proibido = (q.winfo_x(), q.winfo_y(), q.winfo_x() + q.winfo_width(),
                            q.winfo_y() + q.winfo_height())
            except tk.TclError:
                pass
        for _ in range(15):
            x = random.randint(esq, max(esq, dir_ - w))
            y = random.randint(topo, max(topo, base - h))
            if not proibido or (x + w < proibido[0] or x > proibido[2]
                                or y + h < proibido[1] or y > proibido[3]):
                break
        return x, y

    def mostrar_foto(self):
        if not self.ativo or len(self._fotos) >= MAX_FOTOS:
            return
        i = random.randrange(len(FOTOS))
        variacoes = FOTOS[i]
        v = random.randrange(len(variacoes))
        quadros = [self._img(("foto", i, v, k), d) for k, d in enumerate(variacoes[v])]
        cheias = [self._img(("foto", i, vv, len(q) - 1), q[-1]) for vv, q in enumerate(variacoes)]
        w = max(c.width() for c in cheias)
        h = max(c.height() for c in cheias)
        x, y = self._posicao_livre(w, h)

        win = self._janela()
        win.geometry(f"{w}x{h}+{x}+{y}")
        lbl = tk.Label(win, bg=TRANSP, bd=0, highlightthickness=0)
        lbl.place(relx=0.5, rely=0.5, anchor="center")
        self._fotos.append(win)
        estado = {"saindo": False}

        # o gato e o questionário ficam sempre por cima das fotos
        self.root.lift()
        if self._quiz is not None:
            self._quiz.lift()

        for k, q in enumerate(quadros):                      # entra com zoom
            win.after(k * 60, self._mostrar, lbl, q)

        if random.random() < 0.3:                            # às vezes fica dançando
            def dancar(n=0):
                if win in self._janelas and not estado["saindo"]:
                    self._mostrar(lbl, cheias[n % len(cheias)])
                    win.after(170, dancar, n + 1)
            win.after(len(quadros) * 60, dancar)

        def sumir():
            if win not in self._janelas:
                return
            estado["saindo"] = True
            for k, q in enumerate(reversed(quadros)):        # sai com zoom
                win.after(k * 60, self._mostrar, lbl, q)
            win.after(len(quadros) * 60, self._fechar, win)
        win.after(int(random.uniform(*DURACAO_FOTO) * 1000), sumir)

    def aviso(self, texto, segundos=5):
        """Notificação falsa no canto da tela."""
        win = self._janela(bg=VERMELHO, transparente=False)
        caixa = tk.Frame(win, bg=FUNDO)
        caixa.pack(padx=2, pady=2)
        tk.Label(caixa, text="⚠ WENDEL.EXE", fg=VERMELHO, bg=FUNDO, font=(FONTE, 10, "bold"),
                 anchor="w").pack(fill="x", padx=12, pady=(8, 0))
        tk.Label(caixa, text=texto, fg=TEXTO, bg=FUNDO, font=(FONTE, 10), anchor="w",
                 justify="left", wraplength=290, width=36).pack(fill="x", padx=12, pady=(2, 10))
        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        esq, topo, dir_, base = self._area()
        acima = sum(a.winfo_reqheight() + 8 for a in self._avisos)
        win.geometry(f"+{dir_ - w - 12}+{base - h - 12 - acima}")
        self._avisos.append(win)
        win.bind("<Button-1>", lambda e: self._fechar(win))
        win.after(int(segundos * 1000), self._fechar, win)
        bipes([(1200, 60)])

    # ------------------------------------------------------------- ativação
    def ativar(self):
        if self.ativo or self.ocupado:
            return
        self.ocupado = True
        bipes([(880, 110), (660, 110), (988, 110), (440, 300)])
        win, cv, W, H = self._tela(480, 270, VERMELHO)

        def piscar(n=0):
            cv.delete("all")
            cv.create_text(W / 2, H / 2 - 30, text="PROTOCOLO W", fill=VERMELHO, font=(FONTE, 30, "bold"))
            if n % 2 == 0:
                cv.create_text(W / 2, H / 2 + 25, text="ATIVADO", fill=TEXTO, font=(FONTE, 20, "bold"))
            if n < 8:
                win.after(280, piscar, n + 1)
            else:
                instalar()

        def instalar():
            prog = {"p": 0.0, "travado": 0}

            def quadro():
                p = prog["p"]
                cv.delete("all")
                cv.create_text(W / 2, 50, text="Instalando WENDEL.EXE", fill=VERDE, font=(FONTE, 16, "bold"))
                passo = PASSOS_INSTALACAO[min(len(PASSOS_INSTALACAO) - 1, int(p / 100 * len(PASSOS_INSTALACAO)))]
                cv.create_text(W / 2, 108, text=passo, fill=TEXTO, font=(FONTE, 10))
                x1, x2 = 40, W - 40
                cv.create_rectangle(x1, 140, x2, 164, outline=VERDE, width=2)
                cv.create_rectangle(x1 + 4, 144, x1 + 4 + (x2 - x1 - 8) * p / 100, 160, fill=VERDE, outline="")
                cv.create_text(W / 2, 190, text=f"{int(p)}%", fill=VERDE, font=(FONTE, 11, "bold"))
                if p >= 100:
                    win.after(500, instalado)
                    return
                if p >= 98 and prog["travado"] < 22:      # trava no 99% pra dar suspense
                    prog["travado"] += 1
                    prog["p"] = 99
                else:
                    prog["p"] = min(100, p + random.uniform(0.6, 3.5))
                win.after(70, quadro)
            quadro()

        def instalado():
            cv.delete("all")
            cv.create_text(W / 2, 80, text="WENDEL.EXE\nFOI INSTALADO.", fill=VERMELHO,
                           font=(FONTE, 22, "bold"), justify="center")
            cv.create_text(W / 2, 180, text="Seu gato agora trabalha\npara outra pessoa.", fill=TEXTO,
                           font=(FONTE, 12), justify="center")
            bipes([(523, 120), (659, 120), (784, 250)])
            win.after(3800, aviso_final)

        def aviso_final():
            cv.delete("all")
            cv.create_text(W / 2, H / 2, text="Você não deveria\nter feito isso.", fill=VERMELHO,
                           font=(FONTE, 18, "bold"), justify="center")
            self._tremer(win)
            win.after(2600, terminar)

        def terminar():
            self._fechar(win)
            self.ocupado = False
            self.ativo = True
            self.segundos = 0
            self.aviso_escapatoria = False
            self._agendar()
            self.prox_foto = _agora() + 6
            self.root.after(1500, self.rajada, 4)
            self.g.balao("Wendel está observando", ticks=80)

        piscar()

    # ---------------------------------------------------------- desativação
    def encerrar_agora(self):
        """Para tudo na hora, em qualquer etapa e sem questionário."""
        self.ativo = self.ocupado = False
        for w in list(self._janelas):     # os timers de cada janela morrem com ela
            self._fechar(w)
        parar_audio()
        self.g.turbo = self.g.balao_ticks = 0
        if self.g.estado == "encarar":
            self.g.mudar("parado", 40)

    def desativar(self):
        """Menu 'Desativar': antes, tem que passar pelo questionário."""
        if not self.ativo or self.ocupado:
            return
        if self._quiz is not None:
            self._quiz.lift()
            return
        self._escolhas = []
        self._pergunta(0)

    def _pergunta(self, n):
        if self._quiz is not None:
            self._fechar(self._quiz)
        if not self.ativo:
            return
        texto, opcoes = PERGUNTAS[n]
        win = self._janela(bg=VERMELHO, transparente=False)
        self._quiz = win
        caixa = tk.Frame(win, bg=FUNDO)
        caixa.pack(padx=3, pady=3)
        tk.Label(caixa, text="PROTOCOLO W  —  VERIFICAÇÃO DE SEGURANÇA", fg=VERMELHO, bg=FUNDO,
                 font=(FONTE, 11, "bold")).pack(padx=20, pady=(14, 2))
        tk.Label(caixa, text=f"Para desativar, responda corretamente.   ({n + 1}/{len(PERGUNTAS)})",
                 fg="#9A9A9A", bg=FUNDO, font=(FONTE, 9)).pack(padx=20)
        tk.Label(caixa, text=texto, fg=TEXTO, bg=FUNDO, font=(FONTE, 13, "bold"),
                 wraplength=460, justify="center").pack(padx=20, pady=(16, 12))

        grade = tk.Frame(caixa, bg=FUNDO)
        grade.pack(padx=20)
        colunas = 2 if len(opcoes) > 4 else 1
        botoes = []
        resposta = tk.Label(caixa, text=" ", fg=VERMELHO, bg=FUNDO, font=(FONTE, 10, "bold"),
                            wraplength=460, justify="center")
        for k, (nome, reacao) in enumerate(opcoes):
            b = tk.Label(grade, text=f"{chr(65 + k)})  {nome}", fg=TEXTO, bg="#1C1C21",
                         font=(FONTE, 11), anchor="w", padx=14, pady=7, width=22 if colunas == 2 else 40,
                         cursor="hand2")
            b.grid(row=k // colunas, column=k % colunas, padx=4, pady=3, sticky="we")
            b.bind("<Enter>", lambda e, b=b: b.config(bg="#3A1418"))
            b.bind("<Leave>", lambda e, b=b: b.config(bg="#1C1C21"))
            b.bind("<Button-1>", lambda e, nome=nome, reacao=reacao:
                   self._responder(n, nome, reacao, resposta, botoes))
            botoes.append(b)
        resposta.pack(padx=20, pady=(12, 4))
        sair = tk.Label(caixa, text="cancelar", fg="#666666", bg=FUNDO, font=(FONTE, 8, "underline"),
                        cursor="hand2")
        sair.pack(pady=(0, 10))
        sair.bind("<Button-1>", lambda e: self._cancelar_quiz())

        win.update_idletasks()
        w, h = win.winfo_reqwidth(), win.winfo_reqheight()
        win.geometry(f"+{(self.root.winfo_screenwidth() - w) // 2}+{(self.root.winfo_screenheight() - h) // 2}")
        win.lift()

    def _responder(self, n, nome, reacao, resposta, botoes):
        if self._quiz is None:
            return
        ja_escolheu = nome in self._escolhas
        self._escolhas.append(nome)
        if reacao == "CERTA":
            resposta.config(text="Correto.", fg=VERDE)
            for b in botoes:
                b.unbind("<Button-1>")
            bipes([(880, 90), (1175, 140)])
            if n + 1 < len(PERGUNTAS):
                self._quiz.after(800, self._pergunta, n + 1)
            else:
                self._quiz.after(800, self._encerrar)
            return
        if reacao == "FOTO":
            texto = "Wendel ficou lisonjeado."
            self.rajada(2)
        elif reacao == "GABS":
            texto = GABS_DE_NOVO if ja_escolheu else GABS_PRIMEIRA
        else:
            texto = reacao or random.choice(RESPOSTAS_ERRADAS)
        resposta.config(text=texto, fg=VERMELHO)
        bipes([(220, 180)])
        if VOLTAR_AO_INICIO_SE_ERRAR and n > 0:
            self._quiz.after(1400, self._pergunta, 0)

    def _cancelar_quiz(self):
        if self._quiz is not None:
            self._fechar(self._quiz)
        self.aviso("Desistiu? Sábia decisão.")

    def _encerrar(self):
        if self._quiz is not None:
            self._fechar(self._quiz)
        if not self.ativo or self.ocupado:
            return
        self.ocupado = True
        tempo = self.tempo()
        self.ativo = False
        for w in list(self._janelas):
            self._fechar(w)
        self.g.balao_ticks = 0
        win, cv, W, H = self._tela(480, 270, VERDE)
        prog = {"p": 0}

        def encerrando():
            cv.delete("all")
            cv.create_text(W / 2, 75, text="PROTOCOLO\nENCERRADO", fill=VERDE,
                           font=(FONTE, 24, "bold"), justify="center")
            cv.create_text(W / 2, 150, text="Restaurando o gato...", fill=TEXTO, font=(FONTE, 10))
            x1, x2 = 40, W - 40
            cv.create_rectangle(x1, 175, x2, 195, outline=VERDE, width=2)
            cv.create_rectangle(x1 + 4, 179, x1 + 4 + (x2 - x1 - 8) * prog["p"] / 100, 191,
                                fill=VERDE, outline="")
            if prog["p"] < 100:
                prog["p"] += 4
                win.after(50, encerrando)
            else:
                win.after(1000, achou)

        def achou(n=0):
            cv.delete("all")
            cv.create_text(W / 2, H / 2, text="VOCÊ ACHOU QUE\nTINHA ACABADO?",
                           fill=VERMELHO if n % 2 == 0 else TEXTO,
                           font=(FONTE, 22, "bold"), justify="center")
            if n == 0:
                self._tremer(win, 20, 10)
                bipes([(330, 150), (262, 150), (196, 400)])
            if n < 9:
                win.after(260, achou, n + 1)
            else:
                self._fechar(win)
                self._tela_final(tempo)

        encerrando()

    def _tela_final(self, tempo):
        meme = self._img("meme", MEME)
        w, h = meme.width() + 40, meme.height() + 150
        win, cv, W, H = self._tela(w, h, VERMELHO)
        cv.create_image(W / 2, 17, image=meme, anchor="n")
        y = meme.height() + 42
        cv.create_text(W / 2, y, text="Wendel agradece sua participação.", fill=TEXTO,
                       font=(FONTE, 12, "bold"))
        cv.create_text(W / 2, y + 28, text="WendelVirus.exe foi encerrado com sucesso.", fill=VERDE,
                       font=(FONTE, 10))
        cv.create_text(W / 2, y + 54, text=f"Tempo sob influência do Wendel: {tempo}", fill=VERMELHO,
                       font=(FONTE, 10, "bold"))
        cv.create_text(W / 2, y + 84, text="(clique para fechar)", fill="#777777", font=(FONTE, 8))
        self._tremer(win, 10, 12)
        tocar_audio()
        fechado = {"ok": False}

        def fechar(e=None):
            if fechado["ok"]:
                return
            fechado["ok"] = True
            parar_audio()
            self._fechar(win)
            self.ocupado = False
            self.g.miar("clique", 40)

        win.bind("<Button-1>", fechar)
        win.after(int(max(9, AUDIO_DURACAO + 6) * 1000), fechar)
