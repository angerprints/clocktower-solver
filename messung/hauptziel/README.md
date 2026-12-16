# Auswerte-Skripte für das Hauptziel (Dämon finden)

Alle Skripte lesen die Ausgabe von `messung/dmeas.py` (eine JSON-Zeile je Partie). Aufruf immer aus dem Repo-Wurzelordner.

| Skript | Aufruf | Zeigt |
|---|---|---|
| `messung/dmeas_bericht.py` | `python3 messung/dmeas_bericht.py NEU.jsonl [ALT.jsonl]` | **Die Standard-Auswertung** (Patrick, 15.11.2026): alle Partien, ohne und mit Chaos-Lüge; mit zweiter Datei auch neu vorn / nicht mehr vorn |
| `ana.py` | `python3 messung/hauptziel/ana.py DATEI` | Dämon vorn, unter den ersten 2/3, Durchschnitt, warum verfehlt |
| `cmp.py` | `python3 messung/hauptziel/cmp.py ALT NEU` | Vergleich zweier Läufe, Partie für Partie (kürzere Länge zählt) |
| `cal.py` | `python3 messung/hauptziel/cal.py DATEI` | Kalibrierung: erwartete gegen wirkliche Dämonen, nach Prozent-Stufe und nach Behauptung |
| `byinfo.py` | `python3 messung/hauptziel/byinfo.py DATEI` | Kalibrierung nach Behauptungsgruppe (nachts / erste Nacht / ohne Info) und Partielänge. Gruppen nur für Trouble Brewing eingetragen |
| `miss.py` | `python3 messung/hauptziel/miss.py DATEI` | Wo der Dämon verfehlt wird: Gruppe des Dämons gegen Gruppe des Vordersten. Gruppen nur für Trouble Brewing eingetragen |
| `lies.py` | `python3 messung/hauptziel/lies.py SKRIPT DATEI` | Spielt die Partien nach und ordnet jede nach den Lügen der Guten (keine, versteckt, Chaos); schreibt `DATEI.kinds.json`. Nur für alte Dateien ohne Feld `lie` nötig |
| `kv.py` | `python3 messung/hauptziel/kv.py ALT.json NEU.json` | Korpus-Vergleich: Weltenzahl, geänderte Prozente, anderer Sitz vorn, größte Verschiebungen |
| `why2.py` | `python3 messung/hauptziel/why2.py BRETT…` | Für Korpus-Bretter: Welten gruppiert nach Dämon, Außenseiter-Zahl und Schergen, mit und ohne Taschen-Gewicht |

## Grundmessungen in `messung/daten/hauptziel/`

Gegen diese Dateien vergleichen, statt neu zu messen. Der Dateiname nennt Skript, Zahl der Partien (ab Seed 0, 7–10 Spieler, 4 Nächte) und den Commit.

| Datei | Stand | Dämon vorn |
|---|---|---|
| `TB_600_968d815.jsonl` | **main heute: Der Simulator-Dämon tötet nachts zu 95 % einen Guten** (19.11.2026; andere Partien als vorher, Morgen mit 3 Lebenden: Dämon vorn 129 von 198) | 365 von 600 |
| `BMR_450_968d815.jsonl` | dito (Morgen mit 3 Lebenden: 48 von 112) | 206 von 450 |
| `SV_150_968d815.jsonl` | dito (Morgen mit 3 Lebenden: 42 von 67) | 105 von 150 |
| `TB_600_91c9e69.jsonl` | grundlose Lügen selten (2 % der guten Spieler) (18.11.2026; andere Behauptungen als vorher, Morgen mit 3 Lebenden: Dämon vorn 153 von 214) | 376 von 600 |
| `BMR_450_91c9e69.jsonl` | dito, mit „nur die eigene Wahl bindet“ (Morgen mit 3 Lebenden: 77 von 126) | 240 von 450 |
| `SV_150_91c9e69.jsonl` | dito (Morgen mit 3 Lebenden: 46 von 65) | 107 von 150 |
| `TB_600_933f915.jsonl` | Heilige darf hängen, grundloser Lügner erfindet passend (17.11.2026; Morgen mit 3 Lebenden: 147 von 214) | 356 von 600 |
| `BMR_450_933f915.jsonl` | dito (Morgen mit 3 Lebenden: 72 von 126) | 234 von 450 |
| `SV_150_933f915.jsonl` | dito (Morgen mit 3 Lebenden: 38 von 65) | 98 von 150 |
| `TB_600_b67f464.jsonl` | Preis nach der Behauptungswelt (17.11.2026) | 375 von 600 |
| `BMR_450_b67f464.jsonl` | dito | 238 von 450 |
| `SV_150_f2edd2f.jsonl` | dito (Stand f2edd2f; TB und BMR dort in Stichproben von 80 und 50 Partien gleich wie b67f464) | 98 von 150 |
| `TB_600_d0a36ac.jsonl` | böse Bluffer melden Zeilen (16.11.2026) | 344 von 600 |
| `BMR_450_d0a36ac.jsonl` | dito | 215 von 450 |
| `SV_150_d0a36ac.jsonl` | dito | 98 von 150 |
| `TB_600_47b76b9.jsonl` | Lügner schweigt, Bluffer stumm | 405 von 600 |
| `BMR_450_3fb6236.jsonl` | Lügner schweigt, Bluffer stumm | 270 von 450 |
| `SV_150_3fb6236.jsonl` | Lügner schweigt, Bluffer stumm | 106 von 150 |
| `TB_1500_9114cfc.jsonl` | Taschen-Gewicht, Lügner verrät noch seine Zeilen | 994 von 1.500 |
| `BMR_450_de350b0.jsonl` | Taschen-Gewicht Stufe 2 | 269 von 450 |
| `SV_150_9114cfc.jsonl` | Taschen-Gewicht | 108 von 150 |

