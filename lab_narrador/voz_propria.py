"""
Minha voz — troca o timbre da narração pela voz da pessoa (OpenVoice V2, licença MIT).

Como funciona: a voz neural (ex.: Antonio) lê o texto e depois o conversor troca o
timbre pelo da gravação de referência. Tudo roda no computador; só o modelo (~35 MB)
é baixado uma vez da internet.
"""

import importlib.util
import os
import subprocess
import sys
import urllib.request

PASTA = os.path.join(os.environ.get("LOCALAPPDATA") or os.path.expanduser("~"), "NarradorGratis")
PASTA_MODELO = os.path.join(PASTA, "openvoice_int8")
REFERENCIA = os.path.join(PASTA, "minha_voz.wav")
URL = "https://huggingface.co/moonbox-dev/OpenVoiceV2-ONNX/resolve/main/int8/"
ARQUIVOS = ["config.json", "pipeline.py", "ref_encoder.onnx", "converter.onnx"]
MAX_REF = 90          # segundos de referência usados (mais que isso não ajuda)

_vc = None


def modelo_pronto():
    return all(os.path.exists(os.path.join(PASTA_MODELO, a)) for a in ARQUIVOS)


def tem_referencia():
    return os.path.exists(REFERENCIA)


def baixar_modelo(aviso=print):
    """Baixa o conversor na primeira vez (~35 MB)."""
    if modelo_pronto():
        return
    os.makedirs(PASTA_MODELO, exist_ok=True)
    for a in ARQUIVOS:
        destino = os.path.join(PASTA_MODELO, a)
        if os.path.exists(destino):
            continue
        aviso(f"Baixando o modelo da sua voz ({a})... só na primeira vez.")
        tmp = destino + ".part"
        urllib.request.urlretrieve(URL + a, tmp)
        os.replace(tmp, destino)


def _carregar():
    global _vc
    if _vc is None:
        baixar_modelo()
        spec = importlib.util.spec_from_file_location("openvoice_pipeline", os.path.join(PASTA_MODELO, "pipeline.py"))
        mod = importlib.util.module_from_spec(spec)
        sys.modules["openvoice_pipeline"] = mod
        spec.loader.exec_module(mod)
        _vc = mod.OpenVoiceV2(PASTA_MODELO, "cpu")
    return _vc


def salvar_referencia(arquivo, ffmpeg):
    """Guarda a gravação da pessoa (limpa: mono, sem silêncio no começo/fim, até 90 s)."""
    if not arquivo or not os.path.exists(arquivo):
        raise ValueError("Grave ou escolha um áudio com a sua voz primeiro.")
    os.makedirs(PASTA, exist_ok=True)
    tmp = REFERENCIA + ".tmp.wav"
    r = subprocess.run([ffmpeg, "-y", "-hide_banner", "-loglevel", "error", "-i", arquivo, "-t", str(MAX_REF + 10),
                        "-af", "highpass=f=70,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,"
                               "areverse,silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.1,areverse,"
                               "loudnorm=I=-20:TP=-2",
                        "-t", str(MAX_REF), "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", tmp],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Não consegui ler esse áudio: " + r.stderr[-300:])
    import soundfile as sf
    dur = sf.info(tmp).duration
    if dur < 8:
        os.remove(tmp)
        raise ValueError(f"O áudio tem só {dur:.0f} segundos de fala. Grave pelo menos 20 segundos (o ideal é 1 minuto).")
    os.replace(tmp, REFERENCIA)
    return dur


def converter(wav_entrada, wav_saida):
    """Troca o timbre do áudio pela voz guardada."""
    if not tem_referencia():
        raise ValueError("Você ainda não salvou a sua voz (aba 🎤 Minha voz).")
    import soundfile as sf
    vc = _carregar()
    src, sr = sf.read(wav_entrada, dtype="float32")
    ref, ref_sr = sf.read(REFERENCIA, dtype="float32")
    if src.ndim > 1:
        src = src.mean(1)
    if ref.ndim > 1:
        ref = ref.mean(1)
    wav, out_sr = vc(src, sr, ref, ref_sr, seed=0)
    import numpy as np
    wav = np.asarray(wav, dtype="float32").reshape(-1)
    pico = float(np.abs(wav).max() or 1)
    if pico > 0.99:
        wav = wav * (0.97 / pico)
    sf.write(wav_saida, wav, out_sr, subtype="PCM_16")
    return wav_saida
