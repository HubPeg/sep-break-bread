# Break Bread

Break Bread ist eine Web-App für das gemeinsame Mittagessen. Man gründet eine Gruppe, sammelt Restaurants und stimmt ab, wo gegessen wird.

## Python-Version

Python 3.12 oder neuer (Django 6.1 braucht mindestens 3.12).

## Installation

```bash
git clone https://github.com/HubPeg/sep-break-bread.git
cd sep-break-bread
```

macOS / Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
```

Windows (PowerShell):

```powershell
py -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
```

Falls Windows das Aktivieren blockiert: einmal `Set-ExecutionPolicy -Scope CurrentUser RemoteSigned` ausführen und nochmals aktivieren.

## Starten

```bash
python manage.py runserver
```

Danach <http://127.0.0.1:8000/> öffnen. Beenden mit `Ctrl + C`.

## Features

| Nr. | Feature | Was man machen kann |
| --- | --- | --- |
| F1 | Konto und Gruppen | Registrieren und anmelden (mit Benutzername), Passwort mit Recovery-Code zurücksetzen, Profil bearbeiten, Konto löschen. Gruppe erstellen und bearbeiten, mit Einladungscode beitreten, Gruppe verlassen. |
| F2 | Restaurants | Restaurants mit Name, Küche, Gehzeit (max. 120 Min.) und Bild erfassen, bearbeiten und löschen. Restaurants aus einer Abstimmung können nicht gelöscht werden. |
| F3 | Abstimmung | Abstimmung für heute oder später mit mind. 2 Restaurants starten. Jede Person hat eine Stimme und kann sie ändern. Nach dem Datum ist die Abstimmung geschlossen und der Gewinner steht fest (bei Gleichstand mehrere). |
| F4 | Abstimmung abschliessen | Wer die Abstimmung erstellt hat, kann sie vorzeitig abschliessen. Danach kann niemand mehr abstimmen. |

Die Django-Admin-Seite wird nicht verwendet. Hochgeladene Bilder werden im Ordner `media/` gespeichert.

## Manueller Test

Man braucht zwei Konten, am einfachsten das zweite in einem privaten Browserfenster.

**F1 Konto und Gruppen**

1. Registrieren als `anna`. Danach erscheint die Profilseite mit dem Recovery-Code. Code notieren.
2. Abmelden und mit der E-Mail statt dem Benutzernamen anmelden. Das klappt nicht. Mit `anna` klappt es.
3. Abmelden, «Passwort vergessen?» wählen und mit dem notierten Code ein neues Passwort setzen. Ein zweites Mal mit demselben Code geht nicht mehr.
4. Im Profil Vor- und Nachname ändern. Eine leere E-Mail wird nicht gespeichert.
5. Gruppe `BWI Mittagsrunde` mit Bild erstellen. Die Gruppe hat einen Einladungscode.
6. Im privaten Fenster `ben` registrieren und mit einem falschen Code beitreten (Fehlermeldung), dann mit dem richtigen Code (klappt).

**F2 Restaurants**

7. Als `anna` drei Restaurants erfassen: `Pizzeria Roma`, `Thai Garden` und `Mensa`.
8. `pizzeria roma` nochmals erfassen. Das wird abgelehnt.
9. Ein Restaurant bearbeiten und `Mensa` löschen.

**F3 Abstimmung**

10. Neue Abstimmung mit nur einem Restaurant oder einem Datum in der Vergangenheit starten. Beides wird abgelehnt.
11. Abstimmung für heute mit `Pizzeria Roma` und `Thai Garden` starten.
12. `anna` stimmt für `Thai Garden`, `ben` für `Pizzeria Roma`. Es wird ein Gleichstand angezeigt.
13. `ben` ändert seine Stimme auf `Thai Garden`. Jetzt liegt `Thai Garden` vorne.
14. `Thai Garden` löschen. Das geht nicht, weil es in der Abstimmung vorkommt.

**F4 Abstimmung abschliessen**

15. Als `ben` hat die Abstimmung keinen Knopf zum Abschliessen.
16. Als `anna` auf «Abstimmung jetzt abschliessen» klicken und zuerst abbrechen. Die Abstimmung bleibt offen.
17. Nochmals abschliessen. Jetzt steht `Thai Garden` als Gewinner fest und niemand kann mehr abstimmen.

Dass eine Abstimmung nach ihrem Datum automatisch geschlossen ist, lässt sich von Hand nicht testen. Das prüfen die automatischen Tests (`ClosedPollTests`).

**Gruppe verlassen und Konto löschen**

18. `ben` verlässt die Gruppe. Danach kann er sie nicht mehr öffnen.
19. `ben` erstellt die Gruppe `Nur Ben` und löscht danach sein Konto. Die Gruppe wird mitgelöscht, `BWI Mittagsrunde` bleibt bei `anna` bestehen.

## Automatische Tests

```bash
python manage.py test
```

| Feature | Datei |
| --- | --- |
| F1 | `accounts/tests.py`, `groups/tests.py` |
| F2 | `restaurants/tests.py` |
| F3 und F4 | `polls/tests.py` |

## Ordner

| Ordner | Inhalt |
| --- | --- |
| `config/` | Einstellungen und URLs |
| `accounts/` | Konto, Login, Recovery-Code, Profil |
| `groups/` | Gruppen und Mitglieder |
| `restaurants/` | Restaurants |
| `polls/` | Abstimmungen und Stimmen |
| `templates/` | HTML-Seiten |
| `static/` | CSS und Bilder |