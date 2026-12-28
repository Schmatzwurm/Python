---
name: learning-log-deployment
description: 'Deployment von learning_log auf timon@ubunti aktualisieren: Django-App, Ubuntu-26.04-Docker-Container, Docker Compose, Datenbank und HTTP-Tests. Use when: learning_log deployment aktualisieren, Container neu bauen oder App auf ubunti bereitstellen.'
argument-hint: '[lokaler Projektpfad]'
user-invocable: true
---

# Learning Log Deployment aktualisieren

## Zweck

Diese Skill aktualisiert die Django-App **learning_log** auf dem Server **ubunti** und prüft anschließend, ob die Webseite erreichbar ist.

## Feststehende Angaben

- Lokales Repository: `C:\Users\benja\Code\Schmatzwurm\Python`
- Lokale App: `learning_log`
- SSH-Ziel: `timon@ubunti`
- Serverordner: `/opt/benni-apps/learning_log`
- Dauerhafter Datenordner: `/opt/benni-apps/learning_log/data`
- Container: `learning_log`
- HTTP-Port: `8000`
- Serveradresse: `http://ubunti:8000/`

## Sicherheitsregeln

- Niemals den Inhalt von `.env` oder `DJANGO_SECRET_KEY` ausgeben.
- Niemals die serverseitig liegende `data/db.sqlite3` durch eine lokale Datenbank ersetzen.
- `ll_env`, `data`, `staticfiles`, `db.sqlite3` und `.env` nicht in das Docker-Image kopieren.
- Wenn `.env` fehlt oder unvollständig ist, stoppen und den Benutzer fragen. Nicht einfach einen neuen Schlüssel erzeugen, weil alte Sitzungen damit ungültig werden.
- Vor dem Überschreiben von Serverdateien prüfen, ob dort noch eigene Änderungen vorhanden sind.

## Ablauf

### 1. Lokale Änderungen und Tests prüfen

```powershell
git --no-pager status --short
Push-Location learning_log
& .\ll_env\Scripts\python.exe manage.py check
& .\ll_env\Scripts\python.exe manage.py test
Pop-Location
```

`Ran 0 tests` ist kein Fehler, wenn das Projekt keine Tests enthält. Bei einem Django-Fehler zuerst stoppen und den Fehler beheben.

### 2. Serverstatus lesen

```bash
ssh -o BatchMode=yes timon@ubunti 'cd /opt/benni-apps/learning_log && docker compose ps && docker compose logs --tail=40 web'
```

Prüfen, ob der Container läuft und ob bereits ein anderer Prozess Port `8000` belegt.

### 3. Startskript auf Linux-Zeilenenden prüfen

Das Skript muss LF statt CRLF verwenden. Andernfalls kann der Container mit `no such file or directory` neu starten.

```powershell
$path = "learning_log/docker-entrypoint.sh"
$text = [IO.File]::ReadAllText($path)
if ($text.Contains("`r")) {
    [IO.File]::WriteAllText($path, $text.Replace("`r`n", "`n"), [Text.UTF8Encoding]::new($false))
}
```

### 4. Deployment-Archiv erstellen

Die lokale Datenbank und die lokale virtuelle Umgebung bleiben ausgeschlossen.

```powershell
$archive = "$env:TEMP\learning_log-deploy.tar.gz"
tar -czf $archive -C learning_log --exclude=ll_env --exclude=db.sqlite3 --exclude=data --exclude=staticfiles --exclude=.env --exclude=.git .
```

### 5. Code auf den Server kopieren

```powershell
ssh -o BatchMode=yes timon@ubunti 'mkdir -p /opt/benni-apps/learning_log/data'
scp $archive timon@ubunti:/opt/benni-apps/learning_log/learning_log-deploy.tar.gz
ssh -o BatchMode=yes timon@ubunti 'tar -xzf /opt/benni-apps/learning_log/learning_log-deploy.tar.gz -C /opt/benni-apps/learning_log && rm /opt/benni-apps/learning_log/learning_log-deploy.tar.gz'
```

Die vorhandene Datenbank in `data/` bleibt unverändert.

### 6. Env-Datei ohne Ausgabe der Werte prüfen

```bash
ssh -o BatchMode=yes timon@ubunti 'cd /opt/benni-apps/learning_log; wc -l .env; cut -d= -f1 .env'
```

Erwartet werden zwei Zeilen mit den Namen `DJANGO_ALLOWED_HOSTS` und `DJANGO_SECRET_KEY`. Den Inhalt nicht mit `cat` anzeigen.

### 7. Image neu bauen und Container starten

```bash
ssh -o BatchMode=yes timon@ubunti 'cd /opt/benni-apps/learning_log && docker compose build && docker compose up -d'
```

Das Startskript führt Django-Checks, Migrationen und `collectstatic` aus und startet dann Gunicorn.

### 8. Container und HTTP prüfen

```bash
ssh -o BatchMode=yes timon@ubunti 'cd /opt/benni-apps/learning_log; sleep 5; docker compose ps; docker compose logs --tail=60 web'
ssh -o BatchMode=yes timon@ubunti 'curl -sS -I http://127.0.0.1:8000/; curl -sS -I http://127.0.0.1:8000/static/admin/css/base.css; curl -sS -I http://127.0.0.1:8000/accounts/register/; curl -sS -I http://127.0.0.1:8000/accounts/login/'
curl.exe -sS -I --max-time 15 http://ubunti:8000/
```

Erwartet werden `200 OK` für Startseite, statische Datei, Registrierung, Login und den Aufruf über `ubunti`.

## Typische Fehler

- **`no such file or directory` beim Startskript:** CRLF in `docker-entrypoint.sh` prüfen und auf LF umstellen.
- **`DJANGO_SECRET_KEY` fehlt:** `.env` hat möglicherweise nur eine Zeile. Variablennamen prüfen, Werte nicht ausgeben.
- **HTTP 400:** `DJANGO_ALLOWED_HOSTS` in `.env` um die verwendete Domain oder IP ergänzen.
- **Container restartet:** `docker compose logs --tail=80 web` lesen.
- **SSH-Befehle mit vielen Anführungszeichen sind fehlerhaft:** Einfache Befehle wie `curl -sS -I URL` verwenden; keine formatierten `-w`-Ausgaben über SSH nötig.

## Abschluss

Nur melden, wenn Containerstatus und HTTP-Tests erfolgreich sind. Kurz mitteilen, welche Dateien aktualisiert wurden und dass die Serverdatenbank erhalten blieb.
