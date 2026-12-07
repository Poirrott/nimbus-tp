# Nimbus — mini-stack de TP

Version **réduite et pédagogique** du service « Nimbus » (cas fil rouge du cours).
Elle sert de support aux TP des **séances 3 à 6**. Elle tourne entièrement en
local, **sans clé d'IA réelle** : le service d'IA est remplacé par un **faux
service** (« mock ») qui renvoie une réponse fixe.

> Objectif : manipuler une **vraie petite architecture** (web + API + base + IA)
> pour comprendre l'hébergement, la composition, la sécurité et la gouvernance —
> **pas** pour développer. Le code est volontairement court et commenté.

## Les 4 services

| Service     | Rôle                                   | Image           | Port publié |
|-------------|----------------------------------------|-----------------|-------------|
| `frontend`  | page web + relais vers l'API (nginx)   | `nginx:alpine`  | **8080**    |
| `api`       | logique métier (Python/Flask)          | `python:3.12`   | — (privé)   |
| `db`        | base de données (PostgreSQL)           | `postgres:16`   | — (privé)   |
| `mock-ia`   | faux service d'IA générative           | `python:3.12-slim` | — (privé)|

Seul **`frontend`** est accessible depuis le navigateur (`http://localhost:8080`).
`api`, `db` et `mock-ia` se parlent sur un **réseau privé**, par leur **nom de
service**.

## Démarrage (séance 4)

Prérequis : **Docker Desktop** installé et démarré (ou
[Play with Docker](https://labs.play-with-docker.com) en repli).

```bash
cp .env.example .env          # crée votre configuration locale
docker compose up -d --build  # construit et démarre les 4 services
docker compose ps             # les 4 services doivent être "running"
```

Puis ouvrez **http://localhost:8080**, tapez un message : l'API le transmet au
faux service d'IA et affiche la réponse.

Suivre ce qui se passe :
```bash
docker compose logs -f api    # journaux de l'API (Ctrl+C pour sortir)
```

Tout arrêter :
```bash
docker compose down           # arrête (garde les données)
docker compose down -v        # arrête ET supprime le volume (données perdues)
```

## Les TP, séance par séance

- **Séance 4** — démarrer la stack, comprendre réseau privé, volume, variables
  d'environnement, modifier l'architecture.
- **Séance 5** — **chasser les secrets** (il y en a en dur, exprès), compte de
  base **restreint**, **HTTPS** devant le frontend.
- **Séance 6** — **scanner** les images (Trivy), **non-root**, limites, observer
  **sessions/révocation** et **plafond de coût**, repérer une **fuite dans les
  logs**.

👉 Toutes les commandes guidées (« fiches ») sont dans **[FICHES-TP.md](FICHES-TP.md)**.

## ⚠️ Avertissements (c'est un support de cours)

Cette stack contient **volontairement des défauts** à corriger pendant les TP :
- une **clé d'IA écrite en dur** dans le code ;
- un **mot de passe de base en clair** dans `docker-compose.yml` ;
- l'API tourne en **root** et sur une image **non minimale** ;
- un **`print` qui fuite un secret** dans les journaux.

**Ne déployez jamais cette stack sur internet.** Elle est faite pour apprendre à
repérer et corriger ces problèmes.
