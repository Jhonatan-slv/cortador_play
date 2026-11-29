"""Cortador Play — transforma vídeos editados em cortes verticais para Shorts, TikTok e Reels."""
import json
import os
import subprocess
import sys
import time
import tkinter as tk
import tempfile
import threading
import traceback
from tkinter import filedialog, messagebox

import customtkinter as ctk
from PIL import Image, ImageTk

import cortes_core as cc

TEMAS = {
    "Padrão":      dict(PINK="#ff3cc8", PINK_H="#c42a99", CYAN="#00e6ff", CYAN_H="#00b5c9", YEL="#ffd21e", BG="#120a24",
                        CARD="#1d1238", FUNDO2="#0b0618", PAINEL="#150c2c", BTN="#3a2a6a", BTN_H="#4b3a85", BORDA="#5a4a8a",
                        HOVER2="#2a1c4a", TXT="#cfc3f5", SUB="#9d8fc7", SUB2="#b9a8e8", TITULO="#ffffff", MODO="dark"),
    "Oceano":      dict(PINK="#00a8ff", PINK_H="#0084c9", CYAN="#3cffd0", CYAN_H="#22c9a3", YEL="#ffd21e", BG="#071826",
                        CARD="#0d2438", FUNDO2="#04101a", PAINEL="#0a1e30", BTN="#164266", BTN_H="#1f5585", BORDA="#2f6a96",
                        HOVER2="#12324e", TXT="#cfe8ff", SUB="#8fb4d4", SUB2="#a9cbe6", TITULO="#ffffff", MODO="dark"),
    "Pôr do sol":  dict(PINK="#ff6a3d", PINK_H="#d9502a", CYAN="#ffc145", CYAN_H="#e0a52e", YEL="#ffe66d", BG="#1c0d12",
                        CARD="#2b141b", FUNDO2="#12070b", PAINEL="#241016", BTN="#5a2a30", BTN_H="#73363d", BORDA="#8a4a50",
                        HOVER2="#3b1c22", TXT="#ffe3d6", SUB="#d4a596", SUB2="#e6b9aa", TITULO="#ffffff", MODO="dark"),
    "Floresta":    dict(PINK="#2fcf7a", PINK_H="#23a862", CYAN="#b6f36b", CYAN_H="#93cc52", YEL="#ffd21e", BG="#0b1a12",
                        CARD="#12291c", FUNDO2="#06110b", PAINEL="#0f2218", BTN="#1f4a33", BTN_H="#2a6043", BORDA="#3d7a58",
                        HOVER2="#183826", TXT="#d4f5e0", SUB="#94c4a6", SUB2="#aed9bd", TITULO="#ffffff", MODO="dark"),
    "Grafite":     dict(PINK="#4f8cff", PINK_H="#3a6fd1", CYAN="#22d3ee", CYAN_H="#1aaec5", YEL="#facc15", BG="#121214",
                        CARD="#1c1c20", FUNDO2="#0b0b0d", PAINEL="#18181b", BTN="#2e2e35", BTN_H="#3b3b44", BORDA="#4a4a55",
                        HOVER2="#26262c", TXT="#e4e4e7", SUB="#a1a1aa", SUB2="#bcbcc4", TITULO="#ffffff", MODO="dark"),
    "Vermelho gamer": dict(PINK="#ff2e4d", PINK_H="#cc1f3b", CYAN="#ff9f1c", CYAN_H="#d98314", YEL="#ffe14d", BG="#140a0c",
                        CARD="#221215", FUNDO2="#0b0506", PAINEL="#1a0d10", BTN="#4a1e25", BTN_H="#612831", BORDA="#7a3a44",
                        HOVER2="#30161b", TXT="#ffdfe3", SUB="#c9959c", SUB2="#ddadb3", TITULO="#ffffff", MODO="dark"),
    "Meia-noite":  dict(PINK="#8b5cf6", PINK_H="#7140e0", CYAN="#22c3e6", CYAN_H="#18a2c0", YEL="#ffd21e", BG="#0f1117",
                        CARD="#171a22", FUNDO2="#0b0d12", PAINEL="#131620", BTN="#252a36", BTN_H="#2f3544", BORDA="#3a4152",
                        HOVER2="#1d2130", TXT="#d7dbe6", SUB="#8f97aa", SUB2="#a9b0c0", TITULO="#ffffff", MODO="dark"),
    "Ouro":        dict(PINK="#c9962e", PINK_H="#a87b22", CYAN="#f2c86b", CYAN_H="#d1a94f", YEL="#ffe08a", BG="#15120c",
                        CARD="#1f1a12", FUNDO2="#0e0c08", PAINEL="#1a160f", BTN="#3a3122", BTN_H="#4a3f2c", BORDA="#5e5038",
                        HOVER2="#2a2418", TXT="#f0e6d2", SUB="#b8a888", SUB2="#cdbf9f", TITULO="#fff6e0", MODO="dark"),
    "Synthwave":   dict(PINK="#ff4d8d", PINK_H="#d93a73", CYAN="#ff9f43", CYAN_H="#e0852c", YEL="#ffd166", BG="#1a1530",
                        CARD="#241d3f", FUNDO2="#120e24", PAINEL="#1f1938", BTN="#3a2f5e", BTN_H="#4a3c75", BORDA="#5c4c8c",
                        HOVER2="#2c2450", TXT="#e6dcff", SUB="#a397c9", SUB2="#bcb0df", TITULO="#ffffff", MODO="dark"),
}
PERIGO, PERIGO_H = "#5a2030", "#7a2a40"
PW, PH = 252, 448  # tamanho da prévia/player (9:16)
CONFIG = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "CortadorPlay", "config.json")


