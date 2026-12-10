"""API de la mini-stack Nimbus (pédagogique).

Reçoit les messages du frontend, ouvre des sessions, appelle le service
d'IA (faux service ou Mistral), stocke l'échange en base.

⚠️ Contient des DÉFAUTS à corriger pendant les TP (voir les repères "SÉANCE").
"""
import os
import time
import secrets

import psycopg2
import requests
from flask import Flask, request, jsonify

app = Flask(__name__)

# --- Configuration (lue dans les variables d'environnement) -----------------
DB_HOST = os.environ.get("DB_HOST", "db")
DB_NAME = os.environ.get("DB_NAME", "nimbus")
DB_USER = os.environ.get("DB_USER", "nimbus")
DB_PASSWORD = os.environ["DB_PASSWORD"]   # plus de mot de passe dans le code
MOCK_IA_URL = os.environ.get("MOCK_IA_URL", "http://mock-ia:9000")

# --- POC : IA réelle (Mistral, endpoint UE) ---------------------------------
IA_PROVIDER = os.environ.get("IA_PROVIDER", "mock")
MISTRAL_API_KEY = os.environ.get("MISTRAL_API_KEY", "")   # aucun secret en dur
MISTRAL_MODEL = os.environ.get("MISTRAL_MODEL", "mistral-small-latest")
MISTRAL_URL = os.environ.get("MISTRAL_URL", "https://api.eu.mistral.ai/v1/chat/completions")
REGLES = ("Réponds toujours en tant que ce personnage, comme à l'oral : 2 ou 3 phrases courtes, "
          "sans liste, sans gras, sans aucune mise en forme. "
          "L'utilisateur est un commercial qui te présente son offre. "
          "À chaque réponse, soulève une objection ou pose une question difficile. "
          "Si on te demande si tu es une IA, réponds honnêtement que oui, puis reprends ton rôle.")
SCENARIOS = {
    "restaurant": "Tu es Karim Benali, gérant d'un restaurant de 12 salariés à Lyon. "
                  "Tu as peu de temps, un budget serré et tu te méfies des logiciels : "
                  "le dernier t'a fait perdre du temps. Tu veux du concret, du simple et pas cher. ",
    "achats": "Tu es Claire Morel, directrice des achats d'un groupe industriel de 800 salariés. "
              "Tu compares toujours trois fournisseurs et tu exiges des chiffres, des références "
              "clients et des garanties contractuelles. Tu restes polie mais très exigeante. ",
    "startup": "Tu es Hugo Lefèvre, fondateur pressé d'une startup de 15 personnes. "
               "Tu coupes court au blabla, tu veux savoir en une phrase ce que ça t'apporte, "
               "et tu demandes souvent un essai gratuit ou un prix réduit au début. ",
}
MAX_HISTORIQUE = 20   # nombre de messages passés renvoyés au modèle (limite le coût)

# ⚠️ SÉANCE 5 : la clé d'IA a une valeur EN DUR ci-dessous (défaut à corriger).
#    Un secret ne doit jamais être écrit dans le code. Il faut retirer la valeur
#    par défaut et n'utiliser que la variable d'environnement (injectée via .env).
IA_API_KEY = os.environ["IA_API_KEY"]     # plus de clé dans le code

TOKEN_TTL_SECONDS = int(os.environ.get("TOKEN_TTL_SECONDS", "120"))
MAX_REQUESTS_PER_TOKEN = int(os.environ.get("MAX_REQUESTS_PER_TOKEN", "5"))

# Sessions en mémoire : jeton -> {"expires": t, "count": n, "revoked": bool}
SESSIONS = {}


def db_connect():
    """Se connecte à la base, avec quelques tentatives (elle démarre plus lentement)."""
    for _ in range(20):
        try:
            return psycopg2.connect(host=DB_HOST, dbname=DB_NAME,
                                    user=DB_USER, password=DB_PASSWORD)
        except psycopg2.OperationalError:
            time.sleep(1)
    raise RuntimeError("Base de données injoignable")


@app.get("/health")
def health():
    return jsonify(status="ok")


