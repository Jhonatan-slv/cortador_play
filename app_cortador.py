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
from PIL import Image, ImageOps, ImageTk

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


PREF_PADRAO = {"leg_estilo": "Gamer", "leg_fonte": "Arial Black", "leg_tam": "M", "leg_pos": "auto", "leg_cor": "#FFD21E",
               "normalizar": True, "marca_on": False, "marca_arquivo": "", "marca_pos": "cima_dir", "marca_opac": 0.8,
               "marca_tam": 0.16, "res": 1080, "fps": 30, "nome": "{tipo}_{n}", "perfil": "equilibrado"}
# o que a tela principal guarda entre uma vez e outra (valores recomendados)
ESTADO_PADRAO = {"ui": "simples", "corte": "melhores", "qtd": 5, "dur": "60s", "preset": "Gameplay", "layout": "blur",
                 "baixo": "camera", "canto": "Superior direito", "ctam": 28, "zoom": 100, "zoom_cam": 100, "volume": 100,
                 "leg_on": True, "barra": True, "etq_on": False, "etq": "", "etq_tempo": 2}
# estilos prontos: só combinam opções que o app já tem
PRESETS_PADRAO = {
    "Gameplay":     {"layout": "blur", "dur": "60s", "leg_on": True, "leg_estilo": "Gamer", "leg_tam": "M", "zoom": 100, "barra": True},
    "Podcast":      {"layout": "cheia", "dur": "60s", "leg_on": True, "leg_estilo": "Podcast", "leg_tam": "G", "zoom": 100, "barra": False},
    "React":        {"layout": "dividida", "baixo": "camera", "dur": "60s", "leg_on": True, "leg_estilo": "Gamer", "leg_tam": "M",
                     "zoom": 100, "zoom_cam": 100, "barra": True},
    "Shorts":       {"layout": "blur", "dur": "60s", "leg_on": True, "leg_estilo": "Viral", "leg_tam": "G", "zoom": 100, "barra": True},
    "Corte rápido": {"layout": "blur", "dur": "30s", "leg_on": True, "leg_estilo": "Gamer", "leg_tam": "P", "zoom": 100, "barra": True},
}


def estado():
    e = dict(ESTADO_PADRAO)
    e.update(ler_config().get("estado", {}))
    return e


def presets():
    p = ler_config().get("presets")
    return dict(p) if isinstance(p, dict) and p else {k: dict(v) for k, v in PRESETS_PADRAO.items()}


def salvar_presets(p):
    salvar_config(presets=p)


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


def _guardar_recentes(lista):
    # até 40 no histórico, mas os favoritos nunca saem sozinhos
    favs = [r for r in lista if r.get("fav")]
    outros = [r for r in lista if not r.get("fav")][:max(0, 40 - len(favs))]
    salvar_config(recentes=[r for r in lista if r in favs or r in outros])


def adicionar_recente(arq, dur=None):
    lista = [r for r in ler_config().get("recentes", []) if r.get("arq") != arq]
    lista.insert(0, {"arq": arq, "data": time.strftime("%d/%m/%Y %H:%M"), "dur": dur})
    _guardar_recentes(lista)


def mudar_recente(arq, **kw):
    lista = ler_config().get("recentes", [])
    for r in lista:
        if r.get("arq") == arq:
            r.update(kw)
    _guardar_recentes(lista)


def tirar_recente(arq=None):
    """Tira do histórico (o arquivo continua no computador). Sem arq = limpa tudo."""
    lista = [] if arq is None else [r for r in ler_config().get("recentes", []) if r.get("arq") != arq]
    salvar_config(recentes=lista)


def mandar_pra_lixeira(path):
    """Manda o arquivo pra Lixeira do Windows (dá pra recuperar)."""
    if sys.platform != "win32":
        os.remove(path)
        return True
    import ctypes
    from ctypes import wintypes

    class SHFILEOPSTRUCTW(ctypes.Structure):
        _fields_ = [("hwnd", wintypes.HWND), ("wFunc", wintypes.UINT), ("pFrom", wintypes.LPCWSTR),
                    ("pTo", wintypes.LPCWSTR), ("fFlags", ctypes.c_uint16), ("fAnyOperationsAborted", wintypes.BOOL),
                    ("hNameMappings", ctypes.c_void_p), ("lpszProgressTitle", wintypes.LPCWSTR)]
    op = SHFILEOPSTRUCTW(None, 3, os.path.abspath(path) + "\0", None, 0x0040 | 0x0010 | 0x0400 | 0x0004, False, None, None)
    return ctypes.windll.shell32.SHFileOperationW(ctypes.byref(op)) == 0


def salvar_config(**kw):
    c = ler_config()
    c.update(kw)
    try:
        os.makedirs(os.path.dirname(CONFIG), exist_ok=True)
        with open(CONFIG, "w", encoding="utf-8") as f:
            json.dump(c, f, ensure_ascii=False, indent=1)
    except Exception:
        pass

class Dica:
    """Balãozinho de ajuda ao passar o mouse."""

    def __init__(self, w, texto):
        self.w, self.texto, self.tip = w, texto, None
        alvos = list(getattr(w, "_buttons_dict", {}).values()) or [w]   # botão segmentado: cada pedaço
        for a in alvos:
            try:
                a.bind("<Enter>", self.mostrar, add="+")
                a.bind("<Leave>", self.esconder, add="+")
            except Exception:
                pass

    def mostrar(self, _e=None):
        if self.tip:
            return
        x, y = self.w.winfo_rootx() + 10, self.w.winfo_rooty() + self.w.winfo_height() + 4
        self.tip = tk.Toplevel(self.w)
        self.tip.wm_overrideredirect(True)
        self.tip.wm_geometry(f"+{x}+{y}")
        tk.Label(self.tip, text=self.texto, bg="#111111", fg="#ffffff", padx=8, pady=4, font=("Segoe UI", 9),
                 justify="left").pack()

    def esconder(self, _e=None):
        if self.tip:
            self.tip.destroy()
            self.tip = None


def seguro(w, **kw):
    """Configura um widget só se a janela dele ainda estiver aberta (chamadas vindas de outras threads)."""
    try:
        if w.winfo_exists():
            w.configure(**kw)
    except Exception:
        pass


def mmss(t):
    """Segundos → 'mm:ss' (ou 'h:mm:ss')."""
    t = max(0, int(round(t)))
    h, r = divmod(t, 3600)
    return f"{h}:{r // 60:02d}:{r % 60:02d}" if h else f"{r // 60:02d}:{r % 60:02d}"


def ler_tempo(txt):
    """'1:23', '01:02:03' ou '83' → segundos. None se não der."""
    try:
        partes = [float(p.replace(",", ".")) for p in txt.strip().split(":")]
    except ValueError:
        return None
    if not partes or len(partes) > 3 or any(p < 0 for p in partes):
        return None
    t = 0.0
    for p in partes:
        t = t * 60 + p
    return t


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



def icone_formato(tipo, sel=False, w=46, h=82):
    """Desenho simples de cada formato vertical (pros botões de formato)."""
    from PIL import ImageDraw, ImageFilter
    s = 3
    im = Image.new("RGB", (w * s, h * s), FUNDO2)
    d = ImageDraw.Draw(im)
    R = lambda x0, y0, x1, y1, cor, r=3: d.rounded_rectangle([x0 * s, y0 * s, x1 * s, y1 * s], r * s, fill=cor)
    jogo = CYAN if sel else SUB
    if tipo == "blur":
        for k in range(6):
            R(0, k * h / 6, w, (k + 1) * h / 6, _misturar(FUNDO2, jogo, 0.12 + 0.06 * (k % 2)), 0)
        im = im.filter(ImageFilter.GaussianBlur(4 * s))
        d = ImageDraw.Draw(im)
        R(2, h * 0.36, w - 2, h * 0.64, jogo)
    elif tipo == "cheia":
        R(2, 2, w - 2, h - 2, jogo, 4)
    elif tipo == "react":
        R(2, 2, w - 2, h / 2 - 2, jogo)
        R(2, h / 2 + 2, w - 2, h - 2, _misturar(FUNDO2, PINK, 0.35))
        d.ellipse([(w / 2 - 8) * s, (h * 0.62) * s, (w / 2 + 8) * s, (h * 0.62 + 16) * s], fill=PINK if sel else SUB2)
        R(w / 2 - 12, h * 0.84, w / 2 + 12, h - 4, PINK if sel else SUB2, 6)
    elif tipo == "avatar":
        R(2, 2, w - 2, h / 2 - 2, jogo)
        cx, cy = w / 2, h * 0.75
        d.ellipse([(cx - 11) * s, (cy - 11) * s, (cx + 11) * s, (cy + 11) * s], fill=PINK if sel else SUB2)
        for dx in (-4, 4):
            d.ellipse([(cx + dx - 2) * s, (cy - 4) * s, (cx + dx + 2) * s, (cy) * s], fill=FUNDO2)
        d.arc([(cx - 5) * s, (cy - 1) * s, (cx + 5) * s, (cy + 6) * s], 10, 170, fill=FUNDO2, width=2 * s)
    im = im.resize((w, h), Image.LANCZOS)
    return ctk.CTkImage(im, size=(w, h))


def amostra_legenda_img(estilo, fonte=None, cor=None, tam=None):
    """Imagem de exemplo do estilo de legenda (feita pelo mesmo motor dos cortes e guardada)."""
    pasta = os.path.join(os.path.dirname(CONFIG), "amostras")
    os.makedirs(pasta, exist_ok=True)
    chave = "".join(c for c in f"{estilo}_{fonte}_{cor}_{tam}" if c.isalnum() or c in "_-")
    arq = os.path.join(pasta, f"v3_{chave}.png")
    if not os.path.exists(arq):
        cc.amostra_legenda(estilo, arq, fonte, cor, tam)
    im = Image.open(arq)
    im.load()
    return im