def ler_config():
    try:
        with open(CONFIG, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


PREF_PADRAO = {"leg_fonte": "Arial Black", "leg_tam": "M", "leg_pos": "auto", "leg_cor": "#FFD21E", "normalizar": True,
               "marca_on": False, "marca_arquivo": "", "marca_pos": "cima_dir", "marca_opac": 0.8, "marca_tam": 0.16,
               "res": 1080, "fps": 30, "nome": "{tipo}_{n}"}


def prefs():
    p = dict(PREF_PADRAO)
    p.update(ler_config().get("pref", {}))
    return p


def salvar_pref(**kw):
    p = ler_config().get("pref", {})
    p.update(kw)
    salvar_config(pref=p)


def recentes():
    return [r for r in ler_config().get("recentes", []) if os.path.exists(r.get("arq", ""))]


def adicionar_recente(arq):
    lista = [r for r in ler_config().get("recentes", []) if r.get("arq") != arq]
    lista.insert(0, {"arq": arq, "data": time.strftime("%d/%m %H:%M")})
    salvar_config(recentes=lista[:40])


def salvar_config(**kw):
    c = ler_config()
    c.update(kw)
    try:
        os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
    except Exception:
        pass

def _misturar(c1, c2, f):
    a_ = [int(c1[i:i + 2], 16) for i in (1, 3, 5)]
    b_ = [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return "#" + "".join(f"{round(x + (y - x) * f):02x}" for x, y in zip(a_, b_))


def versao_clara(t):
    """Gera a versão clara de um tema escuro, mantendo as cores de destaque."""
    c = dict(t)
    esc = lambda cor, f: _misturar(cor, "#000000", f)
    for k in ("PINK", "CYAN", "YEL"):
        c[k] = esc(t[k], 0.18 if k != "YEL" else 0.30)
    c["PINK_H"], c["CYAN_H"] = esc(t["PINK"], 0.32), esc(t["CYAN"], 0.32)
    base = t["PINK"]
    c.update(BG=_misturar("#ffffff", base, 0.07), CARD="#ffffff", FUNDO2=_misturar("#ffffff", base, 0.13),
             PAINEL=_misturar("#ffffff", base, 0.04), BTN=_misturar("#ffffff", base, 0.16), BTN_H=_misturar("#ffffff", base, 0.25),
             BORDA=_misturar("#ffffff", base, 0.35), HOVER2=_misturar("#ffffff", base, 0.10),
             TXT=_misturar("#2b3440", base, 0.15), SUB="#6b7785", SUB2="#556170", TITULO="#141824", MODO="light")
    return c


def sistema_claro():
    if sys.platform != "win32":
        return False
    try:
        import winreg
        k = winreg.OpenKey(winreg.HKEY_CURRENT_USER, r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        return winreg.QueryValueEx(k, "AppsUseLightTheme")[0] == 1
    except Exception:
        return False


TEMA = ler_config().get("tema", "Padrão")
if TEMA not in TEMAS:          # inclui o nome antigo "Neon Jhow"
    TEMA = "Padrão"
MODO_ESCOLHIDO = ler_config().get("modo", "escuro")   # escuro / claro / sistema
_claro = MODO_ESCOLHIDO == "claro" or (MODO_ESCOLHIDO == "sistema" and sistema_claro())
globals().update(versao_clara(TEMAS[TEMA]) if _claro else TEMAS[TEMA])
TXT_CIANO = "#ffffff" if MODO == "light" else BG   # texto em cima dos botões de destaque claros

ctk.set_appearance_mode(MODO)

if sys.platform == "win32":
    # faz a barra de tarefas mostrar o ícone do Cortador (e não o do Python)
    try:
        import ctypes
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID("JhowPlay.CortadorPlay.1")
    except Exception:
        pass


def miniatura_tema(t, largura=170, altura=104):
    """Desenha uma mini tela do app com as cores do tema (pra pré-visualização)."""
    from PIL import ImageDraw
    s, w, h = 3, 184, 112
    im = Image.new("RGB", (w * s, h * s), t["BG"])
    d = ImageDraw.Draw(im)
    R = lambda x0, y0, x1, y1, cor, r=4, borda=None: d.rounded_rectangle(
        [x0 * s, y0 * s, x1 * s, y1 * s], r * s, fill=cor, outline=borda, width=s if borda else 0)
    # topo
    d.text((6 * s, 4 * s), "CORTADOR", fill=t["TITULO"], font=None)
    R(6, 5, 38, 10, t["TITULO"], 2)
    R(40, 5, 56, 10, t["PINK"], 2)
    R(w - 16, 4, w - 6, 12, t["BTN"], 3)
    # coluna esquerda: 3 cartões
    y = 16
    for alt in (26, 30, 26):
        R(6, y, 84, y + alt, t["CARD"], 5)
        R(11, y + 4, 34, y + 7, t["CYAN"], 2)
        R(11, y + 11, 44, y + 17, t["PINK"], 3)
        R(48, y + 11, 78, y + 17, t["BTN"], 3)
        if alt > 26:
            R(11, y + 21, 60, y + 24, t["SUB"], 2)
        y += alt + 4
    # coluna direita: prévia vertical + lista
    R(90, 16, w - 6, h - 26, t["CARD"], 5)
    R(95, 21, 125, h - 31, t["FUNDO2"], 3)
    R(99, 30, 121, 52, t["PINK"], 2)
    R(99, 56, 121, 74, t["CYAN"], 2)
    for k in range(4):
        yy = 22 + k * 12
        R(130, yy, w - 11, yy + 9, t["PAINEL"], 3)
        R(133, yy + 2, 139, yy + 7, t["PINK"], 2)
        R(143, yy + 3, w - 30, yy + 6, t["TXT"], 1)
        R(w - 24, yy + 2, w - 14, yy + 7, t["PINK"], 2)
    # botão principal
    R(90, h - 21, w - 6, h - 6, t["CARD"], 5)
    R(95, h - 18, w - 45, h - 9, t["PINK"], 3)
    R(w - 41, h - 18, w - 11, h - 9, t["BTN"], 3)
    return im.resize((largura, altura), Image.LANCZOS)


class JanelaConfig(ctk.CTkToplevel):
    """⚙ Configurações: tema, pasta dos cortes, personagem e sobre."""

    def __init__(self, app, aba="Tema"):
        super().__init__(app)
        self.app = app
        self.title("Configurações - Cortador Play")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = 900, 600
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 3
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        ctk.CTkLabel(self, text="⚙  Configurações", font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=22, pady=(16, 0))
        self.abas = ctk.CTkTabview(self, fg_color=CARD, segmented_button_selected_color=PINK,
                                   segmented_button_selected_hover_color=PINK_H, corner_radius=14)
        self.abas.pack(fill="both", expand=True, padx=16, pady=(6, 16))
        for nome in ("🎨 Tema", "💬 Legendas", "🔊 Áudio", "💧 Marca d'água", "📤 Exportação", "📁 Pasta",
                     "🧑 Personagem", "ℹ Sobre"):
            self.abas.add(nome)
        self.p = prefs()
        self._aba_legendas(self.abas.tab("💬 Legendas"))
        self._aba_audio(self.abas.tab("🔊 Áudio"))
        self._aba_marca(self.abas.tab("💧 Marca d'água"))
        self._aba_export(self.abas.tab("📤 Exportação"))
        self._aba_tema(self.abas.tab("🎨 Tema"))
        self._aba_pasta(self.abas.tab("📁 Pasta"))
        self._aba_personagem(self.abas.tab("🧑 Personagem"))
        self._aba_sobre(self.abas.tab("ℹ Sobre"))
        alvo = {"Tema": "🎨 Tema", "Pasta": "📁 Pasta", "Personagem": "🧑 Personagem", "Legendas": "💬 Legendas",
                "Marca": "💧 Marca d'água", "Exportacao": "📤 Exportação"}.get(aba, "🎨 Tema")
        self.abas.set(alvo)

    # ---- helpers de opções
    def _titulo(self, f, t, sub=None):
        ctk.CTkLabel(f, text=t, font=ctk.CTkFont(size=16, weight="bold"), text_color=TITULO).pack(anchor="w", padx=10, pady=(14, 2))
        if sub:
            ctk.CTkLabel(f, text=sub, text_color=SUB, justify="left", wraplength=780).pack(anchor="w", padx=10)

    def _escolha(self, f, rotulo, chave, opcoes, nomes=None):
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=8)
        ctk.CTkLabel(l, text=rotulo, text_color=TXT, width=180, anchor="w").pack(side="left")
        nomes = nomes or [str(o) for o in opcoes]
        seg = ctk.CTkSegmentedButton(l, values=nomes, selected_color=PINK, selected_hover_color=PINK_H,
                                     command=lambda v: salvar_pref(**{chave: opcoes[nomes.index(v)]}))
        atual = self.p.get(chave)
        seg.set(nomes[opcoes.index(atual)] if atual in opcoes else nomes[0])
        seg.pack(side="left")
        return seg

    # ---- legendas
    def _aba_legendas(self, f):
        self._titulo(f, "Estilo das legendas automáticas",
                     "Vale quando a opção 'Legendas automáticas' estiver ligada na tela principal.")
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=8)
        ctk.CTkLabel(l, text="Fonte", text_color=TXT, width=180, anchor="w").pack(side="left")
        fontes = ["Arial Black", "Impact", "Bahnschrift", "Segoe UI Black", "Verdana", "Trebuchet MS",
                  "Comic Sans MS", "Georgia", "Tahoma", "Calibri"]
        self.lb_amostra = ctk.CTkLabel(l, text="  ESSE CORTE É INSANO", text_color=YEL,
                                       font=ctk.CTkFont(family=self.p["leg_fonte"], size=20))

        def mudou_fonte(v):
            salvar_pref(leg_fonte=v)
            self.lb_amostra.configure(font=ctk.CTkFont(family=v, size=20))
        om = ctk.CTkOptionMenu(l, values=fontes, fg_color=BTN, button_color=BTN_H, text_color=TITULO, width=180,
                               command=mudou_fonte)
        om.set(self.p["leg_fonte"])
        om.pack(side="left")
        self.lb_amostra.pack(side="left", padx=12)
        self._escolha(f, "Tamanho da letra", "leg_tam", ["P", "M", "G"], ["Pequena", "Média", "Grande"])
        self._escolha(f, "Posição na tela", "leg_pos", ["auto", "alta", "meio", "baixa"], ["Automática", "Alta", "Meio", "Baixa"])
        ctk.CTkLabel(f, text="Dica: 'Baixa' fica acima dos botões do TikTok/Reels, sem ficar escondida.",
                     text_color=SUB).pack(anchor="w", padx=10)
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=10)
        ctk.CTkLabel(l, text="Cor da palavra falada", text_color=TXT, width=180, anchor="w").pack(side="left")
        cores = ["#FFD21E", "#00E6FF", "#FF3CC8", "#3DDC84", "#FF6A3D", "#FFFFFF"]
        self.bts_cor = []
        for c in cores:
            b = ctk.CTkButton(l, text="", width=34, height=34, corner_radius=17, fg_color=c, hover_color=c,
                              border_width=3, border_color=TITULO if self.p["leg_cor"].upper() == c else BG,
                              command=lambda c=c: self._cor(c))
            b.pack(side="left", padx=4)
            self.bts_cor.append((c, b))

    def _cor(self, c):
        salvar_pref(leg_cor=c)
        for cc_, b in self.bts_cor:
            b.configure(border_color=TITULO if cc_ == c else BG)

    # ---- áudio
    def _aba_audio(self, f):
        self._titulo(f, "Áudio dos cortes")
        v = ctk.BooleanVar(value=self.p["normalizar"])
        ctk.CTkSwitch(f, text="Normalizar o volume (nenhum corte sai estourado ou baixinho)", variable=v,
                      progress_color=PINK, command=lambda: salvar_pref(normalizar=v.get())).pack(anchor="w", padx=10, pady=10)
        ctk.CTkLabel(f, text="Deixa todos os cortes no volume padrão das redes sociais.", text_color=SUB).pack(anchor="w", padx=10)

    # ---- marca d'água
    def _aba_marca(self, f):
        self._titulo(f, "Marca d'água", "Coloque seu logo ou @ nos cortes. Fica salvo pra todos os próximos.")
        self.v_marca = ctk.BooleanVar(value=self.p["marca_on"])
        seg = ctk.CTkSegmentedButton(f, values=["Sem marca d'água", "Com marca d'água"], selected_color=PINK,
                                     selected_hover_color=PINK_H, command=self._marca_onoff)
        seg.set("Com marca d'água" if self.p["marca_on"] else "Sem marca d'água")
        seg.pack(anchor="w", padx=10, pady=10)
        self.box_m = ctk.CTkFrame(f, fg_color="transparent")
        l = ctk.CTkFrame(self.box_m, fg_color="transparent")
        l.pack(anchor="w", pady=4)
        self.thumb_m = ctk.CTkLabel(l, text="", width=70, height=70, fg_color=FUNDO2, corner_radius=8)
        self.thumb_m.pack(side="left")
        ctk.CTkButton(l, text="🖼  Escolher imagem (PNG)", fg_color=PINK, hover_color=PINK_H,
                      command=self._escolher_marca).pack(side="left", padx=10)
        self._mostrar_marca()
        cantos = ["cima_esq", "cima_dir", "baixo_esq", "baixo_dir"]
        self._escolha(self.box_m, "Posição", "marca_pos", cantos, ["↖ Cima esq.", "↗ Cima dir.", "↙ Baixo esq.", "↘ Baixo dir."])
        for rot, chave, a_, b_ in (("Transparência", "marca_opac", 0.2, 1.0), ("Tamanho", "marca_tam", 0.08, 0.35)):
            l = ctk.CTkFrame(self.box_m, fg_color="transparent")
            l.pack(anchor="w", pady=6)
            ctk.CTkLabel(l, text=rot, text_color=TXT, width=180, anchor="w").pack(side="left")
            s_ = ctk.CTkSlider(l, from_=a_, to=b_, width=260, progress_color=PINK, button_color=PINK)
            s_.set(self.p[chave])
            s_.bind("<ButtonRelease-1>", lambda e, k=chave, w=s_: salvar_pref(**{k: round(w.get(), 2)}))
            s_.pack(side="left")
        if self.p["marca_on"]:
            self.box_m.pack(anchor="w", padx=10, fill="x")

    def _marca_onoff(self, v):
        on = v == "Com marca d'água"
        salvar_pref(marca_on=on)
        if on:
            self.box_m.pack(anchor="w", padx=10, fill="x")
            if not prefs()["marca_arquivo"]:
                self._escolher_marca()
        else:
            self.box_m.pack_forget()

    def _escolher_marca(self):
        p = filedialog.askopenfilename(title="Imagem da marca d'água", filetypes=[("Imagens", "*.png *.jpg *.jpeg *.webp")])
        self.lift()
        if not p:
            return
        dest_dir = os.path.join(os.path.dirname(CONFIG), "marca")
        os.makedirs(dest_dir, exist_ok=True)
        dest = os.path.join(dest_dir, "marca.png")
        try:
            im = Image.open(p).convert("RGBA")
            im.thumbnail((800, 800), Image.LANCZOS)
            im.save(dest)
        except Exception as e:
            return messagebox.showerror("Cortador Play", f"Não consegui usar essa imagem:\n{e}")
        salvar_pref(marca_arquivo=dest)
        self._mostrar_marca()

    def _mostrar_marca(self):
        arq = prefs()["marca_arquivo"]
        if arq and os.path.exists(arq):
            im = Image.open(arq)
            im.load()
            im.thumbnail((64, 64))
            self.thumb_m.configure(image=ctk.CTkImage(im, size=im.size), text="")
        else:
            self.thumb_m.configure(image=None, text="sem\nimagem", text_color=SUB)

    # ---- exportação
    def _aba_export(self, f):
        self._titulo(f, "Exportação")
        self._escolha(f, "Qualidade", "res", [1080, 720], ["1080x1920 (Full HD)", "720x1280 (mais leve)"])
        self._escolha(f, "Quadros por segundo", "fps", [30, 60], ["30 fps", "60 fps"])
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=10)
        ctk.CTkLabel(l, text="Nome dos arquivos", text_color=TXT, width=180, anchor="w").pack(side="left")
        e = ctk.CTkEntry(l, width=300)
        e.insert(0, self.p["nome"])
        e.pack(side="left")
        e.bind("<FocusOut>", lambda ev: salvar_pref(nome=e.get().strip() or "{tipo}_{n}"))
        e.bind("<KeyRelease>", lambda ev: salvar_pref(nome=e.get().strip() or "{tipo}_{n}"))
        ctk.CTkLabel(f, text="Use: {video} = nome do vídeo • {tipo} = parte/momento • {n} = número • {data} = data de hoje\n"
                             "Exemplo: {video}_corte_{n}  →  Gameplay_corte_01.mp4",
                     text_color=SUB, justify="left").pack(anchor="w", padx=10)

    # ---- tema
    def _aba_tema(self, f):
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=6, pady=(4, 6))
        ctk.CTkLabel(l, text="Modo:", text_color=TITULO, font=ctk.CTkFont(size=14, weight="bold")).pack(side="left", padx=(0, 10))
        nomes = {"escuro": "🌙 Escuro", "claro": "☀ Claro", "sistema": "💻 Igual ao Windows"}
        seg = ctk.CTkSegmentedButton(l, values=list(nomes.values()), selected_color=PINK, selected_hover_color=PINK_H,
                                     command=lambda v: self.aplicar_modo([k for k, n in nomes.items() if n == v][0]))
        seg.set(nomes.get(MODO_ESCOLHIDO, nomes["escuro"]))
        seg.pack(side="left")
        ctk.CTkLabel(f, text="Escolha as cores do app (cada tema tem versão escura e clara). Ele reinicia rapidinho pra aplicar.",
                     text_color=SUB).pack(anchor="w", padx=6)
        grade = ctk.CTkScrollableFrame(f, fg_color="transparent", height=360)
        grade.pack(fill="both", expand=True, pady=(6, 0))
        for i, (nome, t) in enumerate(TEMAS.items()):
            if _claro:
                t = versao_clara(t)
            atual = nome == TEMA
            card = ctk.CTkFrame(grade, fg_color=t["CARD"], corner_radius=12, width=188, height=190,
                                border_width=3 if atual else 1, border_color=t["PINK"] if atual else t["BORDA"])
            card.grid(row=i // 4, column=i % 4, padx=5, pady=5)
            card.grid_propagate(False)
            card.pack_propagate(False)
            mini = miniatura_tema(t)
            ctk.CTkLabel(card, text="", image=ctk.CTkImage(mini, size=mini.size)).pack(pady=(10, 4))
            ctk.CTkLabel(card, text=nome, text_color=t["TITULO"], font=ctk.CTkFont(size=13, weight="bold")).pack()
            ctk.CTkButton(card, text="✓ Em uso" if atual else "Usar", height=26, width=120,
                          fg_color=t["PINK"], hover_color=t["PINK_H"], text_color="#ffffff",
                          state="disabled" if atual else "normal",
                          command=lambda n=nome: self.aplicar_tema(n)).pack(pady=(4, 0))

    def aplicar_modo(self, modo):
        if modo == MODO_ESCOLHIDO:
            return
        salvar_config(modo=modo)
        self.destroy()
        self.app.reiniciar()

    def aplicar_tema(self, nome):
        salvar_config(tema=nome)
        self.destroy()
        self.app.reiniciar()

    # ---- pasta
    def _aba_pasta(self, f):
        ctk.CTkLabel(f, text="Onde os cortes são salvos", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=10, pady=(16, 4))
        ctk.CTkLabel(f, text="Os vídeos baixados por link vão pra subpasta 'Vídeos baixados' dentro dela.",
                     text_color=SUB).pack(anchor="w", padx=10)
        caixa = ctk.CTkFrame(f, fg_color=FUNDO2, corner_radius=10)
        caixa.pack(fill="x", padx=10, pady=14)
        self.lb_pasta = ctk.CTkLabel(caixa, text=self.app.saida or "(ainda não escolhida — o app pergunta na hora de salvar)",
                                     text_color=TXT, wraplength=620, justify="left")
        self.lb_pasta.pack(anchor="w", padx=14, pady=14)
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10)
        ctk.CTkButton(l, text="📁  Trocar pasta", fg_color=PINK, hover_color=PINK_H, command=self.trocar_pasta).pack(side="left")
        ctk.CTkButton(l, text="Abrir pasta", fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=self.abrir_pasta).pack(side="left", padx=8)

    def trocar_pasta(self):
        if self.app.escolher_saida():
            self.lb_pasta.configure(text=self.app.saida)
        self.lift()

    def abrir_pasta(self):
        p = self.app.saida
        if p and os.path.isdir(p) and sys.platform == "win32":
            os.startfile(p)

    # ---- personagem
    def _aba_personagem(self, f):
        ctk.CTkLabel(f, text="Personagem (pra quem não tem webcam)", font=ctk.CTkFont(size=16, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=10, pady=(16, 4))
        ctk.CTkLabel(f, text="Aparece embaixo na 'Tela dividida → Personagem'. Abre a boca com o som do vídeo e pisca.\n"
                             "Pode ser 1 imagem, ou 3: boca fechada, boca aberta e piscando (PNG sem fundo fica melhor).",
                     text_color=SUB, justify="left").pack(anchor="w", padx=10)
        self.box_p = ctk.CTkFrame(f, fg_color="transparent")
        self.box_p.pack(fill="x", padx=10, pady=14)
        self._montar_personagem()

    def _montar_personagem(self):
        for w in self.box_p.winfo_children():
            w.destroy()
        pp = cc.pasta_personagem()
        if pp:
            linha = ctk.CTkFrame(self.box_p, fg_color=FUNDO2, corner_radius=10)
            linha.pack(fill="x")
            for k in ("fechada", "aberta", "piscando"):
                try:
                    im = Image.open(os.path.join(pp, f"{k}.png"))
                    im.load()
                    col = ctk.CTkFrame(linha, fg_color="transparent")
                    col.pack(side="left", padx=12, pady=10)
                    ctk.CTkLabel(col, text="", image=ctk.CTkImage(im, size=(110, 110))).pack()
                    ctk.CTkLabel(col, text={"fechada": "Boca fechada", "aberta": "Boca aberta", "piscando": "Piscando"}[k],
                                 text_color=SUB).pack()
                except Exception:
                    pass
        else:
            ctk.CTkLabel(self.box_p, text="Nenhum personagem adicionado ainda.", text_color=TXT).pack(anchor="w")
        l = ctk.CTkFrame(self.box_p, fg_color="transparent")
        l.pack(anchor="w", pady=(12, 0))
        ctk.CTkButton(l, text="🔄  Trocar personagem" if pp else "➕  Adicionar personagem", fg_color=PINK, hover_color=PINK_H,
                      command=self.add_personagem).pack(side="left")
        if pp:
            ctk.CTkButton(l, text="Remover", width=80, fg_color=PERIGO, hover_color=PERIGO_H,
                          command=self.rm_personagem).pack(side="left", padx=8)

    def add_personagem(self):
        self.app.adicionar_personagem()
        self._montar_personagem()
        self.lift()

    def rm_personagem(self):
        self.app.remover_personagem()
        self._montar_personagem()
        self.lift()

    # ---- sobre
    def _aba_sobre(self, f):
        ctk.CTkLabel(f, text=f"Cortador Play  v{cc.VERSAO} (beta)", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=10, pady=(18, 4))
        ctk.CTkLabel(f, text="Cortes verticais para Shorts, TikTok e Reels. Feito por Jhow Play.", text_color=SUB).pack(anchor="w", padx=10)
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=16)
        ctk.CTkButton(l, text="🔄  Procurar atualização", fg_color=PINK, hover_color=PINK_H,
                      command=self.procurar).pack(side="left")
        ctk.CTkButton(l, text="🌐  Site do app", fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=lambda: __import__("webbrowser").open(cc.SITE)).pack(side="left", padx=8)
        self.lb_upd = ctk.CTkLabel(f, text="", text_color=SUB)
        self.lb_upd.pack(anchor="w", padx=10)
        ctk.CTkButton(f, text="🧹  Limpar arquivos temporários", fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=self.limpar).pack(anchor="w", padx=10, pady=(18, 4))
        self.lb_limpo = ctk.CTkLabel(f, text="Apaga prévias antigas e libera espaço no disco.", text_color=SUB)
        self.lb_limpo.pack(anchor="w", padx=10)

    def limpar(self):
        mb = cc.limpar_temporarios(manter=(self.app.tmpdir,))
        self.lb_limpo.configure(text=f"✅ Pronto! {mb:.0f} MB liberados.")

    def procurar(self):
        self.lb_upd.configure(text="Procurando...")

        def job():
            try:
                info = cc.checar_atualizacao()
            except Exception:
                return self.after(0, lambda: self.lb_upd.configure(text="Sem internet ou o servidor não respondeu."))
            if info:
                self.after(0, lambda: (self.destroy(), JanelaAtualizacao(self.app, info)))
            else:
                self.after(0, lambda: self.lb_upd.configure(text=f"✅ Você já está na versão mais nova (v{cc.VERSAO})."))
        threading.Thread(target=job, daemon=True).start()


