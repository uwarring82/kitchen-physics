# Cookidoo am Mac · erster Lese- und Schreibversuch

**Vorbereitet am 28. Dezember 2026.** Die Simulation läuft ohne Cookidoo-Konto. Die Live-Funktionen sind noch nicht mit einem echten Konto erprobt. Ziel ist eine einzelne neue Kreation, deren Inhalt wir in Python zurücklesen und anschließend auf dem iPhone und dem TM7 wiedererkennen. Der TM7 braucht dabei nichts zu kochen.

## 1. Vor dem Versuch

- Im bestehenden Konto den Abostatus und die Funktion **Meine Kreationen** prüfen. Das Skript registriert niemanden, aktiviert kein Probeabo und löst keine Zahlung aus. [Vorwerk Deutschland](https://support-de.vorwerk.com/hc/de/articles/33071555356818-Welche-verschiedenen-Cookidoo-Abos-gibt-es) nennt für das einmalige dreimonatige TM7-Probeabo den Kauf und die Aktivierung sowie den Neukundenstatus ohne laufendes oder früheres Bezahlabo. Ein aktives Abo allein belegt keine Schreibberechtigung.
- Nur die berechtigte Person meldet sich an. Ein privates Testrezept kann auf allen Geräten dieses Kontos erscheinen. Im Haushalt vorher abstimmen und keine Zugangsdaten teilen.
- [cookidoo-api 0.19.0](https://pypi.org/project/cookidoo-api/0.19.0/) ist ein inoffizieller Python-Client. Die [deutschen Nutzungsbedingungen](https://cookidoo.de/consent/web/documents/de-DE/latest/tos) behandeln Konten und Zugangsdaten in § 1.1, beschränken Inhaltsdownloads in § 1.3.6 und beschreiben eigene Kreationen in § 2. Die Nutzung eines Python-Clients ist dort nicht ausdrücklich freigegeben. Nur bei zulässigem Zugriff online testen. Im Zweifel bei der lokalen Simulation und der offiziellen Oberfläche bleiben.
- Im aktuellen Projektordner auf dem Mac mit [Python 3.12 oder neuer](https://www.python.org/downloads/macos/) starten. Die vorhandene MEATER-Umgebung bleibt unverändert. Beim ersten Start benötigt die Installation in `.venv-cookidoo` Internet.

## 2. Simulation ohne Anmeldung

```bash
git pull --ff-only
bash cookidoo.sh
```

Der erste Befehl aktualisiert einen vorhandenen Git-Klon. Bei einem frisch heruntergeladenen ZIP entfällt er. Die Ausgabe muss mit **SIMULATION** gekennzeichnet sein. Das Beispiel enthält eine Portion Wasser und einen Textschritt ohne Heiz-, Zeit- oder Rührbefehl. Die Bibliothek sendet bei der Simulation keine Anfragen an Cookidoo.

## 3. Konto lesen

```bash
bash cookidoo.sh check
```

E-Mail und Passwort nur in den beiden verdeckten lokalen Terminalabfragen eingeben. Der Python-Client verarbeitet die Eingaben zur Anmeldung bei Cookidoo Deutschland. Das Skript speichert weder Zugangsdaten noch Sitzungstoken. Keine Anmeldedaten, Screenshots mit Kontoinformationen oder Rohantworten in Chat, Git oder Issues einfügen.

Erwartet werden eine erfolgreiche Anmeldung und zwei Ja/Nein-Angaben zu aktivem Abo und verknüpftem TM7. Das Skript fragt keine bestehenden Rezepte, Wochenpläne oder Einkaufslisten ab. Die Geräteangabe belegt die Kontoverknüpfung. Sie sagt nichts darüber aus, ob der TM7 gerade online ist. Bei einer Abweichung zunächst den Kontostand in der App prüfen.

## 4. Optional genau eine Kreation anlegen

```bash
bash cookidoo.sh create
```

Nach erneuter Anmeldung und zwei positiven Prüfungen erscheint eine Vorschau mit dem Titel `Kitchen Physics Test <Code>`. Nur die exakte Eingabe von `ANLEGEN <Code>` mit dem angezeigten Code löst den Versuch aus. Enter allein bricht ab. Der Client fordert `PRIVATE` an. Die Bibliothek kann bei fehlender Statusangabe diesen Wert ergänzen. Prüfe deshalb die Sichtbarkeit in der App.

Der [Client](https://github.com/miaucl/cookidoo-api/blob/0.19.0/cookidoo_api/cookidoo.py#L1711-L1783) legt zuerst einen neuen Eintrag an, füllt ihn und liest ihn zurück. Unser Skript ruft ausschließlich diese neue ID ein zweites Mal ab. Es prüft Identität, Titel, Zutat, Schritt und Portion. Es hat keine Funktion zum Löschen, Teilen oder Bearbeiten bestehender Rezepte.

**Bei Abbruch oder Zeitüberschreitung** kann bereits ein unvollständiger Eintrag existieren. Nicht erneut absenden. Titel und UTC-Startzeit stehen ab dem Schreibversuch in `runs/cookidoo-attempt.txt`. Die Datei blockiert einen zweiten Versuch in diesem Projektordner, auch nach einem Fehler. Andere Klone kennen diese Sperre nicht. In der App nach dem exakten Titel suchen. Falls gewünscht, ausschließlich den geprüften Testeintrag später manuell entfernen.

## 5. Drei Ergebnisse getrennt erfassen

| Beobachtung | Kriterium |
| --- | --- |
| Python | Zweiter Abruf mit gleicher ID und korrektem Inhalt |
| iPhone | Exakter Titel und Text in „Meine Kreationen“ |
| TM7 | Derselbe Eintrag unter den eigenen Kreationen im selben Konto |

Zeitpunkt des ersten Erscheinens auf jedem Gerät möglichst mit derselben Uhr festhalten. Nach 60 Sekunden und nach fünf Minuten erneut prüfen. Fehlende Einträge als „bis dahin nicht sichtbar“ protokollieren. Die [Rezeptübergabe und die Synchronisation eigener Kreationen](tm7.md#what-the-sources-establish) sind unterschiedliche Funktionen. Das Ergebnis prüft die Cloud-Synchronisation. Für eine Aussage über lokales WLAN gilt weiterhin [Versuch D](handoff-2026-12-27.md#can-wi-fi-alone-carry-a-fresh-tm7-status-update).

## Reproduzierbare Softwareprüfung

Nach der Simulation laufen die zusätzlichen Tests mit folgendem Befehl.

```bash
.venv-cookidoo/bin/python -m unittest discover -s checks -p test_cookidoo.py -v
```

Die Tests prüfen unter anderem die Datenumwandlung der festgelegten Bibliotheksversion mit simulierten Antworten, Abbruch, Doppelausführung und Fehlerausgaben. Die GitHub-Prüfung benötigt keine Kontodaten. Sie kann weder das aktuelle Anmeldeverfahren beim Anbieter noch die Synchronisation mit einem realen TM7 bestätigen.