class JanelaConfig(ctk.CTkToplevel):
    """⚙ Configurações: aparência, legendas, áudio, marca d'água, exportação, desempenho, pasta, avatar e sobre."""
    ABAS = {"Aparencia": "🎨 Aparência", "Legendas": "💬 Legendas", "Audio": "🔊 Áudio", "Marca": "💧 Marca d'água",
            "Exportacao": "📤 Exportação", "Desempenho": "⚡ Desempenho", "Pasta": "📁 Pasta", "Personagem": "🧑 Avatar",
            "Sobre": "ℹ Sobre"}

    def __init__(self, app, aba="Aparencia"):
        super().__init__(app)
        self.app = app
        self.title("Configurações - Cortador Play")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = 1010, 640
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 3
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=22, pady=(16, 0))
        ctk.CTkLabel(topo, text="⚙  Configurações", font=ctk.CTkFont(size=20, weight="bold"),
                     text_color=TITULO).pack(side="left")
        ctk.CTkButton(topo, text="↺  Restaurar configurações recomendadas", height=30, fg_color="transparent",
                      border_width=1, border_color=BORDA, hover_color=HOVER2, text_color=TITULO,
                      command=self.restaurar).pack(side="right")
        self.abas = ctk.CTkTabview(self, fg_color=CARD, segmented_button_selected_color=PINK,
                                   segmented_button_selected_hover_color=PINK_H, corner_radius=14)
        self.abas.pack(fill="both", expand=True, padx=16, pady=(6, 16))
        for nome in self.ABAS.values():
            self.abas.add(nome)
        self.p = prefs()
        for chave, nome in self.ABAS.items():
            getattr(self, f"_aba_{chave.lower()}")(self.abas.tab(nome))
        self.abas.set(self.ABAS.get(aba, self.ABAS["Aparencia"]))

    # ---- helpers de opções
    def _titulo(self, f, t, sub=None):
        ctk.CTkLabel(f, text=t, font=ctk.CTkFont(size=16, weight="bold"), text_color=TITULO).pack(anchor="w", padx=10, pady=(14, 2))
        if sub:
            ctk.CTkLabel(f, text=sub, text_color=SUB, justify="left", wraplength=880).pack(anchor="w", padx=10)

    def _escolha(self, f, rotulo, chave, opcoes, nomes=None, depois=None):
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=7)
        ctk.CTkLabel(l, text=rotulo, text_color=TXT, width=180, anchor="w").pack(side="left")
        nomes = nomes or [str(o) for o in opcoes]

        def mudou(v):
            salvar_pref(**{chave: opcoes[nomes.index(v)]})
            if depois:
                depois()
        seg = ctk.CTkSegmentedButton(l, values=nomes, selected_color=PINK, selected_hover_color=PINK_H, command=mudou)
        atual = self.p.get(chave)
        seg.set(nomes[opcoes.index(atual)] if atual in opcoes else nomes[0])
        seg.pack(side="left")
        return seg

    def restaurar(self):
        if not messagebox.askyesno("Cortador Play",
                                   "Voltar para as configurações recomendadas?\n\n"
                                   "Volta ao padrão: legendas, áudio, exportação, desempenho e as opções da tela principal "
                                   "(Melhores momentos, 5 cortes de 60s, Gameplay, legendas ligadas).\n\n"
                                   "Continuam como estão: tema, pasta dos cortes, marca d'água, avatar e seus estilos salvos.\n\n"
                                   "O app reinicia rapidinho pra aplicar.", parent=self):
            return
        p = ler_config().get("pref", {})
        for k in ("leg_estilo", "leg_fonte", "leg_tam", "leg_pos", "leg_cor", "normalizar", "res", "fps", "nome", "perfil"):
            p[k] = PREF_PADRAO[k]
        e = dict(ESTADO_PADRAO)
        e["ui"] = estado().get("ui", "simples")
        salvar_config(pref=p, estado=e)
        self.destroy()
        self.app.reiniciar(salvar=False)

    # ---- aparência
    def _aba_aparencia(self, f):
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
        grade = ctk.CTkScrollableFrame(f, fg_color="transparent", height=380)
        grade.pack(fill="both", expand=True, pady=(6, 0))
        for i, (nome, t) in enumerate(TEMAS.items()):
            if _claro:
                t = versao_clara(t)
            atual = nome == TEMA
            card = ctk.CTkFrame(grade, fg_color=t["CARD"], corner_radius=12, width=212, height=190,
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

    # ---- legendas
    def _aba_legendas(self, f):
        f = ctk.CTkScrollableFrame(f, fg_color="transparent")
        f.pack(fill="both", expand=True)
        self._titulo(f, "Estilo de legenda", "Vale quando 'Legendas automáticas' estiver ligada na tela principal. "
                                             "As imagens são feitas pelo mesmo motor que escreve as legendas nos cortes.")
        grade = ctk.CTkFrame(f, fg_color="transparent")
        grade.pack(anchor="w", padx=6, pady=(6, 0))
        self.cards_est = {}
        for i, nome in enumerate(cc.ESTILOS_LEGENDA):
            card = ctk.CTkFrame(grade, fg_color=PAINEL, corner_radius=12, border_width=1, border_color=BORDA, cursor="hand2")
            card.grid(row=i // 3, column=i % 3, padx=5, pady=5)
            img = ctk.CTkLabel(card, text="…", width=250, height=97, fg_color="#241a44", corner_radius=0, text_color=SUB)
            img.pack(padx=8, pady=(8, 4))
            lb = ctk.CTkLabel(card, text=nome, text_color=TITULO, font=ctk.CTkFont(size=13, weight="bold"))
            lb.pack(pady=(0, 8))
            for w_ in (card, img, lb):
                w_.bind("<Button-1>", lambda e, n=nome: self._usar_estilo(n))
            self.cards_est[nome] = (card, img)
        self._marcar_estilo()

        def gerar():   # gera as imagens sem travar a janela
            for nome, (card, img) in list(self.cards_est.items()):
                try:
                    im = amostra_legenda_img(nome)
                    self.after(0, lambda img=img, im=im: seguro(img, image=ctk.CTkImage(im, size=(250, 97)), text=""))
                except Exception:
                    pass
        threading.Thread(target=gerar, daemon=True).start()

        self._titulo(f, "Personalizar legendas", "Ajuste fino do estilo escolhido.")
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=8)
        ctk.CTkLabel(l, text="Fonte", text_color=TXT, width=180, anchor="w").pack(side="left")
        fontes = ["Arial Black", "Impact", "Bahnschrift", "Segoe UI Black", "Segoe UI Semibold", "Verdana", "Trebuchet MS",
                  "Comic Sans MS", "Georgia", "Tahoma", "Calibri"]
        self.om_fonte = ctk.CTkOptionMenu(l, values=fontes, fg_color=BTN, button_color=BTN_H, text_color=TITULO, width=200,
                                          command=lambda v: (salvar_pref(leg_fonte=v), self._atualizar_amostra()))
        self.om_fonte.set(self.p["leg_fonte"])
        self.om_fonte.pack(side="left")
        self.seg_tam = self._escolha(f, "Tamanho", "leg_tam", ["P", "M", "G"], ["Pequena", "Média", "Grande"],
                                     depois=self._atualizar_amostra)
        self._escolha(f, "Posição", "leg_pos", ["auto", "alta", "meio", "baixa"], ["Automática", "Alta", "Meio", "Baixa"])
        ctk.CTkLabel(f, text="Todas as posições ficam longe do topo e dos botões do TikTok/Reels/Shorts.",
                     text_color=SUB).pack(anchor="w", padx=10)
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=10)
        ctk.CTkLabel(l, text="Cor de destaque", text_color=TXT, width=180, anchor="w").pack(side="left")
        cores = ["#FFD21E", "#00E6FF", "#FF3CC8", "#3DDC84", "#FF6A3D", "#FFFFFF"]
        self.bts_cor = []
        for c in cores:
            b = ctk.CTkButton(l, text="", width=34, height=34, corner_radius=17, fg_color=c, hover_color=c,
                              border_width=3, border_color=TITULO if self.p["leg_cor"].upper() == c else BG,
                              command=lambda c=c: self._cor(c))
            b.pack(side="left", padx=4)
            self.bts_cor.append((c, b))
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=(6, 14))
        ctk.CTkLabel(l, text="Prévia", text_color=TXT, width=180, anchor="w").pack(side="left", anchor="n")
        self.lb_amostra = ctk.CTkLabel(l, text="…", width=360, height=140, fg_color="#241a44", corner_radius=0, text_color=SUB)
        self.lb_amostra.pack(side="left")
        self._atualizar_amostra()

    def _marcar_estilo(self):
        atual = prefs().get("leg_estilo", "Gamer")
        for nome, (card, _) in self.cards_est.items():
            card.configure(border_width=3 if nome == atual else 1, border_color=PINK if nome == atual else BORDA)

    def _usar_estilo(self, nome):
        e = cc.ESTILOS_LEGENDA[nome]
        salvar_pref(leg_estilo=nome, leg_fonte=e["fonte"], leg_cor=e["cor"], leg_tam=e["tam"])
        self.om_fonte.set(e["fonte"])
        self.seg_tam.set({"P": "Pequena", "M": "Média", "G": "Grande"}[e["tam"]])
        for c, b in self.bts_cor:
            b.configure(border_color=TITULO if c == e["cor"] else BG)
        self._marcar_estilo()
        self._atualizar_amostra()
        self.app.atualizar_texto_legenda()

    def _atualizar_amostra(self):
        p = prefs()
        self.lb_amostra.configure(text="Desenhando...", image=None)

        def job():
            try:
                im = amostra_legenda_img(p["leg_estilo"], p["leg_fonte"], p["leg_cor"], p["leg_tam"])
                self.after(0, lambda: seguro(self.lb_amostra, image=ctk.CTkImage(im, size=(360, 140)), text=""))
            except Exception:
                self.after(0, lambda: seguro(self.lb_amostra, text="(não deu pra desenhar a prévia)"))
        threading.Thread(target=job, daemon=True).start()

    def _cor(self, c):
        salvar_pref(leg_cor=c)
        for cc_, b in self.bts_cor:
            b.configure(border_color=TITULO if cc_ == c else BG)
        self._atualizar_amostra()

    # ---- áudio
    def _aba_audio(self, f):
        self._titulo(f, "Áudio dos cortes")
        v = ctk.BooleanVar(value=self.p["normalizar"])
        ctk.CTkSwitch(f, text="Normalizar o volume (nenhum corte sai estourado ou baixinho)", variable=v,
                      progress_color=PINK, command=lambda: salvar_pref(normalizar=v.get())).pack(anchor="w", padx=10, pady=10)
        ctk.CTkLabel(f, text="Deixa todos os cortes no volume padrão das redes sociais (recomendado: ligado).\n"
                             "O volume de cada vídeo (mais alto ou mais baixo) fica na tela principal, no modo Avançado.",
                     text_color=SUB, justify="left").pack(anchor="w", padx=10)

    # ---- marca d'água
    def _aba_marca(self, f):
        self._titulo(f, "Marca d'água", "Coloque seu logo ou @ nos cortes. Fica salvo pra todos os próximos.")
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
    def _aba_exportacao(self, f):
        self._titulo(f, "Exportação")
        self._escolha(f, "Resolução", "res", [1080, 720], ["1080x1920 (Full HD, recomendado)", "720x1280 (arquivo menor)"])
        self._escolha(f, "Quadros por segundo", "fps", [30, 60], ["30 fps (recomendado)", "60 fps (mais fluido)"])
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=10)
        ctk.CTkLabel(l, text="Nome dos arquivos", text_color=TXT, width=180, anchor="w").pack(side="left")
        e = ctk.CTkEntry(l, width=300)
        e.insert(0, self.p["nome"])
        e.pack(side="left")
        e.bind("<FocusOut>", lambda ev: salvar_pref(nome=e.get().strip() or "{tipo}_{n}"))
        e.bind("<KeyRelease>", lambda ev: salvar_pref(nome=e.get().strip() or "{tipo}_{n}"))
        ctk.CTkLabel(f, text="Use: {video} = nome do vídeo • {tipo} = parte/momento/corte • {n} = número • {data} = data de hoje\n"
                             "Exemplo: {video}_corte_{n}  →  Gameplay_corte_01.mp4\n"
                             "Nunca apaga um corte que já existe: se o nome repetir, vira 'nome (2).mp4'.",
                     text_color=SUB, justify="left").pack(anchor="w", padx=10)

    # ---- desempenho
    def _aba_desempenho(self, f):
        self._titulo(f, "Desempenho", "Escolha como o app usa o seu computador ao preparar prévias e salvar cortes.")
        info = {
            "equilibrado": ("Equilibrado (recomendado)", "Usa quase todo o processador com prioridade baixa: rápido sem travar o PC."),
            "rapido": ("Mais rápido", "Usa o processador inteiro com prioridade normal e o modo de codificação mais rápido. "
                                      "O PC pode ficar lento enquanto salva. A qualidade continua boa."),
            "qualidade": ("Melhor qualidade", "Codifica com mais cuidado e mais dados por segundo: imagem um pouco melhor, "
                                              "arquivos maiores e salvar demora mais."),
            "fraco": ("PC mais fraco", "Usa só 1 ou 2 núcleos, com prioridade baixa, e faz as prévias menores. "
                                       "Demora mais, mas o PC não trava. O corte final sai com a mesma qualidade."),
        }
        self.v_perfil = ctk.StringVar(value=self.p.get("perfil", "equilibrado"))
        for k, (nome, desc) in info.items():
            card = ctk.CTkFrame(f, fg_color=PAINEL, corner_radius=10)
            card.pack(fill="x", padx=10, pady=4)
            ctk.CTkRadioButton(card, text=nome, variable=self.v_perfil, value=k, fg_color=PINK,
                               font=ctk.CTkFont(size=14, weight="bold"), text_color=TITULO,
                               command=lambda: salvar_pref(perfil=self.v_perfil.get())).pack(anchor="w", padx=12, pady=(10, 0))
            ctk.CTkLabel(card, text=desc, text_color=SUB, wraplength=860, justify="left").pack(anchor="w", padx=40, pady=(0, 10))
        self.lb_enc = ctk.CTkLabel(f, text="Verificando a placa de vídeo...", text_color=SUB)
        self.lb_enc.pack(anchor="w", padx=12, pady=(8, 0))

        def job():
            e = cc.encoder()
            nome = {"h264_amf": "placa de vídeo AMD", "h264_nvenc": "placa de vídeo NVIDIA", "h264_qsv": "vídeo Intel"}.get(e)
            txt = (f"✅ Os cortes finais usam a {nome} (bem mais rápido)." if nome else
                   "Os cortes finais usam o processador (não achei uma placa de vídeo compatível).")
            self.after(0, lambda: seguro(self.lb_enc, text=txt))
        threading.Thread(target=job, daemon=True).start()

    # ---- pasta
    def _aba_pasta(self, f):
        self._titulo(f, "Onde os cortes são salvos", "Os vídeos baixados por link vão pra subpasta 'Vídeos baixados' dentro dela.")
        caixa = ctk.CTkFrame(f, fg_color=FUNDO2, corner_radius=10)
        caixa.pack(fill="x", padx=10, pady=14)
        self.lb_pasta = ctk.CTkLabel(caixa, text=self.app.saida or "(ainda não escolhida — o app pergunta na hora de salvar)",
                                     text_color=TXT, wraplength=820, justify="left")
        self.lb_pasta.pack(anchor="w", padx=14, pady=14)
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(anchor="w", padx=10)
        ctk.CTkButton(l, text="📁  Alterar pasta", fg_color=PINK, hover_color=PINK_H, command=self.trocar_pasta).pack(side="left")
        ctk.CTkButton(l, text="Abrir pasta", fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=self.abrir_pasta).pack(side="left", padx=8)
        ctk.CTkLabel(f, text="O nome de cada arquivo pode ser mudado na aba Exportação.", text_color=SUB).pack(anchor="w", padx=10, pady=12)

    def trocar_pasta(self):
        if self.app.escolher_saida():
            self.lb_pasta.configure(text=self.app.saida)
        self.lift()

    def abrir_pasta(self):
        p = self.app.saida
        if p and os.path.isdir(p) and sys.platform == "win32":
            os.startfile(p)

    # ---- avatar
    def _aba_personagem(self, f):
        self._titulo(f, "Avatar animado (pra quem não tem webcam)",
                     "Aparece embaixo no formato 'Avatar'. Abre a boca com o som do vídeo e pisca sozinho.\n"
                     "Pode ser 1 imagem, ou 3: boca fechada, boca aberta e piscando (PNG sem fundo fica melhor).")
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
            ctk.CTkLabel(self.box_p, text="Nenhum avatar adicionado ainda.", text_color=TXT).pack(anchor="w")
        l = ctk.CTkFrame(self.box_p, fg_color="transparent")
        l.pack(anchor="w", pady=(12, 0))
        ctk.CTkButton(l, text="🔄  Trocar avatar" if pp else "➕  Adicionar avatar", fg_color=PINK, hover_color=PINK_H,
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
        ctk.CTkLabel(f, text="Cortes verticais para Shorts, TikTok e Reels. Feito por Jhow Play.\n"
                             "Tudo roda no seu computador: o vídeo não é enviado pra internet.\n"
                             "Usa ffmpeg (vídeo), faster-whisper (legendas), yt-dlp (links) e OpenCV (câmera).",
                     text_color=SUB, justify="left").pack(anchor="w", padx=10)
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
        self.lb_limpo = ctk.CTkLabel(f, text="Apaga só as prévias antigas e arquivos de trabalho. Seus cortes e vídeos não são tocados.",
                                     text_color=SUB)
        self.lb_limpo.pack(anchor="w", padx=10)

    def limpar(self):
        if not messagebox.askyesno("Cortador Play", "Limpar os arquivos temporários?\n\n"
                                                    "São apagadas só as prévias antigas e os arquivos de trabalho do app.\n"
                                                    "Seus cortes salvos e os vídeos baixados continuam onde estão.", parent=self):
            return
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


class JanelaPresets(ctk.CTkToplevel):
    """Gerenciar os estilos prontos: renomear, duplicar, excluir e restaurar."""

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Estilos prontos")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = 520, 470
        self.geometry(f"{w}x{h}+{app.winfo_rootx() + 160}+{app.winfo_rooty() + 120}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        ctk.CTkLabel(self, text="🎨  Estilos prontos", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=20, pady=(16, 2))
        ctk.CTkLabel(self, text="Cada estilo guarda: formato, duração, legendas (estilo e tamanho), enquadramento e barra.",
                     text_color=SUB, wraplength=470, justify="left").pack(anchor="w", padx=20)
        self.lista = ctk.CTkScrollableFrame(self, fg_color=CARD, corner_radius=12)
        self.lista.pack(fill="both", expand=True, padx=16, pady=10)
        ctk.CTkButton(self, text="↺  Restaurar estilos padrão", fg_color="transparent", border_width=1, border_color=BORDA,
                      hover_color=HOVER2, text_color=TITULO, command=self.restaurar).pack(fill="x", padx=16, pady=(0, 16))
        self._montar()

    def _montar(self):
        for w in self.lista.winfo_children():
            w.destroy()
        for nome, p in presets().items():
            l = ctk.CTkFrame(self.lista, fg_color=PAINEL, corner_radius=8)
            l.pack(fill="x", pady=3)
            fmt_ = {"blur": "Gameplay", "cheia": "Tela cheia", "dividida": "React/Avatar"}.get(p.get("layout"), "?")
            ctk.CTkLabel(l, text=nome, text_color=TITULO, font=ctk.CTkFont(size=13, weight="bold")).pack(side="left", padx=10, pady=8)
            ctk.CTkLabel(l, text=f"{fmt_} • {p.get('dur', '60s')}", text_color=SUB).pack(side="left")
            ctk.CTkButton(l, text="🗑", width=32, fg_color=PERIGO, hover_color=PERIGO_H,
                          command=lambda n=nome: self.excluir(n)).pack(side="right", padx=(2, 8))
            ctk.CTkButton(l, text="⧉", width=32, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                          command=lambda n=nome: self.duplicar(n)).pack(side="right", padx=2)
            ctk.CTkButton(l, text="✎", width=32, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                          command=lambda n=nome: self.renomear(n)).pack(side="right", padx=2)

    def _nome_novo(self, titulo, inicial):
        d = ctk.CTkInputDialog(title=titulo, text="Nome do estilo:")
        d.after(50, lambda: (d._entry.insert(0, inicial) if hasattr(d, "_entry") else None))
        nome = (d.get_input() or "").strip()[:30]
        self.lift()
        return nome

    def renomear(self, nome):
        novo = self._nome_novo("Renomear estilo", nome)
        if not novo or novo == nome:
            return
        p = presets()
        if novo in p:
            return messagebox.showinfo("Cortador Play", "Já existe um estilo com esse nome.", parent=self)
        p = {(novo if k == nome else k): v for k, v in p.items()}
        salvar_presets(p)
        self._montar()
        self.app.atualizar_presets(selecionar=novo if self.app.om_preset.get() == nome else None)

    def duplicar(self, nome):
        p = presets()
        novo, k = f"{nome} (cópia)", 2
        while novo in p:
            novo, k = f"{nome} (cópia {k})", k + 1
        p[novo] = dict(p[nome])
        salvar_presets(p)
        self._montar()
        self.app.atualizar_presets()

    def excluir(self, nome):
        p = presets()
        if len(p) <= 1:
            return messagebox.showinfo("Cortador Play", "Precisa ficar pelo menos um estilo.", parent=self)
        if not messagebox.askyesno("Cortador Play", f"Excluir o estilo '{nome}'?", parent=self):
            return
        p.pop(nome, None)
        salvar_presets(p)
        self._montar()
        self.app.atualizar_presets()

    def restaurar(self):
        if not messagebox.askyesno("Cortador Play", "Voltar aos estilos padrão?\nOs estilos que você salvou serão apagados.",
                                   parent=self):
            return
        salvar_presets({k: dict(v) for k, v in PRESETS_PADRAO.items()})
        self._montar()
        self.app.atualizar_presets()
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
    """CORTES PRONTOS! — resumo e atalhos pro resultado."""

    def __init__(self, app, salvos, pasta, segundos=None):
        super().__init__(app)
        self.app, self.salvos, self.pasta = app, salvos, pasta
        self.title("Cortes prontos")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = 540, 500
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 3
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        caixa = ctk.CTkFrame(self, fg_color=CARD, corner_radius=18, border_width=2, border_color=PINK)
        caixa.pack(fill="both", expand=True, padx=14, pady=14)
        ctk.CTkLabel(caixa, text="✅", font=ctk.CTkFont(size=44)).pack(pady=(16, 0))
        ctk.CTkLabel(caixa, text="CORTES PRONTOS!", font=ctk.CTkFont(size=24, weight="bold"), text_color=TITULO).pack()
        n = len(salvos)
        resumo = f"{n} corte{'s' if n != 1 else ''} gerado{'s' if n != 1 else ''}"
        if segundos:
            m, s_ = divmod(int(round(segundos)), 60)
            resumo += f" em {m} min {s_:02d} s" if m else f" em {s_} s"
        ctk.CTkLabel(caixa, text=resumo + " • tamanho certo pra TikTok, Reels e Shorts", text_color=SUB).pack(pady=(2, 10))
        faixa = ctk.CTkFrame(caixa, fg_color="transparent")
        faixa.pack()
        for arq in salvos[:5]:
            im = miniatura_video(arq, 120)
            ctk.CTkLabel(faixa, text="", image=ctk.CTkImage(im, size=(64, int(64 * im.height / im.width)))).pack(side="left", padx=4)
        if n > 5:
            ctk.CTkLabel(faixa, text=f"+{n - 5}", text_color=SUB, font=ctk.CTkFont(size=16, weight="bold")).pack(side="left", padx=6)
        ctk.CTkLabel(caixa, text=f"📁 {pasta}", text_color=SUB, wraplength=460).pack(pady=(10, 4))
        bts = ctk.CTkFrame(caixa, fg_color="transparent")
        bts.pack(side="bottom", fill="x", padx=22, pady=(4, 18))
        l = ctk.CTkFrame(bts, fg_color="transparent")
        l.pack(fill="x")
        ctk.CTkButton(l, text="📁  ABRIR PASTA", height=44, font=ctk.CTkFont(size=15, weight="bold"), fg_color=PINK,
                      hover_color=PINK_H, command=self.abrir_pasta).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(l, text="🖼  VER CORTES", height=44, font=ctk.CTkFont(size=15, weight="bold"), fg_color=BTN,
                      hover_color=BTN_H, text_color=TITULO, command=self.galeria).pack(side="left", fill="x", expand=True, padx=(8, 0))
        l = ctk.CTkFrame(bts, fg_color="transparent")
        l.pack(fill="x", pady=(10, 0))
        b1 = ctk.CTkButton(l, text="Continuar editando", height=36, fg_color="transparent", hover_color=HOVER2, text_color=TITULO,
                           border_width=2, border_color=BORDA, font=ctk.CTkFont(size=14, weight="bold"), command=self.destroy)
        b1.pack(side="left", fill="x", expand=True)
        Dica(b1, "Fecha este aviso e mantém o vídeo e a lista de cortes.")
        b2 = ctk.CTkButton(l, text="Concluir ✓", height=36, fg_color="transparent", hover_color=HOVER2, text_color=TITULO,
                           border_width=2, border_color=BORDA, font=ctk.CTkFont(size=14, weight="bold"), command=self.concluir)
        b2.pack(side="left", fill="x", expand=True, padx=(8, 0))
        Dica(b2, "Fecha e limpa a tela pra começar com outro vídeo.")

    def abrir_pasta(self):
        if sys.platform == "win32" and os.path.isdir(self.pasta):
            os.startfile(self.pasta)
        self.destroy()

    def galeria(self):
        self.destroy()
        JanelaGaleria(self.app)

    def concluir(self):
        self.destroy()
        self.app.remover_video()


class JanelaGaleria(ctk.CTkToplevel):
    """🖼 Minha galeria: cortes salvos, com player, busca e favoritos."""
    PW_, PH_ = 270, 480

    def __init__(self, app):
        super().__init__(app)
        self.app = app
        self.title("Minha galeria - Cortador Play")
        self.configure(fg_color=BG)
        app.update_idletasks()
        w, h = 1040, 680
        x = app.winfo_rootx() + (app.winfo_width() - w) // 2
        y = app.winfo_rooty() + (app.winfo_height() - h) // 4
        self.geometry(f"{w}x{h}+{max(0, x)}+{max(0, y)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force()))
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=20, pady=(14, 6))
        ctk.CTkLabel(topo, text="🖼  Minha galeria", font=ctk.CTkFont(size=20, weight="bold"), text_color=TITULO).pack(side="left")
        self.busca = ctk.CTkEntry(topo, width=220, placeholder_text="🔎 Procurar pelo nome")
        self.busca.pack(side="left", padx=(18, 8))
        self.busca.bind("<KeyRelease>", lambda e: self._montar())
        self.filtro = ctk.CTkSegmentedButton(topo, values=["Todos", "★ Favoritos"], selected_color=PINK,
                                             selected_hover_color=PINK_H, command=lambda _=None: self._montar())
        self.filtro.set("Todos")
        self.filtro.pack(side="left")
        ctk.CTkButton(topo, text="📁 Abrir pasta", width=110, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=self.abrir_pasta).pack(side="right")
        ctk.CTkButton(topo, text="🧹 Limpar histórico", width=130, fg_color="transparent", border_width=1, border_color=BORDA,
                      hover_color=HOVER2, text_color=TITULO, command=self.limpar).pack(side="right", padx=8)
        corpo = ctk.CTkFrame(self, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=14, pady=(0, 6))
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
        ctk.CTkLabel(self, text="✕ tira do histórico (o arquivo continua no PC)   •   🗑 manda o arquivo pra Lixeira",
                     text_color=SUB).pack(anchor="w", padx=22, pady=(0, 10))
        self.player = MiniPlayer(self, self.tela, self.PW_, self.PH_, self._atualizar)
        self.sel = None
        self.protocol("WM_DELETE_WINDOW", self.fechar)
        self._montar()
        threading.Thread(target=self._completar_duracoes, daemon=True).start()

    def _completar_duracoes(self):
        """Cortes antigos (de versões anteriores) não tinham a duração guardada."""
        mudou = False
        for r in recentes():
            if not r.get("dur"):
                try:
                    mudar_recente(r["arq"], dur=cc.duracao(r["arq"]))
                    mudou = True
                except Exception:
                    pass
        if mudou:
            self.after(0, self._montar)

    def _montar(self):
        for w in self.grade.winfo_children():
            w.destroy()
        lista = recentes()
        termo = self.busca.get().strip().lower()
        if termo:
            lista = [r for r in lista if termo in os.path.basename(r["arq"]).lower()]
        if self.filtro.get().startswith("★"):
            lista = [r for r in lista if r.get("fav")]
        if not lista:
            vazio = ("Nenhum corte salvo ainda.\nOs cortes que você salvar aparecem aqui." if not recentes() else
                     "Nada encontrado com esse filtro.")
            ctk.CTkLabel(self.grade, text=vazio, text_color=SUB).pack(pady=40)
            return
        for i, r in enumerate(lista):
            arq = r["arq"]
            card = ctk.CTkFrame(self.grade, fg_color=PAINEL, corner_radius=12, width=160, height=342,
                                border_width=2 if arq == self.sel else 0, border_color=PINK)
            card.grid(row=i // 4, column=i % 4, padx=6, pady=6)
            card.pack_propagate(False)
            im = miniatura_video(arq, 160)
            img = ctk.CTkLabel(card, text="", image=ctk.CTkImage(im, size=(130, int(130 * im.height / im.width))), cursor="hand2")
            img.pack(pady=(8, 4))
            img.bind("<Button-1>", lambda e, a=arq: self.assistir(a))
            nome = os.path.basename(arq)
            ctk.CTkLabel(card, text=nome if len(nome) < 21 else nome[:19] + "…", text_color=TITULO,
                         font=ctk.CTkFont(size=12, weight="bold")).pack()
            info = r.get("data", "")
            if r.get("dur"):
                info += f"  •  {mmss(r['dur'])}"
            ctk.CTkLabel(card, text=info, text_color=SUB, font=ctk.CTkFont(size=11)).pack()
            l = ctk.CTkFrame(card, fg_color="transparent")
            l.pack(pady=(2, 0))
            for txt, cor, cmd, dica in (("▶", PINK, lambda a=arq: self.assistir(a), "Assistir"),
                                        ("📁", BTN, lambda a=arq: self.mostrar_no_explorer(a), "Mostrar na pasta"),
                                        ("★" if r.get("fav") else "☆", BTN, lambda a=arq, f=r.get("fav"): self.favoritar(a, not f),
                                         "Favoritar"),
                                        ("✕", BTN, lambda a=arq: self.tirar(a), "Tirar do histórico"),
                                        ("🗑", PERIGO, lambda a=arq: self.excluir(a), "Excluir arquivo (Lixeira)")):
                b = ctk.CTkButton(l, text=txt, width=27, height=26, fg_color=cor, text_color=YEL if txt == "★" else TITULO,
                                  hover_color=PINK_H if cor == PINK else (PERIGO_H if cor == PERIGO else BTN_H), command=cmd)
                b.pack(side="left", padx=1)
                Dica(b, dica)

    def assistir(self, arq):
        self.sel = arq
        self.lb_nome.configure(text=os.path.basename(arq))
        self.player.abrir(arq)

    def favoritar(self, arq, sim):
        mudar_recente(arq, fav=bool(sim))
        self._montar()

    def tirar(self, arq):
        if self.sel == arq:
            self.player.parar()
        tirar_recente(arq)
        self._montar()

    def excluir(self, arq):
        if not messagebox.askyesno("Cortador Play", f"Mandar este corte pra Lixeira?\n\n{os.path.basename(arq)}\n\n"
                                                    "Ele sai do computador (dá pra recuperar pela Lixeira).", parent=self):
            return
        if self.sel == arq:
            self.player.parar()
            self.sel = None
        try:
            mandar_pra_lixeira(arq)
        except Exception as e:
            return messagebox.showerror("Cortador Play", f"Não consegui excluir:\n{e}", parent=self)
        tirar_recente(arq)
        self._montar()

    def limpar(self):
        if not messagebox.askyesno("Cortador Play", "Limpar o histórico da galeria?\n\n"
                                                    "Os arquivos dos cortes NÃO são apagados, continuam na pasta.", parent=self):
            return
        self.player.parar()
        tirar_recente()
        self._montar()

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
    MODOS = {"dividir": ("✂", "Dividir vídeo", "Divide o vídeo em partes seguidas, com a duração escolhida (parte 1, 2, 3...)."),
             "melhores": ("⭐", "Melhores momentos", "Analisa o áudio e sugere os trechos mais agitados (gritos, risadas, ação). "
                                                     "Você assiste e escolhe quais gerar."),
             "manual": ("🎯", "Corte manual", "Você escolhe exatamente onde cada corte começa e termina.")}
    FORMATOS = {"blur": ("Gameplay", "Jogo inteiro no meio, com o fundo desfocado."),
                "cheia": ("Tela cheia", "O vídeo ocupa a tela toda (corta as laterais)."),
                "react": ("React", "Vídeo em cima e a sua webcam embaixo."),
                "avatar": ("Avatar", "Vídeo em cima e o seu avatar animado embaixo (pra quem não tem webcam).")}
    POR_PAGINA = 30

    def __init__(self):
        super().__init__()
        self.title("Cortador Play")
        self.geometry("1180x820")
        self.minsize(1080, 720)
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
        self.info = {}
        self.total = 0
        cfg = ler_config()
        self.saida = cfg.get("saida") if cfg.get("saida") and os.path.isdir(cfg.get("saida")) else None
        self.est = estado()
        self.tocando = None       # dados do player
        self.cache_legendas = {}  # (vídeo, início, fim) -> palavras
        self.preparando = False
        self._img_tk = None
        self.segs, self.checks = [], []
        self.segs_manual = []
        self.lista_tipo = None    # de qual modo é a lista que está na tela
        self.mostrar_n = self.POR_PAGINA
        self.thumbs = {}          # (vídeo, tempo) -> imagem
        self._gen_thumbs = 0
        self.ocupado = False
        self.cancelar = False
        self.legendador = None
        self.cam_box = None
        self.cam_video = None
        self.cam_buscando = False
        self._cam_depois = []
        self._aplicando = False
        self._salvar_id = None
        self.info_upd = None
        self.tmpdir = tempfile.mkdtemp(prefix="cortador_")
        self._montar()
        self._arrastar_e_soltar()
        self.after(1500, self.checar_atualizacao)

    # ------------------------------------------------------------ peças da interface
    def _card(self, pai, num, titulo):
        f = ctk.CTkFrame(pai, fg_color=CARD, corner_radius=14)
        f.pack(fill="x", padx=10, pady=6)
        l = ctk.CTkFrame(f, fg_color="transparent")
        l.pack(fill="x", padx=14, pady=(12, 6))
        ctk.CTkLabel(l, text=str(num), width=26, height=26, corner_radius=13, fg_color=PINK, text_color="#ffffff",
                     font=ctk.CTkFont(size=13, weight="bold")).pack(side="left")
        ctk.CTkLabel(l, text=titulo, font=ctk.CTkFont(size=15, weight="bold"), text_color=TITULO).pack(side="left", padx=8)
        return f, l

    def _linha(self, pai, pady=4, padx=14):
        l = ctk.CTkFrame(pai, fg_color="transparent")
        l.pack(anchor="w", padx=padx, pady=pady, fill="x")
        return l

    def _bt2(self, pai, texto, cmd, w=None, **kw):
        """Botão secundário (contorno)."""
        o = dict(fg_color="transparent", border_width=1, border_color=BORDA, hover_color=HOVER2, text_color=TITULO)
        o.update(kw)
        return ctk.CTkButton(pai, text=texto, command=cmd, **({"width": w} if w else {}), **o)

    def _tile(self, pai, texto, cmd, img=None, w=140, h=64):
        b = ctk.CTkButton(pai, text=texto, image=img, compound="top" if img else "left", width=w, height=h,
                          fg_color=PAINEL, hover_color=HOVER2, text_color=TITULO, border_width=2, border_color=PAINEL,
                          corner_radius=12, font=ctk.CTkFont(size=13, weight="bold"), command=cmd)
        return b

    def _slider(self, pai, rotulo, de, ate, passos, valor, cor, fmt_, ao_soltar=None, padrao=None, w=190):
        l = self._linha(pai, 3)
        ctk.CTkLabel(l, text=rotulo, width=150, anchor="w", text_color=TXT).pack(side="left")
        lb = ctk.CTkLabel(l, text=fmt_(valor), width=46, text_color=TXT)
        s_ = ctk.CTkSlider(l, from_=de, to=ate, number_of_steps=passos, width=w, progress_color=cor, button_color=cor,
                           command=lambda v: lb.configure(text=fmt_(v)))
        s_.set(valor)
        s_.pack(side="left", padx=6)
        lb.pack(side="left")
        if ao_soltar:
            s_.bind("<ButtonRelease-1>", lambda e: ao_soltar())
        if padrao is not None:
            b = ctk.CTkButton(l, text="↺", width=28, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                              command=lambda: (s_.set(padrao), lb.configure(text=fmt_(padrao)), ao_soltar and ao_soltar()))
            b.pack(side="left")
            Dica(b, "Voltar ao recomendado")
        return l, s_, lb

    def _montar(self):
        e = self.est
        # ---------- cabeçalho
        topo = ctk.CTkFrame(self, fg_color="transparent")
        topo.pack(fill="x", padx=16, pady=(10, 0))
        ctk.CTkLabel(topo, text="✂  CORTADOR", font=ctk.CTkFont(size=26, weight="bold"), text_color=TITULO).pack(side="left")
        ctk.CTkLabel(topo, text=" PLAY", font=ctk.CTkFont(size=26, weight="bold"), text_color=PINK).pack(side="left")
        if getattr(cc, "BETA", False):
            ctk.CTkLabel(topo, text=" BETA ", font=ctk.CTkFont(size=12, weight="bold"), text_color="#1a1033",
                         fg_color=YEL, corner_radius=8).pack(side="left", padx=(10, 6), pady=(4, 0))
        ctk.CTkLabel(topo, text=f"v{cc.VERSAO}", text_color=SUB).pack(side="left", pady=(4, 0))
        ctk.CTkButton(topo, text="🖼  Minha galeria", width=130, height=34, fg_color=BTN, hover_color=BTN_H,
                      text_color=TITULO, command=lambda: JanelaGaleria(self)).pack(side="right", padx=(8, 0))
        ctk.CTkButton(topo, text="⚙  Configurações", width=140, height=34, fg_color=BTN, hover_color=BTN_H,
                      text_color=TITULO, command=lambda: JanelaConfig(self)).pack(side="right", padx=(8, 0))
        self.bt_upd = ctk.CTkButton(topo, text="⬆  Atualização disponível", height=34, fg_color=YEL, hover_color=CYAN_H,
                                    text_color="#1a1033", command=lambda: self.info_upd and JanelaAtualizacao(self, self.info_upd))
        self.seg_ui = ctk.CTkSegmentedButton(topo, values=["Simples", "Avançado"], selected_color=PINK,
                                             selected_hover_color=PINK_H, unselected_color=BTN, unselected_hover_color=BTN_H,
                                             fg_color=BTN, text_color=TITULO, height=34,
                                             command=lambda v: self.mudou_ui())
        self.seg_ui.set("Avançado" if e["ui"] == "avancado" else "Simples")
        self.seg_ui.pack(side="right", padx=(8, 8))
        Dica(self.seg_ui, "Simples: só o essencial.\nAvançado: todas as opções (zoom, câmera, volume...).\n"
                          "Trocar não apaga nenhuma configuração.")

        corpo = ctk.CTkFrame(self, fg_color="transparent")
        corpo.pack(fill="both", expand=True, padx=4, pady=4)
        esq = ctk.CTkScrollableFrame(corpo, fg_color="transparent", width=486)
        esq.pack(side="left", fill="y")
        self.esq = esq
        dir_ = ctk.CTkFrame(corpo, fg_color="transparent")
        dir_.pack(side="left", fill="both", expand=True)

        # ---------- 1. adicionar vídeo
        c, _ = self._card(esq, 1, "Adicionar vídeo")
        self.zona = ctk.CTkFrame(c, fg_color=PAINEL, corner_radius=12, border_width=2, border_color=BORDA)
        self.zona.pack(fill="x", padx=14, pady=(0, 6))
        z = ctk.CTkFrame(self.zona, fg_color="transparent")
        z.pack(pady=10)
        ctk.CTkButton(z, text="📂  Abrir arquivo", height=38, fg_color=PINK, hover_color=PINK_H,
                      font=ctk.CTkFont(size=14, weight="bold"), command=self.escolher).pack(side="left")
        self.lb_arraste = ctk.CTkLabel(z, text="  ou arraste o vídeo pra cá" if sys.platform == "win32" else "",
                                       text_color=SUB)
        self.lb_arraste.pack(side="left", padx=6)
        l = self._linha(c, (2, 4))
        self.url = ctk.CTkEntry(l, width=256, placeholder_text="ou cole o link de um vídeo do YouTube")
        self.url.pack(side="left")
        b = ctk.CTkButton(l, text="📋", width=34, fg_color=BTN, hover_color=BTN_H, text_color=TITULO, command=self.colar_link)
        b.pack(side="left", padx=(6, 0))
        Dica(b, "Colar o link copiado")
        self.bt_baixar = ctk.CTkButton(l, text="⬇  Baixar", width=96, fg_color=CYAN, hover_color=CYAN_H,
                                       text_color=TXT_CIANO, command=self.baixar)
        self.bt_baixar.pack(side="left", padx=6)
        self.box_info = ctk.CTkFrame(c, fg_color=FUNDO2, corner_radius=10)
        l = ctk.CTkFrame(self.box_info, fg_color="transparent")
        l.pack(fill="x", padx=10, pady=8)
        self.lb_video = ctk.CTkLabel(l, text="", text_color=TITULO, font=ctk.CTkFont(size=13, weight="bold"),
                                     wraplength=330, justify="left", anchor="w")
        self.lb_video.pack(side="left", fill="x", expand=True)
        b = ctk.CTkButton(l, text="✕ Remover", width=84, fg_color="transparent", border_width=1, border_color=BORDA,
                          hover_color=HOVER2, text_color=TITULO, command=self.remover_video)
        b.pack(side="right")
        self.lb_video_info = ctk.CTkLabel(self.box_info, text="", text_color=SUB, justify="left", anchor="w")
        self.lb_video_info.pack(anchor="w", padx=10, pady=(0, 8))
        ctk.CTkFrame(c, fg_color="transparent", height=6).pack()

        # ---------- 2. como encontrar os cortes
        c, _ = self._card(esq, 2, "Como deseja encontrar os cortes?")
        l = ctk.CTkFrame(c, fg_color="transparent")
        l.pack(fill="x", padx=14)
        self.tiles_modo = {}
        for k, (ic, nome, _) in self.MODOS.items():
            t = self._tile(l, f"{ic}\n{nome}", lambda k=k: self.mudou_modo(k), w=146, h=60)
            t.pack(side="left", padx=(0, 6))
            self.tiles_modo[k] = t
        self.lb_modo = ctk.CTkLabel(c, text="", text_color=TXT, wraplength=440, justify="left")
        self.lb_modo.pack(anchor="w", padx=14, pady=(8, 2))
        self.lin_qtd, self.qtd, self.lb_qtd = self._slider(c, "Quantidade de cortes:", 1, 20, 19, e["qtd"], PINK,
                                                            lambda v: str(int(v)), ao_soltar=self._estado_mudou)
        self.lin_dur = self._linha(c)
        self.lb_dur = ctk.CTkLabel(self.lin_dur, text="Duração de cada corte:", width=150, anchor="w", text_color=TXT)
        self.lb_dur.pack(side="left")
        self.dur = ctk.CTkSegmentedButton(self.lin_dur, values=["15s", "30s", "60s", "90s", "120s"], selected_color=CYAN,
                                          selected_hover_color=CYAN_H, command=lambda _=None: self.mudou_duracao())
        self.dur.set(e["dur"] if e["dur"] in ("15s", "30s", "60s", "90s", "120s") else "60s")
        self.dur.pack(side="left", padx=6)
        # corte manual
        self.box_manual = ctk.CTkFrame(c, fg_color=PAINEL, corner_radius=10)
        l = ctk.CTkFrame(self.box_manual, fg_color="transparent")
        l.pack(fill="x", padx=10, pady=(10, 2))
        ctk.CTkLabel(l, text="Posição no vídeo:", text_color=TXT).pack(side="left")
        self.lb_pos = ctk.CTkLabel(l, text="00:00", text_color=YEL, font=ctk.CTkFont(size=13, weight="bold"))
        self.lb_pos.pack(side="right")
        self.sl_pos = ctk.CTkSlider(self.box_manual, from_=0, to=1, width=420, progress_color=CYAN, button_color=CYAN,
                                    command=lambda v: self.lb_pos.configure(text=mmss(v)))
        self.sl_pos.set(0)
        self.sl_pos.bind("<ButtonRelease-1>", lambda ev: self._ver_pos())
        self.sl_pos.pack(padx=10, pady=(0, 2))
        l = ctk.CTkFrame(self.box_manual, fg_color="transparent")
        l.pack(fill="x", padx=10, pady=2)
        for dt, txt in ((-5, "−5s"), (-1, "−1s"), (1, "+1s"), (5, "+5s")):
            ctk.CTkButton(l, text=txt, width=46, height=26, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                          command=lambda dt=dt: self._mover_pos(dt)).pack(side="left", padx=(0, 4))
        ctk.CTkLabel(l, text="← mostra o quadro na prévia", text_color=SUB).pack(side="left", padx=4)
        self.ent_ini, self.ent_fim = None, None
        for rot in ("Início", "Fim"):
            l = ctk.CTkFrame(self.box_manual, fg_color="transparent")
            l.pack(fill="x", padx=10, pady=3)
            ctk.CTkLabel(l, text=rot + ":", width=52, anchor="w", text_color=TXT).pack(side="left")
            ent = ctk.CTkEntry(l, width=86, placeholder_text="mm:ss")
            ent.pack(side="left")
            ctk.CTkButton(l, text="⏺  Usar a posição atual", width=170, height=28, fg_color=BTN, hover_color=BTN_H,
                          text_color=TITULO, command=lambda r=rot: self._marcar(r)).pack(side="left", padx=8)
            if rot == "Início":
                self.ent_ini = ent
            else:
                self.ent_fim = ent
        self.lb_manual = ctk.CTkLabel(self.box_manual, text="Dica: ao marcar o início, o fim vem preenchido com a duração escolhida.",
                                      text_color=SUB, wraplength=420, justify="left")
        self.lb_manual.pack(anchor="w", padx=10)
        ctk.CTkButton(self.box_manual, text="➕  Adicionar corte", height=36, fg_color=PINK, hover_color=PINK_H,
                      font=ctk.CTkFont(size=14, weight="bold"), command=self.adicionar_manual).pack(fill="x", padx=10, pady=(6, 10))
        # avançado: ignorar início/fim
        self.lin_pular = self._linha(c, (4, 4))
        ctk.CTkLabel(self.lin_pular, text="Ignorar início do vídeo (s):", text_color=TXT).pack(side="left")
        self.pini = ctk.CTkEntry(self.lin_pular, width=52)
        self.pini.insert(0, "0")
        self.pini.pack(side="left", padx=(6, 12))
        ctk.CTkLabel(self.lin_pular, text="Ignorar final (s):", text_color=TXT).pack(side="left")
        self.pfim = ctk.CTkEntry(self.lin_pular, width=52)
        self.pfim.insert(0, "0")
        self.pfim.pack(side="left", padx=6)
        self.fim_card2 = ctk.CTkFrame(c, fg_color="transparent", height=8)
        self.fim_card2.pack()

        # ---------- 3. formato e estilo
        c, _ = self._card(esq, 3, "Formato e estilo")
        l = self._linha(c, (0, 6))
        ctk.CTkLabel(l, text="Estilo pronto:", text_color=TXT).pack(side="left")
        self.om_preset = ctk.CTkOptionMenu(l, values=["—"], width=170, fg_color=BTN, button_color=BTN_H, text_color=TITULO,
                                           command=self.aplicar_preset)
        self.om_preset.pack(side="left", padx=6)
        b = ctk.CTkButton(l, text="💾", width=34, fg_color=BTN, hover_color=BTN_H, text_color=TITULO, command=self.salvar_preset)
        b.pack(side="left", padx=(0, 4))
        Dica(b, "Salvar as opções atuais como um estilo novo")
        b = ctk.CTkButton(l, text="⋯", width=34, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                          command=lambda: JanelaPresets(self))
        b.pack(side="left")
        Dica(b, "Renomear, duplicar, excluir ou restaurar estilos")
        l = ctk.CTkFrame(c, fg_color="transparent")
        l.pack(fill="x", padx=14, pady=(2, 4))
        self.tiles_fmt = {}
        for k, (nome, _) in self.FORMATOS.items():
            t = self._tile(l, nome, lambda k=k: self.mudou_formato(k), img=icone_formato(k), w=104, h=112)
            t.pack(side="left", padx=(0, 6))
            self.tiles_fmt[k] = t
        self.lb_fmt = ctk.CTkLabel(c, text="", text_color=TXT, wraplength=440, justify="left")
        self.lb_fmt.pack(anchor="w", padx=14, pady=(4, 2))
        # react
        self.box_react = ctk.CTkFrame(c, fg_color=PAINEL, corner_radius=10)
        self.lb_cam = ctk.CTkLabel(self.box_react, text="", text_color=TXT, wraplength=420, justify="left")
        self.lb_cam.pack(anchor="w", padx=10, pady=(8, 4))
        self.box_react_av = ctk.CTkFrame(self.box_react, fg_color="transparent")
        l = ctk.CTkFrame(self.box_react_av, fg_color="transparent")
        l.pack(anchor="w", pady=2)
        ctk.CTkLabel(l, text="Webcam:", text_color=TXT).pack(side="left")
        self.baixo = ctk.CTkSegmentedButton(l, values=[self.CAM_AUTO, self.CAM_MANUAL], selected_color=PINK,
                                            selected_hover_color=PINK_H, command=lambda _=None: self.mudou_baixo())
        self.baixo.set(self.CAM_MANUAL if e["baixo"] in ("manual", "canto") else self.CAM_AUTO)
        self.baixo.pack(side="left", padx=6)
        self.bt_sel = ctk.CTkButton(self.box_react_av, text="✏  Selecionar a webcam de novo", height=30, fg_color=BTN,
                                    hover_color=BTN_H, text_color=TITULO, command=lambda: self.abrir_selecao())
        self.box_canto = ctk.CTkFrame(self.box_react_av, fg_color="transparent")
        l = ctk.CTkFrame(self.box_canto, fg_color="transparent")
        l.pack(anchor="w", pady=2)
        ctk.CTkLabel(l, text="Qual canto:", text_color=TXT).pack(side="left")
        self.canto = ctk.CTkOptionMenu(l, values=list(cc.CANTOS), fg_color=BTN, button_color=BTN_H, text_color=TITULO,
                                       command=lambda _=None: (self.previa(), self._estado_mudou()))
        self.canto.set(e["canto"] if e["canto"] in cc.CANTOS else "Superior direito")
        self.canto.pack(side="left", padx=8)
        _, self.ctam, _ = self._slider_canto(e)
        self.box_react_av.pack(anchor="w", padx=10, pady=(0, 8))
        # avatar
        self.box_avatar = ctk.CTkFrame(c, fg_color=PAINEL, corner_radius=10)
        self.lb_avatar = ctk.CTkLabel(self.box_avatar, text="", text_color=TXT, wraplength=420, justify="left")
        self.lb_avatar.pack(anchor="w", padx=10, pady=(8, 4))
        l = ctk.CTkFrame(self.box_avatar, fg_color="transparent")
        l.pack(anchor="w", padx=10, pady=(0, 10))
        self.thumb_pers = ctk.CTkLabel(l, text="", width=56, height=56)
        self.bt_pers = ctk.CTkButton(l, text="➕  Adicionar avatar", fg_color=PINK, hover_color=PINK_H,
                                     command=self.adicionar_personagem)
        self.bt_pers.pack(side="left")
        self.bt_pers_rm = ctk.CTkButton(l, text="Remover", width=70, fg_color=PERIGO, hover_color=PERIGO_H,
                                        command=self.remover_personagem)
        # avançado: enquadramento
        self.box_zoom = ctk.CTkFrame(c, fg_color="transparent")
        self.lin_zoom, self.zoom, self.lb_zoom = self._slider(
            self.box_zoom, "Enquadramento do vídeo:", 0, 150, 30, e["zoom"], CYAN, lambda v: f"{max(10, int(v))}%",
            ao_soltar=lambda: (self.previa(), self._estado_mudou(), self._preset_mexido()), padrao=100)
        self.lin_zoomcam, self.zoom_cam, self.lb_zoomcam = self._slider(
            self.box_zoom, "Zoom da câmera/avatar:", 0, 150, 30, e["zoom_cam"], PINK, lambda v: f"{max(10, int(v))}%",
            ao_soltar=lambda: (self.previa(), self._estado_mudou()), padrao=100)
        ctk.CTkFrame(c, fg_color="transparent", height=8).pack(side="bottom")

        # ---------- 4. extras
        c, _ = self._card(esq, 4, "Extras")
        l = self._linha(c, (0, 0))
        self.leg_on = ctk.BooleanVar(value=e["leg_on"])
        ctk.CTkSwitch(l, text="Legendas automáticas", variable=self.leg_on, progress_color=PINK, text_color=TITULO,
                      font=ctk.CTkFont(size=13, weight="bold"),
                      command=lambda: (self._estado_mudou(), self._preset_mexido())).pack(side="left")
        ctk.CTkButton(l, text="Personalizar ›", width=100, height=26, fg_color="transparent", hover_color=HOVER2,
                      text_color=CYAN, command=lambda: JanelaConfig(self, "Legendas")).pack(side="right")
        self.lb_leg = ctk.CTkLabel(c, text="", text_color=SUB, wraplength=370, justify="left", anchor="w")
        self.lb_leg.pack(anchor="w", padx=56, pady=(0, 6))
        l = self._linha(c, (4, 0))
        self.lin_etq = l
        self.etq_on = ctk.BooleanVar(value=e["etq_on"])
        ctk.CTkSwitch(l, text="Texto na tela", variable=self.etq_on, progress_color=PINK, text_color=TITULO,
                      font=ctk.CTkFont(size=13, weight="bold"), command=self._mudou_texto).pack(side="left")
        self.box_etq = ctk.CTkFrame(c, fg_color="transparent")
        self.etq = ctk.CTkEntry(self.box_etq, width=360, placeholder_text="Ex.: IT TAKES TWO")
        if e["etq"]:
            self.etq.insert(0, e["etq"])
        self.etq.pack(anchor="w")
        self.etq.bind("<KeyRelease>", lambda ev: (self._estado_mudou(), self._previa_depois()))
        l2 = ctk.CTkFrame(self.box_etq, fg_color="transparent")
        l2.pack(anchor="w", pady=(4, 0))
        ctk.CTkLabel(l2, text="Mostrar:", text_color=TXT).pack(side="left")
        self.etq_tempo = ctk.CTkSegmentedButton(l2, values=["Só nos 2 primeiros segundos", "O vídeo todo"],
                                                selected_color=PINK, selected_hover_color=PINK_H,
                                                command=lambda _=None: self._estado_mudou())
        self.etq_tempo.set("O vídeo todo" if e.get("etq_tempo", 2) == 0 else "Só nos 2 primeiros segundos")
        self.etq_tempo.pack(side="left", padx=6)
        ctk.CTkLabel(self.box_etq, text="Aparece no topo do corte. Em 'Dividir vídeo' soma ' • PARTE 1, 2, 3...' sozinho.",
                     text_color=SUB, wraplength=360, justify="left", anchor="w").pack(anchor="w", pady=(2, 0))
        self.box_extra_av = ctk.CTkFrame(c, fg_color="transparent")
        self.barra_on = ctk.BooleanVar(value=e["barra"])
        ctk.CTkSwitch(self.box_extra_av, text="Barra de progresso no topo", variable=self.barra_on, progress_color=PINK,
                      text_color=TITULO, command=lambda: (self._estado_mudou(), self._preset_mexido())).pack(anchor="w", padx=14, pady=(8, 2))
        _, self.volume, self.lb_vol = self._slider(self.box_extra_av, "🔊 Volume do vídeo:", 0, 200, 40, e["volume"], PINK,
                                                   lambda v: f"{int(v)}%", ao_soltar=self._estado_mudou, padrao=100)
        self.fim_card4 = ctk.CTkFrame(c, fg_color="transparent", height=10)
        self.fim_card4.pack()

        # ---------- direita: cortes + prévia
        caixa = ctk.CTkFrame(dir_, fg_color=CARD, corner_radius=14)
        caixa.pack(fill="both", expand=True, padx=10, pady=6)
        cab = ctk.CTkFrame(caixa, fg_color="transparent")
        cab.pack(fill="x", padx=12, pady=(10, 2))
        ctk.CTkLabel(cab, text="Cortes", font=ctk.CTkFont(size=16, weight="bold"), text_color=TITULO).pack(side="left")
        self.lb_contagem = ctk.CTkLabel(cab, text="", text_color=SUB)
        self.lb_contagem.pack(side="left", padx=8)
        self.bt_refazer = self._bt2(cab, "🔄 Procurar de novo", self.analisar, 140)
        self.bt_refazer.pack(side="right")
        cab2 = ctk.CTkFrame(caixa, fg_color="transparent")
        cab2.pack(fill="x", padx=12, pady=(2, 4))
        self.filtro = ctk.CTkSegmentedButton(cab2, values=["Todos", "Selecionados", "★ Favoritos", "Melhores"],
                                             selected_color=PINK, selected_hover_color=PINK_H,
                                             command=lambda _=None: self._redesenhar_lista())
        self.filtro.set("Todos")
        self.filtro.pack(side="left")
        self._bt2(cab2, "Desmarcar todos", lambda: self._marcar_todos(False), 116).pack(side="right")
        self._bt2(cab2, "Marcar todos", lambda: self._marcar_todos(True), 100).pack(side="right", padx=4)
        meio = ctk.CTkFrame(caixa, fg_color="transparent")
        meio.pack(fill="both", expand=True, padx=8)
        col = ctk.CTkFrame(meio, fg_color="transparent")
        col.pack(side="left", padx=6, pady=6, anchor="n")
        quadro = tk.Frame(col, width=PW, height=PH, bg=FUNDO2)
        quadro.pack()
        quadro.pack_propagate(False)
        self.prev = tk.Label(quadro, text="Prévia\n\nAdicione um vídeo\npra ver como fica", fg=SUB, bg=FUNDO2,
                             font=("Segoe UI", 11))
        self.prev.pack(fill="both", expand=True)
        self.ctrl = ctk.CTkFrame(col, fg_color=FUNDO2, corner_radius=10, width=PW)
        l = ctk.CTkFrame(self.ctrl, fg_color="transparent")
        l.pack(fill="x", padx=6, pady=(6, 2))
        self.bt_play = ctk.CTkButton(l, text="⏸", width=36, fg_color=PINK, hover_color=PINK_H, command=self.play_pause)
        self.bt_play.pack(side="left")
        self.lb_tempo = ctk.CTkLabel(l, text="00:00 / 00:00", text_color=TXT)
        self.lb_tempo.pack(side="left", padx=8)
        ctk.CTkButton(l, text="✕", width=30, fg_color="transparent", hover_color=BTN, text_color=TITULO,
                      command=self.fechar_player).pack(side="right")
        self.sl_tempo = ctk.CTkSlider(self.ctrl, from_=0, to=1, width=PW - 20, progress_color=PINK, button_color=PINK,
                                      command=self._arrastando)
        self.sl_tempo.bind("<ButtonRelease-1>", self._soltou_tempo)
        self.sl_tempo.pack(padx=6, pady=2)
        self.bt_salvar1 = ctk.CTkButton(self.ctrl, text="💾  Gerar só este corte", fg_color=CYAN, hover_color=CYAN_H,
                                        text_color=TXT_CIANO, command=self.salvar_este)
        self.bt_salvar1.pack(fill="x", padx=6, pady=(4, 8))
        self._arrastando_tempo = False
        self.after(40, self._loop_player)
        self.lista = ctk.CTkScrollableFrame(meio, fg_color=FUNDO2, corner_radius=10)
        self.lista.pack(side="left", fill="both", expand=True, padx=6, pady=6)

        baixo = ctk.CTkFrame(dir_, fg_color=CARD, corner_radius=14)
        baixo.pack(fill="x", padx=10, pady=6)
        self.barra = ctk.CTkProgressBar(baixo, progress_color=PINK)
        self.barra.set(0)
        self.barra.pack(fill="x", padx=14, pady=(12, 4))
        self.lb_status = ctk.CTkLabel(baixo, text="Pronto.", text_color=TXT, wraplength=600, justify="left")
        self.lb_status.pack(anchor="w", padx=14)
        bts = ctk.CTkFrame(baixo, fg_color="transparent")
        bts.pack(fill="x", padx=14, pady=(4, 4))
        self.bt_principal = ctk.CTkButton(bts, text="", height=46, font=ctk.CTkFont(size=16, weight="bold"),
                                          fg_color=PINK, hover_color=PINK_H, command=self.acao_principal)
        self.bt_principal.pack(side="left", fill="x", expand=True)
        self.bt_cancelar = ctk.CTkButton(bts, text="Cancelar", width=96, height=46, fg_color=PERIGO, hover_color=PERIGO_H,
                                         command=self.pedir_cancelar, state="disabled")
        self.bt_cancelar.pack(side="left", padx=8)
        b = ctk.CTkButton(bts, text="📁  Abrir pasta\nde cortes", width=120, height=46, fg_color=BTN, hover_color=BTN_H,
                          text_color=TITULO, command=self.abrir_pasta)
        b.pack(side="left")
        l = ctk.CTkFrame(baixo, fg_color="transparent")
        l.pack(fill="x", padx=14, pady=(0, 10))
        self.lb_saida = ctk.CTkLabel(l, text="", text_color=SUB, anchor="w")
        self.lb_saida.pack(side="left")
        ctk.CTkButton(l, text="alterar", width=60, height=22, fg_color="transparent", hover_color=HOVER2, text_color=CYAN,
                      command=self.escolher_saida).pack(side="left", padx=4)

        # estado inicial
        self.atualizar_presets(selecionar=e["preset"] if e["preset"] in presets() else "— Personalizado —")
        self.corte_modo = e["corte"] if e["corte"] in self.MODOS else "melhores"
        self.formato = {"dividida": "avatar" if e["baixo"] == "personagem" else "react"}.get(e["layout"], e["layout"])
        if self.formato not in self.FORMATOS:
            self.formato = "blur"
        self._mostrar_saida()
        self.atualizar_texto_legenda()
        self._mudou_texto(salvar=False)
        self.mudou_modo(self.corte_modo, inicio=True)
        self.mudou_formato(self.formato, prev=False)
        self.mudou_ui(salvar=False)

    def _slider_canto(self, e):
        l, s_, lb = self._slider(self.box_canto, "Tamanho do recorte:", 15, 60, 45, e["ctam"], CYAN, lambda v: f"{int(v)}%",
                                 ao_soltar=lambda: (self.previa(), self._estado_mudou()))
        l.pack_configure(padx=0)
        return None, s_, lb

    # ------------------------------------------------------------ estado salvo
    def _estado_atual(self):
        return {"ui": "avancado" if self.seg_ui.get() == "Avançado" else "simples", "corte": self.corte_modo,
                "qtd": int(self.qtd.get()), "dur": self.dur.get(),
                "preset": self.om_preset.get(),
                "layout": {"react": "dividida", "avatar": "dividida"}.get(self.formato, self.formato),
                "baixo": "personagem" if self.formato == "avatar" else ("manual" if self._modo_manual() else "camera"),
                "canto": self.canto.get(), "ctam": int(self.ctam.get()), "zoom": int(self.zoom.get()),
                "zoom_cam": int(self.zoom_cam.get()), "volume": int(self.volume.get()), "leg_on": self.leg_on.get(),
                "barra": self.barra_on.get(), "etq_on": self.etq_on.get(), "etq": self.etq.get().strip(),
                "etq_tempo": 0 if self.etq_tempo.get() == "O vídeo todo" else 2}

    def _estado_mudou(self, *_):
        """Guarda as escolhas da tela (com um pequeno atraso pra não gravar a cada tecla)."""
        if self._salvar_id:
            self.after_cancel(self._salvar_id)
        self._salvar_id = self.after(600, self.salvar_estado)

    def salvar_estado(self):
        self._salvar_id = None
        try:
            salvar_config(estado=self._estado_atual())
        except Exception:
            pass

    # ------------------------------------------------------------ modo simples / avançado
    def mudou_ui(self, salvar=True):
        av = self.seg_ui.get() == "Avançado"
        if av:
            self.lin_pular.pack(anchor="w", padx=14, pady=(4, 4), fill="x", before=self.fim_card2)
            self.box_zoom.pack(fill="x")
            self.box_extra_av.pack(fill="x", before=self.fim_card4)
        else:
            self.lin_pular.pack_forget()
            self.box_zoom.pack_forget()
            self.box_extra_av.pack_forget()
        self.mudou_formato(prev=False)
        self.lb_cam.configure(text=self._texto_camera())
        if salvar:
            self._estado_mudou()

    # ------------------------------------------------------------ modos de corte
    def _destacar(self, tiles, atual):
        for k, t in tiles.items():
            t.configure(border_color=PINK if k == atual else PAINEL, fg_color=HOVER2 if k == atual else PAINEL)

    def mudou_modo(self, k=None, inicio=False):
        if k and k != self.corte_modo and self.lista_tipo == "manual" and self.segs:
            self.segs_manual = list(self.segs)
        self.corte_modo = k or self.corte_modo
        self._destacar(self.tiles_modo, self.corte_modo)
        self.lb_modo.configure(text=self.MODOS[self.corte_modo][2])
        if self.corte_modo == "melhores":
            self.lin_qtd.pack(anchor="w", padx=14, pady=3, fill="x", after=self.lb_modo)
        else:
            self.lin_qtd.pack_forget()
        self.lb_dur.configure(text="Duração sugerida:" if self.corte_modo == "manual" else "Duração de cada corte:")
        if self.corte_modo == "manual":
            self.box_manual.pack(fill="x", padx=14, pady=(4, 4), after=self.lin_dur)
            self._atualizar_slider_pos()
        else:
            self.box_manual.pack_forget()
        if self.corte_modo == "manual":
            self._mostrar(list(self.segs_manual), "manual")
        elif not inicio:
            self.limpar_lista()
        else:
            self.limpar_lista()
        if not inicio:
            self._estado_mudou()

    def mudou_duracao(self):
        if self.corte_modo != "manual":
            self.limpar_lista()
        self._estado_mudou()
        self._preset_mexido()

    def _atualizar_slider_pos(self):
        self.sl_pos.configure(to=max(1, self.total), number_of_steps=max(1, int(self.total)))
        self.sl_pos.set(min(self.sl_pos.get(), self.total))
        self.lb_pos.configure(text=mmss(self.sl_pos.get()))

    def _ver_pos(self):
        if self.video:
            self.fechar_player(prev=False)
            self.previa(self.sl_pos.get())

    def _mover_pos(self, dt):
        if not self.video:
            return
        v = max(0, min(self.total, self.sl_pos.get() + dt))
        self.sl_pos.set(v)
        self.lb_pos.configure(text=mmss(v))
        self._ver_pos()

    def _marcar(self, qual):
        if not self.video:
            return messagebox.showinfo("Cortador Play", "Adicione um vídeo primeiro.")
        t = self.sl_pos.get()
        ent = self.ent_ini if qual == "Início" else self.ent_fim
        ent.delete(0, "end")
        ent.insert(0, mmss(t))
        if qual == "Início":
            fim = min(self.total, t + int(self.dur.get().rstrip("s")))
            self.ent_fim.delete(0, "end")
            self.ent_fim.insert(0, mmss(fim))

    def adicionar_manual(self):
        if not self.video:
            return messagebox.showinfo("Cortador Play", "Adicione um vídeo primeiro.")
        a, b = ler_tempo(self.ent_ini.get()), ler_tempo(self.ent_fim.get())
        if a is None or b is None:
            return self.lb_manual.configure(text="⚠ Escreva o início e o fim como minutos:segundos (ex.: 12:30).", text_color=YEL)
        b = min(b, self.total)
        if b - a < 3:
            return self.lb_manual.configure(text="⚠ O fim precisa ser pelo menos 3 segundos depois do início.", text_color=YEL)
        if b - a > 180:
            return self.lb_manual.configure(text="⚠ O corte pode ter no máximo 3 minutos.", text_color=YEL)
        segs = list(self.segs) if self.lista_tipo == "manual" else []
        segs.append({"inicio": a, "fim": b, "nota": None, "manual": True})
        segs.sort(key=lambda s: s["inicio"])
        marcados = {id(s): v.get() for s, v in zip(self.segs, self.checks)} if self.lista_tipo == "manual" else {}
        self.segs_manual = segs
        self._mostrar(segs, "manual", marcados)
        self.lb_manual.configure(text=f"✅ Corte {mmss(a)} → {mmss(b)} adicionado na lista.", text_color=TXT)
        self.ent_ini.delete(0, "end")
        self.ent_fim.delete(0, "end")

    # ------------------------------------------------------------ formato
    def mudou_formato(self, k=None, prev=True):
        mudou = k is not None and k != self.formato
        self.formato = k or self.formato
        self._destacar(self.tiles_fmt, self.formato)
        for kk, t in self.tiles_fmt.items():
            t.configure(image=icone_formato(kk, kk == self.formato))
        self.lb_fmt.configure(text=self.FORMATOS[self.formato][1])
        self.box_react.pack_forget()
        self.box_avatar.pack_forget()
        if self.formato == "react":
            self.box_react.pack(fill="x", padx=14, pady=(2, 4), after=self.lb_fmt)
            if self._modo_manual():
                self.bt_sel.pack(anchor="w", pady=(4, 2))
            else:
                self.bt_sel.pack_forget()
            if self._usa_camera():
                self.buscar_camera()
            self.lb_cam.configure(text=self._texto_camera())
        elif self.formato == "avatar":
            self.box_avatar.pack(fill="x", padx=14, pady=(2, 4), after=self.lb_fmt)
            self._atualizar_personagem()
        if self.seg_ui.get() == "Avançado":
            if self.formato in ("react", "avatar"):
                self.lin_zoomcam.pack(anchor="w", padx=14, pady=3, fill="x")
            else:
                self.lin_zoomcam.pack_forget()
        if mudou:
            self._estado_mudou()
            self._preset_mexido()
        if prev:
            self.previa()

    CAM_AUTO, CAM_MANUAL = "🔎 Automático", "✂ Selecionar na tela"

    def _modo_manual(self):
        return self.baixo.get() == self.CAM_MANUAL

    def _usa_camera(self):
        """React com a webcam achada sozinha (precisa procurar no vídeo)."""
        return self.formato == "react" and not self._modo_manual()

    def _caixa_manual(self):
        return ler_config().get("cam_manual", {}).get(self.video) if self.video else None

    def _caixa_cam(self):
        if self._modo_manual():
            return self._caixa_manual()
        return self.cam_box if self.cam_video == self.video else None

    def _falta_selecao(self):
        return self.formato == "react" and self._modo_manual() and self.video and not self._caixa_manual()

    def _fonte_baixo(self):
        return "personagem" if self.formato == "avatar" else "camera"

    def mudou_baixo(self):
        self.mudou_formato(prev=False)
        self._estado_mudou()
        if self._falta_selecao():
            self.abrir_selecao()
        else:
            self.previa()

    def abrir_selecao(self, depois=None):
        if not self.video:
            return messagebox.showinfo("Cortador Play", "Adicione um vídeo primeiro.")
        JanelaSelecao(self, depois)

    def definir_cam_manual(self, caixa):
        """Guarda a área da webcam que a pessoa marcou (por vídeo)."""
        cfg = ler_config().get("cam_manual", {})
        cfg.pop(self.video, None)
        cfg[self.video] = [round(float(v), 4) for v in caixa]
        salvar_config(cam_manual=dict(list(cfg.items())[-30:]))
        self.lb_cam.configure(text=self._texto_camera())
        self.fechar_player(prev=False)
        self.previa()

    # ------------------------------------------------------------ estilos prontos (presets)
    def atualizar_presets(self, selecionar=None):
        nomes = list(presets())
        self.om_preset.configure(values=nomes + ["— Personalizado —"])
        atual = selecionar or self.om_preset.get()
        self.om_preset.set(atual if atual in nomes else "— Personalizado —")

    def _preset_mexido(self):
        if not self._aplicando and self.om_preset.get() != "— Personalizado —":
            self.om_preset.set("— Personalizado —")
            self._estado_mudou()

    def aplicar_preset(self, nome):
        p = presets().get(nome)
        if not p:
            return
        self._aplicando = True
        try:
            lay = p.get("layout", "blur")
            fmt_ = "blur" if lay == "blur" else "cheia" if lay == "cheia" else ("avatar" if p.get("baixo") == "personagem" else "react")
            if "dur" in p:
                self.dur.set(p["dur"])
            if "leg_on" in p:
                self.leg_on.set(p["leg_on"])
            if "barra" in p:
                self.barra_on.set(p["barra"])
            for chave, sl, lb in (("zoom", self.zoom, self.lb_zoom), ("zoom_cam", self.zoom_cam, self.lb_zoomcam)):
                if chave in p:
                    sl.set(p[chave])
                    lb.configure(text=f"{max(10, int(p[chave]))}%")
            if p.get("leg_estilo") in cc.ESTILOS_LEGENDA:
                e = cc.ESTILOS_LEGENDA[p["leg_estilo"]]
                salvar_pref(leg_estilo=p["leg_estilo"], leg_fonte=p.get("leg_fonte", e["fonte"]),
                            leg_cor=p.get("leg_cor", e["cor"]), leg_tam=p.get("leg_tam", e["tam"]))
            if self.corte_modo != "manual":
                self.limpar_lista()
            self.mudou_formato(fmt_)
        finally:
            self._aplicando = False
        self.om_preset.set(nome)
        self.atualizar_texto_legenda()
        self._estado_mudou()
        self.status(f"Estilo '{nome}' aplicado.")

    def salvar_preset(self):
        d = ctk.CTkInputDialog(title="Salvar estilo", text="Nome do novo estilo (ex.: Minhas lives):")
        nome = (d.get_input() or "").strip()[:30]
        if not nome or nome.startswith("—"):
            return
        p = presets()
        if nome in p and not messagebox.askyesno("Cortador Play", f"Já existe '{nome}'. Substituir?"):
            return
        pr = prefs()
        e = self._estado_atual()
        p[nome] = {"layout": e["layout"], "baixo": e["baixo"], "dur": e["dur"], "leg_on": e["leg_on"],
                   "leg_estilo": pr["leg_estilo"], "leg_fonte": pr["leg_fonte"], "leg_cor": pr["leg_cor"], "leg_tam": pr["leg_tam"],
                   "zoom": e["zoom"], "zoom_cam": e["zoom_cam"], "barra": e["barra"]}
        salvar_presets(p)
        self.atualizar_presets(selecionar=nome)
        self._estado_mudou()
        self.status(f"Estilo '{nome}' salvo. Ele aparece em 'Estilo pronto'.")

    # ------------------------------------------------------------ extras
    def atualizar_texto_legenda(self):
        p = prefs()
        tam = {"P": "pequena", "M": "média", "G": "grande"}.get(p["leg_tam"], "média")
        self.lb_leg.configure(text=f"Estilo {p['leg_estilo']}, letra {tam}. Na 1ª vez baixa o leitor de fala (~150 MB) "
                                   f"e cada corte demora um pouco mais.")

    def _previa_depois(self):
        """Atualiza a prévia um pouquinho depois de parar de digitar."""
        if getattr(self, "_prev_id", None):
            self.after_cancel(self._prev_id)
        self._prev_id = self.after(700, lambda: (setattr(self, "_prev_id", None), self.previa()))

    def _mudou_texto(self, salvar=True):
        if self.etq_on.get():
            self.box_etq.pack(anchor="w", padx=56, pady=(2, 4), after=self.lin_etq)
        else:
            self.box_etq.pack_forget()
        if salvar:
            self._estado_mudou()
            self.previa()

    # ------------------------------------------------------------ arrastar e soltar (Windows)
    def _arrastar_e_soltar(self):
        if sys.platform != "win32":
            return
        try:
            import windnd

            def soltou(arqs):
                caminhos = [a.decode("utf-8", "ignore") if isinstance(a, bytes) else a for a in arqs]
                videos = [c for c in caminhos if os.path.splitext(c)[1].lower() in (".mp4", ".mov", ".mkv", ".avi", ".webm", ".m4v", ".flv")]
                self.after(0, lambda: self._carregar(videos[0]) if videos else
                           messagebox.showinfo("Cortador Play", "Solte um arquivo de vídeo (mp4, mov, mkv, avi ou webm)."))
            windnd.hook_dropfiles(self, func=soltou, force_unicode=True)
        except Exception:
            self.lb_arraste.configure(text="")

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

    def _etiqueta(self, n=1):
        """Texto na tela do corte n (em 'Dividir vídeo' soma ' • PARTE n')."""
        if not self.etq_on.get():
            return None
        base = self.etq.get().strip().upper()
        if self.lista_tipo == "dividir" or (not self.segs and self.corte_modo == "dividir"):
            return f"{base} • PARTE {n}" if base else f"PARTE {n}"
        return base or None

    def opcoes(self, n=1):
        return {"etiqueta": self._etiqueta(n), "etq_tempo": 0 if self.etq_tempo.get() == "O vídeo todo" else 2,"layout": {"react": "dividida", "avatar": "dividida"}.get(self.formato, self.formato),
                "zoom": max(10, self.zoom.get()) / 100, "zoom_cam": max(10, self.zoom_cam.get()) / 100,
                "volume": self.volume.get() / 100, "barra": self.barra_on.get(),
                "fonte_baixo": self._fonte_baixo(),
                "cam_box": self._caixa_cam(),
                "src_wh": (self.info.get("w") or 1920, self.info.get("h") or 1080),
                **self._opcoes_pref(),
                "canto": self.canto.get(), "canto_tam": self.ctam.get() / 100}

    def _mostrar_saida(self):
        p = self.saida or (self._pasta_saida() if self.video else None)
        self.lb_saida.configure(text=f"Salvando em: {p}" if p else "Salvando em: (o app pergunta na 1ª vez)")

    def _atualizar_botao(self):
        b = self.bt_principal
        if self.ocupado:
            return
        n_marc = sum(v.get() for v in self.checks)
        if not self.video:
            b.configure(text="📂  ADICIONAR VÍDEO", state="normal")
        elif self.segs:
            b.configure(text=f"✂  GERAR CORTES SELECIONADOS ({n_marc})", state="normal" if n_marc else "disabled")
        elif self.corte_modo == "melhores":
            b.configure(text="🔍  ENCONTRAR MELHORES MOMENTOS", state="normal")
        elif self.corte_modo == "dividir":
            b.configure(text="✂  PREPARAR CORTES", state="normal")
        else:
            b.configure(text="Marque o início e o fim e clique em ➕ Adicionar corte", state="disabled")
        sel = sum(v.get() for v in self.checks)
        self.lb_contagem.configure(text=f"{len(self.segs)} na lista • {sel} marcados" if self.segs else "")
        self.bt_refazer.configure(state="normal" if (self.video and self.segs and self.corte_modo != "manual") else "disabled")

    def acao_principal(self):
        if not self.video:
            return self.escolher()
        if self.segs:
            return self.cortar()
        if self.corte_modo != "manual":
            self.analisar()

    # ------------------------------------------------------------ câmera / avatar
    def _atualizar_personagem(self):
        pp = cc.pasta_personagem()
        if pp:
            im = Image.open(os.path.join(pp, "fechada.png"))
            im.load()
            self.thumb_pers.configure(image=ctk.CTkImage(im, size=(56, 56)))
            self.thumb_pers.pack(side="left", padx=(0, 8), before=self.bt_pers)
            self.bt_pers.configure(text="🔄  Trocar avatar")
            self.bt_pers_rm.pack(side="left", padx=6)
            self.lb_avatar.configure(text="✅ Seu avatar aparece embaixo, abre a boca com o som do vídeo e pisca sozinho.")
        else:
            self.thumb_pers.pack_forget()
            self.bt_pers.configure(text="➕  Adicionar avatar")
            self.bt_pers_rm.pack_forget()
            self.lb_avatar.configure(text="Você ainda não tem um avatar. Adicione 1 imagem (PNG ou JPG), "
                                          "ou 3: boca fechada, boca aberta e piscando.")

    def adicionar_personagem(self):
        tipos = [("Imagens", "*.png *.jpg *.jpeg *.webp"), ("Todos", "*.*")]
        messagebox.showinfo("Cortador Play", "1 de 3: escolha a imagem do avatar de BOCA FECHADA.")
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
        if messagebox.askyesno("Cortador Play", "Remover o avatar?"):
            cc.remover_personagem()
            self._atualizar_personagem()
            self.previa()

    def _texto_camera(self):
        if self._modo_manual():
            if not self.video:
                return "Depois de adicionar o vídeo, você marca com o mouse onde a webcam está."
            if self._caixa_manual():
                return "✅ Usando a área que você marcou: a webcam aparece inteira embaixo."
            return "Clique em '✏ Selecionar a webcam' e marque com o mouse onde ela está."
        if not self.video:
            return "Em cima o vídeo inteiro; embaixo a webcam que aparecer no vídeo (o app acha sozinho)."
        if self.cam_buscando:
            return "🔎 Procurando a webcam no vídeo..."
        if self.cam_video == self.video and self.cam_box:
            return "✅ Webcam encontrada! Ela vai aparecer inteira embaixo."
        if self.cam_video == self.video:
            return "⚠ Não achei uma webcam neste vídeo. Use '✂ Selecionar na tela' e marque onde ela está."
        return "Em cima o vídeo inteiro; embaixo a webcam que aparecer no vídeo."

    def buscar_camera(self, depois=None):
        """Procura a webcam no vídeo (uma vez por vídeo)."""
        self.lb_cam.configure(text=self._texto_camera())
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
        self.lb_cam.configure(text=self._texto_camera())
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
                self.lb_cam.configure(text=self._texto_camera())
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
                def mostrar():
                    self.info_upd = info
                    self.bt_upd.pack(side="right", padx=(8, 0), before=self.seg_ui)
                    JanelaAtualizacao(self, info)
                self.after(0, mostrar)
        threading.Thread(target=job, daemon=True).start()

    # ------------------------------------------------------------ vídeo
    def escolher(self):
        p = filedialog.askopenfilename(title="Escolha o vídeo", filetypes=[("Vídeos", "*.mp4 *.mov *.mkv *.avi *.webm *.m4v"),
                                                                            ("Todos", "*.*")])
        if p:
            self._carregar(p)

    def colar_link(self):
        try:
            txt = self.clipboard_get().strip()
        except Exception:
            txt = ""
        if txt:
            self.url.delete(0, "end")
            self.url.insert(0, txt)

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
        self.bt_principal.configure(text="⬇  BAIXANDO O VÍDEO...")

        def prog(p, txt):
            pct = int(p * 100)
            self.status(txt, p)
            self.after(0, lambda: None if self.tocando else self.prev.configure(image="", text=f"Baixando o vídeo...\n\n{pct}%\n\n" + txt.split("•")[-1].strip()))

        def job():
            erro = None
            try:
                self.status("Conectando ao YouTube...", 0)
                arq = cc.baixar(url, pasta, prog, parar=lambda: self.cancelar)
                if not self.lb_status.cget("text").startswith("Esse vídeo já estava"):
                    self.status("✅ Download concluído!", 1)

                def pronto():
                    self._travar(False)                 # sai do modo "ocupado" antes de abrir o vídeo
                    self.bt_baixar.configure(state="normal")
                    for e in (self.pini, self.pfim):
                        e.delete(0, "end")
                        e.insert(0, "0")
                    self._carregar(arq)
                self.after(0, pronto)
            except Exception as e:
                erro = str(e)
                if self.cancelar:
                    self.status("Download cancelado.", 0)
                else:
                    self.status("Não consegui baixar. Confira o link e a internet e clique em Baixar pra tentar de novo.", 0)
                    self.after(0, lambda: messagebox.showerror("Cortador Play", f"Não consegui baixar esse link:\n\n{erro[-500:]}\n\n"
                                                                                "Você pode tentar de novo no botão Baixar."))
            finally:
                self.after(0, lambda: (self._travar(False), self.bt_baixar.configure(state="normal")))
        threading.Thread(target=job, daemon=True).start()

    def _carregar(self, p):
        if self.ocupado:
            return messagebox.showinfo("Cortador Play", "Espere terminar o que está sendo feito (ou clique em Cancelar).")
        try:
            info = cc.info_video(p)
            if not info["dur"]:
                raise RuntimeError("Não consegui ler esse vídeo. Ele pode estar corrompido ou num formato que o app não abre.")
        except Exception as e:
            messagebox.showerror("Cortador Play", str(e))
            return
        self.fechar_player(prev=False)
        self.video, self.info, self.total = p, info, info["dur"]
        self.cam_box, self.cam_video = None, None
        self.segs_manual = []
        partes = [f"⏱ {cc.fmt(self.total)}"]
        if info["w"]:
            partes.append(f"{info['w']}x{info['h']}")
        if info["mb"]:
            partes.append(f"{info['mb'] / 1024:.1f} GB" if info["mb"] > 1024 else f"{info['mb']:.0f} MB")
        if info["codec"]:
            partes.append(info["codec"].upper())
        self.lb_video.configure(text=f"🎬 {os.path.basename(p)}")
        self.lb_video_info.configure(text="   •   ".join(partes))
        self.box_info.pack(fill="x", padx=14, pady=(4, 4), after=self.bt_baixar.master)
        self.zona.configure(border_color=CYAN)
        if info["codec"] in ("av1", "vp9"):
            self.after(300, lambda: self.status(f"⚠ Este vídeo usa o formato {info['codec'].upper()}, que é pesado pra PCs mais antigos: "
                                                f"as prévias e os cortes podem demorar bem mais."))
        else:
            self.status("Vídeo carregado. Agora escolha como encontrar os cortes.", 0)
        self._mostrar_saida()
        self._atualizar_slider_pos()
        self.mudou_modo(self.corte_modo, inicio=True)
        if self._usa_camera():
            self.buscar_camera()
        self.previa()

    def remover_video(self):
        if self.ocupado:
            return
        self.fechar_player(prev=False)
        self.video, self.info, self.total = None, {}, 0
        self.cam_box = self.cam_video = None
        self.segs_manual = []
        self.box_info.pack_forget()
        self.zona.configure(border_color=BORDA)
        self.limpar_lista()
        self._img_tk = None
        self.prev.configure(image="", text="Prévia\n\nAdicione um vídeo\npra ver como fica")
        self.lb_cam.configure(text=self._texto_camera())
        self._mostrar_saida()
        self.status("Pronto.", 0)

    def escolher_saida(self):
        p = filedialog.askdirectory(title="Onde salvar os cortes", initialdir=self.saida or os.path.expanduser("~"))
        if p:
            self.saida = p
            salvar_config(saida=p)
            self._mostrar_saida()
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

    # ------------------------------------------------------------ lista de cortes
    def limpar_lista(self):
        if self.tocando:
            self.fechar_player(prev=False)
        self.segs, self.checks = [], []
        self.lista_tipo = None
        self._redesenhar_lista()

    def _mostrar(self, segs, tipo, marcados=None):
        self.segs, self.lista_tipo = segs, tipo
        self.checks = []
        for s in segs:
            v = ctk.BooleanVar(value=(marcados or {}).get(id(s), True))
            v.trace_add("write", lambda *_: self._atualizar_botao())
            self.checks.append(v)
        self.mostrar_n = self.POR_PAGINA
        self._redesenhar_lista()

    def _marcar_todos(self, sim):
        for v in self.checks:
            v.set(sim)
        if self.filtro.get() == "Selecionados":
            self._redesenhar_lista()

    def _redesenhar_lista(self):
        for w in self.lista.winfo_children():
            w.destroy()
        self._gen_thumbs += 1
        if not self.segs:
            if not self.video:
                txt = "1. Adicione um vídeo\n2. Escolha como encontrar os cortes\n3. Escolha o formato\n4. Clique no botão rosa lá embaixo"
            elif self.corte_modo == "manual":
                txt = "Marque o início e o fim do corte\n(à esquerda) e clique em\n➕ Adicionar corte."
            elif self.corte_modo == "melhores":
                txt = "Clique em 🔍 ENCONTRAR MELHORES MOMENTOS\npra ver a lista aqui."
            else:
                txt = "Clique em ✂ PREPARAR CORTES\npra ver as partes aqui."
            ctk.CTkLabel(self.lista, text=txt, text_color=SUB, justify="center").pack(pady=30)
            self._atualizar_botao()
            return
        f = self.filtro.get()
        itens = list(enumerate(self.segs))
        if f == "Selecionados":
            itens = [(i, s) for i, s in itens if self.checks[i].get()]
        elif f.startswith("★"):
            itens = [(i, s) for i, s in itens if s.get("fav")]
        elif f == "Melhores":
            if self.lista_tipo != "melhores":
                ctk.CTkLabel(self.lista, text="'Melhores' ordena pela nota de destaque,\nque só existe no modo Melhores momentos.",
                             text_color=SUB).pack(pady=30)
                self._atualizar_botao()
                return
            itens.sort(key=lambda x: -(x[1].get("nota") or 0))
        if not itens:
            ctk.CTkLabel(self.lista, text="Nenhum corte com esse filtro.", text_color=SUB).pack(pady=30)
        for i, s in itens[:self.mostrar_n]:
            self._cartao(i, s)
        if len(itens) > self.mostrar_n:
            ctk.CTkButton(self.lista, text=f"Mostrar mais ({len(itens) - self.mostrar_n})", fg_color=BTN, hover_color=BTN_H,
                          text_color=TITULO, command=self._mais).pack(fill="x", padx=4, pady=6)
        self._gerar_thumbs([s for _, s in itens[:self.mostrar_n]])
        self._atualizar_botao()

    def _mais(self):
        self.mostrar_n += self.POR_PAGINA
        self._redesenhar_lista()

    def _cartao(self, i, s):
        card = ctk.CTkFrame(self.lista, fg_color=CARD, corner_radius=10, border_width=1, border_color=BORDA)
        card.pack(fill="x", padx=4, pady=4)
        l = ctk.CTkFrame(card, fg_color="transparent")
        l.pack(fill="x", padx=8, pady=(8, 2))
        ctk.CTkCheckBox(l, text="", width=24, variable=self.checks[i], fg_color=PINK).pack(side="left")
        th = ctk.CTkLabel(l, text="", width=88, height=50, fg_color=FUNDO2, corner_radius=6, cursor="hand2")
        th.pack(side="left", padx=(0, 8))
        th.bind("<Button-1>", lambda e, a=s["inicio"]: self.previa(a + 1))
        s["_thumb"] = th
        chave = (self.video, round(s["inicio"] + 1, 1))
        if chave in self.thumbs:
            th.configure(image=self.thumbs[chave])
        tx = ctk.CTkFrame(l, fg_color="transparent")
        tx.pack(side="left", fill="x", expand=True)
        nome = {"dividir": f"PARTE {i + 1:02d}", "manual": f"CORTE {i + 1:02d}"}.get(self.lista_tipo, f"MOMENTO {i + 1:02d}")
        ctk.CTkLabel(tx, text=nome, text_color=TITULO, font=ctk.CTkFont(size=13, weight="bold"), anchor="w").pack(anchor="w")
        d = s["fim"] - s["inicio"]
        ctk.CTkLabel(tx, text=f"{cc.fmt(s['inicio'])} – {cc.fmt(s['fim'])}  •  {int(round(d))} s", text_color=TXT,
                     anchor="w").pack(anchor="w")
        if self.lista_tipo == "melhores" and s.get("nota") is not None:
            n = max(1, round(s["nota"] * 5))
            ctk.CTkLabel(tx, text="★" * n + "☆" * (5 - n) + "  destaque", text_color=YEL, anchor="w").pack(anchor="w")
        b = ctk.CTkFrame(card, fg_color="transparent")
        b.pack(fill="x", padx=8, pady=(2, 8))
        bt = ctk.CTkButton(b, text="▶ Assistir", width=86, height=28, fg_color=PINK, hover_color=PINK_H)
        bt.configure(command=lambda s=s, bt=bt: self.assistir(s, bt))
        bt.pack(side="left")
        ctk.CTkButton(b, text="✎ Editar", width=74, height=28, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                      command=lambda i=i: JanelaEditar(self, i)).pack(side="left", padx=4)
        fav = ctk.CTkButton(b, text="★" if s.get("fav") else "☆", width=32, height=28, fg_color=BTN, hover_color=BTN_H,
                            text_color=YEL if s.get("fav") else TITULO, command=lambda s=s: self._favoritar(s))
        fav.pack(side="left")
        Dica(fav, "Favoritar")
        x = ctk.CTkButton(b, text="✕", width=32, height=28, fg_color="transparent", hover_color=HOVER2, text_color=SUB,
                          command=lambda i=i: self._tirar_da_lista(i))
        x.pack(side="right")
        Dica(x, "Tirar da lista (não apaga nada)")

    def _favoritar(self, s):
        s["fav"] = not s.get("fav")
        self._redesenhar_lista()

    def _tirar_da_lista(self, i):
        self.segs.pop(i)
        self.checks.pop(i)
        if self.lista_tipo == "manual":
            self.segs_manual = list(self.segs)
        self._redesenhar_lista()

    def editar_corte(self, i, ini, fim):
        s = self.segs[i]
        s["inicio"], s["fim"] = ini, fim
        s.pop("_thumb", None)
        if self.lista_tipo == "manual":
            self.segs_manual = list(self.segs)
        self._redesenhar_lista()
        self.previa(ini + 1)

    def _gerar_thumbs(self, segs):
        """Miniaturas dos cortes, uma por vez, sem travar a janela."""
        g, video = self._gen_thumbs, self.video
        faltam = [s for s in segs if (video, round(s["inicio"] + 1, 1)) not in self.thumbs]
        if not faltam:
            return

        def job():
            for s in faltam:
                if g != self._gen_thumbs:
                    return
                chave = (video, round(s["inicio"] + 1, 1))
                out = os.path.join(self.tmpdir, f"th_{int(s['inicio'] * 10)}.jpg")
                try:
                    if cc.quadro(video, s["inicio"] + 1, out, 176):
                        im = Image.open(out)
                        im.load()
                        im = ImageOps.fit(im, (88, 50), Image.LANCZOS)

                        def por(s=s, im=im, chave=chave):
                            img = ctk.CTkImage(im, size=(88, 50))
                            self.thumbs[chave] = img
                            w = s.get("_thumb")
                            try:
                                if w is not None and w.winfo_exists():
                                    w.configure(image=img)
                            except Exception:
                                pass
                        self.after(0, por)
                except Exception:
                    pass
        threading.Thread(target=job, daemon=True).start()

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
        if self._falta_selecao():
            return self.abrir_selecao(depois=lambda: self.assistir(s, bt))
        if self._usa_camera() and self.cam_video != self.video:
            bt.configure(state="disabled", text="…")
            self.buscar_camera(depois=lambda: self.assistir(s, bt))
            return
        if self.preparando:
            self.status("Espere a prévia que já está sendo preparada terminar.")
            return
        self.preparando = True
        op = self.opcoes(next((k for k, x in enumerate(self.segs, 1) if x is s), 1))
        bt.configure(state="disabled", text="…")
        self.fechar_player(prev=False)
        self.prev.configure(image="", text="Preparando a prévia...")

        def txt_bt(t):
            try:
                if bt.winfo_exists():
                    bt.configure(text=t)
            except Exception:
                pass

        def job():
            out = os.path.join(self.tmpdir, f"assistir_{int(s['inicio'])}_{int(time.time())}.mp4")
            try:
                def prog(f):
                    pct = int(f * 100)
                    self.after(0, lambda: (None if self.tocando else self.prev.configure(image="", text=f"Preparando a prévia...\n\n{pct}%"),
                                           txt_bt(f"{pct}%")))
                    self.status(f"Preparando a prévia... {pct}%", f)
                if self.leg_on.get():
                    def avisar():
                        self.status("Escrevendo as legendas da prévia... (na 1ª vez baixa o leitor de fala, ~150 MB)", 0)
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
                erro = str(e)
                self.status("Não consegui gerar a prévia.", 0)
                self.after(0, lambda: messagebox.showerror("Cortador Play", f"Não consegui gerar a prévia:\n{erro}"))
            finally:
                self.preparando = False
                self.after(0, lambda: (bt.winfo_exists() and bt.configure(state="normal"), txt_bt("▶ Assistir")))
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

    def fechar_player(self, prev=True):
        if self.tocando:
            self._parar_midia()
            self.tocando = None
        self.ctrl.pack_forget()
        if prev:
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


    def analisar(self):
        if not self.video:
            messagebox.showinfo("Cortador Play", "Adicione um vídeo primeiro.")
            return
        if self.ocupado or self.corte_modo == "manual":
            return
        dur = int(self.dur.get().rstrip("s"))
        pi, pf = self._num(self.pini, 0), self._num(self.pfim, 0)
        modo = self.corte_modo
        qtd = int(self.qtd.get())
        self._travar(True)
        self.bt_principal.configure(text="🔍  PROCURANDO...")
        self.busca_id = getattr(self, "busca_id", 0) + 1
        meu = self.busca_id

        def job():
            try:
                if modo == "dividir":
                    segs = cc.video_completo(self.total, dur, pi, pf)
                else:
                    self.status("Ouvindo o vídeo pra achar os melhores momentos... (vídeos longos levam alguns segundos)", 0.15)
                    segs = cc.melhores_momentos(self.video, dur, qtd, pi, pf)
                if meu != self.busca_id:      # a pessoa cancelou: ignora o resultado
                    return
                self.busca_id = 0
                self.after(0, lambda: (self._travar(False), self._mostrar(segs, modo), self.previa()))
                if segs:
                    self.status(f"{len(segs)} corte{'s' if len(segs) != 1 else ''} na lista. Use ▶ Assistir pra conferir, desmarque os que não quiser "
                                f"e clique em GERAR CORTES SELECIONADOS.", 0)
                else:
                    self.status("Nenhum trecho encontrado. Diminua o 'Ignorar início/final' ou escolha uma duração menor.", 0)
            except Exception as e:
                if meu != self.busca_id:
                    return
                self.busca_id = 0
                erro = str(e)
                self.status("Erro ao analisar o vídeo.", 0)
                self.after(0, lambda: (self._travar(False), messagebox.showerror("Cortador Play", erro)))
        threading.Thread(target=job, daemon=True).start()

    def _travar(self, sim):
        self.ocupado = sim
        self.bt_principal.configure(state="disabled" if sim else "normal")
        self.bt_cancelar.configure(state="normal" if sim else "disabled")
        if not sim:
            self._atualizar_botao()

    def pedir_cancelar(self):
        self.cancelar = True
        if getattr(self, "busca_id", 0):     # cancelando a busca de cortes: libera a tela na hora
            self.busca_id += 1
            self._travar(False)
            self.status("Busca cancelada.", 0)
            return
        self.status("Cancelando...")

    # ------------------------------------------------------------ gerar os cortes
    def cortar(self, apenas=None):
        if self.formato == "avatar" and not cc.pasta_personagem():
            messagebox.showinfo("Cortador Play", "Adicione um avatar primeiro (botão '➕ Adicionar avatar').")
            return
        if self._falta_selecao():
            return self.abrir_selecao(depois=lambda: self.cortar(apenas))
        if self.video and self._usa_camera() and self.cam_video != self.video:
            self.status("Procurando a webcam no vídeo antes de começar...")
            self.buscar_camera(depois=lambda: self.cortar(apenas))
            return
        if not self.video:
            messagebox.showinfo("Cortador Play", "Adicione um vídeo primeiro.")
            return
        if not self.segs:
            return
        escolhidos = apenas or [(i, s) for i, (s, v) in enumerate(zip(self.segs, self.checks), 1) if v.get()]
        if not escolhidos:
            messagebox.showinfo("Cortador Play", "Marque pelo menos um corte.")
            return
        if not self._garantir_pasta():
            return
        pasta = self._pasta_saida()
        os.makedirs(pasta, exist_ok=True)
        tipo = self.lista_tipo
        op_base = self.opcoes()
        etqs = {i: self._etiqueta(i) for i, _ in escolhidos}   # lido aqui (fora da thread)
        legendas = self.leg_on.get()
        prefixo = {"dividir": "parte", "manual": "corte"}.get(tipo, "momento")
        self.cancelar = False
        self.fechar_player(prev=False)
        self._travar(True)
        self.bt_principal.configure(text="✂  GERANDO OS CORTES...")
        self.salvar_estado()

        def job():
            feitos, t0 = 0, time.time()
            usados, salvos, falhas = set(), [], []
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
                    op["etiqueta"] = etqs.get(i)
                    base_txt = f"{k + 1} de {len(escolhidos)}  ({cc.fmt(s['inicio'])} → {cc.fmt(s['fim'])})"
                    if legendas:
                        self.status(f"Escrevendo legendas {base_txt}...", k / len(escolhidos))
                        op["palavras"] = self._palavras(s)
                    saida = self._caminho_livre(pasta, self._nome_arquivo(prefixo, i), usados)
                    tot = len(escolhidos)

                    def prog(f, k=k, base_txt=base_txt):
                        geral = (k + f) / tot
                        passou = time.time() - t0
                        resta = f"  •  falta ~{mmss(passou / geral - passou)}" if geral > 0.05 else ""
                        self.status(f"Salvando corte {base_txt}...  {int(f * 100)}%   (total: {int(geral * 100)}%{resta})", geral)
                    prog(0)
                    try:
                        ok = cc.cortar(self.video, s["inicio"], s["fim"], saida, op, parar=lambda: self.cancelar, progresso=prog)
                    except Exception as e:      # um corte com problema não para os outros
                        traceback.print_exc()
                        falhas.append(f"{os.path.basename(saida)}: {str(e)[-200:]}")
                        continue
                    if ok:
                        feitos += 1
                        salvos.append(saida)
                        adicionar_recente(saida, s["fim"] - s["inicio"])
                gasto = time.time() - t0
                if falhas:
                    lista = "\n\n".join(falhas[:5])
                    self.after(0, lambda: messagebox.showwarning(
                        "Cortador Play", f"{len(falhas)} corte(s) não deram certo (os outros foram salvos):\n\n{lista}"))
                if self.cancelar:
                    self.status(f"Cancelado. {feitos} corte(s) prontos em: {pasta}", 0)
                elif salvos:
                    self.status(f"Pronto! {feitos} corte(s) salvos em: {pasta}", 1)
                    self.after(0, lambda: JanelaPronto(self, salvos, pasta, gasto))
                else:
                    self.status("Nenhum corte foi salvo. Você pode tentar de novo.", 0)
            except Exception as e:
                traceback.print_exc()
                erro = str(e)
                self.status("Deu erro ao gerar os cortes. Você pode tentar de novo.", 0)
                self.after(0, lambda: messagebox.showerror("Cortador Play", f"Erro:\n{erro}"))
            finally:
                self.after(0, lambda: self._travar(False))
        threading.Thread(target=job, daemon=True).start()

    def _opcoes_pref(self):
        p = prefs()
        o = {k: p[k] for k in ("leg_estilo", "leg_fonte", "leg_tam", "leg_pos", "leg_cor", "normalizar", "res", "fps", "perfil")}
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

    def reiniciar(self, salvar=True):
        """Fecha e abre o app de novo (pra aplicar o tema)."""
        try:
            if salvar:
                self.salvar_estado()
            self.fechar_player(prev=False)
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
        p = self._pasta_saida() if self.video else self.saida
        if not p:
            return messagebox.showinfo("Cortador Play", "Ainda não tem pasta de cortes. Ela é escolhida na primeira vez que você gera cortes.")
        os.makedirs(p, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(p)


class JanelaSelecao(ctk.CTkToplevel):
    """Marcar com o mouse onde a webcam está no vídeo (como um recorte de print)."""
    CW, CH = 880, 495

    def __init__(self, app, depois=None):
        super().__init__(app)
        self.app, self.depois = app, depois
        self.title("Selecionar a webcam")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = self.CW + 40, self.CH + 230
        self.geometry(f"{w}x{h}+{max(0, app.winfo_rootx() + (app.winfo_width() - w) // 2)}+{max(0, app.winfo_rooty() + 30)}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force(), self.grab_set()))
        ctk.CTkLabel(self, text="✂  Selecionar a webcam", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=20, pady=(14, 0))
        ctk.CTkLabel(self, text="Clique e arraste o mouse em volta da webcam, bem rente às bordas dela. "
                                "Essa área aparece inteira na parte de baixo do corte.",
                     text_color=SUB, wraplength=self.CW).pack(anchor="w", padx=20, pady=(0, 6))
        self.cv = tk.Canvas(self, width=self.CW, height=self.CH, bg=FUNDO2, highlightthickness=0, cursor="crosshair")
        self.cv.pack(padx=20)
        self.cv.bind("<ButtonPress-1>", self._ini)
        self.cv.bind("<B1-Motion>", self._arrasta)
        self.cv.bind("<ButtonRelease-1>", self._solta)
        l = ctk.CTkFrame(self, fg_color="transparent")
        l.pack(fill="x", padx=20, pady=(8, 0))
        ctk.CTkLabel(l, text="Momento do vídeo:", text_color=TXT).pack(side="left")
        self.lb_t = ctk.CTkLabel(l, text="", text_color=YEL, width=60)
        self.t = min(app.total / 2, 60) if app.total else 0
        self.sl = ctk.CTkSlider(l, from_=0, to=max(1, app.total - 1), width=560, progress_color=CYAN, button_color=CYAN,
                                command=lambda v: self.lb_t.configure(text=mmss(v)))
        self.sl.set(self.t)
        self.sl.bind("<ButtonRelease-1>", lambda e: self._carregar(self.sl.get()))
        self.sl.pack(side="left", padx=8)
        self.lb_t.pack(side="left")
        ctk.CTkLabel(self, text="Dica: se a webcam não aparece nessa imagem, mude o momento do vídeo.",
                     text_color=SUB).pack(anchor="w", padx=20)
        bts = ctk.CTkFrame(self, fg_color="transparent")
        bts.pack(fill="x", padx=20, pady=(8, 14))
        self.lb_info = ctk.CTkLabel(bts, text="Nenhuma área marcada ainda.", text_color=SUB)
        self.lb_info.pack(side="left")
        ctk.CTkButton(bts, text="Cancelar", width=110, height=40, fg_color="transparent", border_width=2, border_color=BORDA,
                      hover_color=HOVER2, text_color=TITULO, command=self.destroy).pack(side="right", padx=(8, 0))
        self.bt_ok = ctk.CTkButton(bts, text="✓  Usar esta área", width=180, height=40, fg_color=PINK, hover_color=PINK_H,
                                   font=ctk.CTkFont(size=14, weight="bold"), state="disabled", command=self.usar)
        self.bt_ok.pack(side="right")
        self.img = None
        self.ret = None          # retângulo em pixels do canvas
        self.a = None
        self.area = (0, 0, self.CW, self.CH)   # onde a imagem do vídeo ocupa o canvas
        ant = app._caixa_manual() or (app.cam_box if app.cam_video == app.video else None)
        self._carregar(self.t, ant)

    def _carregar(self, t, caixa=None):
        self.lb_t.configure(text=mmss(t))
        video, tmp = self.app.video, self.app.tmpdir

        def job():
            out = os.path.join(tmp, f"sel_{int(time.time() * 1000)}.jpg")
            if cc.quadro(video, t, out, 1280):
                im = Image.open(out)
                im.load()
                self.after(0, lambda: self._mostrar(im, caixa))
        threading.Thread(target=job, daemon=True).start()

    def _mostrar(self, im, caixa=None):
        if not self.winfo_exists():
            return
        esc = min(self.CW / im.width, self.CH / im.height)
        w, h = int(im.width * esc), int(im.height * esc)
        x0, y0 = (self.CW - w) // 2, (self.CH - h) // 2
        self.area = (x0, y0, x0 + w, y0 + h)
        self.img = ImageTk.PhotoImage(im.resize((w, h), Image.LANCZOS))
        self.cv.delete("all")
        self.cv.create_image(x0, y0, image=self.img, anchor="nw")
        if caixa:
            fx, fy, fw, fh = caixa
            self.ret = [x0 + fx * w, y0 + fy * h, x0 + (fx + fw) * w, y0 + (fy + fh) * h]
        self._desenhar()

    def _limitar(self, x, y):
        x0, y0, x1, y1 = self.area
        return min(max(x, x0), x1), min(max(y, y0), y1)

    def _ini(self, e):
        self.a = self._limitar(e.x, e.y)
        self.ret = [*self.a, *self.a]
        self._desenhar()

    def _arrasta(self, e):
        if self.a:
            b = self._limitar(e.x, e.y)
            self.ret = [min(self.a[0], b[0]), min(self.a[1], b[1]), max(self.a[0], b[0]), max(self.a[1], b[1])]
            self._desenhar()

    def _solta(self, e):
        self._arrasta(e)
        self.a = None

    def _desenhar(self):
        self.cv.delete("sel")
        if not self.ret:
            return
        x0, y0, x1, y1 = self.ret
        ax0, ay0, ax1, ay1 = self.area
        # escurece o que fica fora da seleção
        for r in ((ax0, ay0, ax1, y0), (ax0, y1, ax1, ay1), (ax0, y0, x0, y1), (x1, y0, ax1, y1)):
            if r[2] > r[0] and r[3] > r[1]:
                self.cv.create_rectangle(*r, fill="#000000", stipple="gray50", outline="", tags="sel")
        self.cv.create_rectangle(x0, y0, x1, y1, outline=PINK, width=3, tags="sel")
        for cx, cy in ((x0, y0), (x1, y0), (x0, y1), (x1, y1)):
            self.cv.create_rectangle(cx - 5, cy - 5, cx + 5, cy + 5, fill=PINK, outline="#ffffff", tags="sel")
        w, h = x1 - x0, y1 - y0
        ok = w >= 20 and h >= 20
        aw, ah = ax1 - ax0, ay1 - ay0
        sw, sh = self.app.info.get("w") or 1920, self.app.info.get("h") or 1080
        self.lb_info.configure(text=f"Área marcada: {int(w / aw * sw)} x {int(h / ah * sh)} pixels do vídeo" if ok else
                               "Arraste um retângulo maior em volta da webcam.", text_color=TXT if ok else YEL)
        self.bt_ok.configure(state="normal" if ok else "disabled")

    def usar(self):
        x0, y0, x1, y1 = self.ret
        ax0, ay0, ax1, ay1 = self.area
        aw, ah = ax1 - ax0, ay1 - ay0
        caixa = ((x0 - ax0) / aw, (y0 - ay0) / ah, (x1 - x0) / aw, (y1 - y0) / ah)
        self.app.definir_cam_manual(caixa)
        depois = self.depois
        self.destroy()
        if depois:
            self.app.after(100, depois)


class JanelaEditar(ctk.CTkToplevel):
    """Editar o início e o fim de um corte da lista."""

    def __init__(self, app, i):
        super().__init__(app)
        self.app, self.i = app, i
        s = app.segs[i]
        self.ini, self.fim = s["inicio"], s["fim"]
        self.title("Editar corte")
        self.configure(fg_color=BG)
        self.resizable(False, False)
        app.update_idletasks()
        w, h = 560, 470
        self.geometry(f"{w}x{h}+{app.winfo_rootx() + (app.winfo_width() - w) // 2}+{app.winfo_rooty() + 110}")
        self.transient(app)
        self.after(150, lambda: (self.lift(), self.focus_force(), self.grab_set()))
        ctk.CTkLabel(self, text=f"✎  Editar corte #{i + 1:02d}", font=ctk.CTkFont(size=18, weight="bold"),
                     text_color=TITULO).pack(anchor="w", padx=20, pady=(16, 2))
        ctk.CTkLabel(self, text="Ajuste onde o corte começa e termina. As imagens mostram o primeiro e o último quadro.",
                     text_color=SUB).pack(anchor="w", padx=20)
        corpo = ctk.CTkFrame(self, fg_color=CARD, corner_radius=14)
        corpo.pack(fill="both", expand=True, padx=16, pady=10)
        self.campos = {}
        for col, (rot, chave) in enumerate((("Início", "ini"), ("Fim", "fim"))):
            f = ctk.CTkFrame(corpo, fg_color="transparent")
            f.grid(row=0, column=col, padx=14, pady=12, sticky="n")
            ctk.CTkLabel(f, text=rot, text_color=CYAN, font=ctk.CTkFont(size=14, weight="bold")).pack()
            img = ctk.CTkLabel(f, text="…", width=224, height=126, fg_color=FUNDO2, corner_radius=8, text_color=SUB)
            img.pack(pady=6)
            ent = ctk.CTkEntry(f, width=110, justify="center", font=ctk.CTkFont(size=15, weight="bold"))
            ent.insert(0, mmss(getattr(self, chave)))
            ent.pack()
            ent.bind("<Return>", lambda e, c=chave: self._digitou(c))
            ent.bind("<FocusOut>", lambda e, c=chave: self._digitou(c))
            l = ctk.CTkFrame(f, fg_color="transparent")
            l.pack(pady=6)
            for dt, txt in ((-5, "−5s"), (-1, "−1s"), (1, "+1s"), (5, "+5s")):
                ctk.CTkButton(l, text=txt, width=48, height=28, fg_color=BTN, hover_color=BTN_H, text_color=TITULO,
                              command=lambda c=chave, dt=dt: self._mover(c, dt)).pack(side="left", padx=2)
            self.campos[chave] = (ent, img)
        self.lb_dur = ctk.CTkLabel(corpo, text="", text_color=TITULO, font=ctk.CTkFont(size=14, weight="bold"))
        self.lb_dur.grid(row=1, column=0, columnspan=2, pady=(0, 4))
        bts = ctk.CTkFrame(self, fg_color="transparent")
        bts.pack(fill="x", padx=16, pady=(0, 16))
        ctk.CTkButton(bts, text="💾  Salvar alterações", height=40, fg_color=PINK, hover_color=PINK_H,
                      font=ctk.CTkFont(size=14, weight="bold"), command=self.salvar).pack(side="left", fill="x", expand=True)
        ctk.CTkButton(bts, text="Cancelar", width=110, height=40, fg_color="transparent", border_width=2, border_color=BORDA,
                      hover_color=HOVER2, text_color=TITULO, command=self.destroy).pack(side="left", padx=(8, 0))
        self._atualizar("ini")
        self._atualizar("fim")

    def _limites(self):
        self.ini = max(0.0, min(self.ini, self.app.total - 1))
        self.fim = max(0.0, min(self.fim, self.app.total))

    def _mover(self, chave, dt):
        setattr(self, chave, getattr(self, chave) + dt)
        self._limites()
        self._atualizar(chave)

    def _digitou(self, chave):
        t = ler_tempo(self.campos[chave][0].get())
        if t is not None and abs(t - round(getattr(self, chave))) >= 0.5:
            setattr(self, chave, t)
            self._limites()
            self._atualizar(chave)

    def _atualizar(self, chave):
        ent, img = self.campos[chave]
        ent.delete(0, "end")
        ent.insert(0, mmss(getattr(self, chave)))
        d = self.fim - self.ini
        ok = 3 <= d <= 180
        self.lb_dur.configure(text=f"Duração: {int(round(d))} segundos" + ("" if ok else "  ⚠ (precisa ficar entre 3 s e 3 min)"),
                              text_color=TITULO if ok else YEL)
        t = getattr(self, chave) + (0.2 if chave == "ini" else -0.3)
        video, tmp = self.app.video, self.app.tmpdir

        def job():
            out = os.path.join(tmp, f"edit_{chave}_{int(time.time() * 1000)}.jpg")
            if cc.quadro(video, t, out, 448):
                im = Image.open(out)
                im.load()
                im = ImageOps.fit(im, (224, 126), Image.LANCZOS)
                self.after(0, lambda: img.winfo_exists() and img.configure(image=ctk.CTkImage(im, size=(224, 126)), text=""))
        threading.Thread(target=job, daemon=True).start()

    def salvar(self):
        self._digitou("ini")
        self._digitou("fim")
        d = self.fim - self.ini
        if not 3 <= d <= 180:
            return messagebox.showinfo("Cortador Play", "O corte precisa ter entre 3 segundos e 3 minutos.", parent=self)
        self.app.editar_corte(self.i, self.ini, self.fim)
        self.destroy()


if __name__ == "__main__":
    app = App()

    def sair():
        try:
            app.salvar_estado()
            app.fechar_player(prev=False)
        except Exception:
            pass
        app.destroy()
    app.protocol("WM_DELETE_WINDOW", sair)
    app.mainloop()
