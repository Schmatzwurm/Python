# Learning Log

Django-Webseite für Lernprotokolle.

## Server

- **URL:** http://ubunti:8000/
- **SSH:** `timon@ubunti`
- **Projekt auf dem Server:** `/opt/benni-apps/learning_log`
- **Container:** `learning_log`
- **Port:** `8000`
- **Datenbank:** `/opt/benni-apps/learning_log/data/db.sqlite3`

## Auf dem Server starten oder aktualisieren

```bash
cd /opt/benni-apps/learning_log
docker compose up -d --build
```

Die Konfigurationswerte stehen in `.env`. Diese Datei und die Datenbank in `data/` dürfen nicht in Git oder das Docker-Image kopiert werden.

## Prüfen

```bash
docker compose ps
docker compose logs --tail=60 web
curl -sS -I http://127.0.0.1:8000/
```
