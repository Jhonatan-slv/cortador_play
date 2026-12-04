import asyncio, os, sys, time, shutil
os.environ["LOCALAPPDATA"] = os.path.abspath("lab_dados")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, soundfile as sf, edge_tts
import app_narrador as A
import voz_propria as vp
print("VOZ_PROPRIA_OK", A.VOZ_PROPRIA_OK)
os.makedirs("saida", exist_ok=True)
txt = ("Olá, tudo bem? Eu sou a voz de referência deste teste. Estou falando por bastante tempo para que o conversor "
       "aprenda o meu timbre. Hoje o dia está bonito, o céu está azul e eu vou contar uma pequena história sobre um "
       "gato que morava numa biblioteca antiga e adorava dormir em cima dos livros de aventura. ") * 2
asyncio.run(edge_tts.Communicate(txt, "pt-BR-FranciscaNeural").save("saida/ref.mp3"))
dur = vp.salvar_referencia("saida/ref.mp3", A.FFMPEG); print("ref salva", round(dur, 1), "s")
vp.baixar_modelo(); print("modelo ok", sorted(os.listdir(vp.PASTA_MODELO)))
frase = "E aí, pessoal, beleza? Esse é um teste do Narrador Grátis com a minha própria voz. Ficou parecido ou não ficou?"
t = time.time()
out, info = asyncio.run(A.narrar(frase, "pt-BR-AntonioNeural", 0, 0, "Nenhum", True, 0.15, True))
print("narrar minha voz ok em", round(time.time() - t, 1), "s")
base, _ = asyncio.run(A.narrar(frase, "pt-BR-AntonioNeural", 0, 0, "Nenhum", True, 0.15, False))
shutil.copy(out, "saida/antonio_convertido_para_francisca.mp3"); shutil.copy(base, "saida/antonio_original.mp3")
vc = vp._carregar()
print("API", [m for m in dir(vc) if not m.startswith("_")])
def emb(path):
    A.rodar_ffmpeg(["-i", path, "-ac", "1", "-ar", "22050", "saida/_t.wav"])
    w, sr = sf.read("saida/_t.wav", dtype="float32")
    try:
        e = vc.embed(w, sr)
    except TypeError:
        e = vc.embed(w)
    e = np.asarray(e).reshape(-1); return e / np.linalg.norm(e)
r, o, c = emb("saida/ref.mp3"), emb("saida/antonio_original.mp3"), emb("saida/antonio_convertido_para_francisca.mp3")
print("SIMILARIDADE com a referencia: original", round(float(r @ o), 3), "| convertido", round(float(r @ c), 3))
comp, z, log = asyncio.run(A.dialogo("Narrador: Começou o episódio.\nEu: E essa sou eu falando com a minha voz.", True, 0.15, 0.25))
print("dialogo ok", log.splitlines()[:2])
print("interface ok", type(A.app).__name__)
