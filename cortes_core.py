"""Núcleo do Cortador Play: análise de áudio, legendas e geração dos cortes verticais com ffmpeg."""
import os
import re
import subprocess
import sys
import tempfile
import threading
import time

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0
# roda o ffmpeg com prioridade "abaixo do normal" pra não travar o computador
LEVE = NO_WINDOW | (0x00004000 if sys.platform == "win32" else 0)
NUCLEOS = os.cpu_count() or 4


# perfis de desempenho (escolhidos em Configurações > Desempenho)
PERFIS = {
    "equilibrado": "Equilibrado",
    "rapido": "Mais rápido",
    "qualidade": "Melhor qualidade",
    "fraco": "PC mais fraco",
}


def threads_ffmpeg(previa=False, perfil="equilibrado"):
    if previa:
        n = 1 if perfil == "fraco" else 2
    elif perfil == "fraco":
        n = max(1, min(2, NUCLEOS // 2))
    elif perfil == "rapido":
        n = NUCLEOS
    else:
        n = max(1, NUCLEOS - 1)
    return ["-threads", str(n), "-filter_threads", str(n), "-filter_complex_threads", str(n)]


def prioridade(perfil="equilibrado"):
    """Mais rápido usa prioridade normal; os outros perfis rodam 'abaixo do normal' pra não travar o PC."""
    return NO_WINDOW if perfil == "rapido" else LEVE


def tamanho_previa(perfil="equilibrado"):
    return (432, 768) if perfil == "fraco" else (540, 960)

# pastas: recursos dentro do .exe (_MEIPASS) e pasta "de verdade" (ao lado do .exe ou do script)
RES = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))


PASTA_PERSONAGEM = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "CortadorPlay", "personagem")


def pasta_personagem():
    """Personagem que a própria pessoa adicionou (fica guardado no PC dela)."""
    if os.path.exists(os.path.join(PASTA_PERSONAGEM, "fechada.png")):
        return PASTA_PERSONAGEM
    return None


def salvar_personagem(fechada, aberta=None, piscando=None):
    """Copia as imagens escolhidas pra pasta do programa (PNG, até 1080px)."""
    os.makedirs(PASTA_PERSONAGEM, exist_ok=True)
    for nome, arq in (("fechada", fechada), ("aberta", aberta or fechada), ("piscando", piscando or fechada)):
        im = Image.open(arq).convert("RGBA")
        im.thumbnail((1080, 1080), Image.LANCZOS)
        im.save(os.path.join(PASTA_PERSONAGEM, f"{nome}.png"))
    return PASTA_PERSONAGEM


def remover_personagem():
    import shutil
    shutil.rmtree(PASTA_PERSONAGEM, ignore_errors=True)


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FF = ffmpeg_exe()


def _run(cmd, **kw):
    return subprocess.run(cmd, creationflags=LEVE, **kw)


def fmt(seg):
    seg = max(0, int(round(seg)))
    h, r = divmod(seg, 3600)
    m, s = divmod(r, 60)
    return f"{h:02d}:{m:02d}:{s:02d}" if h else f"{m:02d}:{s:02d}"


def duracao(path):
    r = _run([FF, "-hide_banner", "-i", path], capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr)
    if not m:
        raise RuntimeError("Não consegui ler a duração do vídeo.")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def info_video(path):
    """Duração, resolução, formato e tamanho do arquivo (pra mostrar ao carregar)."""
    r = _run([FF, "-hide_banner", "-i", path], capture_output=True, text=True, errors="ignore")
    out = {"dur": 0.0, "w": 0, "h": 0, "codec": "", "mb": 0.0}
    m = re.search(r"Duration:\s*(\d+):(\d+):([\d.]+)", r.stderr)
    if m:
        h, mi, s_ = m.groups()
        out["dur"] = int(h) * 3600 + int(mi) * 60 + float(s_)
    m = re.search(r"Video:\s*([a-z0-9]+)[^\n]*?(\d{2,5})x(\d{2,5})", r.stderr)
    if m:
        out["codec"], out["w"], out["h"] = m.group(1), int(m.group(2)), int(m.group(3))
    try:
        out["mb"] = os.path.getsize(path) / 1048576
    except OSError:
        pass
    return out


# ---------------------------------------------------------------- áudio
def audio_trecho(path, inicio=None, dur=None, sr=8000):
    cmd = [FF, "-v", "error"]
    if inicio is not None:
        cmd += ["-ss", f"{inicio:.3f}"]
    cmd += ["-i", path]
    if dur is not None:
        cmd += ["-t", f"{dur:.3f}"]
    cmd += ["-vn", "-ac", "1", "-ar", str(sr), "-f", "s16le", "-"]
    r = _run(cmd, capture_output=True)
    return np.frombuffer(r.stdout, np.int16).astype(np.float32) / 32768


def db_por_passo(x, sr, passo):
    n = max(1, int(sr * passo))
    k = len(x) // n
    if k == 0:
        return np.array([-90.0])
    rms = np.sqrt((x[: k * n].reshape(k, n) ** 2).mean(1) + 1e-10)
    return 20 * np.log10(rms)


def melhores_momentos(path, dur_corte, qtd, pular_ini=0, pular_fim=0, passo=0.5):
    """Trechos mais 'agitados': volume acima do normal + subidas repentinas (gritos, risadas, explosões)."""
    db = db_por_passo(audio_trecho(path), 8000, passo)
    total = len(db) * passo
    if len(db) < 4:
        return []
    alto = np.clip(db - np.median(db), 0, None)
    pico = np.clip(np.diff(db, prepend=db[0]), 0, None)
    nota = alto + 0.8 * pico
    jan = max(1, int(dur_corte / passo))
    soma = np.convolve(nota, np.ones(jan), "valid") / jan
    ini_min = int(pular_ini / passo)
    ini_max = min(int((total - pular_fim - dur_corte) / passo), len(soma) - 1)
    if ini_max < ini_min:
        return []
    cand = sorted(range(ini_min, ini_max + 1), key=lambda i: soma[i], reverse=True)
    escolhidos = []
    for i in cand:
        if all(abs(i - j) >= jan for j in escolhidos):
            escolhidos.append(i)
        if len(escolhidos) >= qtd:
            break
    if not escolhidos:
        return []
    mx = max(soma[i] for i in escolhidos) or 1
    return [{"inicio": i * passo, "fim": i * passo + dur_corte, "nota": float(soma[i] / mx)} for i in sorted(escolhidos)]


def video_completo(total, dur_corte, pular_ini=0, pular_fim=0, minimo=5):
    a, b = pular_ini, max(pular_ini, total - pular_fim)
    segs, t = [], a
    while t < b - 0.05:
        f = min(t + dur_corte, b)
        segs.append([t, f])
        t = f
    if len(segs) > 1 and segs[-1][1] - segs[-1][0] < minimo:
        segs[-2][1] = segs[-1][1]
        segs.pop()
    return [{"inicio": s, "fim": e, "nota": 1.0} for s, e in segs]


