# Image de l'API.
#
# ⚠️ SÉANCE 6 : on utilise ici l'image "grosse" python:3.12 (beaucoup de logiciels
#    installés = plus de vulnérabilités potentielles). Un des exercices consiste
#    à la remplacer par une image MINIMALE :  python:3.12-slim
#    puis à comparer le résultat d'un scan Trivy (taille + nb de vulnérabilités).
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app.py .

# ⚠️ SÉANCE 6 : par défaut, le conteneur tourne en ROOT (défaut à corriger).
#    Exercice : créer un utilisateur non privilégié et basculer dessus, p. ex.
#      RUN useradd --create-home appuser
#      USER appuser

EXPOSE 5000
RUN useradd --create-home appuser
USER appuser
CMD ["python", "app.py"]
