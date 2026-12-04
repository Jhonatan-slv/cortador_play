"""
Narrador Grátis — gera narrações em português com vozes neurais gratuitas
(Microsoft Edge TTS), remove silêncios e monta diálogos da minissérie.

Como usar: dê dois cliques em INICIAR.bat (Windows).
Precisa de internet para gerar as vozes (o serviço é gratuito e não pede conta).
"""

import asyncio
import os
import re
import subprocess
import tempfile
import unicodedata
import wave
import zipfile
from datetime import datetime

import edge_tts
import gradio as gr

try:
    import voz_propria as vp
    VOZ_PROPRIA_OK = True
except Exception as _e:  # falta alguma biblioteca: o resto do app continua funcionando
    print("Minha voz indisponível:", _e)
    VOZ_PROPRIA_OK = False

try:
    import imageio_ffmpeg
    FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
except Exception:  # usa o ffmpeg instalado no sistema
    FFMPEG = "ffmpeg"

PASTA_SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "narracoes")
os.makedirs(PASTA_SAIDA, exist_ok=True)

# ---------------------------------------------------------------------------
# Vozes e personagens
# ---------------------------------------------------------------------------
VOZES_PADRAO = [
    "pt-BR-AntonioNeural",
    "pt-BR-FranciscaNeural",
    "pt-BR-ThalitaMultilingualNeural",
    "pt-BR-MacerioMultilingualNeural",
    "pt-PT-DuarteNeural",
    "pt-PT-RaquelNeural",
]

EFEITOS = {
    "Nenhum": "",
    "Robótica (IA / ÍRIS)": "aecho=0.8:0.85:12:0.45,flanger=delay=2:depth=3:speed=0.6",
    "Rádio / transmissão": "highpass=f=350,lowpass=f=3200,acompressor",
    "Eco (caverna / espaço)": "aecho=0.8:0.7:120|260:0.35|0.2",
    "Voz grave (monstro)": "asetrate=24000*0.85,aresample=24000,atempo=1.1765",
}

# nome: (voz, velocidade %, tom Hz, efeito)
PERSONAGENS = {
    "Narrador (estilo Paulo, grave e confiante)": ("pt-BR-AntonioNeural", 10, -6, "Nenhum"),
    "Narrador Apocalipse (rápido e intenso)": ("pt-BR-AntonioNeural", 18, -2, "Nenhum"),
    "Narrador Apocalipse 2 (Macerio)": ("pt-BR-MacerioMultilingualNeural", 15, -4, "Nenhum"),
    "Narrador 2 (Macerio)": ("pt-BR-MacerioMultilingualNeural", 8, -2, "Nenhum"),
    "Narradora (Thalita)": ("pt-BR-ThalitaMultilingualNeural", 8, 0, "Nenhum"),
    "Jhonatan": ("pt-BR-MacerioMultilingualNeural", 6, 2, "Nenhum"),
    "Kai": ("pt-BR-AntonioNeural", 14, 12, "Nenhum"),
    "Comandante Helena": ("pt-BR-FranciscaNeural", 0, -6, "Nenhum"),
    "ÍRIS": ("pt-BR-ThalitaMultilingualNeural", 0, 4, "Robótica (IA / ÍRIS)"),
    "Voz do final (segue pra parte dois)": ("pt-BR-AntonioNeural", 12, -8, "Nenhum"),
    "🎤 Minha voz": ("pt-BR-AntonioNeural", 0, 0, "Nenhum"),
}
MINHA_VOZ = "🎤 Minha voz"   # personagem que fala com a voz gravada na aba 🎤 Minha voz
PADRAO = "Narrador (estilo Paulo, grave e confiante)"


def carregar_vozes():
    """Busca todas as vozes em português disponíveis (precisa de internet)."""
    try:
        vozes = asyncio.run(edge_tts.list_voices())
        nomes = sorted(v["ShortName"] for v in vozes if v["Locale"].startswith("pt-"))
        if nomes:
            return nomes
    except Exception as e:
        print("Não consegui listar as vozes online, usando a lista padrão:", e)
    return VOZES_PADRAO


VOZES = carregar_vozes()


def voz_valida(voz):
    if voz in VOZES:
        return voz
    return "pt-BR-AntonioNeural"


def chave(nome):
    nome = unicodedata.normalize("NFKD", nome).encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]", "", nome.lower())