def intervalos_boca(entrada, inicio, dur, passo=0.08):
    """Quando o personagem abre a boca (pelo volume do trecho), com 'batida' de sílabas."""
    db = db_por_passo(audio_trecho(entrada, inicio, dur), 8000, passo)
    lim = max(np.median(db) + 6, db.max() - 22)
    aberto = []
    for i, v in enumerate(db):
        aberto.append(v > lim and (i // 2) % 2 == 0 or v > db.max() - 6)
    ints, ini = [], None
    for i, a in enumerate(aberto + [False]):
        if a and ini is None:
            ini = i
        if not a and ini is not None:
            ints.append((ini * passo, i * passo))
            ini = None
    return ints


def _enable(ints):
    if not ints:
        return "0"
    return "+".join(f"between(t,{a:.2f},{b:.2f})" for a, b in ints[:400])


# ---------------------------------------------------------------- legendas
class Legendador:
    """Transcreve com faster-whisper (roda no processador). Baixa o modelo na 1ª vez."""

    def __init__(self, modelo="base"):
        self.modelo = modelo
        self._m = None

    def carregar(self):
        if self._m is None:
            from faster_whisper import WhisperModel
            self._m = WhisperModel(self.modelo, device="cpu", compute_type="int8")
        return self._m

    def palavras(self, entrada, inicio, dur):
        x = audio_trecho(entrada, inicio, dur, sr=16000)
        segs, _ = self.carregar().transcribe(x, language="pt", word_timestamps=True, vad_filter=True, beam_size=1)
        out = []
        for s in segs:
            for w in s.words or []:
                t = w.word.strip()
                if t:
                    out.append((max(0.0, w.start), max(w.start + 0.05, w.end), t))
        return out


def _ass_tempo(t):
    t = max(0.0, t)
    h, r = divmod(t, 3600)
    m, s = divmod(r, 60)
    return f"{int(h)}:{int(m):02d}:{s:05.2f}"


# estilos prontos de legenda. fonte/cor/tam são o ponto de partida (a pessoa pode mudar nas configurações);
# o resto (contorno, maiúsculas, destaque, "pulo" da palavra) vem do estilo.
ESTILOS_LEGENDA = {
    "Gamer":       dict(fonte="Arial Black", cor="#FFD21E", tam="M", base="#FFFFFF", contorno="#000000", borda=7, sombra=3,
                        maiusculas=True, grupo=3, pulo=112, brilho=0, destaca=True),
    "Viral":       dict(fonte="Impact", cor="#3DDC84", tam="G", base="#FFFFFF", contorno="#000000", borda=8, sombra=0,
                        maiusculas=True, grupo=2, pulo=122, brilho=0, destaca=True),
    "Podcast":     dict(fonte="Bahnschrift", cor="#00E6FF", tam="M", base="#FFFFFF", contorno="#101010", borda=4, sombra=2,
                        maiusculas=False, grupo=4, pulo=100, brilho=0, destaca=True),
    "Minimalista": dict(fonte="Segoe UI Semibold", cor="#FFFFFF", tam="P", base="#FFFFFF", contorno="#000000", borda=0, sombra=4,
                        maiusculas=False, grupo=4, pulo=100, brilho=0, destaca=False),
    "Clássica":    dict(fonte="Arial Black", cor="#FFD21E", tam="M", base="#FFD21E", contorno="#000000", borda=6, sombra=2,
                        maiusculas=False, grupo=3, pulo=100, brilho=0, destaca=False),
    "Neon":        dict(fonte="Arial Black", cor="#FF3CC8", tam="M", base="#FFFFFF", contorno="#7A1FFF", borda=6, sombra=0,
                        maiusculas=True, grupo=3, pulo=110, brilho=4, destaca=True),
}
TAM_LEGENDA = {"P": 72, "M": 92, "G": 116}


def _cor_ass(cor, alfa="00"):
    c = (cor or "#FFFFFF").lstrip("#")
    return f"&H{alfa}{c[4:6]}{c[2:4]}{c[0:2]}".upper()


def escrever_ass(palavras, path, y, tam=92, cor="#FFD21E", fonte="Arial Black", estilo="Gamer"):
    e = dict(ESTILOS_LEGENDA.get(estilo, ESTILOS_LEGENDA["Gamer"]))
    cor = cor.lstrip("#")
    cor_ass = f"&H{cor[4:6]}{cor[2:4]}{cor[0:2]}&".upper()
    if not e["destaca"]:          # sem palavra destacada: o texto todo fica na cor escolhida
        e["base"] = "#" + cor
    base_ass = "&H" + _cor_ass(e["base"])[4:] + "&"
    cab = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
           "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
           "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
           "MarginL, MarginR, MarginV, Encoding\n"
           "Style: L,{fonte},{tam},{base},&H00FFFFFF,{contorno},&H64000000,-1,0,0,0,100,100,0,0,1,{borda},{sombra},5,60,60,0,1\n\n"
           "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    cab = (cab.replace("{tam}", str(int(tam))).replace("{fonte}", fonte or "Arial Black")
           .replace("{base}", _cor_ass(e["base"])).replace("{contorno}", _cor_ass(e["contorno"]))
           .replace("{borda}", str(e["borda"])).replace("{sombra}", str(e["sombra"])))
    lim = int(e["grupo"])
    # palavras em ordem e sem uma começar antes da anterior terminar
    pal = []
    for a_, b_, p in sorted(palavras, key=lambda w: w[0]):
        if pal and a_ < pal[-1][1]:
            a_ = pal[-1][1]
        if b_ <= a_ + 0.05:
            b_ = a_ + 0.12
        pal.append((a_, b_, p))
    # grupos de até 3 palavras; quebra também em pausa ou fim de frase
    grupos, g = [], []
    for w in pal:
        fim_frase = g and g[-1][2].rstrip()[-1:] in ".!?,;:"
        if g and (len(g) >= lim or fim_frase or w[0] - g[0][0] > 1.4 or w[0] - g[-1][1] > 0.5):
            grupos.append(g)
            g = []
        g.append(w)
    if g:
        grupos.append(g)
    eventos = []
    for gi, g in enumerate(grupos):
        prox = grupos[gi + 1][0][0] if gi + 1 < len(grupos) else None
        for k, (a_, b_, _) in enumerate(g):
            if k + 1 < len(g):
                fim = g[k + 1][0]
            else:
                fim = b_ + 0.3             # a última palavra fica um pouquinho na tela...
                if prox is not None:
                    fim = min(fim, prox)   # ...mas some antes da próxima frase começar
            up = (lambda t: t.upper()) if e["maiusculas"] else (lambda t: t)
            pulo = int(e["pulo"])
            liga = "{\\c" + cor_ass + (f"\\fscx{pulo}\\fscy{pulo}" if pulo != 100 else "") + "}"
            desliga = "{\\c" + base_ass + ("\\fscx100\\fscy100" if pulo != 100 else "") + "}"
            txt = " ".join((liga + up(p) + desliga) if j == k else up(p) for j, (_, _, p) in enumerate(g))
            if e["brilho"]:
                txt = "{\\blur" + str(e["brilho"]) + "}" + txt
            eventos.append([a_, fim, txt])
    # garantia final: nunca duas legendas ao mesmo tempo
    for i in range(len(eventos) - 1):
        eventos[i][1] = min(eventos[i][1], eventos[i + 1][0])
    linhas = [f"Dialogue: 0,{_ass_tempo(a_)},{_ass_tempo(b_)},L,,0,0,0,,{{\\pos(540,{y})}}{txt}"
              for a_, b_, txt in eventos if b_ - a_ >= 0.02]
    with open(path, "w", encoding="utf-8") as f:
        f.write(cab + "\n".join(linhas) + "\n")
    return path


# ---------------------------------------------------------------- render
def _fonte(tam):
    for f in ["C:/Windows/Fonts/impact.ttf", "C:/Windows/Fonts/arialbd.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]:
        if os.path.exists(f):
            return ImageFont.truetype(f, tam)
    return ImageFont.load_default()


def etiqueta_png(texto, path, y0=150):
    """Etiqueta no topo: quebra em até 2 linhas e diminui a letra se precisar, pra aparecer inteira."""
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    larg_max = W - 140                     # espaço pro texto dentro da caixa

    def quebrar(f):
        pal = texto.split()
        if d.textlength(texto, font=f) <= larg_max or len(pal) < 2:
            return [texto]
        melhor = None                      # divide no ponto que deixa as 2 linhas mais parecidas
        for i in range(1, len(pal)):
            l1, l2 = " ".join(pal[:i]), " ".join(pal[i:])
            m = max(d.textlength(l1, font=f), d.textlength(l2, font=f))
            if melhor is None or m < melhor[0]:
                melhor = (m, [l1, l2])
        return melhor[1]

    tam = 64
    while True:
        f = _fonte(tam)
        linhas = quebrar(f)
        if max(d.textlength(l, font=f) for l in linhas) <= larg_max or tam <= 30:
            break
        tam -= 2
    alt_l = int(tam * 1.18)
    tw = max(d.textlength(l, font=f) for l in linhas)
    pw, ph = int(tw) + 90, alt_l * len(linhas) + 44
    x0 = (W - pw) // 2
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], 36, fill=(14, 8, 28, 225), outline=(255, 60, 200, 255), width=6)
    for i, l in enumerate(linhas):
        d.text((W / 2, y0 + 22 + alt_l * (i + 0.5)), l, font=f, fill=(255, 255, 255, 255), anchor="mm")
    im.save(path)
    return path