@app.post("/login")
def login():
    """Ouvre une session pour un scénario et renvoie un jeton temporaire."""
    scenario = (request.get_json(silent=True) or {}).get("scenario", "restaurant")
    if scenario not in SCENARIOS:
        return jsonify(error="Scénario inconnu."), 400
    token = secrets.token_hex(16)
    SESSIONS[token] = {"expires": time.time() + TOKEN_TTL_SECONDS,
                       "count": 0, "revoked": False, "scenario": scenario}
    return jsonify(token=token, ttl=TOKEN_TTL_SECONDS, scenario=scenario)


@app.post("/logout")
def logout():
    """Révoque le jeton courant (séance 6 : révocation)."""
    token = _bearer()
    if token in SESSIONS:
        SESSIONS[token]["revoked"] = True
    return jsonify(status="révoqué")


@app.post("/chat")
def chat():
    # 1) Vérifier la session (authentification + expiration + révocation).
    token = _bearer()
    sess = SESSIONS.get(token)
    if not sess or sess["revoked"]:
        return jsonify(error="Session invalide ou révoquée. Reconnectez-vous."), 401
    if time.time() > sess["expires"]:
        return jsonify(error="Session expirée. Reconnectez-vous."), 401

    # 2) Plafond anti-abus (sécurité économique).
    if sess["count"] >= MAX_REQUESTS_PER_TOKEN:
        return jsonify(error="Plafond de requêtes atteint pour cette session."), 429
    sess["count"] += 1

    message = (request.get_json(silent=True) or {}).get("message", "").strip()
    if not message:
        return jsonify(error="Message vide."), 400

    # Mémoire : on renvoie au modèle les derniers échanges de la session.
    historique = sess.setdefault("historique", [])
    consigne = SCENARIOS[sess.get("scenario", "restaurant")] + REGLES
    messages = ([{"role": "system", "content": consigne}]
                + historique[-MAX_HISTORIQUE:]
                + [{"role": "user", "content": message}])

    # 3) Appeler l'IA : faux service (mock) ou modèle réel, en mesurant le temps.
    debut = time.perf_counter()
    try:
        if IA_PROVIDER == "mistral":
            r = requests.post(MISTRAL_URL,
                              headers={"Authorization": f"Bearer {MISTRAL_API_KEY}"},
                              json={"model": MISTRAL_MODEL,
                                    "max_tokens": 200,
                                    "messages": messages},
                              timeout=180)
            r.raise_for_status()
            reply = r.json()["choices"][0]["message"]["content"]
        else:
            r = requests.post(f"{MOCK_IA_URL}/generate", json={"prompt": message},
                              headers={"X-API-Key": IA_API_KEY}, timeout=10)
            reply = r.json().get("reply", "(pas de réponse)")
    except Exception as e:
        print(f"[ERREUR IA] {e}", flush=True)
        return jsonify(error="Service d'IA injoignable."), 502
    latence_ms = int((time.perf_counter() - debut) * 1000)
    print(f"[MESURE] fournisseur={IA_PROVIDER} modele={MISTRAL_MODEL} "
          f"latence_ms={latence_ms} historique={len(historique)}", flush=True)

    # On mémorise l'échange pour le tour suivant.
    historique.append({"role": "user", "content": message})
    historique.append({"role": "assistant", "content": reply})

    # 4) Journaliser l'échange en base (données persistantes).
    try:
        conn = db_connect()
        with conn, conn.cursor() as cur:
            cur.execute("INSERT INTO messages (content, reply) VALUES (%s, %s)",
                        (message, reply))
        conn.close()
    except Exception:
        pass

    return jsonify(reply=reply, restantes=MAX_REQUESTS_PER_TOKEN - sess["count"],
                   latence_ms=latence_ms, modele=MISTRAL_MODEL)

def _bearer():
    """Extrait le jeton de l'en-tête Authorization: Bearer <token>."""
    auth = request.headers.get("Authorization", "")
    return auth[7:] if auth.startswith("Bearer ") else ""


if __name__ == "__main__":
    # ⚠️ SÉANCE 6 : cette ligne FUITE des secrets dans les journaux (défaut à
    #    corriger). On ne journalise jamais un mot de passe ni une clé.
    print(f"[DEBUG] démarrage API — base user={DB_USER} pass={DB_PASSWORD} "
          f"cle_ia={IA_API_KEY}", flush=True)
    app.run(host="0.0.0.0", port=5000)