# ---------------------------------------------------------------------------
# Áudio
# ---------------------------------------------------------------------------
def rodar_ffmpeg(args):
    r = subprocess.run([FFMPEG, "-y", "-hide_banner", "-loglevel", "error", *args],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise RuntimeError("Erro no ffmpeg: " + r.stderr[-500:])


def filtro_silencio(pausa_max):
    # Corta o silêncio do início e do fim, e encurta pausas longas no meio,
    # deixando só 'pausa_max' segundos para não ficar picotado.
    return (
        "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05,"
        f"silenceremove=stop_periods=-1:stop_duration={pausa_max}:"
        f"stop_threshold=-45dB:stop_silence={pausa_max}"
    )


def processar(entrada, saida_wav, efeito, tirar_silencio, pausa_max):
    filtros = ["aresample=24000"]
    if EFEITOS.get(efeito):
        filtros.append(EFEITOS[efeito])
    if tirar_silencio:
        filtros.append(filtro_silencio(pausa_max))
    args = ["-i", entrada]
    args += ["-af", ",".join(filtros)]
    args += ["-ar", "24000", "-ac", "1", "-c:a", "pcm_s16le", saida_wav]
    rodar_ffmpeg(args)


def wav_para_mp3(wav, mp3):
    rodar_ffmpeg(["-i", wav, "-c:a", "libmp3lame", "-b:a", "192k", mp3])


def juntar_wavs(wavs, saida, intervalo):
    with wave.open(saida, "wb") as out:
        out.setnchannels(1)
        out.setsampwidth(2)
        out.setframerate(24000)
        silencio = b"\x00\x00" * int(24000 * intervalo)
        for i, w in enumerate(wavs):
            with wave.open(w, "rb") as f:
                out.writeframes(f.readframes(f.getnframes()))
            if i < len(wavs) - 1:
                out.writeframes(silencio)


async def falar(texto, voz, velocidade, tom, arquivo):
    com = edge_tts.Communicate(
        texto,
        voz_valida(voz),
        rate=f"{int(velocidade):+d}%",
        pitch=f"{int(tom):+d}Hz",
    )
    await com.save(arquivo)


def nome_arquivo(prefixo):
    limpo = re.sub(r"[^A-Za-z0-9_-]", "", chave(prefixo)) or "audio"
    return os.path.join(PASTA_SAIDA, f"{limpo}_{datetime.now():%Y%m%d_%H%M%S}")


# ---------------------------------------------------------------------------
# Ações da interface
# ---------------------------------------------------------------------------
def escolher_personagem(nome):
    voz, vel, tom, ef = PERSONAGENS[nome]
    return voz_valida(voz), vel, tom, ef


def para_minha_voz(bruto, tmp, nome):
    """Lê o áudio da voz neural e troca o timbre pela voz da pessoa."""
    if not VOZ_PROPRIA_OK:
        raise gr.Error("A opção Minha voz precisa das bibliotecas novas: feche e abra pelo INICIAR.bat (ele instala sozinho).")
    if not vp.tem_referencia():
        raise gr.Error("Salve a sua voz primeiro, na aba 🎤 Minha voz.")
    base = os.path.join(tmp, f"{nome}_base.wav")
    saida = os.path.join(tmp, f"{nome}_minhavoz.wav")
    rodar_ffmpeg(["-i", bruto, "-ac", "1", "-ar", "22050", "-c:a", "pcm_s16le", base])
    try:
        vp.converter(base, saida)
    except Exception as e:
        raise gr.Error(f"Não consegui passar pra sua voz: {e}")
    return saida


async def narrar(texto, voz, velocidade, tom, efeito, tirar_silencio, pausa_max, minha=False):
    texto = (texto or "").strip()
    if not texto:
        raise gr.Error("Cole o texto do roteiro primeiro.")
    with tempfile.TemporaryDirectory() as tmp:
        bruto = os.path.join(tmp, "voz.mp3")
        wav = os.path.join(tmp, "final.wav")
        try:
            await falar(texto, voz, velocidade, tom, bruto)
        except Exception as e:
            raise gr.Error(f"Não consegui gerar a voz (confira a internet): {e}")
        if minha:
            bruto = para_minha_voz(bruto, tmp, "narracao")
        processar(bruto, wav, efeito, tirar_silencio, pausa_max)
        destino = nome_arquivo("minha_voz" if minha else voz) + ".mp3"
        wav_para_mp3(wav, destino)
    return destino, f"Salvo em: {destino}"


async def dialogo(roteiro, tirar_silencio, pausa_max, intervalo):
    mapa = {chave(n): n for n in PERSONAGENS}
    # nomes curtos também funcionam: "Helena:", "Iris:", "Narrador:"
    mapa.update({"helena": "Comandante Helena", "comandante": "Comandante Helena",
                 "iris": "ÍRIS", "narrador": PADRAO, "final": "Voz do final (segue pra parte dois)",
                 "eu": MINHA_VOZ, "minhavoz": MINHA_VOZ, "jhow": MINHA_VOZ})

    falas = []
    for linha in (roteiro or "").splitlines():
        linha = linha.strip()
        if not linha:
            continue
        m = re.match(r"^([^:]{1,40}):\s*(.+)$", linha)
        if m:
            quem = mapa.get(chave(m.group(1)), PADRAO)
            falas.append((quem, m.group(2)))
        else:
            falas.append((PADRAO, linha))
    if not falas:
        raise gr.Error("Escreva uma fala por linha, no formato  Nome: fala")

    base = nome_arquivo("episodio")
    os.makedirs(base, exist_ok=True)
    wavs, log = [], []
    with tempfile.TemporaryDirectory() as tmp:
        for i, (quem, fala) in enumerate(falas, 1):
            voz, vel, tom, ef = PERSONAGENS[quem]
            bruto = os.path.join(tmp, f"{i}.mp3")
            wav = os.path.join(tmp, f"{i}.wav")
            try:
                await falar(fala, voz, vel, tom, bruto)
            except Exception as e:
                raise gr.Error(f"Erro na fala {i} ({quem}): {e}")
            if quem == MINHA_VOZ:
                bruto = para_minha_voz(bruto, tmp, f"fala{i}")
            processar(bruto, wav, ef, tirar_silencio, pausa_max)
            wav_para_mp3(wav, os.path.join(base, f"{i:02d}_{chave(quem)[:20]}.mp3"))
            wavs.append(wav)
            log.append(f"{i:02d}. {quem}: {fala[:60]}")
        junto = os.path.join(tmp, "junto.wav")
        juntar_wavs(wavs, junto, intervalo)
        completo = base + "_completo.mp3"
        wav_para_mp3(junto, completo)

    zip_path = base + "_falas_separadas.zip"
    with zipfile.ZipFile(zip_path, "w") as z:
        for f in sorted(os.listdir(base)):
            z.write(os.path.join(base, f), f)
    return completo, zip_path, "\n".join(log) + f"\n\nArquivos em: {base}"


# ---------------------------------------------------------------------------
# Interface
# ---------------------------------------------------------------------------
EXEMPLO_DIALOGO = """Narrador: Ano de 2049. A missão Ares Um pousou em Marte.
Comandante Helena: Equipe, relatório de status.
Kai: Tudo certo por aqui, comandante. Só o rádio que tá estranho.
ÍRIS: Detectei um sinal vindo de baixo da superfície.
Jhonatan: Um sinal? Isso é impossível...
ÍRIS: O sinal está transmitindo coordenadas. Coordenadas da Terra.
Final: Segue pra parte dois."""

with gr.Blocks(title="Narrador Grátis") as app:
    with gr.Row():
        gr.Markdown("# 🎙️ Narrador Grátis\nVozes neurais gratuitas em português, já sem os silêncios.")
        fechar = gr.Button("⏻ Fechar o app", variant="stop", scale=0)
    aviso_fechar = gr.Markdown()

    def encerrar():
        import threading
        threading.Timer(1.0, lambda: os._exit(0)).start()
        return "**App fechado.** Pode fechar esta aba. Para abrir de novo, use o atalho da Área de Trabalho."

    fechar.click(encerrar, None, aviso_fechar)

    with gr.Tab("Narração"):
        with gr.Row():
            with gr.Column(scale=3):
                texto = gr.Textbox(label="Texto / roteiro", lines=14,
                                   placeholder="Cole aqui o roteiro do vídeo...")
            with gr.Column(scale=2):
                personagem = gr.Dropdown(list(PERSONAGENS), value=PADRAO, label="Voz pronta")
                voz = gr.Dropdown(VOZES, value=voz_valida(PERSONAGENS[PADRAO][0]),
                                  label="Voz (pode trocar)")
                velocidade = gr.Slider(-50, 100, value=PERSONAGENS[PADRAO][1], step=1,
                                       label="Velocidade (%)")
                tom = gr.Slider(-40, 40, value=PERSONAGENS[PADRAO][2], step=1,
                                label="Tom (mais grave ← → mais agudo)")
                efeito = gr.Dropdown(list(EFEITOS), value="Nenhum", label="Efeito")
                minha = gr.Checkbox(value=False, label="🎤 Falar com a MINHA voz (salve ela na aba 🎤 Minha voz)")
                tirar = gr.Checkbox(value=True, label="Remover silêncios")
                pausa = gr.Slider(0.05, 0.6, value=0.15, step=0.05,
                                  label="Pausa máxima entre frases (s)")
        botao = gr.Button("🎙️ Gerar narração", variant="primary")
        audio = gr.Audio(label="Resultado", type="filepath")
        info = gr.Markdown()
        personagem.change(escolher_personagem, personagem, [voz, velocidade, tom, efeito])
        botao.click(narrar, [texto, voz, velocidade, tom, efeito, tirar, pausa, minha], [audio, info])

    with gr.Tab("Minissérie (diálogo)"):
        gr.Markdown(
            "Uma fala por linha no formato **Nome: fala**. Personagens reconhecidos: "
            "Narrador, Jhonatan, Kai, Helena, ÍRIS, Final e **Eu** (fala com a sua voz). Gera o episódio completo "
            "e também cada fala separada (ZIP)."
        )
        roteiro = gr.Textbox(label="Roteiro do episódio", lines=14, value=EXEMPLO_DIALOGO)
        with gr.Row():
            tirar2 = gr.Checkbox(value=True, label="Remover silêncios")
            pausa2 = gr.Slider(0.05, 0.6, value=0.15, step=0.05, label="Pausa máxima dentro da fala (s)")
            intervalo = gr.Slider(0.0, 1.0, value=0.25, step=0.05, label="Intervalo entre falas (s)")
        botao2 = gr.Button("🎬 Gerar episódio", variant="primary")
        audio2 = gr.Audio(label="Episódio completo", type="filepath")
        zipf = gr.File(label="Falas separadas (ZIP)")
        info2 = gr.Textbox(label="Falas geradas", lines=8)
        botao2.click(dialogo, [roteiro, tirar2, pausa2, intervalo], [audio2, zipf, info2])

    with gr.Tab("🎤 Minha voz"):
        gr.Markdown(
            "### Use a sua própria voz nas narrações\n"
            "1. Grave **de 30 segundos a 1 minuto** falando normal (lendo qualquer texto), num lugar sem barulho, "
            "sem música e sem efeito. Pode gravar aqui no microfone ou escolher um áudio do celular (WhatsApp, mp3, wav...).\n"
            "2. Clique em **Salvar minha voz**. Na primeira vez o app baixa o modelo (~35 MB).\n"
            "3. Na aba **Narração**, marque **🎤 Falar com a MINHA voz**. Na Minissérie, use **Eu:** antes da fala.\n\n"
            "_Como funciona: a voz neural lê o texto e o app troca o timbre pela sua. O ritmo continua o da voz escolhida, "
            "então use uma voz masculina (Antonio) com tom 0 pra ficar mais parecido com você. Tudo roda no seu PC._"
        )
        gravacao = gr.Audio(sources=["microphone", "upload"], type="filepath", label="Sua voz (gravar ou enviar)")
        with gr.Row():
            salvar_voz = gr.Button("💾 Salvar minha voz", variant="primary")
            testar_voz = gr.Button("▶ Ouvir um teste com a minha voz")
        status_voz = gr.Markdown(
            ("✅ Você já tem uma voz salva. Pode trocar gravando outra." if VOZ_PROPRIA_OK and vp.tem_referencia()
             else "Nenhuma voz salva ainda.") if VOZ_PROPRIA_OK else
            "⚠ Falta instalar as bibliotecas novas: feche e abra o app pelo INICIAR.bat.")
        teste_audio = gr.Audio(label="Teste", type="filepath")

        def salvar_minha_voz(arquivo):
            if not VOZ_PROPRIA_OK:
                raise gr.Error("Feche e abra o app pelo INICIAR.bat pra instalar o que falta.")
            try:
                dur = vp.salvar_referencia(arquivo, FFMPEG)
                vp.baixar_modelo()
            except Exception as e:
                raise gr.Error(str(e))
            return f"✅ Voz salva ({dur:.0f} segundos de fala). Agora clique em **Ouvir um teste**."

        async def teste_minha_voz():
            return (await narrar("E aí, pessoal, beleza? Esse é um teste do Narrador Grátis com a minha própria voz. "
                                 "Ficou parecido ou não ficou?", "pt-BR-AntonioNeural", 0, 0, "Nenhum", True, 0.15,
                                 True))[0]

        salvar_voz.click(salvar_minha_voz, gravacao, status_voz)
        testar_voz.click(teste_minha_voz, None, teste_audio)

if __name__ == "__main__":
    app.launch(inbrowser=True)
