# Break Bread

Break Bread ist eine Web-App, mit der Gruppen ihr gemeinsames Mittagessen organisieren können. Das Projekt entsteht im Kurs Software Engineering Processes mit Python und Django.

## Aktueller Stand

Bisher sind folgende Funktionen umgesetzt:

- Registrieren, anmelden und abmelden
- Gruppen erstellen und Namen bearbeiten
- Gruppen über einen Einladungscode beitreten
- Mitglieder einer Gruppe anzeigen
- Gruppen verlassen

Nur Mitglieder können auf ihre Gruppen zugreifen. Verlässt das letzte Mitglied eine Gruppe, wird diese gelöscht.

Die Oberfläche ist aktuell einfach gehalten. Restaurantverwaltung und Abstimmungen sind als nächste Erweiterungen geplant.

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

Beim letzten automatisierten Durchlauf waren alle 32 Tests erfolgreich.

Für einen manuellen Test werden zwei Konten benötigt. Das zweite Konto kann in einem privaten Browserfenster verwendet werden:

1. Erstes Konto registrieren und eine Gruppe erstellen.
2. Einladungscode kopieren.
3. Zweites Konto registrieren und mit dem Code beitreten.
4. Prüfen, ob beide Mitglieder angezeigt werden.
5. Gruppennamen ändern und die Änderung bei beiden Konten prüfen.
6. Mit dem zweiten Konto die Gruppe verlassen. Der Zugriff auf die Gruppe darf danach nicht mehr möglich sein.
7. Mit dem letzten Mitglied die Gruppe verlassen. Die Gruppe muss gelöscht werden.
8. Abmelden und prüfen, ob die Gruppenliste eine Anmeldung verlangt.

## Projektstruktur

| Ordner       | Inhalt                                 |
| ------------ | -------------------------------------- |
| `accounts/`  | Registrierung, Anmeldung und Abmeldung |
| `groups/`    | Gruppen und Mitgliedschaften           |
| `config/`    | Django-Einstellungen und zentrale URLs |
| `templates/` | HTML-Vorlagen                          |
| `static/`    | CSS                                    |

Die SQLite-Datenbank wird lokal erstellt. Sie wird zusammen mit der virtuellen Umgebung und den Python-Cache-Dateien über `.gitignore` vom Repository ausgeschlossen.

# Nächster Push

cd /Users/pegdev/Projects/sep-break-bread

git add static/css/style.css templates/
git diff --cached --stat
git commit -m "Frontend strukturieren: Header, Navigation und Gruppenansichten"
git push
