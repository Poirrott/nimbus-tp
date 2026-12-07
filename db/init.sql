-- Initialisation de la base Nimbus (exécutée une seule fois, à la création du volume).
-- Une table simple pour garder la trace des échanges.

CREATE TABLE IF NOT EXISTS messages (
    id          SERIAL PRIMARY KEY,
    content     TEXT NOT NULL,
    reply       TEXT NOT NULL,
    created_at  TIMESTAMPTZ NOT NULL DEFAULT now()
);

-- ⚠️ SÉANCE 5 (moindre privilège) : par défaut, l'API se connecte avec le compte
-- "nimbus", qui est SUPER-UTILISATEUR de la base (trop de droits).
-- Exercice : créer un compte applicatif RESTREINT et faire pointer l'API dessus.
-- Décommentez et adaptez :
--
--   CREATE USER nimbus_app WITH PASSWORD 'mot-de-passe-app';
--   GRANT SELECT, INSERT ON messages TO nimbus_app;
--   GRANT USAGE, SELECT ON SEQUENCE messages_id_seq TO nimbus_app;
--
-- puis dans docker-compose.yml : DB_USER=nimbus_app + DB_PASSWORD correspondant.