Seit 47b76b9 schweigt der grundlose Lügner. Seit d0a36ac melden böse Bluffer, was ihr behaupteter Charakter in der Welt der Behauptungen erführe (`tests/claims.py`, `told_table`); `dmeas.py` schreibt die Zahl dieser Zeilen ins Feld `bluffed`. Seit b67f464 kostet eine erfundene Zeile 0,7, wenn sie zu den Behauptungen am Tisch passt, sonst 0,2; Entscheidungen kosten nichts, außer „wurde zu X“ und „war besessen“ (seit f2edd2f). Seit 933f915 darf das Dorf eine echte Heilige hängen (die Partie endet dann), und der grundlose Lügner meldet die Zeilen seines behaupteten Charakters; damit sind die Partien andere als in den älteren Dateien. Seit 91c9e69 lügt ein guter Spieler nur noch mit 2 % grundlos (vorher jede Lüge eines Bürgers, ein Drittel der Partien); die Behauptungen sind daher andere. Seit 968d815 wählt der Simulator-Dämon nachts zu 95 % einen guten Spieler (`tests/simulate.py`, `GOOD_VICTIM_SHARE`); vorher war jeder sechste Nachttod ein Scherge. Die Partien sind daher andere, die Zahlen nicht mit den älteren Dateien vergleichbar. Neue Solver-Änderungen gegen die 968d815-Dateien messen, auch mit `final3.py` (Morgen mit genau 3 Lebenden). Versuche zu Chaos-Lügen: `gute_luegen.py`, `unsure_preis.py`, `vgl3.py`. Die Versuche zum Preis liegen in `versuche/` (`variante.py`, `vergleich.py`; sie stammen von vor b67f464).

Ein Lauf: `python3 messung/dmeas.py TB OUT.jsonl 0 600 4` (etwa 25 bis 60 Minuten, im Hintergrund starten). Seit dem 14.12.2026 sind stille Nächte und überstandene Tage eingetragen, wie die Seite sie kennt (Patricks Entscheidung); mit `untold` als sechstem Argument misst er wie bis a1fcfd5.

## Gleichstände (seit 11.12.2026)

`dmeas_bericht.py` und `final3.py` nennen neben „Dämon vorn“ auch „Gleichstand anteilig“ (Patrick, 11.12.2026): Stehen zwei Sitze gleich oben, zählt der Dämon halb, bei allen auf 0 % nur zu seinem Anteil am Tisch. Grundlage 968d815, anteilig: Trouble Brewing 351,5 von 600 (letzte drei 124,1 von 198), Bad Moon Rising 196,8 von 450 (46,5 von 112), Sects & Violets 102,6 von 150 (41,5 von 67).

Grundlage a1fcfd5, stille Nächte eingetragen, anteilig: Trouble Brewing 356,7 von 600 (128,1 von 198), Bad Moon Rising 203,9 von 450 (51,6 von 112), Sects & Violets 94,6 von 150 (37,5 von 66). Seit 8096544 spielt der Simulator Patricks Tischverhalten (`TOWN_FINDS_EVIL` in `tests/simulate.py`, `DEMON_TAKES_INFO` in `tests/claims.py`), seit dem 16.12.2026 kennt der Solver die Info-Bluffs des Dämons (`demon_bluff_odds`); die Partien sind andere. Grundlage dafür (stille Nächte eingetragen, anteilig): Trouble Brewing 429,5 von 600 (letzte drei 160,1 von 208), Bad Moon Rising 213,9 von 450 (58,6 von 107), Sects & Violets 100,2 von 150 (42,5 von 67). Versuche dazu: `daemon_info.py` (im Speicher, fester Faktor oder `auto`), `daemon_info_gegenprobe.py` (Simulator-Dämon und Solver getrennt einstellbar), `opferwahl.py` (Opferwahl, verworfen).