CANTOS = {"Superior direito": ("iw-ow-ih*0.02", "ih*0.02"), "Superior esquerdo": ("ih*0.02", "ih*0.02"),
          "Inferior direito": ("iw-ow-ih*0.02", "ih-oh-ih*0.02"), "Inferior esquerdo": ("ih*0.02", "ih-oh-ih*0.02")}

_ENC = None


def encoder():
    """Placa de vídeo (AMD/NVIDIA/Intel) se der; senão, processador."""
    global _ENC
    if _ENC:
        return _ENC
    for enc in ("h264_amf", "h264_nvenc", "h264_qsv"):
        r = _run([FF, "-v", "error", "-f", "lavfi", "-i", "color=c=black:s=256x256:d=0.2", "-c:v", enc, "-f", "null", "-"],
                 capture_output=True)
        if r.returncode == 0:
            _ENC = enc
            return enc
    _ENC = "libx264"
    return _ENC


def _args_video(enc, previa=False, perfil="equilibrado"):
    if previa:
        return ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "30"]
    qual = perfil == "qualidade"
    if enc == "libx264":
        preset = {"rapido": "ultrafast", "qualidade": "medium"}.get(perfil, "veryfast")
        return ["-c:v", "libx264", "-preset", preset, "-crf", "17" if qual else "20"]
    taxa = "16M" if qual else "10M"
    if enc == "h264_amf":
        return ["-c:v", "h264_amf", "-quality", {"rapido": "speed", "qualidade": "quality"}.get(perfil, "balanced"),
                "-rc", "cbr", "-b:v", taxa]
    return ["-c:v", enc, "-b:v", taxa]


