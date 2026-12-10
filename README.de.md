# Scan page audit

[English](README.md) · [简体中文](README.zh-CN.md) · Deutsch

Ich nutze eine CSV, um für jede gedruckte Seite ein Bild auszuwählen. Das Audit prüft meine Auswahl gegen eine bekannte Seitenzahl und eine aufrechte Bildgröße. Es kann außerdem nummerierte PNGs und einen Kontaktbogen in Lesereihenfolge schreiben.

Ich habe diese Befehle im Wurzelverzeichnis des Repositorys unter macOS mit Python 3.9.6 und Pillow 11.3.0 getestet. In den Beispielen verwende ich den System-Interpreter. Um einen anderen Interpreter zu nutzen, exportiere ich seinen Pfad in `PYTHON`. Das Audit braucht Pillow mit Unterstützung für Rotation, Resampling, PNG und JPEG. Um die Beispiele neu zu zeichnen, brauche ich Pillow 10.1 oder neuer mit FreeType für die skalierbare Standardschrift.

## Die fehlerhafte Auswahl ausprobieren

```sh
"${PYTHON:-/usr/bin/python3}" audit_pages.py page-map-faults.csv --pages 4 --size 480x640 --review-dir review-faults
```

Ich erwarte Exit-Status 1 und drei Funde. Seite zwei ist 401 Pixel breit, Seite drei fehlt und Seite vier verwendet grobe JPEG-Kompression. In `review-faults/contact-sheet.jpg` bleibt der dritte Platz leer. Die schiefe Überschrift auf Seite eins ist sichtbar, obwohl diese Seite die Größenprüfung besteht.

## Die korrigierte Auswahl ausprobieren

```sh
"${PYTHON:-/usr/bin/python3}" audit_pages.py page-map.csv --pages 4 --size 480x640 --review-dir review-fixed
```

Ich bekomme `4 expected pages, 4 selected, 0 findings` und Exit-Status 0. Die CSV führt Seite vier zuerst auf. In `review-fixed/page-004.png` steht sie nach einer Drehung um 90 Grad im Uhrzeigersinn richtig herum. Ich schaue mir die nummerierten PNGs in voller Größe an, um fehlende Markierungen, eine schiefe Seite oder die falsche Seite auf einem Platz zu finden. [Durchgearbeitete visuelle Prüfung](visual-review.md) und [Dateigrößen der Beispiele](size-budget.md).

## Einen anderen Satz prüfen

Ich speichere die Zuordnung als UTF-8-CSV mit der Kopfzeile `page,image,rotate_cw`. Jede Zeile hat eine gedruckte Seitennummer, einen Bildpfad und eine Drehung im Uhrzeigersinn um 0, 90, 180 oder 270 Grad. Leerzeichen, die zu einem Dateinamen gehören, behalte ich, und Felder mit Komma setze ich in Anführungszeichen. Relative Pfade beginnen im Verzeichnis der CSV.

Ich verwende PNG- oder JPEG-Dateien mit einem einzigen Frame. Für `--pages` gebe ich die Gesamtzahl aus dem Original an, einschließlich einer fehlenden letzten Seite. Für `--size` gebe ich die erwartete Breite und Höhe in Pixeln an, nachdem sowohl die EXIF-Orientierung des Bildes als auch die Drehung aus der CSV angewendet wurden.

Einen Fund bekomme ich für eine fehlende oder doppelte Seite, eine mehrfach verwendete Datei, ein nicht lesbares Bild oder eine abweichende Größe. Eine JPEG-Warnung bedeutet, dass der Mittelwert der Quantisierungstabelle 0 über 60 liegt. Anhand dieser Warnung entscheide ich, wo ich nach verlorenen Details suche. Das Audit kann eine vertauschte Seite nicht erkennen und die Lesbarkeit nicht messen.

Für jeden Export nutze ich ein neues Verzeichnis. Ein Kontaktbogen fasst bis zu 896 Seiten. Ich kann `--review-dir` weglassen, um die Prüfung erneut auszuführen, ohne Dateien zu schreiben. Status 1 meldet Funde aus einer lesbaren Zuordnung. Status 2 bedeutet, dass der Befehl nicht abgeschlossen werden konnte, zum Beispiel weil die Zuordnung nicht lesbar war oder das Ausgabeverzeichnis schon existierte.

## Die Tests ausführen und die Beispiele neu zeichnen

```sh
tests/run.sh
```

Ich führe die Tests offline mit einer POSIX-Shell und einem beschreibbaren temporären Verzeichnis aus. Die CSV- und Kommandozeilentests nutzen die Standardbibliothek. Der Runner meldet, wie viele Bildtests er überspringt, wenn dem installierten Python die für das Audit nötige Pillow-Unterstützung fehlt.

Die Lampenanleitung, die Diagramme und die Stiftmarkierungen habe ich im beiliegenden Skript gezeichnet. Um alle sieben Kandidaten neu zu erzeugen, gebe ich ihm ein neues Verzeichnis.

```sh
"${PYTHON:-/usr/bin/python3}" draw_samples.py review-drawings
```
