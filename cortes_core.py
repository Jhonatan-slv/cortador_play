"""Núcleo do Cortador Play: análise de áudio, legendas e geração dos cortes verticais com ffmpeg."""
import os
import re
import subprocess
import sys
import tempfile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
NO_WINDOW = 0x08000000 if sys.platform == "win32" else 0

# pastas: recursos dentro do .exe (_MEIPASS) e pasta "de verdade" (ao lado do .exe ou do script)
RES = getattr(sys, "_MEIPASS", os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) else os.path.dirname(os.path.abspath(__file__))


def pasta_personagem():
    for p in (os.path.join(BASE, "personagem"), os.path.join(RES, "personagem")):
        if os.path.isdir(p):
            return p
    return None


def ffmpeg_exe():
    try:
        import imageio_ffmpeg
        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:
        return "ffmpeg"


FF = ffmpeg_exe()


def _run(cmd, **kw):
    return subprocess.run(cmd, creationflags=NO_WINDOW, **kw)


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


def escrever_ass(palavras, path, y):
    cab = ("[Script Info]\nScriptType: v4.00+\nPlayResX: 1080\nPlayResY: 1920\nWrapStyle: 0\n\n"
           "[V4+ Styles]\nFormat: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, "
           "Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, "
           "MarginL, MarginR, MarginV, Encoding\n"
           "Style: L,Arial Black,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H64000000,-1,0,0,0,100,100,0,0,1,7,3,5,60,60,0,1\n\n"
           "[Events]\nFormat: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text\n")
    grupos, g = [], []
    for w in palavras:
        if g and (len(g) >= 3 or w[0] - g[0][0] > 1.4 or w[0] - g[-1][1] > 0.6):
            grupos.append(g)
            g = []
        g.append(w)
    if g:
        grupos.append(g)
    linhas = []
    for g in grupos:
        for k, (a, b, _) in enumerate(g):
            fim = g[k + 1][0] if k + 1 < len(g) else b + 0.25
            txt = " ".join((r"{\c&H1ED2FF&}" + p.upper() + r"{\c&HFFFFFF&}") if j == k else p.upper()
                           for j, (_, _, p) in enumerate(g))
            linhas.append(f"Dialogue: 0,{_ass_tempo(a)},{_ass_tempo(fim)},L,,0,0,0,,{{\\pos(540,{y})}}{txt}")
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
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    f = _fonte(64)
    bb = d.textbbox((0, 0), texto, font=f)
    pw, ph = bb[2] - bb[0] + 90, bb[3] - bb[1] + 50
    x0 = (W - pw) // 2
    d.rounded_rectangle([x0, y0, x0 + pw, y0 + ph], 36, fill=(14, 8, 28, 225), outline=(255, 60, 200, 255), width=6)
    d.text((W / 2, y0 + ph / 2), texto, font=f, fill=(255, 255, 255, 255), anchor="mm")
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


def _args_video(enc, previa=False):
    if previa:
        return ["-c:v", "libx264", "-preset", "ultrafast", "-crf", "30"]
    if enc == "libx264":
        return ["-c:v", "libx264", "-preset", "veryfast", "-crf", "20"]
    if enc == "h264_amf":
        return ["-c:v", "h264_amf", "-quality", "balanced", "-rc", "cbr", "-b:v", "10M"]
    return ["-c:v", enc, "-b:v", "10M"]


