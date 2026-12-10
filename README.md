# Nimbus — preuve de concept (POC)

Prototype réalisé dans le cadre de l'étude préalable **Nimbus** (Avignon Université,
*Langages, systèmes et réseaux informatiques*, décembre 2026).

Point de départ : la mini-stack de TP fournie en cours (frontend nginx, API Flask,
PostgreSQL, faux service d'IA). Nous l'avons transformée en un petit simulateur
d'entretien commercial : l'utilisateur choisit un acheteur, lui présente son offre,
et un vrai modèle de langage lui répond dans le rôle de l'acheteur.

## Ce que nous avons modifié

| Domaine | Avant (mini-stack du cours) | Après (notre POC) |
| --- | --- | --- |
| IA | Faux service qui renvoie une réponse fixe | Vrai modèle de langage, choisi dans `.env` : modèle local (Ollama) ou API Mistral (point d'accès UE) |
| Mesure | Aucune | Temps de réponse mesuré à chaque appel, journalisé et affiché |
| Mémoire | Seul le dernier message est envoyé | Les 20 derniers messages de la session sont renvoyés au modèle |
| Scénarios | Aucun | 3 acheteurs (gérant de restaurant, directrice des achats, fondateur de startup) |
| Interface | Page de démonstration | Interface type visioconférence, badge « Avatar IA », voix du navigateur |
| Sécurité | Défauts volontaires du TP | Corrigés (voir ci-dessous) |

## Failles de la mini-stack corrigées

| Faille | Correction |
| --- | --- |
| Clé d'IA écrite en dur dans `api/app.py` | Lue uniquement dans `.env` |
| Mot de passe de la base en clair dans `docker-compose.yml` | Remplacé par `${POSTGRES_PASSWORD}`, défini dans `.env` |
| Secrets affichés dans les journaux au démarrage | Ligne supprimée ; le journal n'affiche plus que `[INFO] démarrage API` |
| API exécutée en `root` sur une image complète | Utilisateur `appuser`, image `python:3.12-slim` |

## Démarrer

```bash
cp .env.example .env        # puis compléter .env (voir ci-dessous)
docker compose up -d --build
docker compose exec ollama ollama pull gemma3:1b
```

Ouvrir ensuite http://localhost:8080.

Variables à ajouter dans `.env` pour le modèle local :

```
IA_PROVIDER=mistral
MISTRAL_URL=http://ollama:11434/v1/chat/completions
MISTRAL_MODEL=gemma3:1b
TOKEN_TTL_SECONDS=1800
MAX_REQUESTS_PER_TOKEN=20
```

Pour utiliser l'API Mistral à la place, il suffit de changer trois lignes :
`MISTRAL_URL=https://api.eu.mistral.ai/v1/chat/completions`,
`MISTRAL_MODEL=mistral-small-latest` et `MISTRAL_API_KEY=...`.
Le fichier `.env` n'est jamais versionné.

## Résultats (GitHub Codespaces : 2 vCPU, 8 Go de RAM, sans GPU)

| Essai | Résultat |
| --- | --- |
| API Mistral (offre gratuite) | Refusée (HTTP 402) : un moyen de paiement est exigé |
| Ministral 3 (3B) via Ollama | Échec du chargement sur 8 Go |
| Gemma 3 (1B) via Ollama | Fonctionne : 10 à 55 s par réponse selon la longueur de l'historique et de la réponse |

Objectif de l'étude : 2,5 s par réponse (mesure du concurrent Tavus).
Sans GPU, même un très petit modèle est 4 à 20 fois trop lent, et suit mal les
consignes (réponses trop longues, rôle parfois confondu). Ces mesures justifient
le choix d'une API hébergée et de GPU dans l'architecture cible.

## Limites connues

- Pas d'avatar vidéo : un portrait fixe (généré avec FLUX.1 [schnell]) s'anime quand le personnage « parle ».
- La voix utilise la synthèse vocale du navigateur ; dans Chrome, la voix
  « Google français » est calculée sur les serveurs de Google.
- Les sessions sont gardées en mémoire : elles disparaissent au redémarrage de l'API.
- Le serveur Flask de développement n'est pas fait pour la production.


## Tests complémentaires : voix et avatar (dossier `tests_voix_avatar/`)

| Test | Entrées | Résultat |
| --- | --- | --- |
| Kokoro en français, sans GPU (2 vCPU) | phrase d'objection d'acheteur | 5,9 à 7,3 s pour 6,5 s d'audio ; naturel jugé 2/5 ; liaison correcte |
| MuseTalk (démos publiques) | `claire.mp4` + `voix_kokoro.wav` | Démo officielle hors service ; deux démos communautaires en échec |
| LatentSync (démo publique, GPU partagé) | `claire.mp4` + `voix_kokoro.wav` | Synchronisation labiale en français jugée 5/5 ; 10 à 15 s pour 6 s de vidéo (`test_latentsync.mp4`) |

`claire.mp4` est une vidéo fixe de 10 s créée à partir du portrait généré par FLUX.1 [schnell] :
`ffmpeg -loop 1 -i frontend/avatars/claire.webp -t 10 -r 25 -vf "scale=512:512" -pix_fmt yuv420p claire.mp4`