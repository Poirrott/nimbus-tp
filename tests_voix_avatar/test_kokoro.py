"""Test de Kokoro en français, sans GPU (étude Nimbus, 10 décembre 2026).

Lancement, depuis la racine du dépôt :
  docker run --rm -it -v "$PWD":/work -w /work python:3.12-slim bash
  apt-get update -qq && apt-get install -y -qq espeak-ng
  pip install torch --index-url https://download.pytorch.org/whl/cpu
  pip install "kokoro>=0.9.2" soundfile
  python tests_voix_avatar/test_kokoro.py
"""
import time
import numpy as np
import soundfile as sf
from kokoro import KPipeline

pipeline = KPipeline(lang_code='f', repo_id='hexgrad/Kokoro-82M')   # 'f' = français
texte = ("Trois cents euros par mois, c'est au-dessus de notre budget. "
         "Qu'est-ce qui justifie ce prix par rapport à vos concurrents ?")

for essai in range(3):
    debut = time.perf_counter()
    morceaux = [audio for _, _, audio in pipeline(texte, voice='ff_siwis')]
    print(f"Essai {essai + 1} : génération en {time.perf_counter() - debut:.2f} s")

audio = np.concatenate(morceaux)
sf.write('tests_voix_avatar/voix_kokoro.wav', audio, 24000)
print(f"Durée de l'audio : {len(audio) / 24000:.1f} s")