def montar(entrada, inicio, fim, saida, op, tmp, previa=False, enc="libx264"):
    perfil = op.get("perfil", "equilibrado")
    W, H = tamanho_previa(perfil) if previa else (1080, 1920)   # prévia em tamanho menor = bem mais leve
    """Monta o comando ffmpeg. op: layout, zoom, etiqueta, barra, palavras, fonte_baixo, canto, canto_tam."""
    dur = fim - inicio
    z = min(1.5, max(0.1, op.get("zoom", 1.0)))       # zoom do vídeo: 10% a 150%
    zc = min(1.5, max(0.1, op.get("zoom_cam", 1.0)))  # zoom da câmera/personagem: 10% a 150%
    lay = op.get("layout", "blur")
    cmd = [FF, "-y", "-v", "error", *threads_ffmpeg(previa, perfil), "-ss", f"{inicio:.3f}", "-i", entrada]
    n = 1
    fc = []
    y_leg = 1380
    if lay == "cheia":
        hh = max(2, int(H * z) // 2 * 2)
        fc.append(f"[0:v]split=2[a][b];"
                  f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=25:2,eq=brightness=-0.10[bg];"
                  f"[b]scale=-2:{hh},crop='min(iw,{W})':'min(ih,{H})'[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]")
        y_leg = 1350
    elif lay == "dividida":
        pp = pasta_personagem()
        fonte = op.get("fonte_baixo", "camera")
        usa_personagem = fonte == "personagem" and pp
        cam = op.get("cam_box") if fonte == "camera" else None
        if fonte == "camera" and not cam:
            fonte = "canto"
        HB = H // 2                       # altura da parte de baixo
        if fonte == "camera" and not usa_personagem:
            # a parte de baixo fica do formato da própria webcam: ela aparece inteira, na largura toda
            sw, sh = op.get("src_wh") or (1920, 1080)
            prop = max(0.3, (cam[2] * sw) / max(1e-6, cam[3] * sh))
            HB = int(min(H * 0.55, max(H * 0.28, W / prop))) // 2 * 2
        HT = H - HB                       # altura da parte de cima (o vídeo)
        ww = max(2, int(W * z) // 2 * 2)
        # em cima: o vídeo inteiro (com fundo desfocado preenchendo o resto)
        sp = "split=3[t0][t1][g1]"
        fc.append(f"[0:v]{sp};"
                  f"[t0]scale={W}:{HT}:force_original_aspect_ratio=increase,crop={W}:{HT},boxblur=20:2,eq=brightness=-0.12[tb];"
                  f"[t1]scale={ww}:-2,crop='min(iw,{W})':'min(ih,{HT})'[tf];[tb][tf]overlay=(W-w)/2:(H-h)/2[topo]")

        def caber(rotulo_in, rotulo_out):
            if zc >= 0.999:
                # 100% ou mais: a região preenche a parte de baixo inteira (sem borda desfocada)
                return (f"[{rotulo_in}]scale={max(2, int(W * zc))}:{max(2, int(HB * zc))}:force_original_aspect_ratio=increase,"
                        f"crop={W}:{HB}[{rotulo_out}]")
            # menos de 100%: mostra menor, com o fundo desfocado atrás
            return (f"[{rotulo_in}]split=2[{rotulo_out}a][{rotulo_out}b];"
                    f"[{rotulo_out}a]scale={W}:{HB}:force_original_aspect_ratio=increase,crop={W}:{HB},boxblur=20:2,eq=brightness=-0.12[{rotulo_out}c];"
                    f"[{rotulo_out}b]scale={max(2, int(W * zc))}:{max(2, int(HB * zc))}:force_original_aspect_ratio=decrease[{rotulo_out}d];"
                    f"[{rotulo_out}c][{rotulo_out}d]overlay=(W-w)/2:(H-h)/2[{rotulo_out}]")
        if usa_personagem:
            # imagens do mesmo tamanho (a de boca fechada manda) numa sequência com os tempos de cada uma
            base = Image.open(os.path.join(pp, "fechada.png")).convert("RGBA")
            for k in ("fechada", "aberta", "piscando"):
                im = Image.open(os.path.join(pp, f"{k}.png")).convert("RGBA")
                if im.size != base.size:
                    im = im.resize(base.size, Image.LANCZOS)
                im.save(os.path.join(tmp, f"p_{k}.png"))
            boca = intervalos_boca(entrada, inicio, dur)
            piscas = [(t, t + 0.15) for t in np.arange(1.5, dur, 3.7)]
            piscas = [(a, b) for a, b in piscas if not any(x < b and a < y for x, y in boca)]
            passo = 0.04
            estados = []
            for i in range(int(np.ceil(dur / passo))):
                t = i * passo
                k = ("aberta" if any(x <= t < y for x, y in boca) else
                     "piscando" if any(x <= t < y for x, y in piscas) else "fechada")
                if estados and estados[-1][0] == k:
                    estados[-1][1] += passo
                else:
                    estados.append([k, passo])
            linhas = []
            for k, d in estados:
                linhas += [f"file 'p_{k}.png'", f"duration {d:.3f}"]
            linhas.append(f"file 'p_{estados[-1][0]}.png'")
            with open(os.path.join(tmp, "personagem.txt"), "w", encoding="utf-8") as f:
                f.write("\n".join(linhas) + "\n")
            cmd += ["-f", "concat", "-safe", "0", "-i", os.path.join(tmp, "personagem.txt")]
            i_p = n
            n += 1
            # fundo: o próprio vídeo desfocado; o personagem (com ou sem transparência) por cima, inteiro
            fc.append(f"[g1]scale={W}:{HB}:force_original_aspect_ratio=increase,crop={W}:{HB},boxblur=20:2,"
                      f"eq=brightness=-0.15[pbg]")
            fc.append(f"[{i_p}:v]fps=30,scale={max(2, int(W * zc))}:{max(2, int(HB * zc))}:force_original_aspect_ratio=decrease,"
                      f"crop='min(iw,{W})':'min(ih,{HB})',format=rgba[pimg];"
                      f"[pbg][pimg]overlay=(W-w)/2:H-h:eof_action=repeat[baixo]")
        elif fonte == "camera":
            fx, fy, fw, fh = cam
            fc.append(f"[g1]crop=w='iw*{fw:.4f}':h='ih*{fh:.4f}':x='iw*{fx:.4f}':y='ih*{fy:.4f}'[cam]")
            fc.append(caber("cam", "baixo"))
        else:
            cx, cy = CANTOS.get(op.get("canto", "Superior direito"), CANTOS["Superior direito"])
            s_ = op.get("canto_tam", 0.30)
            fc.append(f"[g1]crop=w='ih*{s_}*{W / HB:.4f}':h='ih*{s_}':x='{cx}':y='{cy}'[cam]")
            fc.append(caber("cam", "baixo"))
        fc.append(f"[topo][baixo]vstack,drawbox=x=0:y={HT - 5}:w={W}:h=10:color=0xFF3CC8@1:t=fill[v]")
        y_leg = int(HT * 1920 / H)   # coordenadas 1080x1920 da legenda (na linha que divide)
    else:
        ww = max(2, int(W * z) // 2 * 2)
        fc.append(f"[0:v]split=2[a][b];"
                  f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=25:2,eq=brightness=-0.10[bg];"
                  f"[b]scale={ww}:-2,crop='min(iw,{W})':'min(ih,{H})'[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]")
    ult = "v"
    if op.get("etiqueta"):
        png = os.path.join(tmp, "etq.png")
        etiqueta_png(op["etiqueta"], png)
        seg_t = float(op.get("etq_tempo", 2) or 0)      # 0 = o vídeo todo
        if 0 < seg_t < dur:
            # aparece no começo e some suave depois de alguns segundos
            cmd += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", png]
            fc.append(f"[{n}:v]scale={W}:{H},format=rgba,fade=t=out:st={max(0.0, seg_t - 0.35):.2f}:d=0.35:alpha=1[etq];"
                      f"[{ult}][etq]overlay=0:0:shortest=1[v_e]")
        else:
            cmd += ["-i", png]
            fc.append(f"[{n}:v]scale={W}:{H}[etq];[{ult}][etq]overlay=0:0[v_e]")
        n += 1
        ult = "v_e"
    if op.get("barra"):
        cmd += ["-f", "lavfi", "-i", f"color=c=0xFF3CC8:s={W}x14:r=30:d={dur:.3f}"]
        fc.append(f"[{ult}][{n}:v]overlay=x='-w+w*t/{dur:.3f}':y=0:eval=frame:shortest=1[v_b]")
        n += 1
        ult = "v_b"
    if op.get("marca") and op["marca"].get("arquivo") and os.path.exists(op["marca"]["arquivo"]):
        m = op["marca"]
        cmd += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", m["arquivo"]]
        mw = max(16, int(W * float(m.get("tam", 0.18))) // 2 * 2)
        mg = int(W * 0.035)
        px = {"esq": f"{mg}", "dir": f"W-w-{mg}"}
        py = {"cima": f"{mg + int(H * 0.02)}", "baixo": f"H-h-{int(H * 0.16)}"}
        canto = m.get("pos", "cima_dir").split("_")
        fc.append(f"[{n}:v]scale={mw}:-1,format=rgba,colorchannelmixer=aa={float(m.get('opac', 0.8)):.2f}[wm];"
                  f"[{ult}][wm]overlay={px.get(canto[1], px['dir'])}:{py.get(canto[0], py['cima'])}:shortest=1[v_m]")
        n += 1
        ult = "v_m"
    if op.get("palavras"):
        pos = op.get("leg_pos", "auto")
        y_final = {"alta": int(1920 * 0.27), "meio": int(1920 * 0.5), "baixa": int(1920 * 0.70)}.get(pos, y_leg)
        escrever_ass(op["palavras"], os.path.join(tmp, "leg.ass"), y_final,
                     TAM_LEGENDA.get(op.get("leg_tam", "M"), 92), op.get("leg_cor", "#FFD21E"),
                     op.get("leg_fonte", "Arial Black"), op.get("leg_estilo", "Gamer"))
        fc.append(f"[{ult}]ass=leg.ass[v_l]")
        ult = "v_l"
    if not previa and op.get("res") == 720:
        fc.append(f"[{ult}]scale=720:1280[v_r]")
        ult = "v_r"
    fps = "30" if previa else str(op.get("fps", 30))
    af = []
    if op.get("normalizar") and not previa:
        af.append("loudnorm=I=-14:TP=-1.5:LRA=11")
    vol = float(op.get("volume", 1.0))
    if abs(vol - 1.0) > 0.01:
        af.append(f"volume={vol:.2f}")
        if vol > 1.0:
            af.append("alimiter=limit=0.95")   # deixa mais alto sem estourar
    audio = ["-af", ",".join(af)] if af else []
    cmd += ["-t", f"{dur:.3f}", "-filter_complex", ";".join(fc), "-map", f"[{ult}]", "-map", "0:a?", *audio,
            *_args_video(enc, previa, perfil), "-pix_fmt", "yuv420p", "-r", fps,
            "-c:a", "aac", "-b:a", "160k", *([] if previa else ["-movflags", "+faststart"]), saida]
    return cmd


def cortar(entrada, inicio, fim, saida, op, parar=None, previa=False, progresso=None):
    """Gera o corte. progresso(fração 0..1) é chamado enquanto o ffmpeg trabalha."""
    global _ENC
    enc = "libx264" if previa else encoder()
    tmp = tempfile.mkdtemp(prefix="corte_")
    destino_tmp = saida + ".tmp.mp4"
    cmd = montar(entrada, inicio, fim, destino_tmp, op, tmp, previa, enc)
    cmd = cmd[:1] + ["-nostats", "-progress", "pipe:1"] + cmd[1:]
    dur = max(0.1, fim - inicio)
    p = subprocess.Popen(cmd, cwd=tmp, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         creationflags=prioridade(op.get("perfil", "equilibrado")),
                         text=True, errors="ignore")
    erros = []

    def ler_err():
        for linha in p.stderr:
            erros.append(linha)
    threading.Thread(target=ler_err, daemon=True).start()

    def ler_prog():
        for linha in p.stdout:
            if linha.startswith("out_time_us=") or linha.startswith("out_time_ms="):
                try:
                    t = int(linha.split("=")[1]) / 1e6
                except ValueError:
                    continue
                if progresso and t >= 0:
                    progresso(min(0.99, t / dur))
    threading.Thread(target=ler_prog, daemon=True).start()
    while True:
        try:
            p.wait(0.3)
            break
        except subprocess.TimeoutExpired:
            if parar and parar():
                p.kill()
                p.wait()
                break
    err = "".join(erros)
    if p.returncode != 0:
        if os.path.exists(destino_tmp):
            os.remove(destino_tmp)
        if parar and parar():
            return False
        if not previa and _ENC != "libx264":
            _ENC = "libx264"
            return cortar(entrada, inicio, fim, saida, op, parar, previa, progresso)
        raise RuntimeError(err.strip()[-700:] or "ffmpeg falhou")
    _trocar_nome(destino_tmp, saida)
    if progresso:
        progresso(1.0)
    return True


def _trocar_nome(origem, destino, espera=30):
    """Dá o nome final ao corte. Se o antivírus ou o OneDrive estiver segurando o arquivo novo
    (erro 'arquivo sendo usado por outro processo'), espera e tenta de novo; no fim, copia."""
    import shutil
    fim = time.time() + espera
    pausa = 0.3
    while True:
        try:
            os.replace(origem, destino)
            return
        except PermissionError:
            if time.time() > fim:
                break
            time.sleep(pausa)
            pausa = min(2.0, pausa * 1.5)
    shutil.copyfile(origem, destino)      # último recurso: copia com o nome certo
    try:
        os.remove(origem)
    except OSError:
        pass


def amostra_legenda(estilo, saida, fonte=None, cor=None, tam=None, texto="Esse corte ficou insano"):
    """Imagem de exemplo de um estilo de legenda, desenhada pelo mesmo motor dos cortes (libass)."""
    e = ESTILOS_LEGENDA.get(estilo, ESTILOS_LEGENDA["Gamer"])
    pal = [(i * 0.5, i * 0.5 + 0.45, p) for i, p in enumerate(texto.split()[:e["grupo"]])]
    tmp = tempfile.mkdtemp(prefix="amostra_")
    # o 2º evento (palavra 2 destacada) no meio do tempo
    escrever_ass(pal, os.path.join(tmp, "a.ass"), 960, TAM_LEGENDA.get(tam or e["tam"], 92), cor or e["cor"],
                 fonte or e["fonte"], estilo)
    t = 0.5 + 0.2 if len(pal) > 1 else 0.2
    r = _run([FF, "-y", "-v", "error", "-f", "lavfi", "-i", "color=c=0x241a44:s=1080x1920:d=2",
              "-vf", "ass=a.ass,crop=1080:420:0:750,scale=360:-2", "-ss", f"{t}", "-frames:v", "1", saida],
             cwd=tmp, capture_output=True)
    return r.returncode == 0


def quadro(entrada, t, saida, largura=160):
    """Um quadro do vídeo original (rápido: pula direto pro tempo)."""
    r = _run([FF, "-y", "-v", "error", "-ss", f"{max(0, t):.2f}", "-i", entrada, "-frames:v", "1",
              "-vf", f"scale={largura}:-2", saida], capture_output=True)
    return r.returncode == 0 and os.path.exists(saida)


def miniatura(entrada, t, op, saida):
    """Quadro de prévia do formato escolhido."""
    tmp = tempfile.mkdtemp(prefix="prev_")
    o = dict(op)
    o.pop("palavras", None)
    cmd = montar(entrada, t, t + 0.5, os.path.join(tmp, "p.mp4"), o, tmp, previa=True)
    # troca a saída de vídeo por um único quadro png
    fc = cmd[cmd.index("-filter_complex") + 1]
    mapa = cmd[cmd.index("-map") + 1]
    base = cmd[: cmd.index("-filter_complex")]
    r = _run(base + ["-filter_complex", fc, "-map", mapa, "-frames:v", "1", saida], cwd=tmp, capture_output=True)
    return r.returncode == 0


# ---------------------------------------------------------------- baixar do YouTube
def _pasta_ffmpeg():
    """yt-dlp precisa de um arquivo chamado ffmpeg(.exe); copia o do imageio uma vez."""
    import shutil
    base = os.path.join(os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "CortadorPlay", "bin")
    os.makedirs(base, exist_ok=True)
    nome = "ffmpeg.exe" if sys.platform == "win32" else "ffmpeg"
    dest = os.path.join(base, nome)
    if not os.path.exists(dest) and os.path.exists(FF):
        shutil.copy2(FF, dest)
    return base if os.path.exists(dest) else None


def baixar(url, pasta, progresso=None, parar=None):
    """Baixa um vídeo (ou live já encerrada) do YouTube em até 1080p. Retorna o caminho do .mp4."""
    import yt_dlp
    os.makedirs(pasta, exist_ok=True)

    inicio_t = time.time()
    arquivos = {}            # o YouTube manda vídeo e áudio separados: soma os dois

    def tempo(seg):
        seg = int(max(0, seg))
        return f"{seg // 60}min {seg % 60:02d}s" if seg >= 60 else f"{seg}s"

    def gancho(d):
        if parar and parar():
            raise yt_dlp.utils.DownloadCancelled("cancelado")
        if not progresso:
            return
        nome = d.get("filename") or d.get("tmpfilename") or "?"
        if d.get("status") == "downloading":
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            arquivos[nome] = (d.get("downloaded_bytes", 0), tot)
        elif d.get("status") == "finished":
            feito, tot = arquivos.get(nome, (0, 0))
            arquivos[nome] = (max(feito, tot), max(feito, tot))
        feito = sum(v[0] for v in arquivos.values())
        total = sum(v[1] for v in arquivos.values())
        # o áudio só aparece depois do vídeo: conta ~8% a mais enquanto ele não começou
        if len(arquivos) == 1 and total:
            total = int(total * 1.08)
        p = min(0.99, feito / total) if total else 0
        passado = time.time() - inicio_t
        falta = passado * (1 - p) / p if p > 0.02 else None
        vel = feito / passado / 1048576 if passado > 0 else 0
        txt = (f"Baixando do YouTube... {int(p * 100)}%   •   {feito / 1048576:.0f} de {total / 1048576:.0f} MB"
               f"   •   {vel:.1f} MB/s   •   já foi {tempo(passado)}")
        txt += f"   •   falta ~{tempo(falta)}" if falta is not None else "   •   calculando o tempo..."
        progresso(p, txt)

    def gancho_pos(d):
        if progresso and d.get("status") == "started":
            progresso(0.99, f"Juntando vídeo e áudio...   •   já foi {tempo(time.time() - inicio_t)}")

    opts = {
        # H.264 (avc1) primeiro: AV1/VP9 são muito pesados pra decodificar em PCs mais antigos
        "format": ("bv*[vcodec^=avc1][height<=1080]+ba[ext=m4a]/bv*[vcodec^=avc1][height<=1080]+ba/"
                   "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b"),
        "merge_output_format": "mp4",
        "outtmpl": os.path.join(pasta, "%(title).80s [%(id)s].%(ext)s"),
        "windowsfilenames": True,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "progress_hooks": [gancho],
        "postprocessor_hooks": [gancho_pos],
    }
    ff = _pasta_ffmpeg()
    if ff:
        opts["ffmpeg_location"] = ff
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if info.get("is_live"):
            raise RuntimeError("Essa live ainda está AO VIVO. Espere ela terminar pra baixar.")
        # já baixado antes? reaproveita — a não ser que esteja num formato pesado (AV1/VP9)
        base = os.path.splitext(ydl.prepare_filename(info))[0]
        for ext in (".mp4", ".mkv", ".webm"):
            antigo = base + ext
            if os.path.exists(antigo):
                if codec_video(antigo) in ("av1", "vp9"):
                    if progresso:
                        progresso(0, "Esse vídeo já estava baixado em formato pesado (AV1). Baixando de novo em H.264...")
                    try:
                        os.remove(antigo)
                    except OSError:
                        pass
                else:
                    if progresso:
                        progresso(1.0, "Esse vídeo já estava baixado — usando o arquivo que já existe.")
                    return antigo
        info = ydl.extract_info(url, download=True)
        caminho = ydl.prepare_filename(info)
    base = os.path.splitext(caminho)[0]
    for ext in (".mp4", ".mkv", ".webm"):
        if os.path.exists(base + ext):
            return base + ext
    return caminho


# ---------------------------------------------------------------- achar a webcam no vídeo
def _quadro_cinza(path, t, largura=640):
    import cv2
    r = _run([FF, "-v", "error", "-ss", f"{t:.2f}", "-i", path, "-frames:v", "1", "-vf", f"scale={largura}:-2",
              "-f", "image2pipe", "-vcodec", "png", "-"], capture_output=True)
    if not r.stdout:
        return None
    im = cv2.imdecode(np.frombuffer(r.stdout, np.uint8), cv2.IMREAD_GRAYSCALE)
    return im


def _caixa_moldura(E, quadros):
    """Plano B (sem rosto): acha um retângulo de bordas paradas (moldura da webcam) com movimento dentro."""
    import cv2
    H0, W0 = E.shape
    m = (E > 0.55).astype(np.uint8) * 255
    m = cv2.dilate(m, np.ones((3, 3), np.uint8), iterations=1)
    cont, _ = cv2.findContours(m, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    mov = np.std(np.array(quadros, dtype=np.float32), axis=0)   # onde a imagem muda (pessoa se mexendo)
    melhor, nota_m = None, 0
    for c in cont:
        x, y, w, h = cv2.boundingRect(c)
        area = w * h / (W0 * H0)
        if not (0.015 < area < 0.45) or not (0.45 < w / max(1, h) < 2.6):
            continue
        perim = 2 * (w + h)
        if cv2.arcLength(c, True) < perim * 0.6:      # precisa parecer um retângulo de verdade
            continue
        dentro = mov[y + 2:y + h - 2, x + 2:x + w - 2]
        if dentro.size == 0 or dentro.mean() < 6:
            continue
        canto = 1 + (min(x, W0 - x - w) < W0 * 0.12) + (min(y, H0 - y - h) < H0 * 0.12)
        nota = area * canto * min(3, dentro.mean() / 10)
        if nota > nota_m:
            melhor, nota_m = (x, y, x + w, y + h), nota
    return melhor


def _caixa_parada(quadros, faces=()):
    """Acha a webcam pelo jeito que ela se comporta: um retângulo com o fundo (quarto) parado,
    enquanto o jogo/vídeo em volta muda o tempo todo. Funciona sem moldura e com a pessoa de lado."""
    import cv2
    A = np.array(quadros, dtype=np.float32)
    H0, W0 = A.shape[1:]
    k = 4                                            # trabalha em tamanho menor (mais rápido)
    w, h = W0 // k, H0 // k
    S = cv2.resize(A.std(0), (w, h), interpolation=cv2.INTER_AREA)       # quanto cada ponto muda
    M = cv2.resize(A.mean(0), (w, h), interpolation=cv2.INTER_AREA)
    tex = np.sqrt(np.clip(cv2.blur(M * M, (5, 5)) - cv2.blur(M, (5, 5)) ** 2, 0, None))   # tem desenho (não é tarja preta)
    lim = min(14.0, max(4.0, 0.45 * float(np.median(S))))
    parado = ((S < lim) & (tex > 3)).astype(np.uint8)
    if parado.mean() > 0.85:                         # vídeo quase todo parado: este método não serve
        return None
    tam = max(5, int(min(w, h) * 0.09)) | 1
    fechado = cv2.morphologyEx(parado, cv2.MORPH_CLOSE, np.ones((tam, tam), np.uint8))   # junta a pessoa (que se mexe)
    fechado = cv2.morphologyEx(fechado, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    n, rot, est, _ = cv2.connectedComponentsWithStats(fechado, 8)
    melhor, nota_m = None, 0
    for i in range(1, n):
        x, y, bw, bh, area = est[i]
        a_rel = bw * bh / (w * h)
        if not (0.015 < a_rel < 0.40) or not (0.5 < bw / max(1, bh) < 3.2):
            continue
        cheio = area / max(1, bw * bh)               # parece um retângulo?
        if cheio < 0.62:
            continue
        canto = 1 + (min(x, w - x - bw) <= w * 0.06) + (min(y, h - y - bh) <= h * 0.06)
        rosto = any(x * k <= fx <= (x + bw) * k and y * k <= fy <= (y + bh) * k for fx, fy in faces)
        if not rosto and a_rel < 0.05:              # quadradinho parado sem rosto (ex.: minimapa do jogo)
            continue
        nota = cheio ** 2 * np.sqrt(a_rel) * canto * (3 if rosto else 1)
        if nota > nota_m:
            melhor, nota_m = (x, y, bw, bh, i), nota
    if not melhor:
        return None
    x, y, bw, bh, i = melhor
    # borda certinha: usa só os pontos parados de verdade dentro da região encontrada
    dentro = (rot == i) & (parado > 0)
    linhas, colunas = np.where(dentro.any(1))[0], np.where(dentro.any(0))[0]
    if len(linhas) and len(colunas):
        # ignora fiapos: cada lado precisa ter pontos parados numa boa parte da linha/coluna
        frac_l = dentro.sum(1) / max(1, bw)
        frac_c = dentro.sum(0) / max(1, bh)
        ys = [r for r in range(y, y + bh) if frac_l[r] > 0.25] or list(linhas)
        xs = [c for c in range(x, x + bw) if frac_c[c] > 0.25] or list(colunas)
        x0, x1, y0, y1 = min(xs), max(xs) + 1, min(ys), max(ys) + 1
    else:
        x0, y0, x1, y1 = x, y, x + bw, y + bh
    # encostou quase na beirada do vídeo: vai até a beirada
    x0 = 0 if x0 <= 2 else x0
    y0 = 0 if y0 <= 2 else y0
    x1 = w if x1 >= w - 2 else x1
    y1 = h if y1 >= h - 2 else y1
    return (x0 * k, y0 * k, x1 * k, y1 * k)


def detectar_camera(path, total, pular_ini=0, pular_fim=0, n=24, progresso=None):
    """Acha onde fica a webcam (pequena ou grande) e devolve a caixa (x, y, w, h) em frações do quadro,
    já centralizada no rosto. Plano B: moldura retangular parada com movimento dentro."""
    import cv2
    pasta = cv2.data.haarcascades
    cascs = [cv2.CascadeClassifier(os.path.join(pasta, nome)) for nome in
             ("haarcascade_frontalface_default.xml", "haarcascade_frontalface_alt2.xml", "haarcascade_profileface.xml")]
    a, b = pular_ini + 1, max(pular_ini + 2, total - pular_fim - 1)
    quadros, faces = [], []
    for k, t in enumerate(np.linspace(a, b, n)):
        g = _quadro_cinza(path, t, 960)      # resolução maior = acha câmeras pequenas
        if g is None:
            continue
        quadros.append(g)
        vistos = []
        eq = cv2.equalizeHist(g)
        # combinações que mais acham rosto (rápido); o de perfil só entra se nada foi achado ainda
        pares = [(g, cascs[0], False), (eq, cascs[0], False), (eq, cascs[1], False)]
        if not faces:   # rosto de lado: olhando pra esquerda e (espelhado) pra direita
            pares += [(eq, cascs[2], False), (cv2.flip(eq, 1), cascs[2], True)]
        for img, casc, esp in pares:
            if not casc.empty():
                for (x, y, w, h) in casc.detectMultiScale(img, 1.1, 4, minSize=(14, 14)):
                    if esp:
                        x = img.shape[1] - x - w
                    c = (x + w / 2, y + h / 2)
                    if all(abs(c[0] - v[0]) > w * 0.5 or abs(c[1] - v[1]) > w * 0.5 for v in vistos):
                        vistos.append(c)
                        faces.append((len(quadros) - 1, c[0], c[1], w))
        if progresso:
            progresso((k + 1) / n)
    if not quadros:
        return None
    H0, W0 = quadros[0].shape
    E = np.mean([cv2.Canny(q, 60, 160) / 255.0 for q in quadros], 0)   # bordas paradas = moldura
    E = cv2.dilate(E.astype(np.float32), np.ones((3, 3), np.uint8))     # junta bordas que caem entre 2 pixels

    def frac(x0, y0, x1, y1):
        x0, y0, x1, y1 = max(0, x0), max(0, y0), min(W0, x1), min(H0, y1)
        return (x0 / W0, y0 / H0, (x1 - x0) / W0, (y1 - y0) / H0)

    # agrupa rostos pela posição; a webcam é o rosto que aparece no mesmo lugar em vários quadros
    grupos = []
    for f, cx, cy, w in faces:
        for gr in grupos:
            if abs(gr["cx"] - cx) < 0.6 * gr["w"] and abs(gr["cy"] - cy) < 0.6 * gr["w"]:
                gr["pts"].append((f, cx, cy, w))
                pts = np.array(gr["pts"])[:, 1:]
                gr["cx"], gr["cy"], gr["w"] = np.median(pts, 0)
                break
        else:
            grupos.append({"cx": cx, "cy": cy, "w": w, "pts": [(f, cx, cy, w)]})

    def caixa(cx, cy, fw):
        def borda(passos, linha):
            for p in passos:
                if linha(p) > 0.34:
                    return p
            return None
        y1, y2 = int(max(0, cy - fw)), int(min(H0, cy + fw))
        x1, x2 = int(max(0, cx - fw)), int(min(W0, cx + fw))
        col = lambda x: E[y1:y2, x].mean() if 0 <= x < W0 and y2 > y1 else 0
        lin = lambda y: E[y, x1:x2].mean() if 0 <= y < H0 and x2 > x1 else 0
        lim = fw * 3.5                          # não procura moldura longe demais do rosto
        # começa a procurar logo na beirada do rosto (rosto grande pode ficar bem perto da moldura)
        lados = [borda(range(int(cx - fw * 0.52), max(-1, int(cx - lim)), -1), col),
                 borda(range(int(cx + fw * 0.52), min(W0, int(cx + lim))), col),
                 borda(range(int(cy - fw * 0.52), max(-1, int(cy - lim)), -1), lin),
                 borda(range(int(cy + fw * 0.6), min(H0, int(cy + lim))), lin)]
        # webcam encostada na beirada do vídeo: a própria beirada é a moldura
        if lados[0] is None and cx - lim <= 0:
            lados[0] = 0
        if lados[1] is None and cx + lim >= W0:
            lados[1] = W0
        if lados[2] is None and cy - lim <= 0:
            lados[2] = 0
        if lados[3] is None and cy + lim >= H0:
            lados[3] = H0
        achou = sum(v is not None for v in lados)
        esq, dir_, cima, baixo = lados
        # lado sem moldura: espelha o lado oposto (se achou) ou estima pelo tamanho do rosto
        if esq is None:
            esq = cx - (dir_ - cx) if dir_ is not None else cx - fw * 1.6
        if dir_ is None:
            dir_ = cx + (cx - esq)
        if cima is None:
            cima = cy - (baixo - cy) * 0.8 if baixo is not None else cy - fw * 1.2
        if baixo is None:
            baixo = cy + (cy - cima) * 1.25
        return [esq, cima, dir_, baixo], achou

    melhor, melhor_nota = None, -1
    for gr in grupos:
        nq = len({p[0] for p in gr["pts"]})
        if nq < max(2, int(0.12 * len(quadros))):
            continue
        box, achou = caixa(gr["cx"], gr["cy"], gr["w"])
        nota = nq + 4 * achou
        if nota > melhor_nota:
            melhor, melhor_nota = (box, gr), nota
    if melhor:
        (esq, cima, dir_, baixo), gr = melhor
        cx, cy, fw = gr["cx"], gr["cy"], gr["w"]
        _, achou = caixa(cx, cy, fw)
        larg, alt = dir_ - esq, baixo - cima
        if achou == 4 and larg > fw * 1.3 and alt > fw * 1.2:
            # achou a moldura inteira: recorta exatamente a webcam, no formato dela (tira a linha da borda)
            m = max(2, int(min(larg, alt) * 0.015))
            return frac(esq + m, cima + m, dir_ - m, baixo - m)
    # sem moldura clara: procura o retângulo de fundo parado (com preferência pro que tem rosto)
    r = _caixa_parada(quadros, [(f[1], f[2]) for f in faces])
    if r:
        return frac(*r)
    if melhor:
        (esq, cima, dir_, baixo), gr = melhor
        cx, cy, fw = gr["cx"], gr["cy"], gr["w"]
        # centraliza no rosto: mesma distância pros dois lados, sem sair da moldura nem do quadro
        meia = min(cx - esq, dir_ - cx, cx, W0 - cx)
        meia = max(meia, min(fw * 0.8, cx, W0 - cx))
        esq, dir_ = cx - meia, cx + meia
        # na vertical: rosto um pouco acima do meio, sem sair da moldura nem do quadro
        acima = min(cy - cima, cy, (baixo - cy) / 1.25 if baixo > cy else cy - cima)
        abaixo = min(baixo - cy, H0 - cy, acima * 1.25)
        acima = min(acima, abaixo / 1.25) if abaixo > 0 else acima
        acima, abaixo = max(acima, min(fw * 0.7, cy)), max(abaixo, min(fw * 0.9, H0 - cy))
        return frac(esq, cy - acima, dir_, cy + abaixo)
    # plano B: moldura retangular com alguém se mexendo dentro
    r = _caixa_moldura(E, quadros)
    if r:
        return frac(*r)
    return None


# ---------------------------------------------------------------- atualização
VERSAO = "1.25"
BETA = True
REPO = "Jhonatan-slv/cortador_play"


SITE = "https://cortadorplay.github.io"


def checar_atualizacao():
    """Retorna {versao, novidades, url_instalador, tamanho} se tiver versão mais nova; senão None."""
    import json
    import urllib.request
    req = urllib.request.Request(f"https://api.github.com/repos/{REPO}/releases/latest",
                                 headers={"User-Agent": "CortadorPlay", "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=6) as r:
        d = json.load(r)
    tag = d.get("tag_name", "").lstrip("vV")
    num = lambda v: tuple(int(x) for x in re.findall(r"\d+", v)[:3])
    if not tag or num(tag) <= num(VERSAO):
        return None
    corpo = d.get("body") or ""
    novidades = []
    if "## Novidades" in corpo:
        for linha in corpo.split("## Novidades", 1)[1].splitlines()[1:]:
            if linha.startswith("##"):
                break
            linha = linha.strip().lstrip("-*• ").strip()
            if linha:
                novidades.append(linha.replace("**", ""))
    asset = next((x for x in d.get("assets", []) if x.get("name", "").lower().endswith(".exe")), None)
    return {"versao": tag, "novidades": novidades[:6],
            "url": asset["browser_download_url"] if asset else None,
            "tamanho": asset.get("size", 0) if asset else 0}


def baixar_instalador(url, progresso=None, parar=None):
    """Baixa o instalador novo pra pasta temporária e devolve o caminho."""
    import urllib.request
    destino = os.path.join(tempfile.gettempdir(), "Instalar_CortadorPlay_nova.exe")
    req = urllib.request.Request(url, headers={"User-Agent": "CortadorPlay"})
    with urllib.request.urlopen(req, timeout=30) as r, open(destino + ".part", "wb") as f:
        total = int(r.headers.get("Content-Length") or 0)
        feito = 0
        while True:
            if parar and parar():
                raise RuntimeError("cancelado")
            bloco = r.read(256 * 1024)
            if not bloco:
                break
            f.write(bloco)
            feito += len(bloco)
            if progresso and total:
                progresso(feito / total, feito, total)
    os.replace(destino + ".part", destino)
    return destino


def limpar_temporarios(manter=()):
    """Apaga prévias e arquivos temporários antigos do Cortador. Retorna MB liberados."""
    import glob
    import shutil
    base = tempfile.gettempdir()
    total = 0
    for padrao in ("corte_*", "prev_*", "cortador_*", "Instalar_CortadorPlay_nova.exe*"):
        for p in glob.glob(os.path.join(base, padrao)):
            if any(os.path.abspath(p) == os.path.abspath(m) for m in manter):
                continue
            try:
                if os.path.isdir(p):
                    for r, _, fs in os.walk(p):
                        total += sum(os.path.getsize(os.path.join(r, f)) for f in fs)
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    total += os.path.getsize(p)
                    os.remove(p)
            except Exception:
                pass
    return total / 1048576


def codec_video(path):
    r = _run([FF, "-hide_banner", "-i", path], capture_output=True, text=True, errors="ignore")
    m = re.search(r"Video:\s*([a-z0-9]+)", r.stderr)
    return m.group(1) if m else ""
