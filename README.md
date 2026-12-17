# Break Bread

Wo gehen wir heute Mittag essen? Mit Break Bread kann eine Gruppe ihre Restaurantideen an einem Ort sammeln. Die App entsteht im Kurs Software Engineering Processes. Wir verwenden Python, Django und SQLite.

## Was schon funktioniert

Nach der Registrierung meldest du dich mit deinem Benutzernamen an. Unter **Meine Gruppen** kannst du eine Gruppe erstellen, ihr ein Bild geben und den Einladungscode weitergeben. Wer den Code eingibt, tritt der Gruppe bei und sieht die Mitglieder.

In der Gruppe findest du **Restaurants verwalten**. Alle Mitglieder können Restaurants hinzufügen, bearbeiten und löschen. Name und Küche sind Pflichtfelder. Adresse und Website kannst du ergänzen.

Wenn das letzte Mitglied austritt, werden die Gruppe und ihre Restaurantliste gelöscht.

## Wie wir die Restaurants speichern

Jede Gruppe hat eine eigene Liste. Zwei Gruppen können also beide ein «Café Zürich» eintragen. Innerhalb derselben Gruppe würde «CAFÉ ZÜRICH» aber einen zweiten Eintrag für dasselbe Restaurant ergeben. Darum speichert das [Modell](restaurants/models.py) zusätzlich zum angezeigten Namen eine einheitliche Schreibweise in `name_key`. Die Datenbank erlaubt jede Kombination aus Gruppe und `name_key` nur einmal.

Beim Öffnen einer Liste prüft [get_group_for_member](groups/access.py) die Mitgliedschaft. Auch beim Bearbeiten und Löschen sucht Django das Restaurant nur in dieser Gruppe. Wer eine fremde ID in die URL einsetzt, bekommt eine 404-Seite.

Gruppenbilder liegen lokal in `media/groups/`. Wer die Bildadresse kennt, kann das Bild auf dem Entwicklungsserver direkt öffnen.

## Was noch offen ist

1. Zuerst die offenen Aufgaben im Team verteilen und den [Ablauf mit zwei Konten](#tests) testen. Fehler mit den Schritten zum Nachstellen festhalten.
2. Für die Abstimmungen klären, ob man seine Stimme ändern darf, was bei Gleichstand passiert und wann sich ein Restaurant löschen lässt.
3. Vor der Veröffentlichung den Zugriff auf Gruppenbilder einschränken und klären, was mit ersetzten Bildern passiert.
4. Vor der Abgabe die Installation auf einem zweiten Rechner ausprobieren und die Anleitung ergänzen.

## Voraussetzungen

- Python 3.12 oder neuer
- Git

## Installation

Repository herunterladen:

```bash
git clone git@github.com:HubPeg/sep-break-bread.git
cd sep-break-bread
```

Virtuelle Umgebung erstellen und aktivieren:

**macOS / Linux**

```bash
python3 -m venv .venv
source .venv/bin/activate
```

**Windows PowerShell**

```powershell
py -m venv .venv
.venv\Scripts\Activate.ps1
```

Abhängigkeiten installieren und Datenbank anlegen:

```bash
python -m pip install -r requirements.txt
python manage.py migrate
```

## Starten

```bash
python manage.py runserver
```

Die Anwendung ist danach unter http://127.0.0.1:8000/ erreichbar.

Mit `Ctrl+C` wird der Server beendet.

## Tests

Automatisierte Tests ausführen:

```bash
python manage.py test
```

### Kurztest mit zwei Konten

Öffne für das zweite Konto ein privates Browserfenster.

1. Erstelle mit dem ersten Konto eine Gruppe mit Bild. Prüfe, ob das Bild in der Übersicht erscheint.
2. Tritt mit dem zweiten Konto per Einladungscode bei. Beide Konten sollten jetzt beide Mitglieder sehen.
3. Ändere den Gruppennamen und prüfe im anderen Fenster, ob die Änderung nach dem Neuladen sichtbar ist.
4. Erfasse zwei Restaurants, eines davon mit Adresse und Website. Versuche einen Namen nochmals in Grossbuchstaben einzugeben. Das Formular sollte den Eintrag ablehnen.
5. Bearbeite mit dem zweiten Konto ein Restaurant und lösche das andere. Prüfe beide Änderungen im ersten Fenster.
6. Kopiere die Adresse der Restaurantliste. Verlasse mit dem zweiten Konto die Gruppe und öffne die Adresse erneut. Du solltest eine 404-Seite sehen.
7. Verlasse mit dem ersten Konto ebenfalls die Gruppe. Die Gruppe und das letzte Restaurant sollten gelöscht sein. Nach dem Abmelden sollte die Gruppenübersicht zur Anmeldung führen.

## Projektstruktur

| Ordner       | Inhalt                                 |
| ------------ | -------------------------------------- |
| `accounts/`  | Registrierung, Anmeldung und Abmeldung |
| `groups/`    | Gruppen und Mitgliedschaften           |
| `restaurants/` | Restaurants der einzelnen Gruppen |
| `config/`    | Django-Einstellungen und zentrale URLs |
| `templates/` | HTML-Vorlagen                          |
| `static/`    | CSS                                    |

Die SQLite-Datenbank wird lokal erstellt. Sie wird zusammen mit der virtuellen Umgebung und den Python-Cache-Dateien über `.gitignore` vom Repository ausgeschlossen.
