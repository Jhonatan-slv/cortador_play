"""Cortador Play — transforma vídeos editados em cortes verticais para Shorts, TikTok e Reels."""
import os
import sys
import tempfile
import threading
import traceback
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image

import cortes_core as cc

PINK, CYAN, YEL = "#ff3cc8", "#00e6ff", "#ffd21e"
BG, CARD = "#120a24", "#1d1238"

ctk.set_appearance_mode("dark")

if sys.platform == "win32":
    # faz a barra de tarefas mostrar o ícone do Cortador (e não o do Python)
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JhowPlay.CortadorPlay.1")
    except Exception:
        pass


class App(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("Cortador Play")
        self.geometry("1120x800")
        self.minsize(1020, 720)
        self.configure(fg_color=BG)
        ico = os.path.join(cc.RES, "icone.ico")
        if sys.platform == "win32" and os.path.exists(ico):
            def por_icone():
                try:
                    self.iconbitmap(ico)
                except Exception:
                    pass
            por_icone()
            self.after(300, por_icone)  # o customtkinter troca o ícone logo depois de abrir
        self.video = None
        self.total = 0
        self.saida = None
        self.segs, self.checks = [], []
        self.ocupado = False
        self.cancelar = False
        self.legendador = None
        self.cam_box = None
        self.cam_video = None
        self.cam_buscando = False
        self.tmpdir = tempfile.mkdtemp(prefix="cortador_")
        self._montar()
        self.after(1500, self.checar_atualizacao)

    # ------------------------------------------------------------ interface
    def _card(self, pai, titulo):
        f = ctk.CTkFrame(pai, fg_color=CARD, corner_radius=14)
        f.pack(fill="x", padx=10, pady=6)
        ctk.CTkLabel(f, text=titulo, font=ctk.CTkFont(size=15, weight="bold"), text_color=CYAN).pack(anchor="w", padx=14, pady=(10, 4))
        return f

    def _linha(self, pai, pady=4):
        l = ctk.CTkFrame(pai, fg_color="transparent")
        l.pack(anchor="w", padx=14, pady=pady)
        return l

    def _montar(self):
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=16, pady=(12, 0))
        ctk.CTkLabel(topo, text="✂  CORTADOR", font=ctk.CTkFont(size=28, weight="bold"), text_color="white").pack(side="left")
        ctk.CTkLabel(topo, text=" PLAY", font=ctk.CTkFont(size=28, weight="bold"), text_color=PINK).pack(side="left")
        ctk.CTkLabel(topo, text=f"Shorts • TikTok • Reels  (1080x1920)   v{cc.VERSAO}", text_color="#b9a8e8").pack(side="right")

        corpo = ctk.CTkFrame(self, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=4, pady=4)
        esq = ctk.CTkScrollableFrame(corpo, fg_color="transparent", width=480)
        esq.pack(side="left", fill="y")
        dir_ = ctk.CTkFrame(corpo, fg_color="transparent")
        dir_.pack(side="left", fill="both", expand=True)

        # 1. vídeo
        c = self._card(esq, "1. Vídeo")
        ctk.CTkButton(c, text="📂  Escolher vídeo", fg_color=PINK, hover_color="#c42a99", command=self.escolher).pack(anchor="w", padx=14)
        l = self._linha(c, (8, 2))
        self.url = ctk.CTkEntry(l, width=300, placeholder_text="ou cole um link do YouTube (vídeo ou live)")
        self.url.pack(side="left")
        self.bt_baixar = ctk.CTkButton(l, text="⬇  Baixar", width=100, fg_color=CYAN, hover_color="#00b5c9",
                                       text_color="#120a24", command=self.baixar)
        self.bt_baixar.pack(side="left", padx=8)
        self.lb_video = ctk.CTkLabel(c, text="Nenhum vídeo escolhido", text_color="#cfc3f5", wraplength=430, justify="left")
        self.lb_video.pack(anchor="w", padx=14, pady=(6, 4))
        ctk.CTkButton(c, text="📁  Pasta dos cortes", fg_color="#3a2a6a", hover_color="#4b3a85", command=self.escolher_saida).pack(anchor="w", padx=14)
        self.lb_saida = ctk.CTkLabel(c, text="(automático: pasta 'Cortes' ao lado do vídeo)", text_color="#9d8fc7", wraplength=430, justify="left")
        self.lb_saida.pack(anchor="w", padx=14, pady=(4, 12))

        # 2. modo
        c = self._card(esq, "2. Como cortar")
        self.modo = ctk.CTkSegmentedButton(c, values=["Vídeo completo", "Melhores momentos"], command=self.mudou_modo,
                                           selected_color=PINK, selected_hover_color="#c42a99")
        self.modo.set("Vídeo completo")
        self.modo.pack(anchor="w", padx=14)
        self.lb_modo = ctk.CTkLabel(c, text="", text_color="#cfc3f5", wraplength=430, justify="left")
        self.lb_modo.pack(anchor="w", padx=14, pady=(6, 2))
        self.lin_qtd = ctk.CTkFrame(c, fg_color="transparent")
        ctk.CTkLabel(self.lin_qtd, text="Quantos cortes:").pack(side="left")
        self.qtd = ctk.CTkSlider(self.lin_qtd, from_=1, to=20, number_of_steps=19, width=200, progress_color=PINK,
                                 button_color=PINK, command=lambda v: self.lb_qtd.configure(text=str(int(v))))
        self.qtd.set(8)
        self.qtd.pack(side="left", padx=8)
        self.lb_qtd = ctk.CTkLabel(self.lin_qtd, text="8", width=30)
        self.lb_qtd.pack(side="left")
        l = self._linha(c)
        ctk.CTkLabel(l, text="Duração de cada corte:").pack(side="left")
        self.dur = ctk.CTkSegmentedButton(l, values=["15s", "30s", "60s", "90s"], command=lambda _=None: self.limpar_lista(),
                                          selected_color=CYAN, selected_hover_color="#00b5c9")
        self.dur.set("15s")
        self.dur.pack(side="left", padx=8)
        l = self._linha(c, (4, 12))
        ctk.CTkLabel(l, text="Pular início (s):").pack(side="left")
        self.pini = ctk.CTkEntry(l, width=55)
        self.pini.insert(0, "8")
        self.pini.pack(side="left", padx=(6, 16))
        ctk.CTkLabel(l, text="Pular fim (s):").pack(side="left")
        self.pfim = ctk.CTkEntry(l, width=55)
        self.pfim.insert(0, "20")
        self.pfim.pack(side="left", padx=6)

        # 3. formato
        c = self._card(esq, "3. Formato vertical")
        self.layout = ctk.StringVar(value="blur")
        for txt, val in [("Jogo inteiro + fundo desfocado", "blur"), ("Tela cheia (corta as laterais)", "cheia"),
                         ("Tela dividida (jogo em cima, você embaixo)", "dividida")]:
            ctk.CTkRadioButton(c, text=txt, variable=self.layout, value=val, fg_color=PINK,
                               command=self.mudou_layout).pack(anchor="w", padx=14, pady=2)
        self.box_div = ctk.CTkFrame(c, fg_color="#150c2c", corner_radius=10)
        l = ctk.CTkFrame(self.box_div, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(l, text="Embaixo:").pack(side="left")
        self.baixo = ctk.CTkSegmentedButton(l, values=["Câmera automática", "Canto do vídeo", "Personagem"], command=lambda _=None: self.mudou_layout(),
                                            selected_color=CYAN, selected_hover_color="#00b5c9")
        self.baixo.set("Câmera automática")
        self.baixo.pack(side="left", padx=8)
        self.box_canto = ctk.CTkFrame(self.box_div, fg_color="transparent")
        l = ctk.CTkFrame(self.box_canto, fg_color="transparent")
        l.pack(anchor="w", pady=2)
        ctk.CTkLabel(l, text="Qual canto:").pack(side="left")
        self.canto = ctk.CTkOptionMenu(l, values=list(cc.CANTOS), fg_color="#3a2a6a", button_color="#4b3a85",
                                       command=lambda _=None: self.previa())
        self.canto.set("Superior direito")
        self.canto.pack(side="left", padx=8)
        l = ctk.CTkFrame(self.box_canto, fg_color="transparent")
        l.pack(anchor="w", pady=2)
        ctk.CTkLabel(l, text="Tamanho do recorte:").pack(side="left")
        self.ctam = ctk.CTkSlider(l, from_=15, to=60, number_of_steps=45, width=170, progress_color=CYAN, button_color=CYAN,
                                  command=lambda v: self.lb_ctam.configure(text=f"{int(v)}%"))
        self.ctam.set(28)
        self.ctam.bind("<ButtonRelease-1>", lambda e: self.previa())
        self.ctam.pack(side="left", padx=8)
        self.lb_ctam = ctk.CTkLabel(l, text="28%", width=40)
        self.lb_ctam.pack(side="left")
        self.lb_div = ctk.CTkLabel(self.box_div, text="", text_color="#9d8fc7", wraplength=400, justify="left")
        self.lb_div.pack(anchor="w", padx=10, pady=(0, 8))
        l = self._linha(c)
        self.lin_zoom = l
        ctk.CTkLabel(l, text="Zoom no jogo:").pack(side="left")
        self.zoom = ctk.CTkSlider(l, from_=100, to=180, number_of_steps=16, width=200, progress_color=CYAN, button_color=CYAN,
                                  command=lambda v: self.lb_zoom.configure(text=f"{int(v)}%"))
        self.zoom.set(100)
        self.zoom.bind("<ButtonRelease-1>", lambda e: self.previa())
        self.zoom.pack(side="left", padx=8)
        self.lb_zoom = ctk.CTkLabel(l, text="100%", width=45)
        self.lb_zoom.pack(side="left", pady=(0, 6))

        # 4. extras
        c = self._card(esq, "4. Extras")
        self.leg_on = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(c, text="Legendas automáticas (estilo TikTok)", variable=self.leg_on, fg_color=PINK).pack(anchor="w", padx=14, pady=2)
        ctk.CTkLabel(c, text="Deixa cada corte mais lento. Na 1ª vez baixa o leitor de fala (~150 MB).",
                     text_color="#9d8fc7", wraplength=390, justify="left").pack(anchor="w", padx=40)
        self.barra_on = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(c, text="Barra de progresso no topo", variable=self.barra_on, fg_color=PINK).pack(anchor="w", padx=14, pady=(8, 2))
        self.etq_on = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(c, text="Etiqueta no topo do vídeo", variable=self.etq_on, fg_color=PINK).pack(anchor="w", padx=14, pady=(8, 2))
        self.etq = ctk.CTkEntry(c, width=330, placeholder_text="Ex.: IT TAKES TWO")
        self.etq.pack(anchor="w", padx=40)
        ctk.CTkLabel(c, text="No modo 'Vídeo completo' ele soma ' • PARTE 1, 2, 3...' sozinho.",
                     text_color="#9d8fc7").pack(anchor="w", padx=40, pady=(2, 12))

        # direita: prévia + lista
        caixa = ctk.CTkFrame(dir_, fg_color=CARD, corner_radius=14)
        caixa.pack(fill="both", expand=True, padx=10, pady=6)
        cab = ctk.CTkFrame(caixa, fg_color="transparent")
        cab.pack(fill="x", padx=12, pady=(10, 4))
        ctk.CTkLabel(cab, text="5. Cortes", font=ctk.CTkFont(size=15, weight="bold"), text_color=CYAN).pack(side="left")
        self.bt_analisar = ctk.CTkButton(cab, text="🔍  Gerar lista", width=130, fg_color="#3a2a6a", hover_color="#4b3a85", command=self.analisar)
        self.bt_analisar.pack(side="right")
        ctk.CTkButton(cab, text="Desmarcar", width=90, fg_color="transparent", border_width=1, border_color="#5a4a8a",
                      command=lambda: [v.set(False) for v in self.checks]).pack(side="right", padx=4)
        ctk.CTkButton(cab, text="Marcar todos", width=100, fg_color="transparent", border_width=1, border_color="#5a4a8a",
                      command=lambda: [v.set(True) for v in self.checks]).pack(side="right", padx=4)
        meio = ctk.CTkFrame(caixa, fg_color="transparent")
        meio.pack(fill="both", expand=True, padx=8)
        self.prev = ctk.CTkLabel(meio, text="Prévia", width=200, height=356, fg_color="#0b0618", corner_radius=10)
        self.prev.pack(side="left", padx=6, pady=6, anchor="n")
        self.lista = ctk.CTkScrollableFrame(meio, fg_color="#0b0618", corner_radius=10)
        self.lista.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        ctk.CTkLabel(self.lista, text="Escolha o vídeo e clique em 'Gerar lista'.", text_color="#9d8fc7").pack(pady=20)

        baixo = ctk.CTkFrame(dir_, fg_color=CARD, corner_radius=14)
        baixo.pack(fill="x", padx=10, pady=6)
        self.barra = ctk.CTkProgressBar(baixo, progress_color=PINK)
        self.barra.set(0)
        self.barra.pack(fill="x", padx=14, pady=(14, 4))
        self.lb_status = ctk.CTkLabel(baixo, text="Pronto.", text_color="#cfc3f5", wraplength=560, justify="left")
        self.lb_status.pack(anchor="w", padx=14)
        bts = ctk.CTkFrame(baixo, fg_color="transparent")
        bts.pack(fill="x", padx=14, pady=(4, 14))
        self.bt_cortar = ctk.CTkButton(bts, text="✂  CORTAR SELECIONADOS", height=44, font=ctk.CTkFont(size=16, weight="bold"),
                                       fg_color=PINK, hover_color="#c42a99", command=self.cortar)
        self.bt_cortar.pack(side="left", fill="x", expand=True)
        self.bt_cancelar = ctk.CTkButton(bts, text="Cancelar", width=100, height=44, fg_color="#5a2030", hover_color="#7a2a40",
                                         command=self.pedir_cancelar, state="disabled")
        self.bt_cancelar.pack(side="left", padx=8)
        ctk.CTkButton(bts, text="📁 Abrir pasta", width=120, height=44, fg_color="#3a2a6a", hover_color="#4b3a85",
                      command=self.abrir_pasta).pack(side="left")
        self.mudou_modo()
        self.mudou_layout(prev=False)

    # ------------------------------------------------------------ helpers
    def status(self, txt, p=None):
        def f():
            self.lb_status.configure(text=txt)
            if p is not None:
                self.barra.set(p)
        self.after(0, f)

    def _num(self, entry, padrao):
        try:
            return max(0.0, float(entry.get().replace(",", ".")))
        except ValueError:
            return padrao

    def opcoes(self):
        return {"layout": self.layout.get(), "zoom": self.zoom.get() / 100, "barra": self.barra_on.get(),
                "fonte_baixo": {"Câmera automática": "camera", "Canto do vídeo": "canto"}.get(self.baixo.get(), "personagem"),
                "cam_box": self.cam_box if self.cam_video == self.video else None,
                "canto": self.canto.get(), "canto_tam": self.ctam.get() / 100}

    def mudou_modo(self, _=None):
        if self.modo.get() == "Vídeo completo":
            self.lb_modo.configure(text="Divide o vídeo inteiro em partes seguidas (parte 1, 2, 3...).")
            self.lin_qtd.pack_forget()
        else:
            self.lb_modo.configure(text="Ouve o vídeo e sugere os trechos mais agitados (gritos, risadas, ação). Você escolhe quais cortar.")
            self.lin_qtd.pack(anchor="w", padx=14, pady=4, after=self.lb_modo)
        self.limpar_lista()

    def mudou_layout(self, prev=True):
        if self.layout.get() == "dividida":
            self.box_div.pack(fill="x", padx=14, pady=(4, 2), before=self.lin_zoom)
            modo = self.baixo.get()
            if modo == "Canto do vídeo":
                self.box_canto.pack(anchor="w", padx=10, pady=2, before=self.lb_div)
                self.lb_div.configure(text="Recorta o canto escolhido do vídeo e mostra inteiro embaixo.")
            else:
                self.box_canto.pack_forget()
                if modo == "Câmera automática":
                    self.buscar_camera()
                else:
                    pp = cc.pasta_personagem()
                    self.lb_div.configure(text="Mostra o personagem da pasta 'personagem': abre a boca com o som e pisca sozinho."
                                          if pp else "Pasta 'personagem' não encontrada — use outra opção.")
        else:
            self.box_div.pack_forget()
        if prev:
            self.previa()

    def _texto_camera(self):
        if not self.video:
            return "Em cima o vídeo inteiro; embaixo a webcam que aparecer no vídeo (achada sozinha)."
        if self.cam_buscando:
            return "🔎 Procurando a webcam no vídeo..."
        if self.cam_video == self.video and self.cam_box:
            return "✅ Webcam encontrada! Ela vai aparecer inteira embaixo."
        if self.cam_video == self.video:
            return "⚠ Não achei uma webcam neste vídeo. Use 'Canto do vídeo' e escolha onde ela está."
        return "Em cima o vídeo inteiro; embaixo a webcam que aparecer no vídeo."

    def buscar_camera(self, depois=None):
        """Procura a webcam no vídeo (uma vez por vídeo)."""
        self.lb_div.configure(text=self._texto_camera())
        if not self.video or self.cam_buscando:
            return
        if self.cam_video == self.video:
            if depois:
                depois()
            return
        self.cam_buscando = True
        self.lb_div.configure(text=self._texto_camera())
        video, total = self.video, self.total
        pi, pf = self._num(self.pini, 8), self._num(self.pfim, 20)

        def job():
            box = None
            try:
                box = cc.detectar_camera(video, total, pi, pf)
            except Exception:
                traceback.print_exc()
            def fim():
                self.cam_buscando = False
                if video == self.video:
                    self.cam_box, self.cam_video = box, video
                self.lb_div.configure(text=self._texto_camera())
                self.previa()
                if depois:
                    depois()
            self.after(0, fim)
        threading.Thread(target=job, daemon=True).start()

    def checar_atualizacao(self):
        def job():
            try:
                r = cc.checar_atualizacao()
            except Exception:
                return
            if r:
                nova, link = r
                def perguntar():
                    if messagebox.askyesno("Cortador Play", f"Tem uma versão nova do Cortador Play: v{nova}\n"
                                                            f"(você está na v{cc.VERSAO}).\n\nQuer baixar agora?"):
                        import webbrowser
                        webbrowser.open(link)
                self.after(0, perguntar)
        threading.Thread(target=job, daemon=True).start()

    def escolher(self):
        p = filedialog.askopenfilename(title="Escolha o vídeo", filetypes=[("Vídeos", "*.mp4 *.mov *.mkv *.avi *.webm"), ("Todos", "*.*")])
        if p:
            self._carregar(p)

    def baixar(self):
        url = self.url.get().strip()
        if not url.startswith("http"):
            messagebox.showinfo("Cortador Play", "Cole o link completo do vídeo (começando com https://).")
            return
        if self.ocupado:
            return
        pasta = os.path.join(os.path.expanduser("~"), "Videos", "Cortador Play")
        self.cancelar = False
        self._travar(True)
        self.bt_baixar.configure(state="disabled")

        def prog(p, vel, eta):
            self.status(f"Baixando... {int(p * 100)}%   {vel}   faltam {eta}", p)

        def job():
            try:
                self.status("Conectando ao YouTube...", 0)
                arq = cc.baixar(url, pasta, prog, parar=lambda: self.cancelar)
                self.status("Download concluído!", 1)
                def pronto():
                    for e in (self.pini, self.pfim):
                        e.delete(0, "end")
                        e.insert(0, "0")
                    self._carregar(arq)
                self.after(0, pronto)
            except Exception as e:
                msg = str(e)
                if self.cancelar:
                    self.status("Download cancelado.", 0)
                else:
                    self.status("Não consegui baixar.", 0)
                    self.after(0, lambda: messagebox.showerror("Cortador Play", f"Não consegui baixar esse link:\n\n{msg[-500:]}"))
            finally:
                self.after(0, lambda: (self._travar(False), self.bt_baixar.configure(state="normal")))
        threading.Thread(target=job, daemon=True).start()

    def _carregar(self, p):
        try:
            self.total = cc.duracao(p)
        except Exception as e:
            messagebox.showerror("Cortador Play", str(e))
            return
        self.video = p
        self.cam_box, self.cam_video = None, None
        self.lb_video.configure(text=f"{os.path.basename(p)}\nDuração: {cc.fmt(self.total)}")
        self.lb_saida.configure(text=self._pasta_saida())
        self.limpar_lista()
        if self.layout.get() == "dividida" and self.baixo.get() == "Câmera automática":
            self.buscar_camera()
        self.previa()

    def escolher_saida(self):
        p = filedialog.askdirectory(title="Onde salvar os cortes")
        if p:
            self.saida = p
            self.lb_saida.configure(text=p)

    def _pasta_saida(self):
        if self.saida:
            return self.saida
        nome = os.path.splitext(os.path.basename(self.video))[0]
        return os.path.join(os.path.dirname(self.video), "Cortes", nome)

    def limpar_lista(self):
        for w in self.lista.winfo_children():
            w.destroy()
        self.segs, self.checks = [], []
        ctk.CTkLabel(self.lista, text="Clique em 'Gerar lista'.", text_color="#9d8fc7").pack(pady=20)

    # ------------------------------------------------------------ prévia
    def previa(self, t=None):
        if not self.video:
            return
        if t is None:
            t = self.segs[0]["inicio"] + 1 if self.segs else min(self.total / 2, self._num(self.pini, 8) + 30)
        op = self.opcoes()

        def job():
            out = os.path.join(self.tmpdir, f"prev_{threading.get_ident()}.png")
            if cc.miniatura(self.video, t, op, out):
                im = Image.open(out)
                im.load()
                self.after(0, lambda: self.prev.configure(image=ctk.CTkImage(im, size=(200, 356)), text=""))
        threading.Thread(target=job, daemon=True).start()

    def assistir(self, s, bt):
        """Gera uma versão rápida do trecho e abre no player do Windows."""
        if not self.video:
            return
        op = self.opcoes()
        bt.configure(state="disabled", text="…")

        def job():
            out = os.path.join(self.tmpdir, f"assistir_{int(s['inicio'])}.mp4")
            try:
                cc.cortar(self.video, s["inicio"], s["fim"], out, op, previa=True)
                if sys.platform == "win32":
                    os.startfile(out)
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Cortador Play", f"Não consegui gerar a prévia:\n{e}"))
            finally:
                self.after(0, lambda: bt.configure(state="normal", text="▶"))
        threading.Thread(target=job, daemon=True).start()

    # ------------------------------------------------------------ lista
    def analisar(self):
        if not self.video:
            messagebox.showinfo("Cortador Play", "Escolha um vídeo primeiro.")
            return
        if self.ocupado:
            return
        dur = int(self.dur.get().rstrip("s"))
        pi, pf = self._num(self.pini, 8), self._num(self.pfim, 20)
        completo = self.modo.get() == "Vídeo completo"
        qtd = int(self.qtd.get())
        self._travar(True)

        def job():
            try:
                if completo:
                    segs = cc.video_completo(self.total, dur, pi, pf)
                else:
                    self.status("Ouvindo o vídeo pra achar os melhores momentos...", 0.2)
                    segs = cc.melhores_momentos(self.video, dur, qtd, pi, pf)
                self.after(0, lambda: self._mostrar(segs, completo))
                self.status(f"{len(segs)} cortes na lista. Use ▶ pra assistir, desmarque os que não quiser e clique em CORTAR.", 0)
            except Exception as e:
                self.status("Erro ao analisar.", 0)
                self.after(0, lambda: messagebox.showerror("Cortador Play", str(e)))
            finally:
                self.after(0, lambda: self._travar(False))
        threading.Thread(target=job, daemon=True).start()

    def _mostrar(self, segs, completo):
        for w in self.lista.winfo_children():
            w.destroy()
        self.segs, self.checks = segs, []
        if not segs:
            ctk.CTkLabel(self.lista, text="Nenhum trecho encontrado. Diminua o 'Pular início/fim'.", text_color="#9d8fc7").pack(pady=20)
            return
        for i, s in enumerate(segs, 1):
            v = ctk.BooleanVar(value=True)
            self.checks.append(v)
            linha = ctk.CTkFrame(self.lista, fg_color="#1d1238", corner_radius=8)
            linha.pack(fill="x", padx=4, pady=3)
            nome = f"Parte {i}" if completo else f"Momento {i}"
            estrelas = "" if completo else "  " + "★" * max(1, round(s["nota"] * 5))
            bt = ctk.CTkButton(linha, text="▶", width=34, fg_color=PINK, hover_color="#c42a99")
            bt.configure(command=lambda s=s, b=bt: self.assistir(s, b))
            bt.pack(side="right", padx=(2, 6))
            ctk.CTkButton(linha, text="👁", width=34, fg_color="transparent", hover_color="#3a2a6a",
                          command=lambda a=s["inicio"]: self.previa(a + 1)).pack(side="right", padx=2)
            ctk.CTkCheckBox(linha, text=f"{nome}   {cc.fmt(s['inicio'])} → {cc.fmt(s['fim'])}{estrelas}",
                            variable=v, fg_color=PINK).pack(side="left", padx=8, pady=6)
        self.previa()

    def _travar(self, sim):
        self.ocupado = sim
        st = "disabled" if sim else "normal"
        self.bt_cortar.configure(state=st)
        self.bt_analisar.configure(state=st)
        self.bt_cancelar.configure(state="normal" if sim else "disabled")

    def pedir_cancelar(self):
        self.cancelar = True
        self.status("Cancelando...")

    # ------------------------------------------------------------ cortar
    def cortar(self):
        if (self.video and self.layout.get() == "dividida" and self.baixo.get() == "Câmera automática"
                and self.cam_video != self.video):
            self.buscar_camera(depois=self.cortar)
            return
        if not self.video:
            messagebox.showinfo("Cortador Play", "Escolha um vídeo primeiro.")
            return
        if not self.segs:
            self.analisar()
            messagebox.showinfo("Cortador Play", "Gerei a lista de cortes. Confira e clique em CORTAR de novo.")
            return
        escolhidos = [(i, s) for i, (s, v) in enumerate(zip(self.segs, self.checks), 1) if v.get()]
        if not escolhidos:
            messagebox.showinfo("Cortador Play", "Marque pelo menos um corte.")
            return
        pasta = self._pasta_saida()
        os.makedirs(pasta, exist_ok=True)
        completo = self.modo.get() == "Vídeo completo"
        op_base = self.opcoes()
        etq_on, etq_base = self.etq_on.get(), self.etq.get().strip().upper()
        legendas = self.leg_on.get()
        prefixo = "parte" if completo else "momento"
        self.cancelar = False
        self._travar(True)

        def job():
            feitos = 0
            try:
                if legendas:
                    if self.legendador is None:
                        try:
                            self.legendador = cc.Legendador("base")
                        except Exception as e:
                            raise RuntimeError(f"Legendas indisponíveis: {e}")
                    self.status("Preparando o leitor de fala (na 1ª vez baixa ~150 MB, pode demorar)...", 0)
                    self.legendador.carregar()
                self.status(f"Preparando (codificador: {cc.encoder()})...", 0)
                for k, (i, s) in enumerate(escolhidos):
                    if self.cancelar:
                        break
                    op = dict(op_base)
                    if etq_on:
                        op["etiqueta"] = (f"{etq_base} • PARTE {i}" if etq_base else f"PARTE {i}") if completo else (etq_base or None)
                    base_txt = f"{k + 1} de {len(escolhidos)}  ({cc.fmt(s['inicio'])} → {cc.fmt(s['fim'])})"
                    if legendas:
                        self.status(f"Escrevendo legendas {base_txt}...", k / len(escolhidos))
                        op["palavras"] = self.legendador.palavras(self.video, s["inicio"], s["fim"] - s["inicio"])
                    self.status(f"Cortando {base_txt}...", (k + 0.3) / len(escolhidos))
                    saida = os.path.join(pasta, f"{prefixo}_{i:02d}.mp4")
                    if cc.cortar(self.video, s["inicio"], s["fim"], saida, op, parar=lambda: self.cancelar):
                        feitos += 1
                if self.cancelar:
                    self.status(f"Cancelado. {feitos} corte(s) prontos em: {pasta}", 0)
                else:
                    self.status(f"Pronto! {feitos} corte(s) salvos em: {pasta}", 1)
                    self.after(0, lambda: messagebox.showinfo("Cortador Play", f"{feitos} corte(s) prontos!\n\n{pasta}"))
            except Exception as e:
                traceback.print_exc()
                self.status("Deu erro ao cortar.", 0)
                self.after(0, lambda: messagebox.showerror("Cortador Play", f"Erro:\n{e}"))
            finally:
                self.after(0, lambda: self._travar(False))
        threading.Thread(target=job, daemon=True).start()

    def abrir_pasta(self):
        if not self.video:
            return
        p = self._pasta_saida()
        os.makedirs(p, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(p)


if __name__ == "__main__":
    App().mainloop()
