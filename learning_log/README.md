# Learning Log

Django-Webseite für Lernprotokolle.

## Themen und Sichtbarkeit

- Neue Themen sind standardmäßig privat.
- Beim Erstellen und Bearbeiten eines Themas kann der Umschalter zwischen
  **Private** und **Public** verwendet werden.
- Öffentliche Themen können von allen Benutzern gelesen werden. Private Themen
  sind nur für deren Besitzer sichtbar.
- Nur der Besitzer kann ein Thema bearbeiten sowie Einträge hinzufügen oder
  bearbeiten.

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
