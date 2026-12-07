"""Faux service d'IA (« mock »).

Remplace l'API d'IA générative LOUÉE du vrai Nimbus : pas de coût, pas de vraie
clé, réponse fixe. Il exige tout de même une clé (comme une vraie API) pour
illustrer le rôle d'un secret partagé entre services.
"""
import os
from flask import Flask, request, jsonify

app = Flask(__name__)

IA_API_KEY = os.environ.get("IA_API_KEY", "cle-ia-de-demo-a-garder-secrete")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/generate")
def generate():
    # Contrôle de la clé : refuse si l'appelant ne présente pas la bonne.
    if request.headers.get("X-API-Key") != IA_API_KEY:
        return jsonify(error="Clé d'IA invalide."), 401

    prompt = (request.get_json(silent=True) or {}).get("prompt", "")
    # Réponse fixe (démonstration) : on renvoie une phrase type + un écho.
    reply = ("Bonjour ! Je suis un service d'IA de démonstration. "
             f"Vous avez écrit : « {prompt} ». (Réponse fictive, aucun vrai modèle.)")
    return jsonify(reply=reply)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=9000)
