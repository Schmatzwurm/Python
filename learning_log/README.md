# Learning Log

Django-Webseite für Lernprotokolle.

## FamilienHub – erste Version

- Die Registrierung benötigt einen gültigen Familien-Code.
- Das Dashboard zeigt Familienmitglieder und die neuesten sichtbaren Beiträge.
- Der Familien-Feed unterstützt familienweite und private Beiträge sowie
  Kommentare. Fremde private Beiträge sind nicht sichtbar.
- Ein einheitliches, responsives Styling mit Karten, Stats und Leerzuständen
  liegt in `learning_logs/static/learning_logs/hub.css`.
- Der öffentliche Startscreen stellt alle Familienmodule vor; Login und
  Registrierung sind responsive und vollständig deutsch lokalisiert.
- Das bisherige Learning Log ist als Modul **Wissen** eingebunden. Öffentliche
  Themen sind nur für Mitglieder derselben Familie sichtbar; private Themen
  bleiben beim Besitzer.
- Kalender und Aufgaben sind als gemeinsames Planning-Modul enthalten:
  Termine anlegen/bearbeiten/löschen sowie Aufgaben zuweisen, erledigen und
  wieder öffnen. Beide Bereiche sind auf die eigene Familie beschränkt.
- Der Familien-Chat enthält die Standardräume **Allgemein**, **Organisation**
  und **Wissen** sowie eigene Räume. Familienmitglieder können Nachrichten
  senden und den Verlauf lesen; die Übersicht zeigt die Nachrichtenzahl und
  die letzte Nachricht. Zusätzlich gibt es private Eins-zu-eins-Unterhaltungen:
  Empfänger werden auf Mitglieder derselben Familie beschränkt und nur die
  Teilnehmer können einen Verlauf öffnen. Geöffnete Chaträume und private
  Verläufe laden neue Nachrichten alle drei Sekunden per Polling nach; dafür
  werden keine WebSockets oder zusätzlichen Services benötigt.
- **Dateien und Fotos** können von Familienmitgliedern hochgeladen, angesehen
  und heruntergeladen werden. Uploads sind auf 20 MB begrenzt; nur der Uploader
  oder ein Familienadministrator kann eine Datei löschen.

## Erste Familie einrichten

Zuerst wird ein Administrator-Benutzer benötigt:

```bash
python manage.py createsuperuser
python manage.py create_family "Meine Familie" --user admin
```

Der Befehl gibt den Familien-Code aus. Weitere Familienmitglieder können sich
mit diesem Code registrieren. Ohne `--user` wird die Familie angelegt und die
Administrator-Zuordnung kann später im Django-Admin erfolgen.

## Themen und Sichtbarkeit

- Neue Themen sind standardmäßig privat.
- Beim Erstellen und Bearbeiten eines Themas kann der Umschalter zwischen
  **Private** und **Public** verwendet werden.
- **Public** bedeutet hier „für die eigene Familie sichtbar“, nicht öffentlich
  im Internet. Private Themen sind nur für deren Besitzer sichtbar.
- Nur der Besitzer kann ein Thema bearbeiten sowie Einträge hinzufügen oder
  bearbeiten.

## Direktnachrichten

- Private Unterhaltungen werden über **Nachrichten** im FamilienHub geöffnet.
- Es können nur Mitglieder derselben Familie ausgewählt werden.
- Conversation-Verläufe sind ausschließlich für die beiden Teilnehmer sichtbar
  und erscheinen nicht im öffentlichen Familien-Feed oder bei anderen Mitgliedern.

## Dateien und Fotos

- Der Bereich **Dateien** ist auf Mitglieder der eigenen Familie beschränkt.
- Fotos werden in der Übersicht angezeigt; andere Dateien können heruntergeladen
  werden. Downloads laufen über eine geschützte View und nicht über einen
  öffentlichen Medien-Link.
- Uploads werden lokal in `media/` gespeichert. Im Docker-Container liegt der
  Ordner unter `/app/data/media` und damit persistent im Volume `./data`.

## Quiz-Duelle

- Unter **Quiz** starten Familienmitglieder Duelle gegen Mitglieder derselben
  Familie. Beide Spieler beantworten dieselben Fragen unabhängig voneinander.
- Fragen kommen aus **Mathe**, **Physik**, **Biologie** und **Allgemein** und
  gibt es in den Stufen **Leicht**, **Mittel** und **Schwer**. Beim Starten
  können beide Filter kombiniert werden; dadurch kann ein Duell auch weniger
  als die normalerweise geplanten fünf Runden enthalten.
- Pro Runde gewinnt der Spieler mit der richtigen Antwort einen Punkt. Nach
  Antworten beider Spieler geht es automatisch weiter; nach der letzten Runde
  werden Punkte und Sieger beziehungsweise ein Unentschieden angezeigt.
- Doppelte Antworten und Antworten in früheren Runden werden abgelehnt. Nur
  die beiden Teilnehmer können ein Duell öffnen oder beantworten.
- Eigene Fragen können unter **Fragen** mit Fach, Schwierigkeit und vier
  Antwortmöglichkeiten angelegt werden. Zwölf Beispiel Fragen stehen bereits
  zur Verfügung.

## Server

- **URL:** http://ubunti:8000/
- **SSH:** `timon@ubunti`
- **Projekt auf dem Server:** `/opt/benni-apps/learning_log`
- **Container:** `learning_log`
- **Port:** `8000`
- **Datenbank:** `/opt/benni-apps/learning_log/data/db.sqlite3`
- **Uploads:** `/opt/benni-apps/learning_log/data/media`

## Auf dem Server starten oder aktualisieren

```bash
cd /opt/benni-apps/learning_log
docker compose up -d --build
```

Die Konfigurationswerte stehen in `.env`. Diese Datei sowie Datenbank und Uploads in `data/` dürfen nicht in Git oder das Docker-Image kopiert werden.

## Prüfen

```bash
docker compose ps
docker compose logs --tail=60 web
curl -sS -I http://127.0.0.1:8000/
```