def montar(entrada, inicio, fim, saida, op, tmp, previa=False, enc="libx264"):
    """Monta o comando ffmpeg. op: layout, zoom, etiqueta, barra, palavras, fonte_baixo, canto, canto_tam."""
    dur = fim - inicio
    z = max(1.0, op.get("zoom", 1.0))
    lay = op.get("layout", "blur")
    cmd = [FF, "-y", "-v", "error", "-ss", f"{inicio:.3f}", "-i", entrada]
    n = 1
    fc = []
    y_leg = 1380
    if lay == "cheia":
        hh = int(H * z) // 2 * 2
        fc.append(f"[0:v]scale=-2:{hh},crop={W}:{H}[v]")
        y_leg = 1350
    elif lay == "dividida":
        HT = H // 2
        hh = int(HT * z) // 2 * 2
        pp = pasta_personagem()
        usa_personagem = op.get("fonte_baixo") == "personagem" and pp
        if usa_personagem:
            fc.append(f"[0:v]scale=-2:{hh},crop={W}:{HT}[topo]")
        else:
            fc.append(f"[0:v]split=2[g0][g1];[g0]scale=-2:{hh},crop={W}:{HT}[topo]")
        if usa_personagem:
            arq = {k: os.path.join(pp, f"{k}.png") for k in ("fechada", "aberta", "piscando")}
            for k in ("fechada", "aberta", "piscando"):
                cmd += ["-loop", "1", "-framerate", "30", "-t", f"{dur:.3f}", "-i", arq[k]]
            i_f, i_a, i_p = n, n + 1, n + 2
            n += 3
            boca = intervalos_boca(entrada, inicio, dur)
            piscas = [(t, t + 0.15) for t in np.arange(1.5, dur, 3.7)]
            piscas = [(a, b) for a, b in piscas if not any(x < b and a < y for x, y in boca)]
            prep = f"scale={W}:-2,crop={W}:{HT}"
            fc.append(f"[{i_f}:v]{prep}[pf];[{i_a}:v]{prep}[pa];[{i_p}:v]{prep}[pp]")
            fc.append(f"[pf][pa]overlay=0:0:enable='{_enable(boca)}'[pb];[pb][pp]overlay=0:0:enable='{_enable(piscas)}'[baixo]")
        else:
            cx, cy = CANTOS.get(op.get("canto", "Superior direito"), CANTOS["Superior direito"])
            s = op.get("canto_tam", 0.30)
            fc.append(f"[g1]crop=w='ih*{s}*{W / HT:.4f}':h='ih*{s}':x='{cx}':y='{cy}',"
                      f"scale={W}:{HT}:force_original_aspect_ratio=increase,crop={W}:{HT}[baixo]")
        fc.append(f"[topo][baixo]vstack,drawbox=x=0:y={HT - 5}:w={W}:h=10:color=0xFF3CC8@1:t=fill[v]")
        y_leg = HT
    else:
        ww = int(W * z) // 2 * 2
        fc.append(f"[0:v]split=2[a][b];"
                  f"[a]scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},boxblur=25:2,eq=brightness=-0.10[bg];"
                  f"[b]scale={ww}:-2,crop={W}:ih[fg];[bg][fg]overlay=(W-w)/2:(H-h)/2[v]")
    ult = "v"
    if op.get("etiqueta"):
        png = os.path.join(tmp, "etq.png")
        etiqueta_png(op["etiqueta"], png)
        cmd += ["-i", png]
        fc.append(f"[{ult}][{n}:v]overlay=0:0[v_e]")
        n += 1
        ult = "v_e"
    if op.get("barra"):
        cmd += ["-f", "lavfi", "-i", f"color=c=0xFF3CC8:s={W}x14:r=30:d={dur:.3f}"]
        fc.append(f"[{ult}][{n}:v]overlay=x='-w+w*t/{dur:.3f}':y=0:eval=frame:shortest=1[v_b]")
        n += 1
        ult = "v_b"
    if op.get("palavras") and not previa:
        escrever_ass(op["palavras"], os.path.join(tmp, "leg.ass"), y_leg)
        fc.append(f"[{ult}]ass=leg.ass[v_l]")
        ult = "v_l"
    if previa:
        fc.append(f"[{ult}]scale=540:-2[v_p]")
        ult = "v_p"
    cmd += ["-t", f"{dur:.3f}", "-filter_complex", ";".join(fc), "-map", f"[{ult}]", "-map", "0:a?",
            *_args_video(enc, previa), "-pix_fmt", "yuv420p", "-r", "30",
            "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", saida]
    return cmd


def cortar(entrada, inicio, fim, saida, op, parar=None, previa=False):
    global _ENC
    enc = "libx264" if previa else encoder()
    tmp = tempfile.mkdtemp(prefix="corte_")
    destino_tmp = saida + ".tmp.mp4"
    cmd = montar(entrada, inicio, fim, destino_tmp, op, tmp, previa, enc)
    p = subprocess.Popen(cmd, cwd=tmp, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, creationflags=NO_WINDOW)
    while True:
        try:
            p.wait(0.3)
            break
        except subprocess.TimeoutExpired:
            if parar and parar():
                p.kill()
                p.wait()
                break
    err = p.stderr.read().decode("utf-8", "ignore") if p.stderr else ""
    if p.returncode != 0:
        if os.path.exists(destino_tmp):
            os.remove(destino_tmp)
        if parar and parar():
            return False
        if not previa and _ENC != "libx264":
            _ENC = "libx264"
            return cortar(entrada, inicio, fim, saida, op, parar)
        raise RuntimeError(err.strip()[-700:] or "ffmpeg falhou")
    os.replace(destino_tmp, saida)
    return True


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

    def gancho(d):
        if parar and parar():
            raise yt_dlp.utils.DownloadCancelled("cancelado")
        if progresso and d.get("status") == "downloading":
            tot = d.get("total_bytes") or d.get("total_bytes_estimate") or 0
            p = d.get("downloaded_bytes", 0) / tot if tot else 0
            progresso(p, d.get("_speed_str", "").strip(), d.get("_eta_str", "").strip())

    opts = {
        "format": "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b",
        "merge_output_format": "mp4",
        "outtmpl": os.path.join(pasta, "%(title).80s [%(id)s].%(ext)s"),
        "windowsfilenames": True,
        "noplaylist": True,
        "quiet": True,
        "no_warnings": True,
        "noprogress": True,
        "progress_hooks": [gancho],
    }
    ff = _pasta_ffmpeg()
    if ff:
        opts["ffmpeg_location"] = ff
    with yt_dlp.YoutubeDL(opts) as ydl:
        info = ydl.extract_info(url, download=False)
        if info.get("is_live"):
            raise RuntimeError("Essa live ainda está AO VIVO. Espere ela terminar pra baixar.")
        info = ydl.extract_info(url, download=True)
        caminho = ydl.prepare_filename(info)
    base = os.path.splitext(caminho)[0]
    for ext in (".mp4", ".mkv", ".webm"):
        if os.path.exists(base + ext):
            return base + ext
    return caminho