def miniatura_video(arq, largura=160):
    """Primeiro quadro (no 1s) do corte salvo, guardado em cache."""
    cache = os.path.join(os.path.dirname(CONFIG), "miniaturas")
    os.makedirs(cache, exist_ok=True)
    chave = str(abs(hash((arq, os.path.getmtime(arq))))) + ".jpg"
    dest = os.path.join(cache, chave)
    if not os.path.exists(dest):
        subprocess.run([cc.FF, "-y", "-v", "error", "-ss", "1", "-i", arq, "-frames:v", "1", "-vf", f"scale={largura}:-2", dest],
                       creationflags=cc.LEVE)
    try:
        im = Image.open(dest)
        im.load()
        return im
    except Exception:
        return Image.new("RGB", (largura, int(largura * 16 / 9)), FUNDO2)


class MiniPlayer:
    """Toca um vídeo num tk.Label (imagem) + som pelo Windows."""

    def __init__(self, master, label, w, h, ao_mudar=None):
        self.master, self.label, self.w, self.h, self.ao_mudar = master, label, w, h, ao_mudar
        self.proc, self.gen, self.arq, self.frame, self.rodando, self.dur = None, 0, None, None, False, 0
        self.t0 = self.pos = 0.0
        self._img = None
        self._loop()

    def abrir(self, arq):
        self.parar()
        self.arq = arq
        try:
            self.dur = cc.duracao(arq)
        except Exception:
            self.dur = 0
        self.tocar(0)

    def tocar(self, pos=0.0):
        self.parar()
        self.gen += 1
        g, arq = self.gen, self.arq
        if sys.platform == "win32":
            def som():
                try:
                    import winsound
                    wav = os.path.join(tempfile.gettempdir(), f"galeria_som_{g}.wav")
                    subprocess.run([cc.FF, "-y", "-v", "error", "-ss", f"{pos:.2f}", "-i", arq, "-vn", "-ac", "2", "-ar", "44100", wav],
                                   creationflags=cc.LEVE)
                    if g == self.gen:
                        self.t0 = time.time() - (self.pos - pos)
                        winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    pass
            threading.Thread(target=som, daemon=True).start()
        p = subprocess.Popen([cc.FF, "-v", "error", "-threads", "1", "-ss", f"{pos:.2f}", "-i", arq, "-an", "-vf",
                              f"scale={self.w}:{self.h}:force_original_aspect_ratio=decrease,pad={self.w}:{self.h}:(ow-iw)/2:(oh-ih)/2,fps=30",
                              "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=cc.LEVE)
        self.proc, self.pos, self.t0, self.rodando = p, pos, time.time() - 0, True
        ini = pos

        def ler():
            n, i = self.w * self.h * 3, 0
            while g == self.gen:
                buf = p.stdout.read(n)
                if len(buf) < n:
                    break
                espera = self.t0 + i / 30 - time.time()
                if espera > 0:
                    time.sleep(espera)
                if g == self.gen:
                    self.frame = buf
                    self.pos = ini + i / 30
                i += 1
            if g == self.gen:
                self.rodando = False
        threading.Thread(target=ler, daemon=True).start()

    def parar(self):
        self.gen += 1
        self.rodando = False
        if self.proc and self.proc.poll() is None:
            self.proc.kill()
        if sys.platform == "win32":
            try:
                import winsound
                winsound.PlaySound(None, 0)
            except Exception:
                pass

    def play_pause(self):
        if self.rodando:
            self.parar()
        elif self.arq:
            self.tocar(0 if self.pos >= self.dur - 0.2 else self.pos)

    def _loop(self):
        try:
            if self.frame:
                buf, self.frame = self.frame, None
                self._img = ImageTk.PhotoImage(Image.frombytes("RGB", (self.w, self.h), buf))
                self.label.configure(image=self._img, text="")
            if self.ao_mudar:
                self.ao_mudar(self)
            self.master.after(30, self._loop)
        except Exception:
            pass


class JanelaPronto(ctk.CTkToplevel):
    """Aviso de cortes prontos, no visual do app."""

    def __init__(self, app, salvos, pasta):
        super().__init__(app)
        self.app, self.salvos, self.pasta = app, salvos, pasta
        self.title("Cortes prontos")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = 520, 470
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 3
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        caixa = ctk.CTkFrame(self, fg_color=CARD, corner_radius=18, border_width=2, border_color=PINK)
        caixa.pack(fill="both", expand=True, padx=14, pady=14)
        ctk.CTkLabel(caixa, text="✅", font=ctk.CTkFont(size=44)).pack(pady=(18, 0))
        n = len(salvos)
        ctk.CTkLabel(caixa, text=f"{n} CORTE{'S' if n != 1 else ''} PRONTO{'S' if n != 1 else ''}!",
                     font=ctk.CTkFont(size=22, weight="bold"), text_color=TITULO).pack()
        ctk.CTkLabel(caixa, text="Já estão no tamanho certo pra TikTok, Reels e Shorts.", text_color=SUB).pack(pady=(2, 10))
        faixa = ctk.CTkFrame(caixa, fg_color="transparent")
        faixa.pack()
        for arq in salvos[:4]:
            im = miniatura_video(arq, 120)
            ctk.CTkLabel(faixa, text="", image=ctk.CTkImage(im, size=(68, int(68 * im.height / im.width)))).pack(side="left", padx=4)
        if n > 4:
            ctk.CTkLabel(faixa, text=f"+{n - 4}", text_color=SUB, font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=6)
        ctk.CTkLabel(caixa, text=f"📁 {pasta}", text_color=SUB, wraplength=440).pack(pady=(10, 4))
        bts = ctk.CTkFrame(caixa, fg_color="transparent")
        bts.pack(side="bottom", fill="x", padx=22, pady=(4, 18))
        l = ctk.CTkFrame(bts, fg_color="transparent")
        l.pack(fill="x")
        ctk.CTkButton(l, text="📁  ABRIR PASTA", height=44, font=ctk.CTkFont(size=15, weight="bold"), fg_color=PINK,
                      hover_color=PINK_H, command=self.abrir_pasta).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(l, text="🖼  VER NA GALERIA", height=44, font=ctk.CTkFont(size=15, weight="bold"), fg_color=BTN,
                      hover_color=BTN_H, text_color=TITULO, command=self.galeria).pack(side="left", fill="x", expand=True, padx=(8, 0))
        ctk.CTkButton(bts, text="OK", height=36, fg_color="transparent", hover_color=HOVER2, text_color=TITULO,
                      border_width=2, border_color=BORDA, font=ctk.CTkFont(size=14, weight="bold"),
                      command=self.destroy).pack(fill="x", pady=(10, 0))

    def abrir_pasta(self):
        if sys.platform == "win32" and os.path.isdir(self.pasta):
            os.startfile(self.pasta)
        self.destroy()

    def galeria(self):
        self.destroy()
        JanelaGaleria(self.app)


class JanelaGaleria(ctk.CTkToplevel):
    """🖼 Galeria dos cortes salvos recentemente, com player."""
    PW_, PH_ = 270, 480

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Galeria - cortes recentes")
        self.configure(fg_color=BG)
        app.update_idletasks()
        w, h = 1000, 640
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 4
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(14, 6))
        ctk.CTkLabel(topo, text="🖼  Cortes recentes", font=ctk.CTkFont(size=20, weight="bold"), text_color=TITULO).pack(side="left")
        ctk.CTkButton(topo, text="📁 Abrir pasta", width=120, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=self.abrir_pasta).pack(side="right")
        corpo = ctk.CTkFrame(self, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=14, pady=(0, 14))
        self.grade = ctk.CTkScrollableFrame(corpo, fg_color=CARD, corner_radius=14)
        self.grade.pack(side="left", fill="both", expand=True, padx=(0, 10))
        lado = ctk.CTkFrame(corpo, fg_color=CARD, corner_radius=14, width=self.PW_ + 30)
        lado.pack(side="left", fill="y")
        quadro = tk.Frame(lado, width=self.PW_, height=self.PH_, bg=FUNDO2)
        quadro.pack(padx=15, pady=(15, 6))
        quadro.pack_propagate(False)
        self.tela = tk.Label(quadro, text="Escolha um corte\npra assistir", fg=SUB, bg=FUNDO2, font=("Segoe UI", 11))
        self.tela.pack(fill="both", expand=True)
        l = ctk.CTkFrame(lado, fg_color="transparent")
        l.pack(fill="x", padx=15)
        self.bt_play = ctk.CTkButton(l, text="▶", width=40, fg_color=PINK, hover_color=PINK_H, command=self.play_pause)
        self.bt_play.pack(side="left")
        self.lb_tempo = ctk.CTkLabel(l, text="", text_color=TXT)
        self.lb_tempo.pack(side="left", padx=8)
        self.lb_nome = ctk.CTkLabel(lado, text="", text_color=SUB, wraplength=self.PW_)
        self.lb_nome.pack(padx=15, pady=(4, 0))
        self.player = MiniPlayer(self, self.tela, self.PW_, self.PH_, self._atualizar)
        self.sel = None
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self._montar()

    def _montar(self):
        lista = recentes()
        if not lista:
            ctk.CTkLabel(self.grade, text="Nenhum corte salvo ainda.\nOs cortes que você salvar aparecem aqui.",
                         text_color=SUB).pack(pady=40)
            return
        for i, r in enumerate(lista):
            card = ctk.CTkFrame(self.grade, fg_color=PAINEL, corner_radius=12, width=150, height=330)
            card.grid(row=i // 4, column=i % 4, padx=7, pady=7)
            card.pack_propagate(False)
            im = miniatura_video(r["arq"], 160)
            img = ctk.CTkLabel(card, text="", image=ctk.CTkImage(im, size=(130, int(130 * im.height / im.width))), cursor="hand2")
            img.pack(pady=(8, 4))
            img.bind("<Button-1>", lambda e, a=r["arq"]: self.assistir(a))
            nome = os.path.basename(r["arq"])
            ctk.CTkLabel(card, text=nome if len(nome) < 20 else nome[:18] + "…", text_color=TITULO,
                         font=ctk.CTkFont(size=12, weight="bold")).pack()
            ctk.CTkLabel(card, text=r.get("data", ""), text_color=SUB, font=ctk.CTkFont(size=11)).pack()
            l = ctk.CTkFrame(card, fg_color="transparent")
            l.pack(pady=(2, 0))
            ctk.CTkButton(l, text="▶", width=40, height=26, fg_color=PINK, hover_color=PINK_H,
                          command=lambda a=r["arq"]: self.assistir(a)).pack(side="left", padx=2)
            ctk.CTkButton(l, text="📁", width=40, height=26, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                          command=lambda a=r["arq"]: self.mostrar_no_explorer(a)).pack(side="left", padx=2)

    def assistir(self, arq):
        self.sel = arq
        self.lb_nome.configure(text=os.path.basename(arq))
        self.player.abrir(arq)

    def play_pause(self):
        self.player.play_pause()

    def _atualizar(self, p):
        if p.arq:
            self.bt_play.configure(text="⏸" if p.rodando else "▶")
            self.lb_tempo.configure(text=f"{cc.fmt(p.pos)} / {cc.fmt(p.dur)}")

    def mostrar_no_explorer(self, arq):
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", os.path.normpath(arq)])

    def abrir_pasta(self):
        p = self.sel and os.path.dirname(self.sel) or self.app.saida
        if p and os.path.isdir(p) and sys.platform == "win32":
            os.startfile(p)

    def fechar(self):
        self.player.parar()
        self.destroy()


class JanelaAtualizacao(ctk.CTkToplevel):
    """Aviso de versão nova, no visual do app."""

    def __init__(self, app, info):
        super().__init__(app)
        self.app, self.info, self.cancelar = app, info, False
        self.title("Atualização disponível")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        w, h = 470, 440 + 26 * max(0, len(info["novidades"]) - 2)
        app.update_idletasks()
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 3
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, self._focar)
        caixa = ctk.CTkFrame(self, fg_color=CARD, corner_radius=18, border_width=2, border_color=PINK)
        caixa.pack(fill="both", expand=True, padx=14, pady=14)
        try:
            im = Image.open(os.path.join(cc.RES, "icone.ico"))
            im.load()
            ctk.CTkLabel(caixa, text="", image=ctk.CTkImage(im, size=(72, 72))).pack(pady=(22, 6))
        except Exception:
            pass
        ctk.CTkLabel(caixa, text="🎉  NOVA VERSÃO DISPONÍVEL", font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=TITULO).pack()
        l = ctk.CTkFrame(caixa, fg_color="transparent")
        l.pack(pady=(8, 4))
        ctk.CTkLabel(l, text=f"v{cc.VERSAO}", text_color=SUB, font=ctk.CTkFont(size=16)).pack(side="left")
        ctk.CTkLabel(l, text="  ➜  ", text_color=CYAN, font=ctk.CTkFont(size=16, weight="bold")).pack(side="left")
        ctk.CTkLabel(l, text=f"v{info['versao']}", text_color=YEL, font=ctk.CTkFont(size=22, weight="bold")).pack(side="left")
        if info["novidades"]:
            nv = ctk.CTkFrame(caixa, fg_color=BG, corner_radius=12)
            nv.pack(fill="x", padx=22, pady=(10, 4))
            ctk.CTkLabel(nv, text="O que mudou:", text_color=CYAN, font=ctk.CTkFont(size=14, weight="bold")).pack(anchor="w", padx=14, pady=(10, 2))
            for item in info["novidades"]:
                ctk.CTkLabel(nv, text=f"•  {item}", text_color=TXT, wraplength=370, justify="left").pack(anchor="w", padx=14)
            ctk.CTkFrame(nv, fg_color="transparent", height=8).pack()
        else:
            ctk.CTkLabel(caixa, text="Melhorias e correções para seus cortes ficarem ainda melhores.",
                         text_color=TXT, wraplength=380).pack(pady=(10, 4))
        bts = ctk.CTkFrame(caixa, fg_color="transparent")
        bts.pack(side="bottom", fill="x", padx=22, pady=(6, 20))
        self.lb = ctk.CTkLabel(caixa, text="", text_color=SUB)
        self.barra = ctk.CTkProgressBar(caixa, progress_color=PINK, width=380)
        self.bt_agora = ctk.CTkButton(bts, text="⬇  ATUALIZAR AGORA", height=46, font=ctk.CTkFont(size=16, weight="bold"),
                                      fg_color=PINK, hover_color=PINK_H, command=self.atualizar)
        self.bt_agora.pack(fill="x")
        self.bt_depois = ctk.CTkButton(bts, text="Atualizar mais tarde", height=34, fg_color="transparent",
                                       hover_color=HOVER2, text_color=SUB2, command=self.fechar)
        self.bt_depois.pack(fill="x", pady=(8, 0))
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        ico = os.path.join(cc.RES, "icone.ico")
        if sys.platform == "win32" and os.path.exists(ico):
            self.after(250, lambda: self.iconbitmap(ico))

    def _focar(self):
        try:
            self.lift()
            self.focus_force()
            self.grab_set()
        except Exception:
            pass

    def fechar(self):
        self.cancelar = True
        try:
            self.grab_release()
        except Exception:
            pass
        self.destroy()

    def atualizar(self):
        url = self.info.get("url")
        if not url:
            import webbrowser
            webbrowser.open(f"{cc.SITE}/?versao={cc.VERSAO}")
            return self.fechar()
        self.bt_agora.configure(state="disabled", text="Baixando a nova versão...")
        self.bt_depois.configure(text="Cancelar")
        self.barra.set(0)
        self.lb.pack(side="bottom", pady=(0, 2))
        self.barra.pack(side="bottom", pady=(6, 2))

        def prog(f, feito, total):
            self.after(0, lambda: (self.barra.set(f),
                                   self.lb.configure(text=f"{int(f * 100)}%   ({feito // 1048576} de {total // 1048576} MB)")))

        def job():
            try:
                arq = cc.baixar_instalador(url, prog, parar=lambda: self.cancelar)
            except Exception:
                if not self.cancelar:
                    import webbrowser
                    webbrowser.open(f"{cc.SITE}/?versao={cc.VERSAO}")
                    self.after(0, self.fechar)
                return
            self.after(0, lambda: self._instalar(arq))
        threading.Thread(target=job, daemon=True).start()

    def _instalar(self, arq):
        self.lb.configure(text="Abrindo o instalador... o Cortador Play vai fechar e abrir atualizado.")
        try:
            if sys.platform == "win32":
                os.startfile(arq)
        finally:
            self.after(1500, self.app.destroy)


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
        cfg = ler_config()
        self.saida = cfg.get("saida") if cfg.get("saida") and os.path.isdir(cfg.get("saida")) else None
        self.tocando = None       # dados do player
        self.cache_legendas = {}  # (vídeo, início, fim) -> palavras
        self.preparando = False
        self._img_tk = None
        self.segs, self.checks = [], []
        self.ocupado = False
        self.cancelar = False
        self.legendador = None
        self.cam_box = None
        self.cam_video = None
        self.cam_buscando = False
        self._cam_depois = []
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
        ctk.CTkLabel(topo, text="✂  CORTADOR", font=ctk.CTkFont(size=28, weight="bold"), text_color=TITULO).pack(side="left")
        ctk.CTkLabel(topo, text=" PLAY", font=ctk.CTkFont(size=28, weight="bold"), text_color=PINK).pack(side="left")
        if getattr(cc, "BETA", False):
            ctk.CTkLabel(topo, text=" BETA ", font=ctk.CTkFont(size=13, weight="bold"), text_color="#1a1033",
                         fg_color=YEL, corner_radius=8).pack(side="left", padx=10, pady=(6, 0))
        ctk.CTkLabel(topo, text=f"Shorts • TikTok • Reels  (1080x1920)   v{cc.VERSAO}{' beta' if getattr(cc, 'BETA', False) else ''}", text_color=SUB2).pack(side="right")
        ctk.CTkButton(topo, text="🖼", width=42, height=36, font=ctk.CTkFont(size=19), fg_color=BTN, hover_color=BTN_H,
                      text_color=TITULO, command=lambda: JanelaGaleria(self)).pack(side="right", padx=(8, 0))
        ctk.CTkButton(topo, text="⚙", width=42, height=36, font=ctk.CTkFont(size=20), fg_color=BTN, hover_color=BTN_H,
                      text_color=TITULO, command=lambda: JanelaConfig(self)).pack(side="right", padx=(14, 0))

        corpo = ctk.CTkFrame(self, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=4, pady=4)
        esq = ctk.CTkScrollableFrame(corpo, fg_color="transparent", width=480)
        esq.pack(side="left", fill="y")
        dir_ = ctk.CTkFrame(corpo, fg_color="transparent")
        dir_.pack(side="left", fill="both", expand=True)

        # 1. vídeo
        c = self._card(esq, "1. Vídeo")
        ctk.CTkButton(c, text="📂  Escolher vídeo", fg_color=PINK, hover_color=PINK_H, command=self.escolher).pack(anchor="w", padx=14)
        l = self._linha(c, (8, 2))
        self.url = ctk.CTkEntry(l, width=300, placeholder_text="ou cole um link do YouTube (vídeo ou live)")
        self.url.pack(side="left")
        self.bt_baixar = ctk.CTkButton(l, text="⬇  Baixar", width=100, fg_color=CYAN, hover_color=CYAN_H,
                                       text_color=TXT_CIANO, command=self.baixar)
        self.bt_baixar.pack(side="left", padx=8)
        self.lb_video = ctk.CTkLabel(c, text="Nenhum vídeo escolhido", text_color=TXT, wraplength=430, justify="left")
        self.lb_video.pack(anchor="w", padx=14, pady=(6, 4))
        ctk.CTkButton(c, text="📁  Pasta dos cortes", fg_color=BTN, hover_color=BTN_H, text_color=TITULO, command=self.escolher_saida).pack(anchor="w", padx=14)
        self.lb_saida = ctk.CTkLabel(c, text=self.saida or "(escolha onde salvar — fica guardado para as próximas vezes)",
                                     text_color=SUB, wraplength=430, justify="left")
        self.lb_saida.pack(anchor="w", padx=14, pady=(4, 12))

        # 2. modo
        c = self._card(esq, "2. Como cortar")
        self.modo = ctk.CTkSegmentedButton(c, values=["Vídeo completo", "Melhores momentos"], command=self.mudou_modo,
                                           selected_color=PINK, selected_hover_color=PINK_H)
        self.modo.set("Vídeo completo")
        self.modo.pack(anchor="w", padx=14)
        self.lb_modo = ctk.CTkLabel(c, text="", text_color=TXT, wraplength=430, justify="left")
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
        self.dur = ctk.CTkSegmentedButton(l, values=["15s", "30s", "60s", "90s", "120s"], command=lambda _=None: self.limpar_lista(),
                                          selected_color=CYAN, selected_hover_color=CYAN_H)
        self.dur.set("15s")
        self.dur.pack(side="left", padx=8)
        l = self._linha(c, (4, 12))
        ctk.CTkLabel(l, text="Pular início (s):").pack(side="left")
        self.pini = ctk.CTkEntry(l, width=55)
        self.pini.insert(0, "0")
        self.pini.pack(side="left", padx=(6, 16))
        ctk.CTkLabel(l, text="Pular fim (s):").pack(side="left")
        self.pfim = ctk.CTkEntry(l, width=55)
        self.pfim.insert(0, "0")
        self.pfim.pack(side="left", padx=6)

        # 3. formato
        c = self._card(esq, "3. Formato vertical")
        self.layout = ctk.StringVar(value="blur")
        for txt, val in [("Jogo inteiro + fundo desfocado", "blur"), ("Tela cheia (corta as laterais)", "cheia"),
                         ("Tela dividida (jogo em cima, você embaixo)", "dividida")]:
            ctk.CTkRadioButton(c, text=txt, variable=self.layout, value=val, fg_color=PINK,
                               command=self.mudou_layout).pack(anchor="w", padx=14, pady=2)
        self.box_div = ctk.CTkFrame(c, fg_color=PAINEL, corner_radius=10)
        l = ctk.CTkFrame(self.box_div, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=(8, 2))
        ctk.CTkLabel(l, text="Embaixo:").pack(side="left")
        self.baixo = ctk.CTkSegmentedButton(l, values=["Câmera automática", "Canto do vídeo", "Personagem"], command=lambda _=None: self.mudou_layout(),
                                            selected_color=CYAN, selected_hover_color=CYAN_H)
        self.baixo.set("Câmera automática")
        self.baixo.pack(side="left", padx=8)
        self.box_canto = ctk.CTkFrame(self.box_div, fg_color="transparent")
        l = ctk.CTkFrame(self.box_canto, fg_color="transparent")
        l.pack(anchor="w", pady=2)
        ctk.CTkLabel(l, text="Qual canto:").pack(side="left")
        self.canto = ctk.CTkOptionMenu(l, values=list(cc.CANTOS), fg_color=BTN, button_color=BTN_H, text_color=TITULO,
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
        self.lb_div = ctk.CTkLabel(self.box_div, text="", text_color=SUB, wraplength=400, justify="left")
        self.lb_div.pack(anchor="w", padx=10, pady=(0, 8))
        self.box_pers = ctk.CTkFrame(self.box_div, fg_color="transparent")
        self.thumb_pers = ctk.CTkLabel(self.box_pers, text="", width=60, height=60)
        self.thumb_pers.pack(side="left", padx=(0, 8))
        self.bt_pers = ctk.CTkButton(self.box_pers, text="➕  Adicionar personagem", fg_color=PINK, hover_color=PINK_H,
                                     command=self.adicionar_personagem)
        self.bt_pers.pack(side="left")
        self.bt_pers_rm = ctk.CTkButton(self.box_pers, text="Remover", width=70, fg_color=PERIGO, hover_color=PERIGO_H,
                                        command=self.remover_personagem)
        l = self._linha(c)
        self.lin_zoom = l
        ctk.CTkLabel(l, text="Zoom do vídeo:", width=110, anchor="w").pack(side="left")
        self.zoom = ctk.CTkSlider(l, from_=0, to=150, number_of_steps=30, width=200, progress_color=CYAN, button_color=CYAN,
                                  command=lambda v: self.lb_zoom.configure(text=f"{max(10, int(v))}%"))
        self.zoom.set(100)
        self.zoom.bind("<ButtonRelease-1>", lambda e: self.previa())
        self.zoom.pack(side="left", padx=8)
        self.lb_zoom = ctk.CTkLabel(l, text="100%", width=45)
        self.lb_zoom.pack(side="left")
        ctk.CTkButton(l, text="↺", width=28, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=lambda: (self.zoom.set(100), self.lb_zoom.configure(text="100%"), self.previa())).pack(side="left")
        l = self._linha(c, (0, 8))
        self.lin_zoomcam = l
        ctk.CTkLabel(l, text="Zoom da câmera:", width=110, anchor="w").pack(side="left")
        self.zoom_cam = ctk.CTkSlider(l, from_=0, to=150, number_of_steps=30, width=200, progress_color=PINK, button_color=PINK,
                                      command=lambda v: self.lb_zoomcam.configure(text=f"{max(10, int(v))}%"))
        self.zoom_cam.set(100)
        self.zoom_cam.bind("<ButtonRelease-1>", lambda e: self.previa())
        self.zoom_cam.pack(side="left", padx=8)
        self.lb_zoomcam = ctk.CTkLabel(l, text="100%", width=45)
        self.lb_zoomcam.pack(side="left")
        ctk.CTkButton(l, text="↺", width=28, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=lambda: (self.zoom_cam.set(100), self.lb_zoomcam.configure(text="100%"), self.previa())).pack(side="left")

        # 4. extras
        c = self._card(esq, "4. Extras")
        self.leg_on = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(c, text="Legendas automáticas (estilo TikTok)", variable=self.leg_on, fg_color=PINK).pack(anchor="w", padx=14, pady=2)
        ctk.CTkLabel(c, text="Deixa cada corte mais lento. Na 1ª vez baixa o leitor de fala (~150 MB).",
                     text_color=SUB, wraplength=390, justify="left").pack(anchor="w", padx=40)
        l = self._linha(c, (10, 2))
        ctk.CTkLabel(l, text="🔊 Volume do vídeo:").pack(side="left")
        self.volume = ctk.CTkSlider(l, from_=0, to=200, number_of_steps=40, width=180, progress_color=PINK, button_color=PINK,
                                    command=lambda v: self.lb_vol.configure(text=f"{int(v)}%"))
        self.volume.set(100)
        self.volume.pack(side="left", padx=8)
        self.lb_vol = ctk.CTkLabel(l, text="100%", width=45)
        self.lb_vol.pack(side="left")
        ctk.CTkButton(l, text="↺", width=28, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=lambda: (self.volume.set(100), self.lb_vol.configure(text="100%"))).pack(side="left")
        self.barra_on = ctk.BooleanVar(value=True)
        ctk.CTkCheckBox(c, text="Barra de progresso no topo", variable=self.barra_on, fg_color=PINK).pack(anchor="w", padx=14, pady=(8, 2))
        self.etq_on = ctk.BooleanVar(value=False)
        ctk.CTkCheckBox(c, text="Etiqueta no topo do vídeo", variable=self.etq_on, fg_color=PINK).pack(anchor="w", padx=14, pady=(8, 2))
        self.etq = ctk.CTkEntry(c, width=330, placeholder_text="Ex.: IT TAKES TWO")
        self.etq.pack(anchor="w", padx=40)
        ctk.CTkLabel(c, text="No modo 'Vídeo completo' ele soma ' • PARTE 1, 2, 3...' sozinho.",
                     text_color=SUB).pack(anchor="w", padx=40, pady=(2, 12))

        # direita: prévia + lista
        caixa = ctk.CTkFrame(dir_, fg_color=CARD, corner_radius=14)
        caixa.pack(fill="both", expand=True, padx=10, pady=6)
        cab = ctk.CTkFrame(caixa, fg_color="transparent")
        cab.pack(fill="x", padx=12, pady=(10, 4))
        ctk.CTkLabel(cab, text="5. Cortes", font=ctk.CTkFont(size=15, weight="bold"), text_color=CYAN).pack(side="left")
        self.bt_analisar = ctk.CTkButton(cab, text="🔍  Gerar lista", width=130, fg_color=BTN, hover_color=BTN_H, text_color=TITULO, command=self.analisar)
        self.bt_analisar.pack(side="right")
        ctk.CTkButton(cab, text="Desmarcar", width=90, fg_color="transparent", border_width=1, border_color=BORDA, text_color=TITULO,
                      command=lambda: [v.set(False) for v in self.checks]).pack(side="right", padx=4)
        ctk.CTkButton(cab, text="Marcar todos", width=100, fg_color="transparent", border_width=1, border_color=BORDA, text_color=TITULO,
                      command=lambda: [v.set(True) for v in self.checks]).pack(side="right", padx=4)
        meio = ctk.CTkFrame(caixa, fg_color="transparent")
        meio.pack(fill="both", expand=True, padx=8)
        col = ctk.CTkFrame(meio, fg_color="transparent")
        col.pack(side="left", padx=6, pady=6, anchor="n")
        quadro = tk.Frame(col, width=PW, height=PH, bg=FUNDO2)
        quadro.pack()
        quadro.pack_propagate(False)
        self.prev = tk.Label(quadro, text="Prévia", fg=TITULO, bg=FUNDO2, font=("Segoe UI", 11))
        self.prev.pack(fill="both", expand=True)
        self.ctrl = ctk.CTkFrame(col, fg_color=FUNDO2, corner_radius=10, width=PW)
        l = ctk.CTkFrame(self.ctrl, fg_color="transparent")
        l.pack(fill="x", padx=6, pady=(6, 2))
        self.bt_play = ctk.CTkButton(l, text="⏸", width=36, fg_color=PINK, hover_color=PINK_H, command=self.play_pause)
        self.bt_play.pack(side="left")
        self.lb_tempo = ctk.CTkLabel(l, text="00:00 / 00:00", text_color=TXT)
        self.lb_tempo.pack(side="left", padx=8)
        ctk.CTkButton(l, text="✕", width=30, fg_color="transparent", hover_color=BTN, command=self.fechar_player).pack(side="right")
        self.sl_tempo = ctk.CTkSlider(self.ctrl, from_=0, to=1, width=PW - 20, progress_color=PINK, button_color=PINK,
                                      command=self._arrastando)
        self.sl_tempo.bind("<ButtonRelease-1>", self._soltou_tempo)
        self.sl_tempo.pack(padx=6, pady=2)
        self.bt_salvar1 = ctk.CTkButton(self.ctrl, text="💾  Salvar este corte", fg_color=CYAN, hover_color=CYAN_H,
                                        text_color=TXT_CIANO, command=self.salvar_este)
        self.bt_salvar1.pack(fill="x", padx=6, pady=(4, 8))
        self._arrastando_tempo = False
        self.after(40, self._loop_player)
        self.lista = ctk.CTkScrollableFrame(meio, fg_color=FUNDO2, corner_radius=10)
        self.lista.pack(side="left", fill="both", expand=True, padx=6, pady=6)
        ctk.CTkLabel(self.lista, text="Escolha o vídeo e clique em 'Gerar lista'.", text_color=SUB).pack(pady=20)

        baixo = ctk.CTkFrame(dir_, fg_color=CARD, corner_radius=14)
        baixo.pack(fill="x", padx=10, pady=6)
        self.barra = ctk.CTkProgressBar(baixo, progress_color=PINK)
        self.barra.set(0)
        self.barra.pack(fill="x", padx=14, pady=(14, 4))
        self.lb_status = ctk.CTkLabel(baixo, text="Pronto.", text_color=TXT, wraplength=560, justify="left")
        self.lb_status.pack(anchor="w", padx=14)
        bts = ctk.CTkFrame(baixo, fg_color="transparent")
        bts.pack(fill="x", padx=14, pady=(4, 14))
        self.bt_cortar = ctk.CTkButton(bts, text="✂  CORTAR SELECIONADOS", height=44, font=ctk.CTkFont(size=16, weight="bold"),
                                       fg_color=PINK, hover_color=PINK_H, command=self.cortar)
        self.bt_cortar.pack(side="left", fill="x", expand=True)
        self.bt_cancelar = ctk.CTkButton(bts, text="Cancelar", width=100, height=44, fg_color=PERIGO, hover_color=PERIGO_H,
                                         command=self.pedir_cancelar, state="disabled")
        self.bt_cancelar.pack(side="left", padx=8)
        ctk.CTkButton(bts, text="📁 Abrir pasta", width=120, height=44, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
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
        return {"layout": self.layout.get(), "zoom": max(10, self.zoom.get()) / 100, "zoom_cam": max(10, self.zoom_cam.get()) / 100,
                "volume": self.volume.get() / 100, "barra": self.barra_on.get(),
                "fonte_baixo": {"Câmera automática": "camera", "Canto do vídeo": "canto"}.get(self.baixo.get(), "personagem"),
                "cam_box": self.cam_box if self.cam_video == self.video else None,
                **self._opcoes_pref(),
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
            self.lin_zoomcam.pack(anchor="w", padx=14, pady=(0, 8), after=self.lin_zoom)
            modo = self.baixo.get()
            if modo == "Canto do vídeo":
                self.box_canto.pack(anchor="w", padx=10, pady=2, before=self.lb_div)
                self.lb_div.configure(text="Recorta o canto escolhido do vídeo e mostra inteiro embaixo.")
            else:
                self.box_canto.pack_forget()
                if modo == "Câmera automática":
                    self.buscar_camera()
                else:
                    self._atualizar_personagem()
            if modo != "Personagem":
                self.box_pers.pack_forget()
        else:
            self.box_div.pack_forget()
            self.lin_zoomcam.pack_forget()
        if prev:
            self.previa()

    def _atualizar_personagem(self):
        pp = cc.pasta_personagem()
        self.box_pers.pack(anchor="w", padx=10, pady=(0, 10), after=self.lb_div)
        if pp:
            im = Image.open(os.path.join(pp, "fechada.png"))
            im.load()
            self.thumb_pers.configure(image=ctk.CTkImage(im, size=(60, 60)))
            self.thumb_pers.pack(side="left", padx=(0, 8), before=self.bt_pers)
            self.bt_pers.configure(text="🔄  Trocar personagem")
            self.bt_pers_rm.pack(side="left", padx=6)
            self.lb_div.configure(text="Seu personagem aparece embaixo, abre a boca com o som do vídeo e pisca sozinho.")
        else:
            self.thumb_pers.pack_forget()
            self.bt_pers.configure(text="➕  Adicionar personagem")
            self.bt_pers_rm.pack_forget()
            self.lb_div.configure(text="Sem webcam no vídeo? Adicione um personagem seu (PNG ou JPG). "
                                       "Pode ser 1 imagem, ou 3: boca fechada, boca aberta e piscando.")

    def adicionar_personagem(self):
        tipos = [("Imagens", "*.png *.jpg *.jpeg *.webp"), ("Todos", "*.*")]
        messagebox.showinfo("Cortador Play", "1 de 3: escolha a imagem do personagem de BOCA FECHADA.")
        fechada = filedialog.askopenfilename(title="1/3 - Boca fechada", filetypes=tipos)
        if not fechada:
            return
        aberta = piscando = None
        if messagebox.askyesno("Cortador Play", "2 de 3: você tem uma imagem com a BOCA ABERTA (falando)?\n\n"
                                                "Se tiver, ele abre a boca quando tiver som no vídeo."):
            aberta = filedialog.askopenfilename(title="2/3 - Boca aberta", filetypes=tipos) or None
        if messagebox.askyesno("Cortador Play", "3 de 3: você tem uma imagem PISCANDO (olhos fechados)?"):
            piscando = filedialog.askopenfilename(title="3/3 - Piscando", filetypes=tipos) or None
        try:
            cc.salvar_personagem(fechada, aberta, piscando)
        except Exception as e:
            messagebox.showerror("Cortador Play", f"Não consegui usar essa imagem:\n{e}")
            return
        self._atualizar_personagem()
        self.previa()

    def remover_personagem(self):
        if messagebox.askyesno("Cortador Play", "Remover o personagem?"):
            cc.remover_personagem()
            self._atualizar_personagem()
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
        if not self.video:
            return
        if self.cam_buscando:
            if depois:
                self._cam_depois.append(depois)
            return
        if self.cam_video == self.video:
            if depois:
                depois()
            return
        self.cam_buscando = True
        self.lb_div.configure(text=self._texto_camera())
        video, total = self.video, self.total
        pi, pf = self._num(self.pini, 0), self._num(self.pfim, 0)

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
                pend, self._cam_depois = self._cam_depois, []
                for f in ([depois] if depois else []) + pend:
                    f()
            self.after(0, fim)
        threading.Thread(target=job, daemon=True).start()

    def checar_atualizacao(self):
        def job():
            try:
                info = cc.checar_atualizacao()
            except Exception:
                return
            if info:
                self.after(0, lambda: JanelaAtualizacao(self, info))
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
        pasta = os.path.join(self.saida, "Vídeos baixados") if self.saida else os.path.join(os.path.expanduser("~"), "Videos", "Cortador Play")
        self.cancelar = False
        self._travar(True)
        self.bt_baixar.configure(state="disabled")

        def prog(p, txt):
            pct = int(p * 100)
            self.status(txt, p)
            self.after(0, lambda: None if self.tocando else self.prev.configure(image="", text=f"Baixando o vídeo...\n\n{pct}%\n\n" + txt.split("•")[-1].strip()))

        def job():
            try:
                self.status("Conectando ao YouTube...", 0)
                arq = cc.baixar(url, pasta, prog, parar=lambda: self.cancelar)
                if not self.lb_status.cget("text").startswith("Esse vídeo já estava"):
                    self.status("✅ Download concluído!", 1)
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
        cod = cc.codec_video(p)
        if cod in ("av1", "vp9"):
            self.after(300, lambda: self.status(f"⚠ Este vídeo usa o formato {cod.upper()}, que é pesado pra PCs mais antigos: "
                                                f"as prévias e os cortes podem demorar bem mais."))
        self.lb_video.configure(text=f"{os.path.basename(p)}\nDuração: {cc.fmt(self.total)}")
        self.lb_saida.configure(text=self._pasta_saida())
        self.limpar_lista()
        if self.layout.get() == "dividida" and self.baixo.get() == "Câmera automática":
            self.buscar_camera()
        self.previa()

    def escolher_saida(self):
        p = filedialog.askdirectory(title="Onde salvar os cortes", initialdir=self.saida or os.path.expanduser("~"))
        if p:
            self.saida = p
            salvar_config(saida=p)
            self.lb_saida.configure(text=p)
            return True
        return False

    def _garantir_pasta(self):
        """Se a pessoa ainda não escolheu a pasta, pergunta uma vez (e guarda)."""
        if self.saida and os.path.isdir(self.saida):
            return True
        messagebox.showinfo("Cortador Play", "Escolha a pasta onde os cortes vão ser salvos.\n(O programa guarda e não pergunta mais.)")
        return self.escolher_saida()

    def _pasta_saida(self):
        if self.saida:
            return self.saida
        nome = os.path.splitext(os.path.basename(self.video))[0]
        return os.path.join(os.path.dirname(self.video), "Cortes", nome)

    def limpar_lista(self):
        for w in self.lista.winfo_children():
            w.destroy()
        self.segs, self.checks = [], []
        ctk.CTkLabel(self.lista, text="Clique em 'Gerar lista'.", text_color=SUB).pack(pady=20)

    # ------------------------------------------------------------ prévia
    def previa(self, t=None):
        if not self.video:
            return
        if t is None:
            t = self.segs[0]["inicio"] + 1 if self.segs else min(self.total / 2, self._num(self.pini, 0) + 30)
        op = self.opcoes()

        def job():
            out = os.path.join(self.tmpdir, f"prev_{threading.get_ident()}.png")
            if cc.miniatura(self.video, t, op, out):
                im = Image.open(out)
                im.load()
                im = im.resize((PW, PH), Image.BILINEAR)
                def mostrar():
                    if self.tocando:
                        return
                    self._img_tk = ImageTk.PhotoImage(im)
                    self.prev.configure(image=self._img_tk, text="")
                self.after(0, mostrar)
        threading.Thread(target=job, daemon=True).start()

    def _palavras(self, s, avisar=None):
        """Transcreve o trecho (uma vez só; a prévia e o corte final reaproveitam)."""
        chave = (self.video, round(s["inicio"], 2), round(s["fim"], 2))
        if chave not in self.cache_legendas:
            if self.legendador is None:
                self.legendador = cc.Legendador("base")
            if avisar:
                avisar()
            self.legendador.carregar()
            self.cache_legendas[chave] = self.legendador.palavras(self.video, s["inicio"], s["fim"] - s["inicio"])
        return self.cache_legendas[chave]

    def assistir(self, s, bt):
        """Gera uma versão rápida do trecho e toca aqui dentro do programa."""
        if not self.video:
            return
        if (self.layout.get() == "dividida" and self.baixo.get() == "Câmera automática"
                and self.cam_video != self.video):
            bt.configure(state="disabled", text="…")
            self.buscar_camera(depois=lambda: self.assistir(s, bt))
            return
        if self.preparando:
            self.status("Espere a prévia que já está sendo preparada terminar.")
            return
        self.preparando = True
        op = self.opcoes()
        bt.configure(state="disabled", text="…")
        self.fechar_player()
        self.prev.configure(image="", text="Preparando a prévia...")

        def job():
            out = os.path.join(self.tmpdir, f"assistir_{int(s['inicio'])}_{int(time.time())}.mp4")
            try:
                def prog(f):
                    pct = int(f * 100)
                    self.after(0, lambda: (None if self.tocando else self.prev.configure(image="", text=f"Preparando a prévia...\n\n{pct}%"),
                                           bt.configure(text=f"{pct}%")))
                    self.status(f"Preparando a prévia... {pct}%", f)
                if self.leg_on.get():
                    def avisar():
                        self.status("Escrevendo as legendas da prévia... (na 1ª vez baixa o leitor de fala)", 0)
                        self.after(0, lambda: None if self.tocando else self.prev.configure(image="", text="Escrevendo as legendas..."))
                    op["palavras"] = self._palavras(s, avisar)
                cc.cortar(self.video, s["inicio"], s["fim"], out, op, previa=True, progresso=prog)
                wav = out[:-4] + ".wav"
                if sys.platform == "win32":
                    subprocess.run([cc.FF, "-y", "-v", "error", "-i", out, "-vn", "-ac", "2", "-ar", "44100", wav],
                                   creationflags=cc.LEVE)
                self.status("Prévia pronta! Tocando aqui ao lado.", 0)
                self.after(0, lambda: self.abrir_player(out, s, wav))
            except Exception as e:
                self.after(0, lambda: messagebox.showerror("Cortador Play", f"Não consegui gerar a prévia:\n{e}"))
            finally:
                self.preparando = False
                self.after(0, lambda: bt.configure(state="normal", text="▶"))
        threading.Thread(target=job, daemon=True).start()

    # ------------------------------------------------------------ player
    def abrir_player(self, arq, seg, wav=None):
        dur = seg["fim"] - seg["inicio"]
        self.tocando = {"arq": arq, "seg": seg, "dur": dur, "pos": 0.0, "rodando": False,
                        "proc": None, "t0": 0.0, "ini": 0.0, "frame": None, "gen": 0, "wav": wav}
        self.sl_tempo.configure(to=max(0.1, dur))
        self.ctrl.pack(fill="x", pady=(6, 0))
        self._tocar(0.0)

    def _parar_midia(self):
        t = self.tocando
        if not t:
            return
        t["gen"] += 1
        p = t.get("proc")
        if p and p.poll() is None:
            p.kill()
        t["proc"] = None
        if sys.platform == "win32":
            try:
                import winsound
                winsound.PlaySound(None, 0)
            except Exception:
                pass

    def _tocar(self, pos):
        t = self.tocando
        if not t:
            return
        self._parar_midia()
        pos = max(0.0, min(pos, t["dur"] - 0.05))
        gen = t["gen"]
        # som (Windows): toca o áudio já preparado; se pulou pra outro ponto, prepara em segundo plano
        if sys.platform == "win32":
            def som(pos=pos, gen=gen):
                try:
                    import winsound
                    if pos < 0.05 and t.get("wav") and os.path.exists(t["wav"]):
                        wav = t["wav"]
                    else:
                        wav = os.path.join(self.tmpdir, f"som_{gen}.wav")
                        subprocess.run([cc.FF, "-y", "-v", "error", "-ss", f"{pos:.2f}", "-i", t["arq"], "-vn", "-ac", "2",
                                        "-ar", "44100", wav], creationflags=cc.LEVE)
                    if self.tocando is t and t["gen"] == gen and os.path.exists(wav):
                        # alinha o vídeo com o momento em que o som começa
                        t["t0"] = time.time() - (t["pos"] - pos)
                        winsound.PlaySound(wav, winsound.SND_FILENAME | winsound.SND_ASYNC)
                except Exception:
                    pass
            threading.Thread(target=som, daemon=True).start()
        p = subprocess.Popen([cc.FF, "-v", "error", "-threads", "1", "-ss", f"{pos:.2f}", "-i", t["arq"], "-an",
                              "-vf", f"scale={PW}:{PH},fps=30", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                             stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, creationflags=cc.LEVE)
        t.update(proc=p, ini=pos, pos=pos, t0=time.time(), rodando=True)
        self.bt_play.configure(text="⏸")

        def leitor():
            n = PW * PH * 3
            i = 0
            while self.tocando is t and t["gen"] == gen:
                buf = p.stdout.read(n)
                if len(buf) < n:
                    break
                alvo = t["t0"] + i / 30
                espera = alvo - time.time()
                if espera > 0:
                    time.sleep(espera)
                elif espera < -0.1:   # atrasado: pula o quadro
                    i += 1
                    continue
                if self.tocando is t and t["gen"] == gen:
                    t["frame"] = buf
                i += 1
            if self.tocando is t and t["gen"] == gen:
                t["rodando"] = False
                t["fim"] = True
        threading.Thread(target=leitor, daemon=True).start()

    def _loop_player(self):
        t = self.tocando
        if t:
            if t.get("frame"):
                buf, t["frame"] = t["frame"], None
                self._img_tk = ImageTk.PhotoImage(Image.frombytes("RGB", (PW, PH), buf))
                self.prev.configure(image=self._img_tk, text="")
            if t["rodando"]:
                t["pos"] = min(t["dur"], t["ini"] + time.time() - t["t0"])
            if t.pop("fim", False):
                t["pos"] = t["dur"]
                self.bt_play.configure(text="▶")
            if not self._arrastando_tempo:
                self.sl_tempo.set(t["pos"])
            self.lb_tempo.configure(text=f"{cc.fmt(t['pos'])} / {cc.fmt(t['dur'])}")
        self.after(30, self._loop_player)

    def play_pause(self):
        t = self.tocando
        if not t:
            return
        if t["rodando"]:
            self._parar_midia()
            t["rodando"] = False
            self.bt_play.configure(text="▶")
        else:
            self._tocar(0.0 if t["pos"] >= t["dur"] - 0.1 else t["pos"])

    def _arrastando(self, v):
        self._arrastando_tempo = True
        if self.tocando:
            self.lb_tempo.configure(text=f"{cc.fmt(v)} / {cc.fmt(self.tocando['dur'])}")

    def _soltou_tempo(self, _e=None):
        self._arrastando_tempo = False
        t = self.tocando
        if t:
            v = self.sl_tempo.get()
            if t["rodando"]:
                self._tocar(v)
            else:
                t["pos"] = v

    def fechar_player(self):
        if self.tocando:
            self._parar_midia()
            self.tocando = None
        self.ctrl.pack_forget()
        self.previa()

    def salvar_este(self):
        t = self.tocando
        if not t or self.ocupado:
            return
        seg = t["seg"]
        i = next((k for k, s_ in enumerate(self.segs, 1) if s_ is seg), 1)
        for k, (s_, v) in enumerate(zip(self.segs, self.checks)):
            v.set(s_ is seg)
        self.cortar(apenas=[(i, seg)])

    # ------------------------------------------------------------ lista
    def analisar(self):
        if not self.video:
            messagebox.showinfo("Cortador Play", "Escolha um vídeo primeiro.")
            return
        if self.ocupado:
            return
        dur = int(self.dur.get().rstrip("s"))
        pi, pf = self._num(self.pini, 0), self._num(self.pfim, 0)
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
            ctk.CTkLabel(self.lista, text="Nenhum trecho encontrado. Diminua o 'Pular início/fim'.", text_color=SUB).pack(pady=20)
            return
        for i, s in enumerate(segs, 1):
            v = ctk.BooleanVar(value=True)
            self.checks.append(v)
            linha = ctk.CTkFrame(self.lista, fg_color=CARD, corner_radius=8)
            linha.pack(fill="x", padx=4, pady=3)
            nome = f"Parte {i}" if completo else f"Momento {i}"
            estrelas = "" if completo else "  " + "★" * max(1, round(s["nota"] * 5))
            bt = ctk.CTkButton(linha, text="▶", width=34, fg_color=PINK, hover_color=PINK_H)
            bt.configure(command=lambda s=s, b=bt: self.assistir(s, b))
            bt.pack(side="right", padx=(2, 6))
            ctk.CTkButton(linha, text="👁", width=34, fg_color="transparent", hover_color=BTN,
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
    def cortar(self, apenas=None):
        if self.layout.get() == "dividida" and self.baixo.get() == "Personagem" and not cc.pasta_personagem():
            messagebox.showinfo("Cortador Play", "Adicione um personagem primeiro (botão '➕ Adicionar personagem').")
            return
        if (self.video and self.layout.get() == "dividida" and self.baixo.get() == "Câmera automática"
                and self.cam_video != self.video):
            self.buscar_camera(depois=lambda: self.cortar(apenas))
            return
        if not self.video:
            messagebox.showinfo("Cortador Play", "Escolha um vídeo primeiro.")
            return
        if not self.segs:
            self.analisar()
            messagebox.showinfo("Cortador Play", "Gerei a lista de cortes. Confira e clique em CORTAR de novo.")
            return
        escolhidos = apenas or [(i, s) for i, (s, v) in enumerate(zip(self.segs, self.checks), 1) if v.get()]
        if not escolhidos:
            messagebox.showinfo("Cortador Play", "Marque pelo menos um corte.")
            return
        if not self._garantir_pasta():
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
            usados, salvos = set(), []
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
                        op["palavras"] = self._palavras(s)
                    saida = self._caminho_livre(pasta, self._nome_arquivo(prefixo, i), usados)
                    tot = len(escolhidos)

                    def prog(f, k=k, base_txt=base_txt):
                        geral = (k + f) / tot
                        self.status(f"Salvando corte {base_txt}...  {int(f * 100)}%   (total: {int(geral * 100)}%)", geral)
                    prog(0)
                    if cc.cortar(self.video, s["inicio"], s["fim"], saida, op, parar=lambda: self.cancelar, progresso=prog):
                        feitos += 1
                        salvos.append(saida)
                        adicionar_recente(saida)
                if self.cancelar:
                    self.status(f"Cancelado. {feitos} corte(s) prontos em: {pasta}", 0)
                else:
                    self.status(f"Pronto! {feitos} corte(s) salvos em: {pasta}", 1)
                    self.after(0, lambda: JanelaPronto(self, salvos, pasta))
            except Exception as e:
                traceback.print_exc()
                self.status("Deu erro ao cortar.", 0)
                self.after(0, lambda: messagebox.showerror("Cortador Play", f"Erro:\n{e}"))
            finally:
                self.after(0, lambda: self._travar(False))
        threading.Thread(target=job, daemon=True).start()

    def _opcoes_pref(self):
        p = prefs()
        o = {k: p[k] for k in ("leg_fonte", "leg_tam", "leg_pos", "leg_cor", "normalizar", "res", "fps")}
        if p["marca_on"] and p["marca_arquivo"] and os.path.exists(p["marca_arquivo"]):
            o["marca"] = {"arquivo": p["marca_arquivo"], "pos": p["marca_pos"], "opac": p["marca_opac"], "tam": p["marca_tam"]}
        return o

    def _nome_arquivo(self, tipo, n):
        modelo = prefs().get("nome") or "{tipo}_{n}"
        video = os.path.splitext(os.path.basename(self.video))[0]
        video = "".join(c for c in video if c not in '\\/:*?"<>|').strip()[:60] or "video"
        try:
            nome = modelo.format(video=video, tipo=tipo, n=f"{n:02d}", data=time.strftime("%Y-%m-%d"))
        except Exception:
            nome = f"{tipo}_{n:02d}"
        nome = "".join(c for c in nome if c not in '\\/:*?"<>|').strip() or f"{tipo}_{n:02d}"
        return nome + ".mp4"

    def _caminho_livre(self, pasta, nome, usados):
        """Nunca sobrescreve: se o nome já existe (ou já foi usado neste lote), vira 'nome (2).mp4'."""
        base, ext = os.path.splitext(nome)
        caminho, k = os.path.join(pasta, nome), 2
        while caminho in usados or os.path.exists(caminho):
            caminho = os.path.join(pasta, f"{base} ({k}){ext}")
            k += 1
        usados.add(caminho)
        return caminho

    def reiniciar(self):
        """Fecha e abre o app de novo (pra aplicar o tema)."""
        try:
            self.fechar_player()
        except Exception:
            pass
        if getattr(sys, "frozen", False):
            cmd = [sys.executable]
        else:
            exe = sys.executable
            w = os.path.join(os.path.dirname(exe), "pythonw.exe")
            cmd = [w if os.path.exists(w) else exe, os.path.abspath(__file__)]
        subprocess.Popen(cmd, cwd=os.path.dirname(os.path.abspath(__file__)))
        self.destroy()

    def abrir_pasta(self):
        if not self.video:
            return
        p = self._pasta_saida()
        os.makedirs(p, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(p)


if __name__ == "__main__":
    app = App()

    def sair():
        try:
            app.fechar_player()
        except Exception:
            pass
        app.destroy()
    app.protocol("WM_DELETE_WINDOW", sair)
    app.mainloop()
