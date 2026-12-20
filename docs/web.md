# dovi_web — interface web légère autour de dovi_convert.py

Petite app Flask + SQLite qui pilote `dovi_convert.py` (inchangé) : réglages,
cache de scans, conversions à la demande, logs et automatisations cron.
Image Docker autonome (`Dockerfile.web`), rien à voir avec l'image upstream
(`Dockerfile` / `docker-compose.yml`).

## Prérequis

Créer les dossiers de données et de cache, avec le bon propriétaire :

```bash
mkdir -p config cache && chown 1000:1000 config cache
```

L'UID doit correspondre à `PUID`/`PGID` du compose, et l'utilisateur doit
avoir les droits d'écriture sur la bibliothèque média (voir plus bas).

## Lancement

```bash
docker compose -f docker-compose.web.yml up -d --build
```

Puis ouvrir `http://<hôte>:8080`.

## Réglages

Dans l'onglet **Réglages** :

- **Dossiers à lire** : chemins *dans le conteneur*, un par ligne
  (ex. `/media/movies`).
- **Dossier temporaire** : `/cache`.
- **Inclure les sous-dossiers** : cocher si la bibliothèque est arborescente.

## Cron hôte

Sur l'hôte, hors fenêtre de sauvegarde (Marvin sauvegarde entre 4 h et 6 h) :

```
0 3 * * * docker exec dovi-web python3 -m dovi_web.cli scan
30 3 * * * docker exec dovi-web python3 -m dovi_web.cli convert-all
```

Ajouter `--include-simple` à `convert-all` pour inclure les Simple FEL
(`CONVERT*`). Les conversions peuvent aussi être lancées à la demande depuis
la page **Fichiers**, ou pour un seul fichier avec
`docker exec dovi-web python3 -m dovi_web.cli convert /media/movies/film.mkv`.

## Variables d'environnement

| Variable | Défaut | Rôle |
| --- | --- | --- |
| `DOVI_DATA_DIR` | `/config` | Base SQLite `dovi_web.db` et logs des jobs |
| `DOVI_SCRIPT` | `/app/dovi_convert.py` | Script original à piloter |
| `DOVI_HOST` | `0.0.0.0` | Écoute du serveur web |
| `DOVI_PORT` | `8080` | Port du serveur web |

## Volume média : inscriptible obligatoire

`dovi_convert.py` écrit en place (fichier `.mkv.bak.dovi_convert` temporaire
et `.tmp` dans le dossier source). Le volume média doit donc être monté en
lecture/écriture, jamais en `:ro`, et l'UID du conteneur doit y avoir les
droits d'écriture.
