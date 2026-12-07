# Fiches de TP — commandes guidées (Nimbus)

Toutes les commandes se tapent depuis le dossier `nimbus-tp/`. Gardez cette page
ouverte pendant les séances. En cas de blocage → forum Moodle.

---

## Séance 4 — Monter et modifier la stack

**Démarrer / observer**
```bash
cp .env.example .env
docker compose up -d --build
docker compose ps
docker compose logs -f api        # Ctrl+C pour sortir
```
Ouvrir http://localhost:8080 et envoyer un message.

**B. Réseau & isolation** — la base n'est pas publiée ; l'API l'atteint par le nom `db` :
```bash
docker compose exec api sh
# dans le conteneur :
python -c "import psycopg2,os; psycopg2.connect(host='db',dbname='nimbus',user='nimbus',password=os.environ['DB_PASSWORD']); print('OK: api joint db')"
exit
```
Vérifier qu'aucun port de `db` n'est publié : `docker compose ps` (colonne PORTS vide pour `db`).

**C. Volumes (persistance)**
```bash
# envoyez un message via l'appli, puis :
docker compose down            # arrêt (volume conservé)
docker compose up -d           # les données sont TOUJOURS là
docker compose down -v         # supprime le volume
docker compose up -d           # la table est vide : données PERDUES
```

**D. Modifier l'architecture** (au choix) — ex. changer le port publié :
dans `docker-compose.yml`, `"8080:80"` → `"8081:80"`, puis
`docker compose up -d` et ouvrir http://localhost:8081.

---

## Séance 5 — Durcir la stack

**A. Chasser les secrets**
1. Un secret est **en dur** dans `api/app.py` (la valeur par défaut de `IA_API_KEY`,
   ligne repérée « ⚠️ SÉANCE 5 »). Retirez la valeur par défaut :
   ```python
   IA_API_KEY = os.environ["IA_API_KEY"]   # plus de secret dans le code
   ```
2. Deux mots de passe sont **en clair** dans `docker-compose.yml` (`db` et `api`).
   Remplacez-les par la variable injectée :
   ```yaml
   POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}   # service db
   DB_PASSWORD: ${POSTGRES_PASSWORD}         # service api
   ```
   La valeur vit désormais dans `.env` (non versionné). Reconstruire :
   ```bash
   docker compose up -d --build
   ```
3. Vérifier que `.env` est bien ignoré et que `.env.example` ne l'est pas :
   ```bash
   git check-ignore .env          # affiche ".env" → ignoré (bien)
   git check-ignore .env.example  # n'affiche rien → versionné (bien)
   ```
   **Discussion** : si un secret a déjà fuité (poussé sur un dépôt), il faut le
   **révoquer** (le changer chez le fournisseur), pas seulement le supprimer.

**B. Compte de base restreint (moindre privilège)** — voir `db/init.sql`.
Créer un compte applicatif limité (à faire tourner une fois) :
```bash
docker compose exec db psql -U nimbus -d nimbus -c \
  "CREATE USER nimbus_app WITH PASSWORD 'app-motdepasse';"
docker compose exec db psql -U nimbus -d nimbus -c \
  "GRANT SELECT, INSERT ON messages TO nimbus_app; \
   GRANT USAGE, SELECT ON SEQUENCE messages_id_seq TO nimbus_app;"
```
Puis dans `docker-compose.yml` (service `api`) : `DB_USER: nimbus_app` et le mot
de passe correspondant → `docker compose up -d`. L'API fonctionne **sans** droits
d'administration sur la base.

**C. HTTPS (chiffrement en transit)**
```bash
docker compose -f docker-compose.yml -f docker-compose.tls.yml up -d
```
Ouvrir **https://localhost** (accepter le certificat auto-signé). Comparer avec
`http://localhost:8080` (en clair). Preuve du clair en HTTP :
```bash
curl -v http://localhost:8080/ 2>&1 | head -20
```

---

## Séance 6 — Audit de sécurité

**A. Scanner les images (Trivy)**
```bash
# image "grosse" de l'API :
docker run --rm aquasec/trivy image nimbus-tp-api
# image minimale du faux IA :
docker run --rm aquasec/trivy image nimbus-tp-mock-ia
```
> Le nom exact des images est donné par `docker compose images`.
Comparez le nombre de vulnérabilités et la taille (`docker images`). Puis dans
`api/Dockerfile`, `FROM python:3.12` → `FROM python:3.12-slim`, `docker compose
build api`, re-scannez, comparez.

**B. Durcissement**
```bash
docker compose exec api whoami        # affiche "root" → à éviter
```
Ajouter dans `api/Dockerfile` (avant `CMD`) :
```dockerfile
RUN useradd --create-home appuser
USER appuser
```
Ajouter des limites dans `docker-compose.yml` (service `api`) :
```yaml
    mem_limit: 256m
    cpus: 0.5
    cap_drop: [ALL]
```
`docker compose up -d --build` puis revérifier `whoami` (→ `appuser`).

**C. Sessions & plafond**
```bash
# observer le plafond : au 6e message (MAX_REQUESTS_PER_TOKEN=5), l'API refuse.
TOKEN=$(curl -s -X POST http://localhost:8080/api/login | python -c "import sys,json;print(json.load(sys.stdin)['token'])")
for i in $(seq 1 6); do
  curl -s -X POST http://localhost:8080/api/chat \
    -H "Authorization: Bearer $TOKEN" -H "Content-Type: application/json" \
    -d '{"message":"test"}'; echo
done
# les 5 premiers répondent, le 6e : "Plafond de requêtes atteint".
```
Expiration : baisser `TOKEN_TTL_SECONDS=10` dans `.env`, `docker compose up -d`,
attendre 10 s puis rejouer un `/api/chat` → « Session expirée ». Révocation :
`POST /api/logout` avec le jeton, puis un `/api/chat` → « révoquée ».

**D. Journal & fuite**
```bash
docker compose logs api | grep DEBUG    # on voit une ligne qui affiche les secrets
```
Corriger : supprimer le `print("[DEBUG] …")` dans `api/app.py` (repère
« ⚠️ SÉANCE 6 »), `docker compose up -d --build`, revérifier que la fuite a disparu.
