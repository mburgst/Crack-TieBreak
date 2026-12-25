# Tie Break Ultimate onefile v07: Testliste für echte Hardware

Dateien: `release/onefile-v07/TieBreak-OurVersion-v07-onefile.d64` oder die `.prg`.
Ein einziges Programm, danach wird nichts mehr nachgeladen. Start: `LOAD"*",8,1` und `RUN`.

## Vor dem Test bitte notieren

- C64-Modell und Board (z. B. Brotkasten 250407, C64C 250469), PAL oder NTSC
- SID: 6581 oder 8580
- Laufwerk: 1541, 1541-II, 1571, 1581, SD2IEC, Pi1541, Ultimate/1541U, Kung Fu Flash o. ä., mit Firmware
- Steckmodule oder Speeder (JiffyDOS, Action Replay, Final Cartridge): besser ohne testen, sonst angeben
- Joystick in Port 2

Jede Zeile: **OK**, **Fehler** (was genau, ab welchem Bildschirm) oder **nicht getestet**.
Bei Fehlern hilft ein Handyfoto vom Bildschirm und die Angabe, ob ein Neustart mit
ausgeschaltetem Laufwerk hilft. Zum Speichern eine **beschreibbare Kopie** der Diskette nehmen,
nie das einzige Exemplar.

## 1. Laden und Menü

- [ ] Laden mit dem normalen KERNAL-Lader (dauert etwas), danach erscheint das Menü
- [ ] Menütasten T, 1, 2, 3, V, D reagieren je einmal pro Druck
- [ ] D: alle acht Anleitungsseiten, zurück mit RETURN, D, M, RUN/STOP, ← oder Feuer
- [ ] F1 startet das Spiel, Titelmusik normal

## 2. Spiel

- [ ] Ein Match gegen den Computer, Spieltempo normal (PAL und NTSC fühlen sich gleich schnell an)
- [ ] Doppel oder ein Match zu zweit, beide Joysticks (Port 1 und 2) steuern
- [ ] Mit Trainer an: F1 schaltet "Punkt nie verlieren" (Rahmen rot, grün, cyan),
      F3 gewinnt den laufenden Punkt (Rahmen weiß); Spielstand zählt richtig weiter
- [ ] Laufwerk während des Spiels ausschalten: Spiel läuft weiter (lädt nichts nach)

## 3. Speichern (beschreibbare Kopie)

- [ ] Ranking speichern und nach Aus/An wieder laden
- [ ] Turnier speichern und laden
- [ ] Schreibschutz drauf und speichern: verständliche Fehlermeldung, kein Absturz
- [ ] Mit V ein anderes Gerät (z. B. 9) wählen, dort speichern und laden

## 4. Sonderfälle

- [ ] NTSC-C64 (und alter NTSC-C64, falls vorhanden): Spieltempo richtig
- [ ] SD2IEC oder Pi1541: Laden und Speichern
