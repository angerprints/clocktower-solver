# Clocktower-Solver — Roadmap, neu bewertet

**Stand:** 25.12.2026 (Neubewertung vom 29.09.2026, seither fortgeschrieben)
**Projekt:** botc-solver (Tischhilfe, gehostet auf angerprints.github.io/clocktower-solver)
**Ausgangslage:** 959 Tests grün, 0 unmögliche Bretter auf Trouble Brewing, Bad Moon Rising, Sects & Violets und in allen fünf Charakter-Gates. solver.py nach dem Aufräumen 3.596 Zeilen.

Diese Neubewertung schaut über das Solver-Repo hinaus auf das ganze Projekt. Daraus kommt die größte Verschiebung.

---

## Sechs Befunde

### 1 · Es gibt zwei Solver für dasselbe Spiel

| | botc-solver (dieses Repo) | Solver im Einzelspieler-Spiel (`J:\dev\clocktower`) |
|---|---|---|
| Zweck | Hilfe für echte Partien am Tisch | Gehirn der Bots |
| Sprache | Python + JavaScript | Python |
| Skripte | TB, BMR, S&V + 5 experimentelle | nur TB |
| Spieler | 5–15, Stichproben vorhanden | 5–9, volle Aufzählung |
| Tiefe | Zeitleisten, Gift-/Trunkenheitsquellen, Charakterwechsel | Skelett-Welten (2.610 bei 7 Spielern) |
| Tempo | 127 ms Median auf voll geclaimten TB-Brettern, Sekunden auf frühen | 20 ms |

Die Roadmap des Spiels plant für v2: *„Zwei Schergen machen einen Solver-Umbau nötig: Stichproben statt vollständiger Aufzählung. Danach Bad Moon Rising und Sects & Violets."* Genau das kann botc-solver schon.

**Aber:** botc-solver ist kein Ersatz für das Bot-Gehirn. Die Bots fragen den Solver bei fast jeder Entscheidung, tausende Partien lang. Mit 127 ms und mehr pro Aufruf wäre der Selbstspiel-Harness um ein Vielfaches langsamer. Teilen lohnt sich beim **Regelwissen** (Charaktere, Nachtreihenfolge, Registrierung, Giftquellen), nicht beim Gehirn.

### 2 · Der Zirkelschluss lässt sich jetzt billig brechen

Alles an botc-solver wird gegen den eigenen Simulator geprüft, und der wurde zusammen mit dem Solver geschrieben. Mehrere Fehler dieser Sitzungen gab es nur, weil beide Seiten dieselbe falsche Annahme hatten.

Die Engine des Einzelspieler-Spiels ist eine **unabhängige** Trouble-Brewing-Umsetzung, zweimal auditiert (M8.4), 14 Testdateien. Jede Partie dort liefert die volle Wahrheit und das öffentliche Protokoll. Daraus wird ein Brett für botc-solver, und der muss die wahre Welt behalten.

Das sind tausende unabhängig gespielte Partien, ohne dass jemand etwas eintippt. Und es wirkt in beide Richtungen: Wo die beiden sich widersprechen, hat einer von beiden einen Regelfehler. Welcher, entscheidet das Lesen des Bretts, und das ist deine Stärke.

### 3 · Die Abdeckung war falsch eingeschätzt

Ich hatte „43 Charaktere übrig" gesagt. Gemessen:

```
Katalog:        83 Charaktere, 73 modelliert, 10 nicht
außerhalb:      mindestens 56 offizielle Charaktere gar nicht im Katalog
```

Wichtiger ist, was **auf deinen Skripten** fehlt:

| Skript | fehlt |
|---|---|
| Easter Trouble (AnqeR & Shellynax) | Oger, Marionette, Artist (nur aufgezeichnet) |
| Bad Moon Rising | Mastermind |
| Sects & Violets | Artist (nur aufgezeichnet) |

Preacher, Nightwatchman und Poppy Grower, die ich zuletzt vorgeschlagen hatte, stehen auf keinem deiner Skripte außer Whale Buffet.

### 4 · Der Solver hat kein Zuhause auf deinem Rechner

Unter `J:\dev` liegt nur `clocktower`, das Spiel. botc-solver existiert nur in diesem Container und als ZIP, das du von Hand auf GitHub hochlädst.

Der Container wurde in diesen Sitzungen zweimal zurückgesetzt, einmal gingen drei fertige Fehlerbehebungen verloren. Das ZIP-Hochladen hat die Verwirrung um den „fehlenden" Balloonist verursacht. Und du hast für das Spiel schon festgelegt, dass Dateien direkt in den Projektordner sollen statt als ZIP.

### 5 · Die Dokumentation ist ein Tagebuch

Im Projekt steht zum Solver kein einziges Dokument. Alles steckt in NEXT.md (2.454 Zeilen Sitzungsprotokoll) und README.md (4.606 Zeilen). Das Spiel dagegen hat saubere m-Dokumente. Dieses Dokument ist der erste Schritt dagegen.

### 6 · Die Website zählt frühe Bretter nicht exakt

Dein gespeichertes Farmer-Brett wurde per Stichprobe beantwortet: 417.546 Welten, Fehlermarge ±2 Punkte. Die Seite zählt nur bis 40.000 Welten exakt. Zum Spielen reicht das. Dringend ist es nicht.

---

## Die neue Reihenfolge

### Phase 0 — Zuhause und Auslieferung · *erledigt am 28.09.2026*

Der komplette Quellcode liegt jetzt im GitHub-Repo `angerprints/clocktower-solver`, nicht mehr nur in einem Container. GitHub Pages liefert die Seite aus `docs/` aus.

So wird ab jetzt veröffentlicht:

```
python tools/build_site.py      # baut docs/ neu
git add -A && git commit        # Quellcode und Seite zusammen
git push                        # nach ein bis zwei Minuten ist die Seite aktuell
```

Kein ZIP mehr, kein Hochladen von Hand. Ein Container-Reset kostet nichts mehr, weil alles auf GitHub liegt.

### Phase 1 — Der unabhängige Schiedsrichter · *erledigt am 28.09.2026*

`tools/engine_bridge.py` macht aus jeder Partie der Engine in `J:\dev\clocktower` ein Brett und aus ihrer Austeilung die wahre Welt. Die Engine wird dabei nur gelesen, nie verändert.

Zwei Modi: **grimoire** (jeder Sitz ehrlich, auch gestörte Information) prüft die Regeln, **tisch** (nur öffentliche Behauptungen, Böse bluffen) prüft das Werkzeug so, wie man es benutzt.

```
Ergebnis nach den Korrekturen:
  grimoire   300 Partien, 5 bis 9 Spieler, alle Komplexitäten   0 verworfen
  tisch      140 Partien mit bluffenden Bots                    0 verworfen
```

**Vier Regelfehler im Solver gefunden**, alle in Python und JavaScript behoben:

1. **Ein vergifteter Dämon tötet niemanden.** Eine ruhige Nacht konnte der Solver nur mit einem Schild vor dem Opfer erklären. Ein Giftmischer, der den eigenen Imp trifft, machte das Brett unmöglich. Jetzt trägt der Kill des Dämons seinen Täter. Gewichtet mit 0,05, weil das an deinem Tisch selten vorkommt. Damit bleibt ein behaupteter Mönch nach einer ruhigen Nacht zu 99,5 % echt statt vorher zu 100 %.
2. **Hat der Dämon getötet, muss er funktioniert haben.** Die Gegenrichtung von 1.
3. **Die Wahrsagerin bekommt auch für einen toten Dämon ein Nicken.** Der Solver fragte, wer in dieser Nacht als Dämon handelt. Nach einer Übernahme durch die Scharlachrote Frau war ein wahres „Ja" auf den hingerichteten Imp für ihn unmöglich.
4. **Ein Liebchen macht *einen* Spieler betrunken, nicht alle.** Die Planung der Störungen behandelte jede kostenlose Quelle so, als träfe sie jeden, den sie erreichen kann. Das stimmt für den Trunkenbold und den Minnesänger. Liebchen, Vigormortis und Schläger wählen aber genau einen. Nach dem Tod eines Liebchens galt deshalb die ganze Stadt als betrunken, und „der Dämon hat funktioniert" (Punkt 2) war unmöglich. Aufgefallen ist das an vier S&V-Partien des eigenen Simulators, nicht an der Engine. Punkt 2 hat den alten Fehler nur sichtbar gemacht. Das Brett, das im ersten Commit von 268 auf 76 Welten fiel, hat wieder 268. Die 76 waren dieser Fehler, keine Erkenntnis.

Dazu ein Fehler, den ich beim Beheben selbst eingebaut und wieder entfernt habe: Die neue Erklärung für ruhige Nächte ohne Giftquelle verdrängte in der auf 24 Kombinationen begrenzten Suche die echte Geschichte.

**Offene Designfrage:** Der Solver nimmt an, dass das Spiel weiterläuft. Stirbt der Dämon ohne Nachfolger oder wird eine funktionierende Heilige hingerichtet, ist das Brett für ihn unmöglich, obwohl das Spiel einfach vorbei ist. Während einer Partie stimmt die Annahme. Wer ein fertiges Spiel nachträglich eingibt, bekommt „unmöglich". Die Brücke schneidet deshalb das Spielende ab.

**Gegenrichtung noch offen:** Ob die Engine Regelfehler hat, die der Solver findet. In 440 Partien hat keine einzige Abweichung auf einen Fehler der Engine gezeigt. Alle Treffer lagen beim Solver oder in der Brücke.

### Phase 2 — Deine Skripte vollständig · *erledigt am 29.09.2026*

1. **Oger** und **Marionette** · *erledigt am 28.09.2026.* Easter Trouble ist bis auf den Artist vollständig.
2. **Mastermind** · *erledigt am 29.09.2026.* Bad Moon Rising ist vollständig.
3. **Sects & Violets:** die 22 von 1000 Simulator-Partien, die der Solver verwarf, und **Mutant**, **Cerenovus**, **Savant** · *erledigt am 29.09.2026.* Alle drei Grundskripte sind komplett, nur der Artist bleibt „aufgezeichnet".
4. Artist bleibt „aufgezeichnet": Seine Frage ist frei formuliert und lässt sich nicht als Regel prüfen.

**Sects & Violets aufgeräumt.** Die 22 Fehlfälle waren kein einzelner Fehler, sondern ein Muster: Mehrere Charaktere verändern in derselben Partie, wer was ist (Schlangenbeschwörer, Grubenweib, Barbier, Fang Gu, Farmer, Oger), und der Solver hat alle Nächte auf einmal betrachtet. Ein Barbier-Tausch in Nacht 3 sah dann nicht, dass der Schlangenbeschwörer in Nacht 2 schon getauscht hatte. Neu: Sind zwei oder mehr dieser Charaktere im Spiel, baut der Solver die Geschichte **Nacht für Nacht** auf. Jede Regel sieht dabei, was die anderen vor ihr getan haben, aber nicht ihre eigenen früheren Änderungen. Aussortiert wird erst ganz am Ende. Mit nur einem solchen Charakter läuft der alte, schnellere Weg.

Dabei gefunden und in Python und JavaScript behoben:

- *Solver:* Der Mathematiker zählt nur **lebende** gestörte Spieler. Zwei Schlangenbeschwörer-Tausche hintereinander sehen einander. Ein Barbier, den das Grubenweib erschaffen hat, zählt als Barbier. Ein getauschter Dämon behält beim Barbier-Tausch seine böse Seite. Die Vigormortis vergiftet nur für Schergen, die sie **selbst getötet** hat. In der Nacht, in der ein Liebchen stirbt, muss der Dämon nicht getötet haben. Ein wahres Ergebnis unter dem Vortox ist erklärt, wenn der Vortox aus ist **oder** die Quelle gestört war (vorher nur das Erste). Die Geschichten einer Welt waren nicht nach Zeit sortiert, eine spätere Änderung konnte eine frühere überschreiben.
- *Simulator:* Tötet der Fang Gu einen Außenseiter, springt er (vorher fehlte das ganz). Der Barbier tauscht nur Lebende, auch bei einem Tod in der Nacht. Der Philosoph handelt ab Nacht 2 an der Stelle seines neuen Charakters. Das Grubenweib macht keinen Dämon zu etwas anderem. Tote bekommen keine gestörten Informationen mehr.

Geprüft: 2000 S&V-Partien mit 7 bis 11 Spielern und 4 Nächten, keine verwirft die Wahrheit, der Fang Gu springt dabei über 10-mal. TB, BMR und Easter: je 0 von 2000, auch mit 5 Nächten. Engine: 300 Grimoire-Partien und 70 Tisch-Partien mit Bot-Hirn, 0 verworfen. Sieben gespielte Partien liegen jetzt als feste Bretter im Korpus, Python und JavaScript stimmen auf allen 783 Welten überein. **Offen:** Mit 5 Nächten verwirft der Solver genau eine von 2000 S&V-Partien (Seed 181), noch nicht untersucht.

**Mutant, Cerenovus, Savant.** Alle drei waren bisher „nicht modelliert" oder „nur aufgezeichnet". Jetzt:

- **Mutant:** Er darf nicht sagen, dass er ein Außenseiter ist, sonst wird er vielleicht hingerichtet. Also steht er **immer hinter einem Townsfolk-Claim**, und das kostet die Welt nichts. Vorher baute der Solver eine Welt mit Mutant nur, wenn jemand „Mutant" behauptete, also genau dann, wenn der Mutant es nie tut. Gemessen an 60 S&V-Partien mit 7 bis 9 Spielern: Auf dem Sitz des echten Mutanten stieg die Wahrscheinlichkeit „Mutant" von 0 % (17 von 18 Partien) auf 17 % im Mittel, und kein Brett ist mehr ohne Welten (vorher 6 von 60). Der Dämon steht im Median auf Rang 1 statt 2. **Preis:** Viele S&V-Bretter haben jetzt mehr legale Welten, eines 7.320 statt 1.104. Das Lösen dauert im Mittel 6,8 statt 2,9 Sekunden, einzelne Bretter über 40 Sekunden.
- **Savant:** Die zwei Sätze bleiben Freitext. Zusätzlich kann jeder Satz in einer von neun prüfbaren Formen eingegeben werden: „X ist böse", „X ist gut", „X und Y sind auf derselben Seite", „auf verschiedenen Seiten", „X ist der C", „C ist im Spiel", „C ist nicht im Spiel", „es gibt N Außenseiter", „der Dämon ist einer von …". Sind beide Sätze so eingegeben, wird das Paar gewogen: Genau einer war wahr, unter dem Vortox beide falsch, ein gestörter Savant kann alles hören. Fehlregistrierung (Einsiedler, Spion) ist erlaubt. Der Simulator lässt den Savant jetzt jeden Tag fragen: 538 gewogene Paare in 1000 Partien, keines verwirft die Wahrheit. Zur Gegenprobe wurde je ein Paar in zwei gleiche Sätze verfälscht, dann verwirft der Solver 120 von 201 Brettern (der Rest ist mit Gift oder Vortox erklärbar).
- **Cerenovus:** Die Besessenheit selbst hinterlässt keine Spur. Drei Dinge sieht der Tisch aber: eine Hinrichtung wegen gebrochener Besessenheit (gab es schon), die neue Zeile **„war besessen davon, X zu sein"**, die der Gewählte selbst sagt und die einen lebenden Cerenovus in jener Nacht belegt, und einen guten Spieler, der etwas Falsches behauptet. Diese Lüge kostet in einer Welt mit lebendem Cerenovus 0,25 statt 0,02, höchstens eine pro Nacht. Das wirkt, wenn der Sitz als „unsicher" markiert ist.

**Offen:** Zwei seltene S&V-Partien verwirft der Solver noch, beide mit einem Philosophen, der den Schlangenbeschwörer nahm und tauschte, während der echte Beschwörer in derselben Nacht auch tauschte (Seed 836 bei 4 Nächten, vermutlich auch Seed 181 bei 5 Nächten). Die Regeln sind dort selbst unklar: Endet die Trunkenheit des echten Beschwörers, sobald der Philosoph kein Philosoph mehr ist?

**S&V schneller (29.09.2026).** Gemessen an 30 gespielten S&V-Brettern mit 7 bis 11 Spielern, so wie die Seite sie im Browser rechnet: **98,6 → 65,3 Sekunden** gesamt. Die schwersten Bretter: 30 → 19 bis 21 s, 21 → 11 s, 13 → 6 s. Kein Ergebnis hat sich verändert, geprüft Brett für Brett im Korpus und an allen exakt gerechneten Messbrettern.

- *Nacht für Nacht nur, wo es nötig ist:* Ob die langsame Nacht-für-Nacht-Rechnung läuft, entschied das Skript. Auf S&V also jede Welt. Jetzt entscheidet die einzelne Welt: nur wenn in ihr zwei Arten von Tausch wirklich passieren können.
- *Die Zeitleiste merkt sich, welcher Sitz sich ändert:* Die Frage „wer war wann was" lief jedes Mal durch alle Änderungen und las jede Phase neu, 14 Millionen Mal auf einem Brett.
- *Der Barbier kostet am meisten:* Stirbt er, entsteht für jedes Sitzpaar eine eigene Geschichte, bei zehn Spielern 45 bis 55. Seine Angebote und die Todeserklärungen der Nächte vor dem Tausch werden jetzt einmal pro Welt berechnet statt einmal pro Geschichte. Unnötige Vergleiche beim Zusammenführen der Geschichten fallen weg.

Beim Messen gefunden: Die Testhilfe für gespielte Bretter schrieb Stimmen und Nominierungen an eine Stelle, die weder Seite noch Server lesen. Die sieben gespielten Bretter im Korpus liefen deshalb ohne Stimmen. Behoben. Über den Weg der Seite halten jetzt 300 von 300 S&V-Partien die Wahrheit.

**Rechnung im Hintergrund (30.09.2026).** Die Seite löst jetzt in einem Web Worker, einem eigenen Thread neben der Seite. Sie friert bei langen Brettern nicht mehr ein und zeigt den Fortschritt in Prozent in der Mitte. Der Knopf „Solve" wird während der Rechnung zu „Stop". Die Empfindlichkeitsprüfung zeigt ebenfalls Prozent. Kann ein Browser keinen Modul-Worker starten, rechnet die Seite wie bisher direkt. Geprüft in Chromium auf dem schwersten Messbrett (22 s): 447 von 448 Zeittakten der Seite liefen während der Rechnung weiter, 147 Fortschrittsmeldungen, dasselbe Ergebnis wie direkt gerechnet. Stopp, erneutes Lösen, Empfindlichkeitsprüfung und der Rückfall ohne Worker funktionieren. An der Rechenzeit selbst ändert sich nichts.

**Tischregel Barbier (29.09.2026, deine Entscheidung):** Ein Barbier-Tausch wird nur noch betrachtet, wenn ein Sitz gestorben ist, der Barbier behauptet hat. Das gilt als Claim oder in einer Zeile „wurde/war Barbier". Gemessen an denselben 30 Brettern: **65,3 → 52,3 Sekunden**, zusammen mit dem Obigen also 98,6 → 52,3. Bretter mit einem offen genannten toten Barbier bleiben so langsam wie vorher (bis etwa 20 s). **Preis:** Von 2000 S&V-Partien mit 4 Nächten erklärt der Solver jetzt 10 nicht mehr, etwa eine von 200. In allen zehn hatte sich der Barbier versteckt (anderer Claim oder nur „ich wache nie auf"), starb, und der Dämon tauschte wirklich.

**Tischregel Barbier-Gewichtung (30.09.2026, deine Entscheidung):** An deinem Tisch tauscht der Dämon nach einem Barbier-Tod meistens, oft mit einem eigenen Schergen. Der Tod ist laut, der Tausch leise. Deshalb sind jetzt zwei Fragen getrennt. *Welt gegen Welt:* Ein Tausch Dämon ↔ Scherge kostet nichts, jeder andere Tausch 0,15. *Innerhalb einer Welt* („wer ist jetzt was"): „kein Tausch" bekommt 25 %, die Dämon-Scherge-Paare teilen sich 37,5 %, alle übrigen Paare die anderen 37,5 %, egal wie viele es sind. Vorher bekamen 45 Paare à 0,15 fast neun Zehntel und der übliche Tausch fast nichts. Beide Anteile stehen in der Empfindlichkeitsprüfung.

Gemessen an 129 simulierten S&V-Partien mit genanntem totem Barbier (7 bis 9 Spieler, 4 Nächte). Der Simulator tauscht dabei wie dein Tisch: in 75 % der Fälle, und wenn noch ein Scherge lebt, zur Hälfte mit ihm.

| Fall | Partien | echter Dämon oben | P(echter Dämon) |
|---|---|---|---|
| Tausch Dämon ↔ Scherge | 26 | 16 → 18 | 52,1 → 57,8 % |
| kein Tausch | 40 | 28 → 27 | 60,1 → 59,0 % |
| anderer Tausch | 63 | 28 → 27 | 41,1 → 40,6 % |
| alle | 129 | 72 → 72 | 49,2 → 49,7 % |

**Ausprobiert und verworfen:** Ein zweiter Auslöser sollte Barbier-Tausche auch dann öffnen, wenn jemand einen Rollenwechsel meldet, den nichts erklärt. Dazu gehörte, dass der Solver einen Sitz mit „wurde X, vorher Y" aus Y heraus durchrechnet. Gemessen: Von 14 Partien, die ein versteckter Barbier kostet, rettete das keine einzige. In keiner hatte jemand gemeldet. In den 8 Partien mit Meldung fiel der echte Dämon im Schnitt von 54 auf 34 %. Grund: Ein Tausch betrifft zwei Sitze, meist meldet nur einer. Der Code liegt auf dem Zweig `barber-trigger-experiment`.

**Dabei gefunden, noch offen:** Die Zeile „wurde X" wird nur aufgeschrieben, für die Suche zählt der aktuelle Claim. Ein guter Spieler, dessen Rolle sich geändert hat und der die neue nennt (nach Grubenweib oder Barbier), wird nie mit seiner wahren Anfangsrolle durchgerechnet. Eine Lösung müsste beide Sitze eines Tauschs zusammen denken.

**Mastermind.** Die Grundidee war schon da: Nach der Hinrichtung des Dämons darf das Spiel einen Tag weiterlaufen. Gefehlt haben drei Bedingungen aus dem Wiki. Nur eine **Hinrichtung** zählt, auch der Nominierende einer Jungfrau und eine Hinrichtung wegen Besessenheit, aber kein Schuss des Dämonenjägers. Der Mastermind muss **funktionieren**. Und eine Scharlachrote Frau, die übernehmen könnte, **hat Vorrang**. Die Mastermind-Geschichte ist jetzt markiert und wird zu Forderungen an den Störungsplan: Mastermind nicht gestört, Scharlachrote Frau gestört. Vorher standen beide Geschichten kostenlos nebeneinander.

**Der breitere Test hat mehr gefunden als den Mastermind.** Der bisherige BMR-Test spielte 6 Partien mit 9 Spielern. 300 Partien mit 7 bis 11 Spielern und 4 Nächten verwarfen die Wahrheit **32-mal** – schon vor dem Mastermind. Behoben, jetzt 0 von 1000:

- *Solver:* Ein Aliasing-Fehler in `_night_accounts` (nur Python; JavaScript war richtig): Beim Kombinieren der Nächte teilten sich alle Varianten dieselben Mengen, und die Forderungen verschiedener Erklärungen häuften sich, bis kein einzelner Pukka sie erfüllen konnte.
- *Solver:* Ein Zombuul, der zum ersten Mal hingerichtet wird, stirbt nicht. Der Solver hielt das für einen echten Tod, fand keinen Erben und verwarf jedes solche Brett.
- *Solver:* Ein Glücksspieler, der falsch rät und lebt, war immer „gestört". Eine Teedame neben ihm oder eine aufgezeichnete Wahl des Gastwirts hält ihn aber auch am Leben.
- *Solver:* Der Assassine wacht in Nacht 1 nicht für seine Fähigkeit auf („at night*").
- *Simulator:* Die Trunkenheit des Höflings fehlte (die sechste fehlende Störquelle in seiner Liste). Ein nüchterner Segler, ein Narr beim ersten Tod und die Nachbarn einer Teedame starben bei Hinrichtungen. Das Gift des Pukka tötete durch jeden Schutz hindurch. Der Assassine wurde nur in Nacht 1 gezählt.

Der Simulator darf jetzt den Dämon hinrichten: Ein Zombuul überlebt das beim ersten Mal, ein funktionierender Mastermind verlängert um einen Tag, danach endet das Spiel. In 1000 Partien: 60 Zusatztage, 75 überlebende Zombuuls, und bei jedem Zusatztag ist die Mastermind-Geschichte die beste Erklärung. Ein dauerhafter Test spielt 200 solche Partien.

**Oger.** Er wählt in der ersten Nacht einen Spieler und bekommt dessen wahre Gesinnung, auch betrunken oder vergiftet, ohne es zu erfahren. Spion und Einsiedler zählen für ihn als böse (Jinx). Er handelt spät in der Nacht, also sehen Empath, Adlige und Großmutter ihn in Nacht 1 noch als gut. Ab Tag 1 zählt die neue Seite. Neue Protokollzeile „Oger wählte X": Dann steht seine Seite fest, sofern der Sprecher wirklich der Oger ist. Ohne diese Zeile wiegt „böse geworden" so viel wie das Verhältnis böser zu guten Sitzen.

**Marionette.** Die Technik für „glaubt, jemand anderes zu sein" war schon allgemein, der Hinweis im Katalog war veraltet. Gefehlt hat nur die Aufbauregel „sitzt neben dem Dämon". Sie steht jetzt als Feld `beside` im Katalog und wird in der Suche und in der Stichprobe geprüft.

**Nebenbei zwei Verbesserungen, die mehr als den Oger betreffen:**

- *Jede passende Geschichte zählt anteilig.* Bisher bekam die beste Geschichte einer Welt das ganze Gewicht. Ein Oger, der böse geworden sein könnte, stand dadurch als gut da, sobald „gut geblieben" nichts kostete. Jetzt wird das Gewicht einer Welt nach dem Gewicht ihrer Geschichten aufgeteilt. Das Gewicht der Welt selbst bleibt gleich. Im Korpus ändern sich 11 von 142 Brettern: alle Oger-Sitze (das leere Easter-Brett 40 → 55 % böse), der Barbier-Tausch, und ein Brett, auf dem Mastermind und Scharlachrote Frau gleich gut passten. Dort gewann vorher zufällig die erste Geschichte.
- *Adlige und Schneiderin lesen die aktuelle Seite*, wie Empath und Koch schon vorher. Ein guter Giftmischer vom Grubenweib las sich für sie noch als böse.

Geprüft mit dem eigenen Simulator, der beide Charaktere nach seiner eigenen Lesart der Regeln spielt: 500 Easter-Partien, keine verwirft die Wahrheit. In 34 der 66 Partien mit bösem Oger ist „Oger böse" die beste Geschichte, die neue Regel wird also wirklich gebraucht. Die Engine deines Spiels kennt nur Trouble Brewing und kann hier nicht mitprüfen.

### Phase 3 — Gemeinsames Regelwissen für das Spiel

Wenn das Spiel bei v2 ankommt (vorher kommen dort M9 bis M13): kein Solver-Neubau, sondern das Charakterwissen von botc-solver als Grundlage für BMR und S&V in der Engine. Die Schnittstelle wird entschieden, wenn es so weit ist, nicht jetzt.

Das ist auch der Grund, warum botc-solver zweisprachig bleiben sollte. Die Python-Hälfte ist genau die, die das Spiel nutzen kann.

### Phase 4 — Eine echte Partie · *Werkzeug fertig am 30.09.2026, erste Partie ausgewertet am 01.10.2026*

Bleibt wertvoll, auch neben Phase 1: ein gespeichertes Brett aus einer echten Runde, und der Vergleich, was das Werkzeug sagt und was passiert ist. Die Engine-Partien prüfen die Regeln, eine echte Partie prüft, ob das Werkzeug am Tisch hilft.

**Gebaut:** Auf der Seite gibt es unter **…** → **After the game…** die Auflösung. Du trägst ein, wer was war, vorbelegt mit den Claims. **Look back** rechnet jeden Morgen der Partie neu, mit genau dem Wissen, das der Tisch damals hatte: Nacht-Ereignisse bis zu dieser Nacht, Tages-Ereignisse bis zum Vortag. Bewertet wird nach deinem Maßstab, also wo der echte Dämon stand, mit wie viel Prozent, und ob er klarer Hauptverdacht war. Gleichstände werden angezeigt. Die Auflösung wird mit der Partie gespeichert. `tools/review_game.mjs` liefert dieselbe Auswertung für eine Datei, die du mir schickst. Die Anleitung für den Spieleabend steht in `ANLEITUNG-ECHTE-PARTIE.md`.

**Erste Partie (01.10.2026):** ein gestreamtes „Trouble Brewing with a Marionette“ mit 12 Spielern, abgeschrieben aus einem Transkript. Die Datei liegt unter `real-games/`, die Einzelheiten stehen in `real-games/README.md`.

- **Regelprüfung bestanden:** Die wahre Welt ist an allen sechs Morgen gültig. `tests/test_real_games.py` hält das fest.
- **Tischprüfung aus Bens Sicht bestanden:** Das Transkript stammt von Ben, und er kennt sein eigenes Token. Sein Sitz steht deshalb auf **This seat is me**: Butler, außer der Erzähler hat ihn zur Marionette gemacht. Damit liegt Sam an vier von sechs Morgen klar vorn, am Ende mit 96–99 %. An den Morgen 3 und 4 ist es ein Dreikampf mit Emily und Alejo, Sam liegt dort auf Platz 2 bis 3.
- **Ohne Bens eigenes Token** lag Sam nie vorn. Es gibt eine billigere Welt mit Ben als Imp und Butler-Bluff, Cosmo als nüchternem Fortune Teller und Ekken als Drunk. Wer am Tisch mitschreibt, sollte also immer seinen eigenen Sitz markieren.
- **Rollen teils falsch, Dämon richtig:** Am Ende hält der Solver Patters für den wahrscheinlicheren Poisoner (57 %) und Ekken eher für den Drunk. Der Grund ist, dass Ekkens erfundene Undertaker-Angaben Gewicht kosten. Nach dem Maßstab des Tisches ist der Job trotzdem getan.
- **Offene Ideen, nicht gebaut:**
  - Ein Info-Claim, der lange öffentlich bekannt ist und nie stirbt, deutet auf Drunk, Marionette oder böse.
  - Ein Verlauf der Claims pro Sitz. In dieser Partie haben allerdings drei Gute ihren Claim gewechselt, das Signal hätte also in die Irre geführt.

**Als Nächstes:** weitere Partien, am besten selbst am Tisch mitgeschrieben, mit gesicherter Sitzordnung.

### Regelabgleich Bad Moon Rising mit dem Spiel · *erledigt am 02.10.2026*

Der Chat, der das Einzelspieler-Spiel baut, hat alle 25 Charaktere von Bad Moon Rising gegen Wiki, Pukka-Flowchart und diesen Code gelesen und sechs Abweichungen übergeben (`claude/handover-web-solver-bmr-regeln.md`). Alle sechs sind abgearbeitet, in Python und JavaScript, mit Tests.

| Nr. | Stelle | Jetzt |
|---|---|---|
| 1 | Kammerzofe, Dämon in Nacht 1 | **Weg B, duldsam** (deine Entscheidung): Die Dämon-Info ist nicht die Fähigkeit des Dämons, aber beide Zahlen bleiben erlaubt. Nur die Pukka zählt sicher. Der Simulator spielt deinen Tisch und zählt nicht. |
| 2 | Kammerzofe, Verrückte | Zählt, nach dem Plan des Dämons, für den sie sich hält. |
| 3 | Kammerzofe, Professor | Zählt ab Nacht 2, bis jemand wiederbelebt wurde. Ist ein Shabaloth im Spiel, bleibt es danach offen. |
| 4 | Kammerzofe, Pate | Nacht 1, danach nur nach einem Tag, an dem ein Außenseiter starb. |
| 5 | Gift der Pukka | Vergiftet bis zum nächsten Zug der Pukka, getrennt vom Gift des Giftmischers, und es ruht, solange die Pukka selbst gestört ist. |
| 6 | Exorzist und Pukka | Der Exorzist verhindert die Wahl, nicht den Tod: Das Opfer von gestern stirbt, die Nacht danach ist die ruhige. Im Simulator und im Solver. |

**Was dabei zusätzlich herauskam:**

- **Jeder Kill der Pukka kostete ihre Welt 0,35.** Das Gift auf dem späteren Opfer wurde bepreist wie ein Treffer des Giftmischers, als wäre es Glück. Die wahre Welt einer Pukka-Partie wog dadurch im Mittel 0,17, bei den anderen Dämonen 0,78 bis 0,86. Jetzt ist das Gift auf dem, der in der Nacht darauf stirbt, kostenlos: 0,76.
- **Ein Glücksspieler, der richtig rät und in derselben Nacht vom Dämon getötet wird, war unmöglich.** Der Solver las „tot, also falsch geraten“. Gefunden, sobald der Simulator den Glücksspieler vor dem Dämon handeln ließ. Das hätte an einem echten Tisch die wahre Welt gekostet.
- **Der Night-Walk hat einen Fehler im neuen Simulator gefunden:** Das neue Gift liegt, bevor das alte fällig wird. Eine heute vergiftete Teedame schützt den gestern Vergifteten also nicht.
- **Im JavaScript fehlte der Zeitplan des Philosophen** für die Kammerzofe. Python hatte ihn.
- Die Aussage der Übergabe, das Gift ende schon in der Nacht der Wahl, stimmte nur halb: Nacht und folgender Tag teilen sich hier eine Spanne, der Tag war also gedeckt. Es fehlte die Todesnacht.

**Messung:**

- Wahrheit gehalten: 1.500 BMR-Partien über 4 Nächte, 0 verworfen, auf beiden Wegen (direkt und über das Brett der Seite). Schiedsrichter: 440 Engine-Partien, 0 verworfen. 994 Tests grün.
- Simulator gegen Night-Walk, Pukka-Nächte: vorher 14 von 620 verschieden, jetzt 5 von 1.248, und das sind alles die bekannten Fälle „Bastler stirbt in Nacht 1“.
- **Dämon gefunden, alter gegen neuen Giftpreis, 152 Partien:** praktisch unverändert (Pukka: 23 → 22 von 41 vorn, mittlere Sicherheit 35,1 → 36,3 %). Der Preis traf alle Pukka-Welten gleich, deshalb verschiebt er vor allem, *welcher* Dämon es ist, kaum *wer*.
- Das Korpus: 9 von 153 Brettern geben andere Zahlen, alle Bad Moon Rising.

**Nachtrag am selben Tag, deine Entscheidung zur Marionette:** Die Kammerzofe bekommt die Zahl, die das Token der Marionette ergibt, genau wie beim Trunkenbold. Der Solver hatte sie gar nicht gezählt, der Simulator schon immer nach ihrem Token. Kein Skript in den Messläufen hatte beide Charaktere, deshalb fiel es nie auf. Auf einem gemischten Skript mit beiden verwarf der Solver vorher die wahre Welt in 115 von 532 Partien, jetzt in 0.

### Regelprüfung Bad Moon Rising und Sects & Violets · *erledigt am 02.10.2026*

Die Frage war: Sind die Regeln beider Skripte noch richtig umgesetzt? Alle 50 Charaktere wurden gegen das Regelwerk des Spiels, das Pukka-Flowchart und das offizielle Wiki gelesen, mit rund 130 Probebrettern mit bekannter Wahrheit. Der volle Bericht steht in `claude/regelpruefung-bmr-und-snv.md`.

**Regeln, die fehlten (die wahre Welt ging verloren), alle behoben:**

| Skript | Charakter | Was fehlte |
|---|---|---|
| BMR | Teedame | Sie schützte nachts, aber nicht vor der Hinrichtung. |
| BMR | Teedame und Shabaloth | Tötet der Shabaloth erst sie und dann ihren Nachbarn, sterben beide. |
| BMR | Shabaloth | Das Hochwürgen fehlte ganz. |
| BMR | Höfling | Die Trunkenheit lief weiter, wenn der Höfling tot oder beim Wählen selbst gestört war. |
| BMR | Minnesänger | Er löste auch aus, wenn der hingerichtete Scherge überlebte. |
| BMR | Überlebte Hinrichtung | Standen zwei mögliche Retter auf dem Brett, mussten beide funktioniert haben. |
| S&V | **Vigormortis** | **„[−1 Außenseiter]“ fehlte ganz.** Der wahre Beutel kam in der Suche nicht vor. Der wichtigste Fund. |
| S&V | Vigormortis und Schergen | Eine vom Vigormortis getötete Hexe oder ein Cerenovus wirkte nicht weiter. |
| S&V | No Dashii | Ein Nachbar, der nachts die Rolle wechselt, war vorher in derselben Nacht noch vergiftet. |
| S&V | Philosoph | Dasselbe für die Nacht, in der er aufhört oder stirbt, und: beim Wählen gestört, macht er niemanden betrunken. |

**Stellen, die zu viel durchließen, jetzt strenger:** Teedame (Nachbar wird gehängt), Poe (höchstens ein Toter in Nacht 2), Gastwirt (eingetragenes Paar bindet), Exorzist (nennt er den Dämon, tötet der nicht), Mondkind (ein gewählter Guter stirbt), Teufelsadvokat (nicht zweimal hintereinander derselbe), Narr (nur einmal), Vortox (auch ein gestörter Bürger sagt nichts Wahres, nach dem Wiki), Böser Zwilling (guter Zwilling gehängt heißt Spielende), Hexe (keine Fähigkeit bei drei Lebenden).

**Berichtigung zum 29.09.2026:** Damals hatte ich beim Vortox das Gegenteil eingebaut, weil der Simulator ein betrunkenes Orakel die Wahrheit sagen ließ. Solver und Simulator hatten denselben Fehler. Beide folgen jetzt dem Wiki.

**Nebenbei gefunden:** Die alte lokale Python-App speicherte den Tag bei Hexen-Tod und Hinrichtung wegen Besessenheit als Text statt als Zahl. Die Seite war richtig.

**Messung:**

- Wahrheit gehalten: Bad Moon Rising, Trouble Brewing und das Oster-Skript je 3.000 Partien, 0 verworfen.
- Sects & Violets, 3.000 Partien: 22 verworfen (0,7 %, vorher 1,3 %). Alle 22 haben einen Barbier-Tausch, in 21 hat sich der Barbier nie gemeldet. Das ist nach deiner Regel Sache des Dorfs.
- Python und JavaScript stimmen auf allen 171 Brettern des Korpus überein, darunter 18 neue für diese Regeln. 1.034 Tests grün.

### Der Simulator spielt die vier fehlenden Dinge · *erledigt am 03.10.2026*

Der Simulator spielt jetzt, was die Regelprüfung nur an Einzelbrettern prüfen konnte. Der volle Bericht steht in `claude/simulator-vier-dinge.md`.

| Was | Wie oft in 6.000 Partien Bad Moon Rising (4 Nächte) |
|---|---|
| Überlebte Hinrichtung | Pazifist 1.529, Narr 667, Teedame 575, Teufelsadvokat 506, Segler 436 |
| Wiederbelebung | Professor 769, Shabaloth 603 |
| Mondkind stirbt nachts und wählt am Morgen | 275 Wahlen, davon 139 mit Totem |
| Nominierender fällt durch die Hexe tot um | 836 von 6.000 Partien Sects & Violets |

**Die neuen Partien haben neun Fehler im Solver gefunden,** alle behoben, in Python und JavaScript:

| Nr. | Fehler | Jetzt |
|---|---|---|
| 1 | **Die Erzählungen der Nächte wurden bei 24 abgeschnitten,** unsortiert und mit Doppelten. Ab der vierten Nacht lag die wahre Erzählung oft dahinter, und die wahre Welt flog raus. | Eine Erzählung je Forderung, die beste zuerst, bis 96. |
| 2 | **Ein Professor kann seine Fähigkeit unsichtbar verbrauchen** (auf einen Nicht-Bürger, oder betrunken). Der Solver hielt ihn danach weiter für geweckt. | Nacht 2 sicher geweckt, danach offen. |
| 3 | **Eine Rückkehr ist auf eine Nacht datiert, und eine Nacht hat siebzig Plätze.** Wer in Nacht 3 zurückkam, galt die ganze Nacht als lebend: Teedame, Großmutter, Höfling, Minnesänger und Pukka-Gift waren dadurch falsch. | Was vom Lebendsein abhängt, wird nur verlangt, wenn es in beiden Lesarten gilt. Segler, Gastwirt und Exorzist handeln in der Nacht ihrer Rückkehr nicht. |
| 4 | **Ein Narr, der tot war und zurückkam,** überlebt wieder einmal. | Abgebildet. |
| 5 | **Eine betrunkene Pukka greift nicht an, ihr Gift ruht,** und das Opfer stirbt eine Nacht später. | Der Kill darf eine oder zwei Nächte später kommen. |
| 6 | **Schläger:** War nur noch ein Wähler am Leben, galt er jede Nacht als betrunken. | Die Trunkenheit ist ein Angebot, kein Zwang. |
| 7 | **Großmutter:** Trauer ist ein Tod wie jeder andere. Neben einer Teedame oder im Paar des Gastwirts stirbt sie nicht. | Abgebildet. |
| 8 | **Teedame:** Ist nur noch ein Spieler neben ihr am Leben, ist er ihr Nachbar auf beiden Seiten. | Abgebildet. |
| 9 | **Python und JavaScript waren bei Gleichstand uneins,** welche Störung sie wählen. | Gleiche Reihenfolge. |

**Der Night-Walk hat dabei sechs Fehler im Simulator gefunden,** die schon vorher da waren: mehrere Kills einer Nacht liefen nicht nacheinander ab, der Dämon wählte jemanden, der in derselben Nacht schon tot war, die Großmutter starb trotz Teedame, beim Mondkind zählte der falsche Zeitpunkt, ein wiederbelebter Minnesänger machte rückwirkend alle betrunken, und ein Shabaloth wählte denselben Spieler zweimal. Umgekehrt fehlten dem Night-Walk der Segler und der Gastwirt bei anderen Toden als dem des Dämons.

**Messung:**

- Wahrheit gehalten, Bad Moon Rising: 0 von 6.000 (4 Nächte), 0 von 20.000 (5 Nächte), 0 von 26.000 (6 Nächte).
- Trouble Brewing und das Oster-Skript: je 0 von 6.000 (5 Nächte).
- Sects & Violets: 49 von 6.000 (4 Nächte), alle mit Barbier-Tausch, 47 davon mit verstecktem Barbier. Am Morgen waren es 45. Die Hexen-Tode bringen keine neue Klasse.
- Simulator gegen Night-Walk, Bad Moon Rising: ohne Schläger stimmen alle 13.016 Nächte überein, mit Schläger weichen 39 von 4.639 ab. Am Morgen waren es 37 von 5.857 über alles. Trouble Brewing: 0 von 6.000. Sects & Violets: 21 von 6.000, am Morgen 14 von 3.000.
- Korpus: 181 Bretter, 10 davon neue gespielte Partien. Python und JavaScript stimmen überein. 1.066 Tests grün.

### Schläger, die drei fehlenden Kills und „neue Instanz“ · *erledigt am 03.10.2026*

Der volle Bericht steht in `claude/simulator-schlaeger-und-drei-kills.md`.

**Deine Regel vom 03.10.2026:** Die Fähigkeit eines Charakters endet immer mit seinem Tod. Wer wiederbelebt oder neu erschaffen wird, ist eine neue Instanz und wählt neu. Für den Höfling: Die Trunkenheit endet sofort mit seinem Tod. Kommt er zurück, darf er neu wählen, und die neue Trunkenheit hält wieder drei Tage. Für die Großmutter: Sie bekommt bei der Rückkehr ein neues Enkelkind, das alte bedeutet ihr nichts mehr. Simulator, Night-Walk und beide Solver spielen das jetzt so.

**Was der Simulator neu spielt,** in 20.000 Partien Bad Moon Rising (4 Nächte):

| Was | Wie oft |
|---|---|
| Schläger wird als Erster gewählt (Wähler betrunken) | Dämon 1.405, Kammerzofe 834, Gastwirt 781, Segler 741, Exorzist 393, Glücksspieler 346, Verrückte 241, Teufelsadvokat 166, Pate 61, Meuchelmörder 54 |
| Schläger wird böse | 1.618 Partien |
| Meuchelmörder schlägt zu | 2.767 mit Totem, 576 ohne Wirkung |
| Pate tötet nach einem bei Tag gestorbenen Außenseiter | 1.130 mit Totem, 522 ohne |
| Schwätzer hatte recht | 2.954 Partien |
| Höfling wählt in einem neuen Leben noch einmal | 211 |
| Großmutter bekommt ein neues Enkelkind | 369 |

**Die neuen Partien haben sechs Fehler im Solver gefunden,** alle behoben, in Python und JavaScript:

| Nr. | Fehler | Jetzt |
|---|---|---|
| 1 | **Teedame neben einem Schläger:** Der Solver hielt den Schläger immer für gut. War er böse geworden und ihr anderer Nachbar starb, musste die Teedame „gestört“ gewesen sein, und nichts konnte das erklären. | Neben einem Schläger kann ihr Schutz ein Überleben erklären, ein Tod neben ihr beweist nichts. |
| 2 | **Mondkind wählt den Schläger,** und der lebt weiter: gleiche Ursache. | Die Wahl kann töten, muss aber nicht. |
| 3 | **Meuchelmörder und Kammerzofe:** Er wird geweckt, bis er zugeschlagen hat. Schlägt er betrunken zu, sieht das niemand. Der Solver hielt ihn weiter für geweckt (alte offene Stelle 17). | Nacht 2 sicher geweckt, danach offen, außer der Schlag ist eingetragen. |
| 4 | **Pate:** Ein betrunkener Pate tötet nicht. Der Solver kannte dafür nur „er hat auf einen Toten gezielt“. | Der Kill kann an der Quelle gestoppt sein. |
| 5 | **Pukka-Gift auf jemandem, der überlebt:** Das Gift bleibt bis zum Zug der Pukka in der nächsten Nacht. Ein vergifteter Gastwirt, den eine Teedame am Leben hält, wählt also ohne Fähigkeit. Der Solver kannte das Gift nur auf dem, der stirbt. | Das Gift kann auch auf einem Überlebenden liegen (als Vermutung bepreist). |
| 6 | **Die Erzählungen der Nächte wurden bei 96 abgeschnitten.** Mit Meuchelmörder und Schwätzer im Spiel lag in sechs Nächten die wahre Erzählung 3-mal in 20.000 Partien dahinter. | Erst fallen Erzählungen weg, die mehr verlangen und nicht billiger sind (verlustfrei, nachgemessen). Dann Grenze 400. |

**Preis von Nr. 6:** 13 Partien mit sechs Nächten brauchen zusammen 178 statt 152 Sekunden (plus 17 %), die langsamste einzelne 56 statt 29 Sekunden. Dafür zählt der Solver bei 6 der 13 Partien mehr gültige Welten als vorher (bis zu 11 % mehr), die Grenze 96 hat also auch sonst Welten verloren. Bei vier und fünf Nächten ist der Unterschied klein (plus 12 % Zeit). Wenn dir das zu teuer ist, lässt sich die Grenze mit einer Zahl zurückstellen.

**Ein Fehler im Simulator, der schon vorher da war:** Ein Segler oder Gastwirt, der noch das Gift der Pukka vom Vortag trägt, wählte ohne Fähigkeit, aber wenn er die Nacht überlebte, machte seine Wahl am Ende doch jemanden betrunken. Der Night-Walk hatte es richtig.

**Messung:**

- Wahrheit gehalten, Bad Moon Rising: 0 von 20.000 (4 Nächte), 0 von 16.000 (5 Nächte), 0 von 24.000 (6 Nächte).
- Trouble Brewing und das Oster-Skript: je 0 von 6.000 (4 Nächte). Die gespielten Partien dieser beiden Skripte und von Sects & Violets sind Zeichen für Zeichen dieselben wie vorher.
- Sects & Violets: unverändert 49 von 6.000, alle mit Barbier-Tausch, 47 davon mit verstecktem Barbier.
- Simulator gegen Night-Walk, Bad Moon Rising, jetzt mit Schläger: 0 von 23.544 Nächten (4 Nächte), 0 von 29.021 (6 Nächte). Vorher wichen mit Schläger 39 von 4.639 ab.
- Korpus: 190 Bretter, 9 davon neue gespielte Partien. Python und JavaScript stimmen überein. 1.091 Tests grün.

### Messung: Wie oft findet der Solver den Dämon? · *gemessen am 03.10.2026, berichtigt am 04.10.2026*

Berichte: `claude/messung-daemon-gefunden.md` und `claude/messung-stille-naechte.md`. Am Solver wurde dafür nichts geändert.

Je Skript 400 gespielte Partien, 7 bis 10 Spieler, Stand nach vier Nächten. „Vorn“ heißt: Kein anderer Sitz hat einen höheren Dämon-Wert als der wahre Dämon. Gezählt sind nur **offene Partien** (mindestens drei Spieler am Leben). Unter den Lebenden zu raten träfe zu etwa 23 % (Bad Moon Rising) und 30 % (Sects & Violets). Jede Zahl schwankt um 6 bis 7 Punkte.

| Bad Moon Rising | offene Partien | vorn | unter den ersten drei |
|---|---|---|---|
| Shabaloth | 41 | 61 % | 100 % |
| Poe | 63 | 57 % | 95 % |
| Pukka | 81 | 62 % | 94 % |
| **Zombuul** | 89 | **36 %** | 73 % |
| alle | 274 | 52 % | 88 % |

| Sects & Violets | offene Partien | vorn | unter den ersten drei |
|---|---|---|---|
| Fang Gu | 48 | 73 % | 98 % |
| Vigormortis | 52 | 73 % | 100 % |
| No Dashii | 50 | 64 % | 96 % |
| Vortox | 50 | 64 % | 100 % |
| alle | 200 | 68 % | 98 % |

**Berichtigung:** Die zuerst gemeldeten Zahlen (63 % und 79 %) enthielten Partien, die längst entschieden waren. Der Simulator spielt weiter, wenn nur noch zwei Spieler leben, und dort ist der Dämon leicht zu finden. Bei Sects & Violets mit 7 und 8 Spielern sind nach vier Nächten 193 von 200 Partien entschieden, für diese Größen gibt es also noch keine brauchbare Messung.

**Warum der Zombuul schwach ist:**

1. **Er tötet im Simulator fast nie.** Das Dorf richtet fast jeden Tag hin, in 55 von 90 Partien hat er kein einziges Mal getötet. Es wird kaum jemand entlastet.
2. **Ein scheintoter Zombuul** (hingerichtet, spielt weiter) sieht aus wie ein toter Guter: 2 von 23 vorn.
3. Dass der Solver den Zombuul nicht an stillen Nächten erkennt, stimmt, ist aber **nicht** der Grund (siehe nächster Abschnitt).

### Messung: stille Nächte bei Shabaloth und Pukka · *gemessen am 04.10.2026*

Der volle Bericht steht in `claude/messung-stille-naechte.md`. Kein Code geändert.

- **Der Messaufbau hat dem Solver stille Nächte nie eingetragen.** Kein Messlauf hat bisher geprüft, was der Solver mit einer Nacht ohne Toten macht. Nachgeholt an je 3.000 Partien Bad Moon Rising und Trouble Brewing: Die wahre Welt geht nie verloren.
- **Warum Nächte wirklich still sind** (6.000 Partien): Beim Shabaloth wurde in 85 % der stillen Nächte der Dämon selbst gestoppt (Exorzist, betrunken durch Gastwirt, Segler, Schläger, Höfling), nur in 15 % waren beide Ziele geschützt. Bei der Pukka wurde in 38 % der Vergiftete vorher hingerichtet. Still sind beim Shabaloth 19 % der Nächte, bei der Pukka 32 %, beim Poe 38 %, beim Zombuul 65 %.
- **Womit der Solver sie erklärt:** nur mit „das Ziel konnte nicht sterben“, und das ist gratis (Segler, Gastwirt, Narr, Teedame, Exorzist). In 98 % des Gewichts der Shabaloth-Welten hat jede stille Nacht eine Gratis-Erklärung. Beim Shabaloth reicht eine für beide Kills.
- **Wegnehmen im Versuch** (71 offene Partien mit zwei oder drei stillen Nächten): Eine einzelne Erklärung zu streichen ändert fast nichts. Alle fünf zu streichen drückt Shabaloth und Pukka auf 6 % und 9 %, der Glaube wandert aber vor allem zum Poe, **der Zombuul steht nicht öfter vorn** (15 von 42), und in 10 von 71 Partien geht die wahre Welt verloren.
- **Strenge Lesart** (gestörter Dämon als eigene Erklärung, zwei Erklärungen für zwei Shabaloth-Kills, das Ziel der Pukka schützt sich nicht selbst): verliert in 382 Partien keine wahre Welt, findet den Dämon nicht öfter, kostet 20 % Rechenzeit.

**Folgerung:** Stille Nächte zu bepreisen hilft nicht, den Dämon zu finden.

### Der Simulator beendet die Partie, wenn Böse gewonnen hat · *erledigt am 04.10.2026*

Der volle Bericht steht in `claude/simulator-spielende.md`. Am Solver und an der Website wurde nichts geändert.

**Deine Entscheidungen vom 04.10.2026:** Stille Nächte in Messläufe und Tests eintragen: ja, zuerst. Strenge Lesart für stille Nächte: erst nach einem großen Lauf. Stille Nächte bepreisen: nein. Dämon-Messung am letzten offenen Morgen wiederholen: ja. Den Simulator reparieren, statt nur im Messaufbau zu filtern.

**Wie groß der Mangel war** (je 6.000 Partien, 7 bis 11 Spieler, vor der Reparatur). „Entschieden“ heißt: Böse hatte nach den Regeln schon gewonnen. „Lief weiter“ heißt: Der Simulator hat danach noch mindestens einen Tag oder eine Nacht gespielt.

| Skript | 4 Nächte: entschieden / lief weiter | 5 Nächte | 6 Nächte |
|---|---|---|---|
| Trouble Brewing | 1.885 / 822 | 4.053 / 3.061 | 5.608 / 5.147 |
| Oster-Skript | 2.175 / 1.014 | 4.447 / 3.328 | 5.848 / 5.514 |
| Sects & Violets | 2.464 / 1.233 | 4.927 / 3.782 | 5.948 / 5.826 |
| Bad Moon Rising | 1.356 / 705 | 2.588 / 1.991 | 3.616 / 3.208 |

Die Läufe über sechs Nächte („0 von 24.000“) haben also zum größten Teil Partien geprüft, die es am Tisch nicht gibt.

**Was der Simulator jetzt tut:**

- **Zwei Lebende:** Leben nur noch zwei Spieler und einer ist der Dämon, endet die Partie. Geprüft wird am Morgen, nach einem Hexen-Tod am Tag und nach der Hinrichtung. Die letzte Nacht wird zu Ende gespielt, damit ihr Protokoll vollständig ist.
- **Zombuul:** Ein Zombuul, der als tot gilt, zählt als lebend. Die Partie läuft mit ihm und zwei anderen weiter (Regelwerk, Teil 2).
- **Strippenzieher:** Der Zusatztag läuft, egal wie wenige noch leben (Regelwerk, Teil 6, Punkt 7).
- **Niemand kommt in eine entschiedene Partie zurück:** Sind vor dem Zug des Professors nur noch zwei am Leben, belebt er niemanden. Dasselbe gilt für das Hochwürgen des Shabaloth. Zusammen kam das in 2 von 6.000 Partien vor.
- **Vortox:** Ein Tag ohne Hinrichtung unter einem funktionierenden Vortox beendet die Partie. Der Solver kennt diese Regel und liest einen solchen Tag als Beweis gegen einen Vortox. Das betraf 75 von 6.000 Partien Sects & Violets und wäre beim Eintragen der Tage ohne Hinrichtung als falscher Alarm aufgefallen.

Neu an einer gespielten Partie: `ended_at` (der Moment, zum Beispiel `N4` oder `E3`), `ended_why` (`two alive` oder `vortox`), `mastermind_day` (der Zusatztag). `game_ends_after` ist jetzt in jedem Fall die letzte gespielte Nacht.

**Was sich an den Partien ändert,** Partie für Partie verglichen, 72.000 Partien (vier Skripte, 4 bis 6 Nächte, je 6.000):

- Jede Partie, die offen bleibt, ist Zeichen für Zeichen dieselbe wie vorher, mit Claims.
- Jede Partie, die endet, ist bis zu ihrem Ende dieselbe wie vorher. Ausnahme sind die 2 Partien, in denen der Professor jemanden in eine entschiedene Partie zurückgeholt hätte.
- Weil die Claims nach dem Spielen gewürfelt werden, bekommt eine verkürzte Partie andere Claims als vorher.

**Korpus:** 8 von 190 Brettern ändern sich. Sieben sind dieselbe Partie, nur kürzer. `bmr-played-regurgitated` hat einen neuen Seed (94 statt 1), weil das Hochwürgen bei Seed 1 in einer Nacht lag, die es nicht mehr gibt. Python und JavaScript stimmen auf allen 190 überein.

**Messung nach der Reparatur:**

- Wahrheit gehalten, Bad Moon Rising: 0 von 20.000 (4 Nächte), 0 von 16.000 (5 Nächte), 0 von 24.000 (6 Nächte).
- Trouble Brewing und Oster-Skript: je 0 von 6.000 (4 Nächte).
- Sects & Violets: 43 von 6.000 (vorher 49), alle mit Barbier-Tausch, 41 mit verstecktem Barbier.
- Mit eingetragenen stillen Nächten: 0 von 3.000 (Bad Moon Rising), 0 von 3.000 (Trouble Brewing).
- Simulator gegen Night-Walk: Bad Moon Rising 0 von 22.558 Nächten (4 Nächte) und 0 von 23.093 (6 Nächte), Trouble Brewing 0 von 17.178. Sects & Violets 60 von 16.641. Vor der Reparatur waren es dort 61 von 18.000, die Abweichung ist also alt.
- Die Dämon-Messung vom 03.10.2026 gilt weiter, weil sie nur offene Partien zählt und die sich nicht geändert haben.
- 1.100 Tests grün, davon 9 neue für das Spielende. Die Website ist unverändert.

### Stille Nächte eingetragen, Dämon am letzten offenen Morgen · *erledigt am 04.10.2026*

Der volle Bericht steht in `claude/stille-naechte-eingetragen-und-letzter-morgen.md`. Am Solver und an der Website wurde nichts geändert.

**Was neu ist:** Eine gespielte Partie gibt dem Solver jetzt auch, was nicht passiert ist: die Nächte ohne Toten (ab Nacht 2) und die Tage, nach denen die Partie weiterging. Das gilt für alle Tests und Messläufe mit gespielten Partien und für die 26 gespielten Bretter im Korpus.

**Der große Lauf mit eingetragenen stillen Nächten** (wahre Welt gehalten):

| Skript | Partien | verworfen |
|---|---|---|
| Bad Moon Rising, 4 Nächte | 20.000 | 16 |
| Bad Moon Rising, 5 Nächte | 16.000 | 19 |
| Bad Moon Rising, 6 Nächte | 24.000 | 48 |
| Trouble Brewing, 4 und 6 Nächte | je 6.000 | 0 |
| Oster-Skript, 4 und 6 Nächte | je 6.000 | 0 |
| Sects & Violets, 4 Nächte | 6.000 | 43, alle Barbier-Tausch, wie ohne Eintrag |
| Sects & Violets, 6 Nächte | 6.000 | 72, alle Barbier-Tausch |

**Befund: 83 von 60.000 Partien Bad Moon Rising gehen verloren,** ohne eingetragene stille Nächte waren es 0. In allen 83 war die Nacht still, weil der **Dämon selbst gestoppt** wurde, und es gab keinen Schutz, mit dem der Solver die Nacht sonst erklären konnte. Bei vier Nächten hatte der Dämon in 15 von 16 Fällen den Schläger zuerst gewählt (in dieser Nacht, oder die Pukka in der Nacht davor). Bei sechs Nächten war er in 32 von 48 Fällen durch den Schläger gestoppt, in 16 anders betrunken oder vergiftet. Das ist die offene Stelle 1.

Wie oft das überhaupt vorkommt: In 6.000 Partien gab es 6.609 stille Nächte, in 1.907 davon war der Dämon selbst gestoppt. Fast immer findet der Solver trotzdem eine andere, falsche Erklärung (einen Schutz auf dem Opfer). Deshalb fiel es bisher nicht auf.

**Versuch im Speicher** (nichts im Solver geändert), verworfen von 20.000 / 16.000 / 24.000 Partien bei 4 / 5 / 6 Nächten:

| Variante | 4 Nächte | 5 Nächte | 6 Nächte |
|---|---|---|---|
| Solver, wie er ist | 16 | 19 | 48 |
| dazu nur die Erklärung „der Dämon selbst wurde gestoppt“ | 0 | 1 | 12 |
| strenge Lesart (Variante `logic`) | 2 | 3 | 6 |

Keine der beiden Varianten ist fertig. Die einfache lässt bei sechs Nächten 12 übrig und verliert dabei auch Partien, die der Solver heute hält. Die strenge verliert andere Partien als der Solver heute. Beides ist nicht untersucht.

**Dämon gefunden am letzten offenen Morgen** (400 Partien je Skript, 7 bis 10 Spieler, höchstens sechs Nächte, stille Nächte eingetragen). Das Brett ist das, was der Tisch am letzten Morgen hat, bevor die Partie entschieden ist. Jede Partie zählt, nicht mehr nur die nach vier Nächten offenen.

| Bad Moon Rising | Partien | vorn | unter den ersten drei |
|---|---|---|---|
| Pukka | 105 | 65 % | 96 % |
| Poe | 102 | 58 % | 97 % |
| Shabaloth | 103 | 58 % | 99 % |
| **Zombuul** | 90 | **34 %** | 78 % |
| alle | 400 | 54 % | 93 % |

| Sects & Violets | Partien | vorn | unter den ersten drei |
|---|---|---|---|
| No Dashii | 99 | 69 % | 98 % |
| Vigormortis | 105 | 67 % | 100 % |
| Vortox | 92 | 63 % | 98 % |
| Fang Gu | 104 | 62 % | 97 % |
| alle | 400 | 65 % | 98 % |

Raten unter den Lebenden träfe zu 28 % und 29 %. Jede Zahl für ein ganzes Skript schwankt um etwa 5 Punkte, für einen einzelnen Dämon um etwa 10.

- **Das Bild ist dasselbe wie nach festen vier Nächten** (52 % und 68 %). Der andere Zeitpunkt ändert das Ergebnis nicht über die Schwankung hinaus.
- **Der Zombuul ist nur schwach, solange er als tot gilt:** 3 von 44 vorn. Ist er sichtbar am Leben, steht er in 28 von 46 Partien vorn (61 %), so oft wie die anderen Dämonen.
- **Lange Partien sind schwerer:** Bad Moon Rising, nach sechs Nächten noch offen: 48 % vorn (111 Partien). Am dritten und vierten Morgen: 60 % und 62 %.
- Sects & Violets endet im Simulator fast immer am dritten oder vierten Tag (372 von 400).
- In 4 Partien Sects & Violets geht die wahre Welt verloren (Barbier-Tausch). Der richtige Spieler steht in allen vier trotzdem vorn.

1.108 Tests grün, davon 8 neue. Korpus: Alle 26 gespielten Bretter tragen die neuen Angaben, bei 2 ändert sich die Zahl der Welten.

### Stille Nacht: der Dämon selbst wurde gestoppt · *erledigt am 04.10.2026*

Der volle Bericht steht in `claude/stille-nacht-daemon-gestoppt.md`.

**Deine Entscheidungen vom 04.10.2026:** Die Grenze 400 für die Erzählungen der Nächte bleibt. Zu B: Weg 1, also nur die fehlende Erklärung bauen und keine wegnehmen.

**Gebaut, in Python und JavaScript:**

- **Zombuul, Pukka und Shabaloth** können eine stille Nacht jetzt damit erklären, dass der Dämon selbst betrunken oder vergiftet war. Angeboten wird das nur, wenn ihn in dieser Nacht etwas erreichen kann (Schläger, Segler, Gastwirt, Höfling, Minnesänger, Gift). Es kostet nichts extra: Die Störquelle kostet, was sie immer kostet, und der Schläger ist gratis.
- **Pukka:** War sie in der Nacht davor gestört, hat sie niemanden vergiftet. Dann ist in dieser Nacht nichts fällig (von Nacht 1 auf Nacht 2), oder die Marke aus der Nacht davor wird fällig, und deren Träger konnte nicht sterben.
- **Der Poe** braucht nichts davon, er darf ohnehin niemanden wählen.
- **Nichts weggenommen:** Ein Kill sagt bei diesen Dämonen weiterhin nichts darüber, ob der Dämon nüchtern war.

**Die letzten zwei Partien gingen an der Grenze 400 verloren, nicht an einer Regel.** Mit mehr Erklärungen je Nacht waren alle 400 Plätze mit Erzählungen belegt, die das Brett ohnehin ausschließt (ein Sitz soll gestört sein, den eine Auskunft arbeitend braucht, oder umgekehrt). Diese fallen jetzt weg, bevor die Plätze vergeben werden. Das verliert nichts, weil der Plan jede davon abgelehnt hätte. Die Grenze selbst bleibt bei 400. Beide Partien gehen jetzt sogar mit der alten Grenze 96 auf.

**Messung, wahre Welt gehalten, stille Nächte eingetragen:**

| Skript | Partien | vorher | jetzt |
|---|---|---|---|
| Bad Moon Rising, 4 / 5 / 6 Nächte | 20.000 / 16.000 / 24.000 | 16 / 19 / 48 | **0 / 0 / 0** |
| Trouble Brewing, Oster-Skript | je 12.000 | 0 | 0 |
| Sects & Violets, 4 / 6 Nächte | je 6.000 | 43 / 72 | 43 / 72, alle Barbier-Tausch |

**Dämon gefunden** (Bad Moon Rising, dieselben 400 Partien wie am Mittag): 222 statt 218 vorn, also 56 % statt 54 %. In 391 von 400 Partien hat der Dämon denselben Rang wie vorher, in 6 einen besseren, in 3 einen schlechteren. Der Zombuul, der als tot gilt, steht weiter in 3 von 44 Partien vorn. Die Erklärung rettet also Welten, den Dämon findet der Solver dadurch nicht öfter. So war es erwartet.

**Rechenzeit.** Die neue Erklärung hätte lange Bretter mit stillen Nächten um die Hälfte langsamer gemacht. Zwei Änderungen ohne Einfluss auf das Ergebnis gleichen das aus:

| 48 Bretter Bad Moon Rising | vor der Änderung | mit der Erklärung allein | jetzt |
|---|---|---|---|
| Python | 316 s | 497 s | 329 s |
| JavaScript (die Website) | 138 s | etwa 207 s | 134 s |

- Der Solver rechnet den Störungsplan einer Erzählung nicht mehr aus, wenn sie nicht mehr gewinnen kann.
- Beim Kombinieren der Nächte werden die Mengen geteilt statt jedes Mal kopiert, und eine Erzählung, die schon geschlagen ist, wird gar nicht erst gebaut.

Geprüft: Der Korpus ist nach beiden Änderungen Zeichen für Zeichen derselbe.

**Korpus:** 10 von 190 Brettern geben andere Zahlen, alle zehn haben eine stille Nacht. Die übrigen 180 sind unverändert. Python und JavaScript stimmen auf allen 190 überein. 1.120 Tests grün, davon 12 neue.

### Messung: der Zombuul, der als tot gilt · *gemessen am 04.10.2026*

Der volle Bericht steht in `claude/messung-zombuul-gilt-als-tot.md`. Kein Code am Solver geändert.

- **Wo er steht** (44 Partien, letzter offener Morgen): meist auf Rang 3 oder 4, mit im Mittel 13 %. Vor ihm liegt fast immer ein lebender Spieler (35 von 41 Partien) mit im Mittel 56 %.
- **Ursache 1, eine fehlende Regel (22 der 44 Partien):** Das Brett zeigt nur noch zwei Lebende, und die Partie läuft. Das geht nur, wenn einer der Toten in Wahrheit lebt, also ein Zombuul ist. Der Solver kennt „Böse gewinnt bei zwei Lebenden“ nicht und gibt den toten Sitzen zusammen 45 % statt fast alles.
- **Versuch im Speicher** mit der Regel „die Partie läuft, also leben wirklich mindestens drei“: In diesen 22 Partien glaubt der Solver zu 95 % statt 52 % an einen Zombuul, der wahre Sitz steht in 9 statt 3 vorn und in 21 statt 16 unter den ersten drei. Über alle 400 Partien Bad Moon Rising: 228 statt 222 vorn. Keine wahre Welt geht verloren, und keine der 310 Partien ohne Zombuul ändert sich.
- **Ursache 2, keine Regel greift (die anderen 22 Partien):** Das Brett zeigt drei oder mehr Lebende. Der Solver glaubt dort zu etwa einem Drittel an einen Zombuul, der wahre Sitz hat im Mittel 9 %. Hier fehlt kein Regelwissen, sondern ein Hinweis: Der Zombuul tötet im Simulator fast nie, weil das Dorf fast jeden Tag hinrichtet.
- **Was auch mit der Regel bleibt:** Welcher der Hingerichteten der Zombuul ist. In den 22 Partien gibt es im Mittel 5,7 Tote, der wahre steht unter ihnen in 9 Partien an erster und in 8 an zweiter Stelle.

### Die Partie läuft, also leben wirklich mindestens drei · *erledigt am 04.10.2026*

Der volle Bericht steht in `claude/zwei-auf-dem-brett-und-die-partie-laeuft.md`.

**Deine Entscheidung vom 04.10.2026:** Weg 1. Die Regel gilt nur, wenn ein Zombuul auf dem Skript steht.

**Gebaut, in Python und JavaScript:** Zeigt das Brett zu einem Zeitpunkt, an dem die Partie lief, nur noch zwei Lebende, dann gilt für jede Welt:

- Ein Zombuul, der einmal gestorben ist, zählt als dritter. Die Welt bleibt.
- Jeder andere Dämon, der noch lebt, hätte gewonnen. Die Welt fällt weg. Das gilt auch für einen Zombuul, der nie gestorben ist.
- Ein Dämon, der wirklich tot ist, lässt nur den Zusatztag des Strippenziehers. Das prüft der Solver wie bisher.

„Die Partie lief“ heißt: zu Beginn jeder Nacht und jedes Tages, den das Brett erreicht, und jetzt. Auf Skripten ohne Zombuul ändert sich nichts.

**Neu: ein Brett kann sagen, dass die Partie vorbei ist** (`game_over`). Dann gilt die Regel nicht für „jetzt“, nur für die Zeitpunkte davor. Gespielte Partien des Simulators setzen das selbst. Der Rückblick „After the game“ der Website setzt es für seinen letzten Morgen. Die Seite selbst hat dafür noch keinen Schalter.

**Vorher geprüft, was ein Brett nach Spielende bekommt** (40 beendete Partien je Skript, zwei Lebende, kein Zombuul):

| | als beendet markiert | nicht markiert |
|---|---|---|
| Bad Moon Rising: Dämon vorn | 32 | 1 |
| Bad Moon Rising: ein Toter vorn | 2 | 33 |
| Trouble Brewing: Dämon vorn | 20 | 20 |

Wer auf Bad Moon Rising nach dem Ende einer Partie weiterrechnet, ohne dass das Brett es weiß, wird also auf die Toten verwiesen. Das ist der Preis von Weg 1.

**Messung:**

- Wahrheit gehalten, stille Nächte eingetragen: Bad Moon Rising 0 von 60.000, Trouble Brewing und Oster-Skript je 0 von 6.000, Sects & Violets unverändert 43 und 72 von je 6.000 (alle Barbier-Tausch).
- **Dämon gefunden, Bad Moon Rising, 400 Partien: 228 statt 222 vorn (57 %).** Zombuul, der als tot gilt: 9 statt 3 von 44 vorn, 30 statt 25 unter den ersten drei. Alle anderen Partien unverändert. Die gebaute Regel gibt in allen 90 Zombuul-Partien genau die Zahlen des Versuchs.
- Korpus: 194 Bretter, 4 neue für diese Regel. Kein altes Brett gibt eine andere Antwort. Python und JavaScript stimmen überein. 1.133 Tests grün, davon 13 neue.

**Was bleibt:** In den 22 Partien, in denen das Brett drei oder mehr Lebende zeigt, greift die Regel nicht (0 von 22 vorn). Und unter den Toten ist weiter offen, welcher der Zombuul ist.

**Schalter „the game is over“ auf der Website** (deine Entscheidung vom 04.10.2026, gebaut am selben Tag): Er steht als letzte Zeile unter **Information**, wird mit der Partie gespeichert und geht bei **Solve** und **How much is guesswork?** an den Solver. Der Rückblick braucht ihn nicht. Im Browser geprüft an einem Brett mit zwei Lebenden auf Bad Moon Rising: ohne Haken 555 Welten und kein Lebender als Dämon, mit Haken 1.419 Welten und die beiden Lebenden mit je 30 %. Die Anleitung für den Spieleabend nennt den Haken.

### Messung: der Zombuul, der als tot gilt, bei drei oder mehr Lebenden · *gemessen am 05.10.2026*

Der volle Bericht steht in `claude/messung-zombuul-tot-drei-lebende.md`. Kein Code am Solver geändert.

- **Woran man ihn erkennen könnte:** nur am Muster der Nächte. Ein Zombuul tötet nur nach einem Tag ohne Toten. In 4.000 gespielten Partien ist die Nacht nach einem Tag mit einem Toten beim Zombuul in 81 % still, beim Poe in 40 %, bei der Pukka in 39 %, beim Shabaloth in 24 %. Nach vier solchen stillen Nächten und keiner lauten ist es in 93 % ein Zombuul.
- **Ob der Solver es sieht:** nein. In den 22 Partien sagt das Muster allein im Mittel 70 % Zombuul, der Solver sagt 32 % und verteilt den Rest gleichmäßig auf Poe, Pukka und Shabaloth (24, 24, 20 %). Grund: Jede stille Nacht ist bei den anderen Dämonen gratis erklärbar (das Ziel konnte nicht sterben, der Dämon wurde gestoppt, der Poe wählte niemanden). Das ist nach den Regeln richtig, also fehlt keine Regel.
- **Preis im Versuch** (nur im Speicher, 400 Partien): Eine stille Nacht kostet jede Welt, deren Dämon hätte töten können, den Faktor 0,5 oder 0,25. In den 22 Partien steht der Zombuul dann in 3 oder 7 statt 0 vorn und in 17 oder 18 statt 9 unter den ersten drei. Über alle 400 Partien wird es aber schlechter: 225 oder 218 statt 228 vorn. Der Glaube an den Zombuul fließt auch dann zu den Toten, wenn der Zombuul lebt (dort 26 oder 21 statt 30 vorn). Keine wahre Welt geht verloren.
- **Was auch mit dem richtigen Typ bleibt:** welcher der Toten es ist. In 13 der 22 Partien steht der wahre Sitz unter den Toten vorn, vor ihm liegen dann nur lebende Sitze.

**Folgerung:** Deine Entscheidung „stille Nächte nicht bepreisen“ ist jetzt direkt gemessen und bestätigt. Die Stelle bleibt offen und hängt am Dorf im Simulator: Es richtet fast jeden Tag hin, deshalb tötet der Zombuul fast nie und hinterlässt kaum Spuren.

### Messung: das Dorf im Simulator · *gemessen am 05.10.2026*

Der volle Bericht steht in `claude/dorf-im-simulator-und-nachtmuster.md`. Am Simulator ist nichts geändert. Je 4.000 Partien mit `messung/dorf.py`.

- **Es richtet fast jeden Tag hin:** an 97 bis 99 % der Tage. In Bad Moon Rising überlebt der Hingerichtete an 21 % der Tage (Teufelsadvokat, Pazifist, Teedame, Narr, Segler), tot ist am Ende an 78 % der Tage jemand.
- **Es stimmt nicht ab wie ein Tisch.** Wer die meisten Stimmen hat, geht, auch mit einer einzigen. Nur 54 bis 59 % der Hinrichtungen hatten die halbe Zahl der Lebenden hinter sich, bei 6 bis 12 % hatte niemand gestimmt und ein Sitz wurde gezogen. Nach der Tischregel (meiste Stimmen, mindestens die Hälfte der Lebenden, kein Gleichstand) gäbe es an etwa 55 % der Tage eine Hinrichtung.
- **Es weiß nichts.** Nominiert wird ein gezogener Sitz, jeder Lebende stimmt mit 45 % zu, Böse für Böse mit 20 %. Der Dämon ist ausgenommen, solange die Partie mit ihm enden würde: 0 % der Hinrichtungen in Trouble Brewing und Sects & Violets, 6 % in Bad Moon Rising.
- **Folge für den Zombuul:** Er darf nur in 22 % seiner Nächte töten.

**Deine Entscheidung vom 05.10.2026:** Der Simulator bleibt, wie er ist. An deinem Tisch wird fast jeden Tag hingerichtet, die Rate passt also. Die Tischregel beim Abstimmen wird nicht gebaut, und keine Partie wird neu ausgeteilt.

### Website: das Muster der Nächte · *erledigt am 05.10.2026*

Unter den Nächten steht ein Kasten „Night pattern“, wenn ein Zombuul auf dem Skript ist. Er zählt die Nächte, getrennt nach dem Tag davor: nach einem Tag mit einem Toten und nach einem Tag ohne Toten, jeweils still oder mit Toten. Darunter steht die Regel „A Zombuul kills only after a day with no death“ und, je nach Zählung, „This pattern fits one“ oder „If the Demon is a Zombuul, something else killed on N nights“.

Der Kasten zählt nur, was auf dem Brett steht. Er ändert keine Zahl, und der Solver bleibt, wie er ist (deine Entscheidung „nur Fakten“ vom 05.10.2026). Geprüft in `tests/test_night_pattern.py` und im Browser.

### Sects & Violets: Simulator gegen Night-Walk · *untersucht und Night-Walk repariert am 05.10.2026*

Der volle Bericht steht in `claude/sv-simulator-gegen-night-walk.md`. Am Solver und am Simulator ist nichts geändert.

- **Ergebnis:** Alle 60 abweichenden Nächte (von 16.641) waren Lücken des Night-Walk, kein Regelfehler in Simulator oder Solver.
- **Lücke 1 (53 Nächte):** Der Night-Walk bekam gesagt, wer am **Ende** der Nacht betrunken oder vergiftet ist, und las das schon am Anfang. Tötet der Dämon das Liebchen und wird dadurch selbst betrunken, galt er schon vor dem Kill als betrunken. Dasselbe nach einem Barbier-Tausch, der den No Dashii und sein Gift erst nach dem Kill versetzt. Jetzt bekommt er drei Dinge gesagt: wer zu Beginn der Nacht gestört war, wer es im Lauf der Nacht wurde und wer es nicht mehr ist.
- **Lücke 2 (7 Nächte):** Ein Philosoph mit der Fähigkeit des Schlangenbeschwörers tauschte im Night-Walk nie. Jetzt wählt er an der Stelle des Schlangenbeschwörers, und zwei Schlangenbeschwörer in einer Nacht haben je ihr eigenes Ziel.
- **Nachher:** 0 von 16.641 Nächten (4 Nächte), 1 von 9.458 (6 Nächte, vorher 35). Bad Moon Rising, Trouble Brewing und das Oster-Skript bleiben bei 0.
- **Die eine verbliebene Nacht ist ein Fehler im Simulator** (offene Stelle 35): Er ordnet die Nacht nach dem Charakter, den ein Sitz **ausgeteilt** bekam, nicht nach dem, den er jetzt hat. Ein Sitz, den das Grubenweib zum Schlangenbeschwörer gemacht hat, handelt deshalb zu spät. Im Versuch (nur im Speicher) behebt die richtige Reihenfolge auch diese Nacht. Sie ändert 283 von 6.000 Partien Sects & Violets, keine auf den anderen Skripten und keines der sechs Bretter im Korpus.
- **Der Solver** hält in 57 der 60 betroffenen Partien die wahre Welt. Die 3 anderen sind Barbier-Tausche ohne gemeldeten Barbier (offene Stelle 4).

### Der Simulator ordnet die Nacht nach dem aktuellen Charakter · *erledigt am 05.10.2026*

Deine Entscheidung „Weg 1“. Eine Zeile in `tests/simulate.py`: Die Reihenfolge der Nacht liest den Charakter, den ein Sitz in dieser Nacht hat, nicht den ausgeteilten.

- **Night-Walk:** jetzt 0 Abweichungen auf allen Skripten, auch bei sechs Nächten (Sects & Violets 0 von 9.456).
- **Was sich ändert:** 283 von 6.000 Partien Sects & Violets laufen anders. Bad Moon Rising, Trouble Brewing, das Oster-Skript und alle Bretter im Korpus sind unverändert.
- **Wahre Welt gehalten, Sects & Violets neu gemessen:** 43 von 6.000 verloren (4 Nächte, wie vorher) und 69 von 6.000 (6 Nächte, vorher 72). Davon mit verstecktem Barbier 40 und 64.
- **Ein neuer Fund im Solver** (offene Stelle 36): In einer der neu gespielten Partien (Seed 1078) wählt ein Schlangenbeschwörer an Platz 11 und wird in derselben Nacht vom Grubenweib an Platz 16 zum Uhrmacher gemacht. Der Solver rechnet in ganzen Nächten, hält den Sitz in dieser Nacht für einen Uhrmacher und verwirft seine Wahl als Schlangenbeschwörer. Damit geht die wahre Welt verloren, in 1 von 6.000 Partien.
- **Nicht neu gemessen:** „Dämon gefunden“ für Sects & Violets (65 %, 400 Partien). Etwa 5 % der Partien sind neu, der Wert kann sich um wenige Punkte verschieben.
- 1.149 Tests, drei davon neu.

### Die ersten fünf experimentellen Charaktere · *erledigt am 05.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-1.md`.

**Deine Entscheidungen vom 05.10.2026:** Der erste Batch ist Gutsverwalter, Ritter, Shugenja, Nachtwächter und König. Der Dorftrottel aus dem Vorschlag ist nicht dabei: Sein Aufbau bringt denselben Charakter bis zu dreimal ins Spiel, und die Suche lässt jeden Charakter nur einmal zu. Dazu fünfmal Weg 1:

| | Entscheidung |
|---|---|
| A | Der Shugenja liest nach dem, wie ein Spieler registriert, wie Koch und Empath. |
| B | Beim Nachtwächter zählt nur die Zeile des Gewählten. Was der Nachtwächter selbst sagt, wird aufgezeichnet. |
| C | Der König zählt an seinem Platz in der Nacht, also mit den Toten dieser Nacht. |
| D | Ein Zombuul, der als tot gilt, zählt für den König als lebend. |
| E | Die drei Plätze, die die Nachtreihenfolge im Repo nicht kennt, sind von Hand eingetragen. |

**Gebaut, in Python und JavaScript:**

| Charakter | Zeile auf der Website | Was der Solver prüft |
|---|---|---|
| Gutsverwalter | „X ist gut“ | X registriert als gut. Ein Spion darf es sein, dann war er in dieser Nacht nicht gestört. Unter einem Vortox ist X böse. |
| Ritter | „X und Y sind nicht der Dämon“ | Keiner der beiden hält in dieser Nacht einen Dämon. Schergen sind erlaubt und können später Dämon werden. Unter einem Vortox ist der Dämon dabei. |
| Shugenja | „im Uhrzeigersinn“ oder „gegen den Uhrzeigersinn“ | Der nächste Sitz, der dort als böse registrieren kann, ist nicht weiter weg als der nächste auf der anderen Seite, der es muss. Bei gleicher Entfernung passt beides, auch unter einem Vortox. |
| Nachtwächter | „wählte X“, gesagt vom Nachtwächter | Aufgezeichnet. Datiert die Wahl: Bis zu dieser Nacht wird er geweckt, danach nicht mehr (Kammerzofe). |
| | „wurde geweckt: Y ist der Nachtwächter“, gesagt vom Gewählten | Y ist der Nachtwächter, lebte an seinem Platz in der Nacht und war nicht gestört. Ein falscher Name lässt sich nicht mit Gift erklären, denn ein gestörter Nachtwächter weckt niemanden. Ein Trunkenbold mit dem Plättchen auch nicht. Unter einem Vortox wird ein falscher Spieler gezeigt. |
| König | „Charakter C lebt“ | Es gibt mindestens so viele Tote wie Lebende, und ein Lebender registriert als C. Unter einem Vortox hält kein Lebender C. |
| | „erfuhr nichts“ | Es gibt weniger Tote als Lebende. Zeigt das Brett es anders, lebt einer der Toten: ein Zombuul. |

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 20 neue Bretter im Korpus, beide stimmen überein. |
| 2 | Simulator | Spielt alle fünf, auch betrunken, vergiftet und unter einem Vortox. |
| 3 | Night-Walk | 0 von 17.593 und 0 von 16.203 Nächten weichen ab (zwei eigene Skripte). |
| 4 | Vierzig gemischte Partien | 1 von 40 verliert die wahre Welt, nicht wegen der fünf (siehe Befund). |
| 5 | Website | Sechs Zeilen eintragbar, der Prüftest ist grün, im Browser geprüft. |
| 6 | Korpus und Suite | 214 Bretter, 1.210 Tests grün (61 neue). |

**Messung:**

- **Zwei eigene Skripte**, weil die fünf kein Skript haben (`tests/test_experimental.py`): eines mit Spion, Einsiedler und Zombuul, eines mit Vortox. Wahre Welt gehalten: 0 von 24.000 verloren (je 6.000 Partien über 4 und 6 Nächte).
- **Auskünfte, Night-Walk gegen Simulator:** 1 von 4.254 weicht ab. Dort wählt das Grubenweib den Schläger, und der Simulator fragt den Schläger nicht.
- **Grundskripte unverändert:** Trouble Brewing, Oster-Skript und Sects & Violets spielen Zeichen für Zeichen dieselben Partien (Prüfsummen gleich). Bad Moon Rising, Trouble Brewing und Oster-Skript: je 0 von 6.000 verloren. Sects & Violets: 43 von 6.000, wie vorher.
- **Korpus:** 134 alte Bretter geben dieselbe Antwort. Die 60 Zufallsbretter sind neu gezogen, weil ihr Vorrat an Charakteren um fünf gewachsen ist.

**Befund: Die gemischten Skripte waren schon vorher nicht sauber** (offene Stelle 37). `messung/tor.py` spielt gemischte Partien, einmal mit den fünf auf jedem Skript und einmal mit dem alten Stand ohne sie:

| 3.000 gemischte Partien, 4 Nächte | wahre Welt verloren | Night-Walk weicht ab |
|---|---|---|
| alter Stand, nichts Neues | 107 (3,6 %) | 129 von 8.456 Nächten |
| mit den fünf auf jedem Skript | 50 (1,7 %) | 45 von 8.367 Nächten |

Keine der 45 Nächte hängt am Nachtwächter, dem einzigen der fünf, der jemanden wählt. Von den 50 Partien bleiben 48 verloren, wenn man die Zeilen der fünf wegnimmt. Die anderen 2 haben ihre Ursache ebenfalls anderswo (Philosoph neben Kammerzofe, Barbier-Tausch mit einem Philosophen). Mit den fünf sind es weniger, weil sie auf jedem Skript fünf Plätze belegen, auf denen sonst etwas Schwieriges stünde.

Die Ursachen sind Paarungen, die es auf keinem Grundskript gibt:

| Paarung | Wo der Fehler sitzt |
|---|---|
| Vortox neben Rabenhüter oder Totengräber | Simulator: Der Rabenhüter bekommt unter einem Vortox die Wahrheit, beim Totengräber geht der Sitz verloren. |
| Vortox neben Koch, Empath, Orakel oder Schneiderin, mit Spion, Einsiedler oder Schläger | Solver: Eine falsche Auskunft, die durch Registrieren legal wäre, gilt ihm als wahr. Hier ist eine Lesart zu wählen. |
| Kammerzofe neben Schlangenbeschwörer | Simulator: Die Kammerzofe zählt nach dem ausgeteilten Charakter, nicht nach dem aktuellen. |
| Kammerzofe neben Philosoph | Solver: In der Nacht seiner Wahl gilt der Philosoph nicht als geweckt. Simulator: Danach weckt er ihn nie mehr. |
| Grubenweib wählt den Schläger | Simulator: Der Schläger antwortet nicht. |

### Die gemischten Skripte aufgeräumt · *erledigt am 07.10.2026*

Der volle Bericht steht in `claude/gemischte-skripte-aufgeraeumt.md`.

**Deine Entscheidung vom 07.10.2026:** erst die gemischten Skripte aufräumen, dann Batch 2.

**Ergebnis:** `messung/tor.py` spielt gemischte Partien auf Skripten, die Charaktere zusammenbringen, die sich auf keinem Grundskript begegnen.

| 3.000 gemischte Partien | wahre Welt verloren, vorher | jetzt | Night-Walk weicht ab, vorher | jetzt |
|---|---|---|---|---|
| 4 Nächte, nichts Neues | 96 (3,2 %) | 16 (0,5 %) | 32 von 8.325 Nächten | 25 von 8.316 |
| 4 Nächte, mit den fünf aus Batch 1 | 50 (1,7 %) | 14 (0,5 %) | 12 von 8.301 | 9 von 8.284 |
| 6 Nächte, nichts Neues | 106 (3,5 %) | 20 (0,7 %) | 39 von 10.461 | 30 von 10.451 |

„Vorher“ ist der Stand nach Batch 1. Vor Batch 1 waren es 107, seitdem werden die Skripte aus einem um fünf Charaktere größeren Vorrat gezogen.

**Berichtigung zum 05.10.2026:** Die Zahl „Night-Walk weicht in 129 von 8.456 Nächten ab“ war zum größten Teil ein Fehler in meinem Messskript. Es lief Nächte nach, die nie gespielt wurden, wenn ein Alsaahir die Partie beendet hatte. Richtig gemessen waren es 32 von 8.325. Die Zahl der verlorenen wahren Welten war davon nicht betroffen.

**Was falsch war, im Simulator** (er las die ausgeteilten Charaktere, wo er die von heute Nacht meinte, oder spielte etwas nicht):

| Paarung | Fehler | Behoben |
|---|---|---|
| Vortox neben Totengräber | Die falsche Auskunft verlor ihren Sitz und sprach immer von Sitz 1. Das galt auch für einen vergifteten Totengräber in Trouble Brewing. | Der Sitz bleibt, nur der Charakter ist falsch. |
| Vortox neben Rabenhüter | Er bekam immer die Wahrheit, auch vergiftet. | Er bekommt jetzt etwas Falsches. |
| Kammerzofe neben Schlangenbeschwörer oder Grubenweib | Sie zählte nach dem ausgeteilten Charakter. | Sie zählt nach dem Charakter von heute Nacht. |
| Kammerzofe neben Philosoph | Nach seiner Wahl wurde er nie mehr geweckt. | Er wird geweckt wie der Charakter, den er genommen hat. |
| Kammerzofe neben Charakteren, die ihre Fähigkeit einmal nutzen | Die Nacht, in der sie sie nutzen, zählte nicht (Schneiderin in Nacht 1). | Sie zählt. |
| Waschweib, Bibliothekar, Koch nach einem Tausch in Nacht 1 | Sie lasen die Charaktere vor dem Tausch. | Sie lesen den Stand an ihrem Platz in der Nacht. |
| Baron neben Fang Gu | Beide konnten im selben Beutel liegen, der nur für einen gezählt war. Diese Welt ist nicht legal. | Höchstens ein Charakter, der den Aufbau ändert. |
| Fang Gu springt in den Trunkenbold | Der neue Fang Gu galt für den Rest der Partie als betrunken und tötete nie. | Das falsche Plättchen endet, wenn der Sitz einen anderen Charakter bekommt. |
| Giftmischer neben Grubenweib | Der ausgeteilte Sitz vergiftete weiter, nachdem er verwandelt war, und ein neu erschaffener Giftmischer vergiftete nie. | Es vergiftet, wer den Charakter heute Nacht hält. Wird er in derselben Nacht verwandelt, endet das Gift. |
| Gestörter Sitz nach einem Tausch | Er hörte Auskünfte für den Charakter, den er abgegeben hatte. | Er hört, was zu seinem heutigen Charakter passt. |

**Was falsch war, im Solver** (Python und JavaScript):

| Paarung | Fehler | Behoben |
|---|---|---|
| Kammerzofe neben Philosoph | In der Nacht seiner Wahl galt er nur als geweckt, wenn der genommene Charakter aufwacht. | Er ist in dieser Nacht wach, weil er wählt. |
| Wahrsagerin unter einem Vortox | Ein „Nein“ auf zwei gute Spieler galt als wahr. Liegt der rote Hering im Paar, ist es falsch. | Der rote Hering wird auch unter einem Vortox gesucht. |
| Kammerzofe unter einem Vortox | Eine Zahl galt als wahr, sobald sie möglich war, auch wenn eine zweite genauso möglich war. | Wahr ist sie nur, wenn keine andere möglich ist. |
| Glücksspieler neben Schlangenbeschwörer, Grubenweib oder Barbier | Der Tipp wurde am Stand nach der Nacht geprüft. Der Glücksspieler rät aber an Platz 10, vor allen, die Charaktere bewegen. | Geprüft wird der Stand vor der Nacht. Stirbt er und wird danach verwandelt, bleibt sein Tod erklärt. |
| Philosoph mit der Fähigkeit des Glücksspielers | Sein falscher Tipp tötete ihn nicht, weil die Regel nur den echten Glücksspieler kannte. | Jeder, der die Fähigkeit hat, riskiert seinen eigenen Tipp. Auch im Night-Walk. |
| Exorzist neben Fang Gu | Nannte er den Außenseiter, in den der Fang Gu gleich danach sprang, galt der Dämon als gestoppt. | Es zählt der Dämon, den es an Platz 21 gab. |
| Fang Gu springt in den Trunkenbold | Das falsche Plättchen störte den Sitz weiter. | Es endet mit dem Charakter, wie im Simulator. |
| Philosoph nimmt die Verrückte | Zwei Regeln riefen sich endlos gegenseitig auf, der Solver stürzte ab. | Er wacht dafür nicht auf. |

**Drei Fehler der Website,** die erst die gemischten Bretter gezeigt haben:

| Fehler | Folge | Behoben |
|---|---|---|
| Die Regel für den Tod der Akrobatin rief in JavaScript einen Namen auf, den es nicht gab. | Jedes Brett mit einer eingetragenen Wahl der Akrobatin brach auf der Website mit einem Fehler ab. Python war nicht betroffen. | Ja. |
| Die Zeile einer Akrobatin, die in derselben Nacht stirbt, wurde abgelehnt („wurde getötet und ist nie aufgewacht“). | Etwa jedes 25. gemischte Brett ließ sich nicht eintragen. Sie stirbt aber gerade wegen ihrer Wahl, wie der Glücksspieler. | Ja, in Python und JavaScript. |
| Die Zeile des Ballonfahrers galt in JavaScript unter einem Vortox als gewogene Auskunft. | JavaScript verwarf jede Welt mit einem arbeitenden Vortox neben einem Ballonfahrer, Python nicht. | Ja. |

**Messung:**

- **Python gegen JavaScript:** Die wahre Welt von 4.446 gemischten Partien kostet in beiden Sprachen dasselbe (vorher brach JavaScript bei 82 von 1.421 ab). Im Korpus stehen 9 gemischte Bretter, je eines pro behobener Klasse.
- **Grundskripte:** Trouble Brewing, Bad Moon Rising, Oster-Skript und die zwei eigenen Skripte aus Batch 1 verlieren weiter 0 von je 6.000 Partien (4 und 6 Nächte). Sects & Violets: 62 von 6.000, vorher ebenfalls 62, davon 58 die Barbier-Klasse aus Stelle 4. Night-Walk: 0 abweichende Nächte auf allen sechs Skripten.
- **Der Simulator spielt einige Partien anders als vorher.** Bad Moon Rising: keine. Trouble Brewing und Oster-Skript: 4 % der Partien haben eine berichtigte Totengräber-Zeile, 0,4 % verlaufen anders (wegen des Rabenhüters). Sects & Violets: 8 % verlaufen anders, weil ein vergifteter Sitz nach einem Tausch jetzt zu seinem neuen Charakter befragt wird. Die Prüfsummen in `messung/tbhash.py` sind deshalb neu.
- **Tests:** 1.232 grün, davon 22 neue in `tests/test_mixed_scripts.py`. Der letzte davon spielt 600 gemischte Partien je Lauf und lässt nur die Seeds durch, die mit Grund auf der Liste stehen.
- **Korpus:** 223 Bretter. 212 alte geben dieselbe Antwort. `sv-played-672` ist eine der Partien, die jetzt anders verlaufen. `random-58` behält 150 statt 141 Welten: Dort kann der Fang Gu in eine Verrückte springen, die danach wirklich tötet.

**Was noch verloren geht** (16 von 3.000 ohne die fünf, 14 von 3.000 mit ihnen):

| Klasse | ohne die fünf | mit den fünf | Stand |
|---|---|---|---|
| Barbier-Tausch, den niemand gemeldet hat | 10 | 6 | Offene Stelle 4, nach deiner Regel gewollt. |
| Vortox und Registrieren (Koch, Empath, Orakel, Schneiderin, Wahrsagerin) | 5 | 3 | *Behoben am selben Tag,* siehe unten. Danach sind es 11 und 11. |
| Gastwirt schützt einen Fang Gu, der springt | 0 | 2 | Offene Stelle 41, Regelfrage. |
| Mathematiker unter einem Vortox | 0 | 1 | Offene Stelle 6. |
| Eine Auskunft stimmt nur durch Registrieren, in einer Nacht, in der alle betrunken sind | 1 | 0 | Offene Stelle 42. |
| Einzelfälle | 0 | 2 | Einer ist die offene Stelle 36 (Gastwirt wählt und wird in derselben Nacht verwandelt). Den anderen habe ich nicht zugeordnet (Seed 461: Trunkenbold mit dem Plättchen des Schlangenbeschwörers neben einem Philosophen, der dieselbe Fähigkeit nahm). |

**Vortox und Registrieren · *entschieden und gebaut am 07.10.2026*** (frühere offene Stelle 38). Unter einem Vortox muss die Auskunft eines Bürgers falsch sein. **Deine Entscheidung: Weg 1, die Wirklichkeit zählt, und die Adlige auch.** Beispiel: Ein Koch sitzt an einem Tisch ohne böses Paar, neben dem Dämon sitzt ein Einsiedler. Sagt der Erzähler „1“, ist das falsch, weil es in Wirklichkeit kein böses Paar gibt. Dass der Einsiedler als böse registrieren dürfte, macht die Zahl nicht wahr.

| Charakter | Unter einem Vortox gilt als wahr (und kann deshalb nicht gesagt worden sein) |
|---|---|
| Koch | Die Zahl der Paare, die wirklich böse sind. |
| Empath | Die Zahl der Nachbarn, die wirklich böse sind. |
| Orakel | Die Zahl der Toten, die wirklich böse sind. |
| Schneiderin | Ob die zwei wirklich auf derselben Seite stehen. |
| Wahrsagerin | „Ja“, wenn ein Dämon oder der rote Hering im Paar ist. Ein „Ja“ auf einen Einsiedler ist falsch. |
| Jongleur | Die Zahl der Tipps, die den wirklichen Charakter treffen. |
| Großmutter | Der wirkliche Charakter eines wirklich guten Spielers. |
| Adlige | Genau einer der drei ist wirklich böse. Vorher las der Code hier als einziger streng: falsch war nur, was auch mit Registrieren nicht „genau einer“ ergeben konnte. Der Simulator verfälscht jetzt ebenfalls nach der Wirklichkeit. |

Ohne Vortox ändert sich nichts: Eine ehrliche Auskunft muss weiter nur legal sein, also mit Registrieren stimmen können. Waschweib, Bibliothekar, Detektiv, Träumer, Totengräber, Rabenhüter, Gutsverwalter und König rechneten schon so.

| 3.000 gemischte Partien | wahre Welt verloren, vor der Entscheidung | danach |
|---|---|---|
| 4 Nächte, nichts Neues | 16 | 11 (0,4 %) |
| 4 Nächte, mit den fünf aus Batch 1 | 14 | 11 (0,4 %) |
| 6 Nächte, nichts Neues | 20 | 15 (0,5 %) |

Die Grundskripte verlieren dieselben Partien wie vorher (Sects & Violets 23 und 39 von je 3.000, alle anderen 0). Das Oster-Skript spielt einige Partien anders, weil eine vergiftete Adlige jetzt eine andere falsche Auskunft hört. Neue Prüfsumme: `EASTER b58eb3f2d8074508`. Python und JavaScript kosten die wahre Welt von 4.446 gemischten Partien gleich. Im Korpus stehen 5 neue Bretter für diese Regel (228 insgesamt, alle 223 alten geben dieselbe Antwort). 1.239 Tests sind grün.

### Die zweiten fünf experimentellen Charaktere · *erledigt am 07.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-2.md`.

**Dein Auftrag vom 07.10.2026:** „Such fünf kleine aus und mach direkt weiter.“ Ausgesucht: **Banshee, Eiferer, Ketzer, Goblin und Ojo**, also ein Bürger, zwei Außenseiter, ein Scherge und ein Dämon. Keiner von ihnen liest etwas, nur der Ojo handelt nachts. Die Regeln sind aus dem Wiki gelesen.

**Sechs Lesarten habe ich selbst gewählt,** weil du nicht gefragt werden wolltest. Jede lässt sich umdrehen:

| | Was ich gewählt habe | Warum |
|---|---|---|
| A | Die Ansage der Banshee ist eine Tatsache ohne Sitz: „Heute Nacht starb die Banshee.“ Welcher der Toten sie war, sagt die Welt. | Das Wiki lässt den Erzähler nur ansagen, dass sie starb. |
| B | Geprüft wird, dass eine Banshee in dieser Nacht starb und nicht gestört war. Nicht geprüft wird, dass der Dämon sie getötet hat. | Was einen Sitz getötet hat, kann eine Zeile den Solver nicht fragen. Das lässt eher zu viel durch als zu wenig. |
| C | Ein Eiferer, der nicht abgestimmt hat, kostet die Welt den Faktor 0,1. Er macht sie nicht unmöglich. | Nach dem Wiki wäre es Betrug. Am Tisch ist eine nicht eingetragene Stimme aber wahrscheinlicher, und eine fehlende Stimme darf die wahre Welt nicht kosten. |
| D | Der Goblin wird nur geprüft, wenn der Sprecher hingerichtet wurde, daran starb und die Partie weiterging. Wurde er hingerichtet und überlebte, sagt das Brett nichts. | Ob „hingerichtet“ ohne Tod für den Sieg reicht, steht nicht im Wiki. |
| E | Nennt der Ojo den Charakter des Schlägers, gilt der Schläger als gewählt. | Das Wiki zum Schläger nennt als Beispiel einen Höfling, der den Schläger wählt (siehe offene Stelle 45). |
| F | Der Platz des Ojo in der Nacht ist von Hand eingetragen (nach der Vigormortis). | Die Nachtreihenfolge im Repo kennt ihn nicht (offene Stelle 39). |

**Gebaut, in Python und JavaScript:**

| Charakter | Zeile auf der Website | Was der Solver prüft |
|---|---|---|
| Banshee | „Banshee announced“ (Nacht) | Eine Banshee starb in dieser Nacht und war nicht gestört. Eine Welt ohne solche Banshee ist unmöglich. Ein Trunkenbold mit dem Plättchen zählt nicht, ein Philosoph mit der Fähigkeit schon. Ein Vortox ändert nichts (ihr Jinx). |
| Eiferer | keine | An einem Tag mit eingetragenen Stimmen, einer Nominierung und fünf oder mehr Lebenden hat der Eiferer abgestimmt. Sonst kostet die Welt den Faktor 0,1 je Tag. |
| Ketzer | keine | Nichts. Die Partie endet im selben Moment, nur der Sieger ist vertauscht. |
| Goblin | „Goblin claim“ (Tag) | Wer das sagt, hingerichtet wird und stirbt, während die Partie weitergeht, war kein arbeitender Goblin. War er der Goblin, muss er an diesem Tag gestört gewesen sein. Jeder darf es sagen. |
| Ojo | keine | Tötet wie jeder Dämon einen Spieler je Nacht. Er gibt den Stern nicht weiter, wenn er nachts stirbt. |

Der Simulator spielt alle fünf: Der Eiferer stimmt immer ab, der Goblin sagt es in 70 % der Fälle, wenn er hingerichtet wird, und beendet damit die Partie, wenn er nicht gestört ist. In 6 % der Hinrichtungen sagt es jemand anderes.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 15 neue Bretter im Korpus, beide stimmen überein. Die wahre Welt von 4.453 gemischten Partien kostet in beiden gleich. |
| 2 | Simulator | Spielt alle fünf. 3.000 gemischte Partien: 305 Ansagen der Banshee, 687 Goblin-Sätze, etwa 220 Partien, die ein Goblin gewinnt. |
| 3 | Night-Walk | Alle 305 Ansagen der Banshee passen zum Night-Walk. Auf den zwei eigenen Skripten weicht 1 von 16.360 Nächten ab (offene Stelle 46). |
| 4 | Gemischte Partien mit den fünf | 6 von 3.000 verlieren die wahre Welt (4 Nächte), 11 von 3.000 bei 6 Nächten. Keine wegen der Zeilen der fünf. |
| 5 | Website | Zwei neue Zeilen eintragbar, im Browser geprüft. |
| 6 | Korpus und Suite | 243 Bretter, 1.280 Tests grün (41 neue). |

**Messung:**

- **Zwei eigene Skripte** (`tests/test_experimental_2.py`), eines wie Trouble Brewing und eines wie Bad Moon Rising. Wahre Welt gehalten: 1 von 12.000 verloren. Diese eine Partie (Seed 2118, 6 Nächte) geht an der Grenze von 400 Erzählungen verloren, nicht an den fünf: Mit einer höheren Grenze hält der Solver sie. Das ist das erste Mal, dass die Grenze messbar eine wahre Welt kostet (offene Stelle 22).
- **Grundskripte:** Trouble Brewing, Bad Moon Rising, Oster-Skript und die zwei Skripte aus Batch 1 verlieren 0 von je 6.000. Sects & Violets 62 von 6.000 wie vorher.
- **Gemischte Partien ohne Pflicht-Charaktere:** 15 von 3.000 (0,5 %). Das ist nicht mit den 11 von vorher zu vergleichen: Die Skripte werden jetzt aus 93 statt 88 Charakteren gezogen, es sind andere Partien. Von den 15 sind 10 die Barbier-Klasse, 2 die offene Stelle 41, 2 der Mathematiker unter einem Vortox (Stelle 6) und 1 ein Philosoph mit der Fähigkeit des Höflings.
- **Korpus:** 168 alte Bretter geben dieselbe Antwort. Die 60 Zufallsbretter sind neu gezogen, weil ihr Vorrat um fünf gewachsen ist.
- **Benannte gemischte Partien bleiben stabil:** Tests und Korpus ziehen ihre gemischten Skripte aus dem Vorrat vom 07.10.2026 (88 Charaktere), damit „Seed 1250“ nach jedem Batch dieselbe Partie bleibt (`an_awkward_script(as_named=True)`). Das Tor zieht aus allem.

**Nebenbei gefunden und behoben:**

| Wo | Fehler | Folge |
|---|---|---|
| Website | Hielt eine feste Tatsache in einer Welt nicht (ein Schuss, der tötete, eine Nominierung, die den Nominierenden tötete) und stand danach noch eine erfundene Zeile auf dem Brett, zählte JavaScript die Welt als möglich mit Gewicht null. Python verwarf sie. | Die Zahl „worlds remain“ konnte auf der Website zu hoch sein. Die Prozente stimmten. |
| Simulator | Ein gestörter Spion oder Einsiedler wurde Waschweib, Bibliothekar und Detektiv trotzdem als etwas anderes gezeigt. Deine Regel sagt: Wer gestört ist, registriert nicht anders. | Trouble Brewing spielt deshalb einige Partien anders (neue Prüfsumme `TB 4ff5ece3d7c1f8a7`). Verloren ging dort nichts. |
| Simulator | Das Dorf richtete den Dämon hin und spielte den Extratag des Strippenziehers, obwohl eine Scharlachrote Frau bereitstand. Sie übernimmt zuerst. | Nur auf gemischten Skripten. |
| Solver | Meine Regel für den Exorzisten vom selben Tag griff zu weit: Tauschte ein Schlangenbeschwörer vorher mit dem Dämon und tötete der neue Dämon den alten, galt der alte als genannt. | Jetzt zählt der alte Dämon nur, wenn er als Dämon starb (Sprung, Stern). |

### Deine Antworten zu Batch 2 und der Höfling · *erledigt am 08.10.2026*

Der Nachtrag steht im Bericht `claude/experimentelle-charaktere-batch-2.md`.

**Deine Antworten vom 08.10.2026:** A, E und F bleiben. B, C und D sind umgedreht. Beim Höfling gilt Weg 1, wie im Wiki.

| | Deine Regel | Was der Solver jetzt tut |
|---|---|---|
| B | Die Banshee wird nur angesagt, wenn der Dämon sie getötet hat. Auch ihre Fähigkeit im Tod gilt nur dann. | Steht „Banshee announced“ auf dem Brett, muss die Banshee in dieser Nacht durch den Dämon gestorben sein. Eine Welt, in der sie anders starb (Attentäter, Klatschbase, Pate), ist unmöglich. Gebaut in der Todes-Mechanik: Jede andere Ursache prallt an ihr ab. |
| C | Ein Eiferer, der nicht abstimmt, ist kein Eiferer. | An einem Tag mit eingetragenen Stimmen, einer Nominierung und fünf oder mehr Lebenden ist eine Welt unmöglich, in der der Eiferer nicht abgestimmt hat. Der Faktor 0,1 ist weg. Eine Vergiftung entschuldigt das nicht, weil ein Eiferer seine Fähigkeit nicht nutzt, sondern einhalten muss. |
| D | Ein Goblin, der hingerichtet wird und nicht stirbt, beendet die Partie trotzdem. | Geprüft wird jetzt jeder hingerichtete Sprecher, nicht nur einer, der daran starb. Ging die Partie danach weiter, war er kein arbeitender Goblin. Im Simulator gewinnt ein hingerichteter Goblin auch, wenn er überlebt. |
| Höfling | Nennt der Höfling den Schläger, zählt das als Wahl des Schlägers. | Ist der Höfling in dieser Nacht der Erste, wird er betrunken, und der Schläger bleibt nüchtern. Solver, Simulator und Night-Walk rechnen so. Die Abweichung für das Einzelspieler-Spiel steht in `claude/handover-hoefling-schlaeger.md`. |

**Messung:**

| Was | Ergebnis |
|---|---|
| Bad Moon Rising | 0 von 6.000 verloren, Night-Walk 0 von 8.467 Nächten abweichend. Die Partien sind etwas anders, weil der Höfling eine Wahl mehr hat. |
| Zwei eigene Skripte aus Batch 2 | 1 von 12.000 verloren (Seed 1073, 6 Nächte). Wie vorher an der Grenze von 400 Erzählungen: Mit 2.000 hält der Solver sie. Seed 2118 ist jetzt eine andere Partie und wird gehalten. |
| Andere Grundskripte | Trouble Brewing, Oster-Skript, Sects & Violets: Prüfsummen unverändert. Sects & Violets 62 von 6.000 wie vorher, die anderen 0. |
| Gemischte Partien mit den fünf | 7 von 3.000 bei 4 Nächten, 11 von 3.000 bei 6 Nächten. Keine wegen der Zeilen der fünf. Neu verloren ist Seed 304: Weil der Höfling jetzt auch den Schläger nennen kann, verläuft die Partie anders und landet in der bekannten Klasse „Philosoph mit der Fähigkeit des Höflings“. |
| Gemischte Partien ohne Pflicht-Charaktere | 16 von 3.000. Neu ist Seed 1576, aus demselben Grund eine andere Partie, und sie gehört zur Barbier-Klasse. |
| Banshee, Simulator gegen Night-Walk | 316 Ansagen, 0 abweichend. |
| Python gegen JavaScript | Die wahre Welt von 2.972 gemischten Partien kostet in beiden gleich. |
| Korpus | 237 von 243 Brettern geben dieselbe Antwort. Zwei Bad-Moon-Rising-Partien sind neu gespielt (Höfling). Vier Bretter auf dem eigenen Skript mit Banshee geben andere Prozente, weil ihr Tod jetzt dem Dämon gehören muss. |
| Suite | 1.287 Tests grün, 4 davon neu (der Höfling, der den Schläger nennt). |


### Die dritten fünf experimentellen Charaktere · *erledigt am 08.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-3.md`.

**Dein Auftrag vom 08.10.2026:** „Such aus.“ Ausgesucht habe ich die fünf kleinsten, die noch übrig waren: **Magierin, Mohnzüchter, Politiker, Petze und Geist**. Das sind zwei Bürger, zwei Außenseiter und ein Scherge. Vier von ihnen ändern nur, was das böse Team weiß oder wer am Ende gewinnt. Das zeigt kein Brett. Der Geist ändert, wer nachts wach ist, und das sieht die Kammerzofe.

| Charakter | Was der Solver daraus macht |
|---|---|
| Magierin | Nichts. Sie wacht nie für sich auf. |
| Mohnzüchter | Nichts. Wenn das böse Team in der Nacht seines Todes geweckt wird, ist das nicht ihre eigene Fähigkeit. Die Kammerzofe zählt es nicht. |
| Politiker | Nichts. Ob er die Seite wechselt, entscheidet sich erst nach der Partie. |
| Petze | Nichts. Die Schergen bekommen ihre Bluffs, ohne dass das als Aufwachen durch ihre eigene Fähigkeit zählt. |
| Geist | Er wacht in jeder Nacht auf, in der ein anderer böser Spieler durch seine eigene Fähigkeit aufwacht. Die Kammerzofe zählt ihn. Ist das Aufwachen des anderen Bösen offen (der Dämon in Nacht 1, der Exorzist), ist es auch beim Geist offen. |

**Vier Lesarten hatte ich selbst gewählt:**

| | Was ich gewählt habe | Warum |
|---|---|---|
| A | Der Geist zählt für die Kammerzofe als durch seine eigene Fähigkeit geweckt. | Der Erzähler weckt ihn nur wegen seiner Fähigkeit. Das Wiki sagt zur Kammerzofe nichts. |
| B | Geweckt wird er nur, wenn ein anderer Böser durch seine eigene Fähigkeit aufwacht. Schergen- und Dämonen-Info in Nacht 1 zählen nicht. Ein Spion, der das Grimoire sieht, zählt. Ein Böser Zwilling nur in Nacht 1. | Deine Regel vom 02.10.2026: Der Dämon in Nacht 1 zählt nicht für die Kammerzofe. Der Spion öffnet die Augen, auch wenn er nur etwas gezeigt bekommt. |
| C | Ein betrunkener oder vergifteter Geist zählt trotzdem. | Er wird geweckt, um zu erfahren, dass er nicht schauen darf. So rechnet der Solver bei jedem gestörten Charakter. |
| D | Lebt ein Mohnzüchter, ist offen, ob der Spion das Grimoire gesehen hat. | Ihr Jinx: Hat der Mohnzüchter seine Fähigkeit, sieht der Spion das Grimoire nicht. Ob er sie hat, weiß der Solver an dieser Stelle nicht. |

Nicht gebaut: der Jinx von Magierin und Geist. Nach jeder Hinrichtung darf eine lebende Magierin öffentlich raten, wer der Geist ist. Liegt sie richtig, muss der Dämon in dieser Nacht den Geist wählen.

**Deine Antworten vom 08.10.2026:** A und B sind richtig. C und D sind umgedreht, und das ist gebaut:

| | Deine Regel | Was der Solver jetzt tut |
|---|---|---|
| C | Ein betrunkener oder vergifteter Geist wacht nicht auf. | Die Kammerzofe zählt ihn dann nicht. Braucht ihre Zahl einen wachen Geist, muss er nüchtern gewesen sein. Braucht sie einen schlafenden, muss er gestört gewesen sein. In beiden Fällen darf stattdessen die Kammerzofe selbst gestört gewesen sein. Der Solver probiert beide Wege. |
| D | Der Spion sieht das Grimoire nicht, solange der Mohnzüchter lebt. | Ob der Mohnzüchter dabei gestört ist, spielt keine Rolle. Ein Spion neben einem lebenden Mohnzüchter weckt den Geist nicht. |

Dass der Jinx von Magierin und Geist nicht gebaut ist, passt für dich.

Für C kann eine Zeile jetzt sagen: „entweder die Kammerzofe war gestört oder der Geist“. Der Solver probiert beide Wege, so wie beim Vortox mit dem Mathematiker. Gemessen: Auf dem Skript wie Bad Moon Rising fragte die Kammerzofe 324-mal nach einem Geist, 70-mal war er gestört, und 0 von 6.000 Partien verlieren die wahre Welt. Die gemischten Partien verlieren dieselben 6 von 3.000 wie vorher, Python und JavaScript stimmen auf 2.984 Partien überein. Im Korpus stehen zwei neue Bretter mit einem Höfling, der den Geist nennt (255 insgesamt). 1.311 Tests sind grün.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 10 neue Bretter im Korpus, beide stimmen überein. Die wahre Welt von 2.984 gemischten Partien kostet in beiden gleich. |
| 2 | Simulator | Spielt alle fünf. Die Kammerzofe zählt den Geist nach derselben Regel. In 3.000 gemischten Partien fragte sie 50-mal nach einem Geist. |
| 3 | Night-Walk | Keiner der fünf handelt nachts. Auf den zwei eigenen Skripten weicht 1 von 17.222 Nächten ab, nicht wegen der fünf (offene Stelle 47). |
| 4 | Gemischte Partien mit den fünf | 6 von 3.000 verlieren die wahre Welt bei 4 Nächten, 8 bei 6 Nächten. Keine wegen der fünf. |
| 5 | Website | Ein Brett mit Geist-Skript und Kammerzofe im Browser gelöst. |
| 6 | Korpus und Suite | 253 Bretter, 1.308 Tests grün (21 neue). |

**Messung:**

| Was | Ergebnis |
|---|---|
| Zwei eigene Skripte (eines wie Trouble Brewing, eines wie Bad Moon Rising mit Kammerzofe und Spion) | 0 von 12.000 Partien verlieren die wahre Welt. |
| Grundskripte | Prüfsummen von Trouble Brewing, Oster-Skript und Sects & Violets unverändert. Bad Moon Rising 0 von 6.000, Sects & Violets 62 von 6.000 wie vorher. |
| Gemischte Partien mit den fünf | 6 von 3.000: 3 Barbier-Klasse, 1 Mathematiker unter einem Vortox (Stelle 6), 1 Philosoph und ein Trunkenbold mit demselben Plättchen (Stelle 43), 1 Fang Gu springt in einen Schläger, den vorher in derselben Nacht ein Glücksspieler gewählt hat (Stelle 36). Bei 6 Nächten sind es 8, dieselben Klassen, davon 5 Barbier-Klasse. |
| Gemischte Partien ohne Pflicht-Charaktere | 11 von 3.000. Wieder andere Partien als bei Batch 2, weil der Vorrat um fünf gewachsen ist. |
| Korpus | 183 alte Bretter geben dieselbe Antwort. Die 60 Zufallsbretter sind neu gezogen, weil ihr Vorrat gewachsen ist. |

**Nebenbei gefunden und behoben:** Der Simulator weckte den Geist neben einem Bösen Zwilling in jeder Nacht. Der Böse Zwilling sieht seinen Zwilling aber nur in Nacht 1. Gefunden am Tor (Seed 1623), bevor etwas gemessen war.

### Die vierten vier experimentellen Charaktere · *erledigt am 10.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-4.md`.

**Dein Auftrag vom 08.10.2026:** „Diese vier alleine, sag mir aber vorher deine Interpretation.“ Ich habe die Lesarten A bis M vorgelegt. Deine Antworten vom 10.10.2026: alles wie vorgeschlagen, mit zwei Klarstellungen. Der Angstmacher wird nur angesagt, wenn er wirklich einen **neuen** Spieler wählt. Ein Wesir, der an seinem ersten Tag vergiftet ist, hat keine Fähigkeit und wird **gar nicht** angesagt. Gebaut ist genau das, umbauen musste ich nichts.

| Charakter | Zeile auf der Website | Was der Solver daraus macht |
|---|---|---|
| Unschuld | „Damsel guess“ (Tag) | Nur der erste öffentliche Tipp eines Schergen zählt. Trifft er die lebende Unschuld und geht die Partie weiter, war sie gestört. Ein gestörter Scherge gewinnt trotzdem. Spion im Spiel, jetzt oder früher: Unschuld vergiftet (Jinx). |
| Angstmacher | „Fearmonger chose“ (Nacht) | Tatsache: ein lebender Angstmacher hat einen neuen Spieler gewählt, auch gestört. Fehlende Ansage sagt nichts. Das Spielende spielt nur der Simulator. |
| Wesir | „Vizier announced“ (Tag), mit Sitz | Tatsache: dieser Sitz ist an seinem ersten Tag der Wesir und arbeitet. Tagsüber kann er nicht sterben; gestört schon, außer ein Höfling hat ihn betrunken gemacht (Jinx). Wacht mit dem Angstmacher auf. |
| Drehorgelspieler | „Blind vote“ (Tag) | Tatsache: ein lebender, arbeitender Drehorgelspieler an diesem Tag. Ein Tag mit Stimmen hatte keinen arbeitenden. Selbst betrunken kostet nichts, der Mathematiker zählt es nicht. |

Daraus folgt auch: Das Blumenmädchen wird an einem blinden Tag nicht gewertet, weil keine Stimmen auf dem Brett stehen. Angstmacher und Drehorgelspieler wachen jede Nacht auf, die Kammerzofe zählt sie, und sie wecken den Geist.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 17 neue Bretter, beide stimmen überein. 1.488 gemischte Partien mit den vier kosten die wahre Welt in beiden gleich. |
| 2 | Simulator | Spielt alle vier. In 3.000 gemischten Partien: 1.702 Tipps auf die Unschuld, 1.921 Ansagen des Angstmachers, 639 des Wesirs, 1.443 blinde Tage. |
| 3 | Night-Walk | Kennt die Wahl des Angstmachers. Auf den eigenen Skripten 1 von 15.483 Nächten abweichend (offene Stelle 47). |
| 4 | Gemischte Partien mit den vier | 11 von 3.000 bei 4 Nächten, 9 bei 6 Nächten. Keine wegen der vier. |
| 5 | Website | Vier neue Zeilen, im Browser geprüft. |
| 6 | Korpus und Suite | 272 Bretter, 1.342 Tests grün (31 neue). |

**Messung:** Die zwei eigenen Skripte verlieren 0 von 12.000 Partien. Grundskripte unverändert (Prüfsummen gleich, Bad Moon Rising 0, Sects & Violets 62 von 6.000). Die 11 gemischten Partien: 4 Barbier-Klasse, 1 Stelle 43, 1 Stelle 41, 1 Stelle 6, und 4 in drei kleinen Klassen, die neu sind und nichts mit den vier zu tun haben (offene Stelle 48).

**Nebenbei gefunden und behoben:** Im Simulator wählte ein Angstmacher, den das Grubenweib in derselben Nacht vorher verwandelt hatte (Platz 16 vor 17). Der Night-Walk meldete einen Charakter als „nicht gesagt bekommen“, obwohl der Sitz in dieser Nacht vorher zu etwas anderem gemacht worden war. Ohne die vier weicht er jetzt in 15 statt 19 von gut 8.000 gemischten Nächten ab.

### Die fünften fünf experimentellen Charaktere · *erledigt am 10.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-5.md`.

**Dein Auftrag vom 10.10.2026:** „such aus“. Ich habe Chorknabe, Prinzessin, Golem, Psychopath und Witwe mit den Lesarten A bis P vorgelegt. Deine Antworten: alles wie vorgeschlagen. Dazu zwei Hinweise: Ein Skript mit Chorknabe und ohne König ist falsch gebaut. Und wer bei der Hinrichtung Schere-Stein-Papier spielen muss, ist zu 100 % der Psychopath. Ein Tagestod durch den Yaggababble kommt erst, wenn dieser Dämon gebaut ist.

| Charakter | Zeile auf der Website | Was der Solver daraus macht |
|---|---|---|
| Chorknabe | „Choirboy“ (Nacht) | Nie ohne König. Starb in der Nacht ein König, ist der Gezeigte der Dämon oder ein Einsiedler. Arbeitet der Chorknabe, hat der Dämon den König getötet. Wacht nur in dieser Nacht. |
| Prinzessin | „Princess nominated“ (Tag) | Erster Tag als Prinzessin, Nominierter hingerichtet: In der Nacht danach tötet der Dämon niemanden, wenn sie lebt und arbeitet. Auch das alte Gift der Pukka tötet nicht. |
| Golem | „Golem nomination“ (Tag), mit „died“ | Tot: arbeitender Golem, erste Nominierung, kein Dämon. Überlebt: registriert als Dämon, konnte nicht sterben, oder der Golem war gestört. Einmal pro Spiel, auch gestört. |
| Psychopath | „Psychopath kill“ (Tag), mit „died“; „Roshambo at the execution“ (Tag) | Tot: lebender, arbeitender Psychopath. Schere-Stein-Papier heißt sicher Psychopath, arbeitend. Eine überlebte Hinrichtung kostet nichts. |
| Witwe | „Widow known“ (Nacht) | Wahr nur in ihrer ersten Nacht, wenn sie arbeitete. Ihr Gift darf auf jedem liegen, solange sie lebt, kostenlos. Vergiftet die Unschuld (Jinx). Die Kammerzofe zählt sie in der ersten Nacht. |

Daraus folgt auch: Vergiftet die Pukka oder nennt der Höfling die Witwe nach ihrem Zug in derselben Nacht, hatte sie trotzdem schon gewählt. Bei der Hinrichtung sind die Nachbarn der Teedame die, die dann noch leben.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 20 neue Bretter, beide stimmen überein. 1.490 gemischte Partien mit den fünf kosten die wahre Welt in beiden gleich. |
| 2 | Simulator | Spielt alle fünf. In 3.000 gemischten Partien: 202 Auskünfte des Chorknaben, 730 Nominierungen der Prinzessin, 345 des Golems, 762 Tötungen des Psychopathen, 348-mal Schere-Stein-Papier, 1.083 Hinweise der Witwe. |
| 3 | Night-Walk | Kennt die Wahl der Witwe und die Prinzessin. Auf den eigenen Skripten 0 von 16.899 Nächten abweichend. |
| 4 | Gemischte Partien mit den fünf | 1 von 3.000 bei 4 Nächten, 5 bei 6 Nächten. Keine wegen der fünf. |
| 5 | Website | Sechs neue Zeilen, im Browser geprüft. |
| 6 | Korpus und Suite | 292 Bretter, 1.380 Tests grün (38 neue). |

**Messung:** Die zwei eigenen Skripte verlieren 0 von 12.000 Partien. Grundskripte unverändert (Prüfsummen gleich, Bad Moon Rising 0, Sects & Violets 62 von 6.000). Gemischte Partien ohne Pflicht: 10 von 3.000, davon 6 Barbier-Klasse, 1 Stelle 6, 1 Stelle 48 c und 2 neue kleine Klassen (Stelle 48 e und f). Bei den fünf über 6 Nächte: 4 Barbier-Klasse und 1 neue kleine Klasse (Stelle 48 d).

**Nebenbei gefunden und behoben:** Im Simulator vergiftete ein vergifteter Giftmischer trotzdem und ein gestörtes Grubenweib verwandelte trotzdem. Unter einem Vortox wurde ein „Ja“ der Wahrsagerin auf einen Einsiedler zu einem wahren „Nein“. Im Solver galten bei der Hinrichtung die Nachbarn der Teedame vom Morgen, auch wenn einer davon am selben Tag schon gestorben war. Der Night-Walk bekam das Gift der Pukka aus der Vornacht zu spät gesagt, wenn ein Schlangenbeschwörer in derselben Nacht mit der Pukka tauschte.

### Die sechsten fünf experimentellen Charaktere · *erledigt am 10.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-6.md`.

**Dein Auftrag vom 10.10.2026:** „weiter“. Ich habe Prediger, Jäger, Puzzlemeister, Xaan und Bombenleger mit den Lesarten A bis Q vorgelegt. Deine Antwort: alles wie vorgeschlagen, mit einer Korrektur zu O. In der Nacht des Xaan ist der Mathematiker selbst vergiftet und bekommt beliebige Informationen. Genau so ist es gebaut.

| Charakter | Zeile auf der Website | Was der Solver daraus macht |
|---|---|---|
| Prediger | „Preacher chose“ (Nacht) | Ein Scherge, den er arbeitend wählt, hat keine Fähigkeit, solange der Prediger lebt und arbeitet. Das ist Pflicht. Ein gepredigter Giftmischer oder eine gepredigte Witwe vergiftet niemanden. Ein gepredigter Wesir stirbt tagsüber trotzdem nicht (Jinx). Der Mathematiker zählt den Schergen. |
| Jäger | „Huntsman chose“ (Nacht), einmal | Er bringt die Unschuld statt eines Bürgers mit. Gewählt wird sie ein Bürger, der nicht im Spiel ist; welcher, liest der Solver aus ihrer Zeile „Became“. Bleibt sie die Unschuld, war der Jäger gestört. |
| Puzzlemeister | „Puzzlemaster guess“ (Tag) | Ein Spieler ist das ganze Spiel betrunken, kostenlos, auch ein Böser. Wird ihm der Dämon gezeigt, hat er den Betrunkenen erraten oder war selbst gestört. |
| Xaan | keine | Jede Zahl an Außenseitern ist erlaubt. In Nacht X (Zahl der ausgeteilten Außenseiter) sind alle Bürger vergiftet, auch der Mathematiker, wenn der Xaan lebt und arbeitet. |
| Bombenleger | „Boomdandy exploded“ (Tag) | Tatsache: der Hingerichtete ist der Bombenleger und arbeitet. Der Dämon stirbt nur durch das Zeigen, dann gewinnt Gut. |

Daraus folgt auch: „Jede Störung ruht, solange ihre Quelle gestört ist“ steckt für Prediger und Xaan jetzt im Plan, und wen die beiden stummschalten, der macht selbst niemanden betrunken oder vergiftet. Ein beendetes Spiel darf mit dem Tod des Dämons enden. Das hilft auch der Barbier-Klasse.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 17 neue Bretter, beide stimmen überein. 1.491 gemischte Partien mit den fünf kosten die wahre Welt in beiden gleich. |
| 2 | Simulator | Spielt alle fünf. In 3.000 gemischten Partien: 3.111 Wahlen des Predigers, 706 des Jägers, 412 Rateversuche des Puzzlemeisters, 267 Explosionen. |
| 3 | Night-Walk | Kennt Prediger und Jäger. Auf den eigenen Skripten 2 von 15.315 Nächten abweichend, beide bekannt (Stellen 46 und 47). |
| 4 | Gemischte Partien mit den fünf | 5 von 3.000 bei 4 Nächten, 9 bei 6 Nächten. Keine wegen der fünf. |
| 5 | Website | Vier neue Zeilen, im Browser geprüft. |
| 6 | Korpus und Suite | 311 Bretter, 1.409 Tests grün (29 neue), 2 übersprungen. |

**Messung:** Die zwei eigenen Skripte verlieren 0 von 12.000 Partien. Grundskripte: Prüfsummen gleich, Bad Moon Rising 0 von 6.000, Sects & Violets 43 statt 62 von 6.000, weil ein Spielende durch den Tod des Dämons jetzt erzählbar ist. Gemischte Partien ohne Pflicht: 5 von 3.000, davon 2 Barbier-Klasse, 1 Stelle 6 und 2 Stelle 48 e. Mit den fünf: 4 Barbier-Klasse und 1 Stelle 6 bei 4 Nächten. Bei 6 Nächten sind es 6 Barbier-Klasse, 2 Stelle 6 und 1 Stelle 48 e.

**Nebenbei gefunden und behoben:** Ein verlangter Charakter konnte auf einem gemischten Skript doppelt stehen; am Tor waren es zwei Xaan in einer Partie. Ein Jäger wachte im Simulator für die Kammerzofe nie auf. Ein Zombuul, den das Zeigen nach einer Explosion zum zweiten Mal traf, verlor im Simulator seinen ersten Tod. Die Website stürzte bei jedem Hinweis ab, dass ein Skript zu klein sei, und dieser Hinweis rechnete jede Wahl eines Charakters wie dem Xaan zusammen, statt die größte zu nehmen.

### Die siebten fünf experimentellen Charaktere · *erledigt am 11.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-7.md`.

**Dein Auftrag vom 11.10.2026:** „Weiter“. Ich habe Feenkind, Dorftrottel, Werwolf, Harpyie und Lleech mit den Lesarten A bis V vorgelegt. Deine Antwort: alles wie vorgeschlagen, mit einer Korrektur zu J. Die falsche Pfote darf auch der Werwolf selbst sein. Genau so ist es gebaut.

| Charakter | Zeile auf der Website | Was der Solver daraus macht |
|---|---|---|
| Feenkind | „Pixie shown“ (Nacht 1) | Der gezeigte Bürger ist im Spiel oder ein Spion registriert als er, unter einem Vortox falsch. Ihn zu behaupten heißt, besessen von ihm zu sein, und kostet nichts. Stirbt sein Halter, während das Feenkind lebt, arbeitet und besessen von ihm ist, hat es die Fähigkeit ab der nächsten Nacht. Verweigert der Erzähler sie, kostet das 0,35. |
| Dorftrottel | „Village Idiot“ (Nacht) | Ein bis drei, zusätzliche ersetzen Bürger. Ab zwei ist einer das ganze Spiel betrunken, kostenlos. Gesinnung nach Registrieren. Der Mathematiker zählt den Betrunkenen. |
| Werwolf | „Lycanthrope chose“ (Nacht) | Ein guter Gewählter stirbt, und der Dämon tötet niemanden, auch das alte Gift der Pukka nicht. Kein Dämon-Kill: Mönch und Soldat schützen nicht. Ein guter Spieler, auch der Werwolf, registriert sicher als böse (falsche Pfote), solange der Werwolf lebt und arbeitet. |
| Harpyie | „Harpy madness“ (Tag) | Sagt der Besessene es, lebt eine Harpyie. Regel 24 des Cerenovus. Tagestode ohne Ursache, nie der Dämon. |
| Lleech | keine | Der Wirt ist vergiftet, solange der Lleech lebt, und das ruht, solange der Lleech gestört ist. Der Lleech stirbt nur mit dem Wirt, gestört erst, wenn er wieder arbeitet. Jinx mit Dämonenjäger und Strippenzieher gebaut. |

Daraus folgt auch: Wer die falsche Pfote ist und wer Wirt des Lleech, erzählt der Solver für jede mögliche Wahl einmal und behält die beste. Der Dorftrottel ist der erste Charakter, der mehrfach ausgeteilt wird.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 20 neue Bretter, beide stimmen überein. 1.488 gemischte Partien mit den fünf kosten die wahre Welt in beiden gleich. |
| 2 | Simulator | Spielt alle fünf. In 3.000 gemischten Partien: 5.386 Auskünfte der Dorftrottel, 1.217 des Feenkinds, 1.407 Wahlen des Werwolfs, 965 Wahn der Harpyie, 725 Lleeches. |
| 3 | Night-Walk | Kennt Werwolf, falsche Pfote, Harpyie und jeden Wirt. Auf den eigenen Skripten 3 von 15.526 Nächten abweichend, alle Stelle 47. |
| 4 | Gemischte Partien mit den fünf | 9 von 3.000 bei 4 Nächten, 8 bei 6 Nächten. Keine wegen der fünf. |
| 5 | Website | Vier neue Zeilen, im Browser geprüft. |
| 6 | Korpus und Suite | 331 Bretter, 1.449 Tests grün (40 neue), 2 übersprungen. |

**Messung:** Die zwei eigenen Skripte verlieren 0 von 12.000 Partien. Grundskripte: Prüfsummen gleich, Bad Moon Rising 0 von 6.000, Sects & Violets 37 von 6.000 wie auf dem Stand vor dem Batch. Gemischte Partien ohne Pflicht: 5 von 3.000, davon 2 Barbier-Klasse, 1 Stelle 41, 1 Stelle 42 und 1 Stelle 48 e. Mit den fünf: 6 Barbier-Klasse, 2 Stelle 6 und 1 Stelle 48 a bei 4 Nächten. Bei 6 Nächten 5 Barbier-Klasse, 2 Stelle 6 und 1 Stelle 48 a.

**Nebenbei gefunden und behoben:** Die Scharlachrote Frau übernahm nur am Tag; starb ein anderer Dämon als der Imp in der Nacht, gab es keine Erbin. Ein Philosoph mit dem Höfling machte nie jemanden betrunken, und Philosoph wie Höfling trafen von mehreren Haltern nur den ersten. Der Schuss des Dämonenjägers kannte in Python nur die Dämonen aus Trouble Brewing. Im Night-Walk endete die Trunkenheit durch Segler oder Gastwirt nicht, wenn der Giftmischer sie danach vergiftete, und ein Trunkenbold, den das Grubenweib verwandelt, wurde erst am Platz des Liebchens nüchtern. Im Simulator tötete der Schwätzer auch durch den Schutz des Gastwirts und des Seglers.

### Die achten fünf experimentellen Charaktere · *erledigt am 11.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-8.md`.

**Dein Auftrag vom 11.10.2026:** Ich habe Kopfgeldjäger, Kultführer, Mezepheles, Leviathan und Yaggababble mit den Lesarten A bis Z vorgelegt. Deine Antwort: C Weg 2, I Weg 1, O Weg 2, S Weg 1, X Weg 1, dazu zwei Korrekturen. Zu F: Für den Kultführer zählt, wie ein Nachbar registriert, und ein Zombuul, der als tot gilt, ist kein Nachbar. Zu T: Weiß das Dorf vom Leviathan, richtet es vorsichtig hin. Genau so ist es gebaut.

| Charakter | Zeile auf der Website | Was der Solver daraus macht |
|---|---|---|
| Kopfgeldjäger | „Bounty Hunter“ (Nacht) | Der Gezeigte registriert als böse. Eine spätere Zeile gilt nur, wenn der zuvor Gezeigte gestorben ist, und nennt nie denselben Spieler. Mit einem ausgeteilten Kopfgeldjäger ist genau ein Bürger böse, auch der Kopfgeldjäger selbst darf es sein. |
| Kultführer | „Cult called“ (Tag) | Am Ende jeder Nacht nimmt er die Fraktion eines lebenden Nachbarn, so wie der registriert. Gestört oder tot behält er sie. Wo beides möglich ist, zählt er halb als böse. Wird der Kult gerufen und die Partie läuft weiter, ist einer gut, der nicht beitrat, oder der Kultführer war gestört. |
| Mezepheles | keine | Höchstens ein guter Spieler wird ab Nacht 2 böse, kostenlos. Der Mezepheles muss in dieser Nacht leben und arbeiten. Der Solver erzählt den Wechsel nur, wo eine Erzählung ohne ihn nicht aufgeht oder etwas kostet. |
| Leviathan | „Leviathan announced“ und „Nominated the executed“ (Tag) | Er tötet nie. Ohne Ansage war er an seinem ersten Tag gestört. Der zweite gute Hingerichtete und das Ende von Tag 5 beenden die Partie; läuft sie weiter, war er gestört. Jinxes mit König, Banshee, Farmer, Rabenhüter, Weise, Soldat, Gastwirt, Exorzist und Großmutter gebaut. |
| Yaggababble | keine | Ab Nacht 2 beliebig viele Tote je Nacht: der erste kostenlos, jeder weitere 0,5, stille Nächte kostenlos. Es sind Kills des Dämons. Wer beim Nominieren tot umfällt, kann ihr Opfer sein (0,25). |

Daraus folgt auch: Wer weiß, dass er böse geworden ist (der böse Bürger, der Gewechselte des Mezepheles), behält Charakter und Fähigkeit und darf lügen. Was er sagt und stimmt, gilt als gesagt, was nicht stimmt, kostet wie jede erfundene Auskunft. Ein Leviathan, der wegen seiner Jinxes jede Nacht wählt, kann den Schläger als Erster wählen und ist dann einen Tag betrunken.

**Das Tor:**

| Nr. | Schritt | Ergebnis |
|---|---|---|
| 1 | Solver in Python und JavaScript | 38 neue Bretter im Korpus, beide stimmen überein. Dazu 160 gespielte Bretter auf den eigenen Skripten außerhalb des Korpus verglichen, keine Abweichung wegen der fünf. *Berichtigt am 12.10.2026:* Die 63 gemischten Bretter, die ich hier zuerst mitgezählt hatte, enthielten keinen der fünf. Nachgeholt mit 96 gemischten Brettern, die alle fünf auf dem Skript haben: 95 gleich, eines geschätzt und deshalb nicht vergleichbar. |
| 2 | Simulator | Spielt alle fünf. In 3.000 gemischten Partien ausgeteilt: 1.222 Kopfgeldjäger, 1.266 Kultführer, 1.058 Mezepheles, 733 Leviathane, 708 Yaggababbles. |
| 3 | Night-Walk | Kennt den Wechsel des Mezepheles, die Toten der Yaggababble und die Wahl des Leviathans. Auf den eigenen Skripten 1 von 17.077 Nächten abweichend, nicht wegen der fünf (Stelle 51). |
| 4 | Gemischte Partien mit den fünf | 3 von 3.000 verlieren die wahre Welt, bei 4 und bei 6 Nächten. Keine wegen der fünf. |
| 5 | Website | Vier neue Zeilen, im Browser geprüft. |
| 6 | Korpus und Suite | 369 Bretter, 1.527 Tests grün (78 neue), 2 übersprungen. |

**Messung:** Die zwei eigenen Skripte verlieren 0 von 12.000 Partien. Grundskripte: Prüfsummen gleich, Bad Moon Rising 0 von 6.000, Sects & Violets 37 von 6.000 wie vorher. Gemischte Partien mit den fünf: 3 von 3.000 (Stellen 4, 36, 41). Ohne Pflicht: 5 von 3.000 (2 Barbier-Klasse, 2 Stelle 48 e, 1 Stelle 43).

**Nebenbei gefunden und behoben:** Eine Prinzessin, die das Grubenweib in derselben Nacht verwandelt, hielt den Dämon im Solver weiter auf. Im Night-Walk zählte bei einem Schläger, den das Grubenweib in derselben Nacht erschafft, das Grubenweib als erste Wahl. Im Simulator lasen Adlige, Gutsverwalter und Farmer die Fraktion aus dem Charakter statt vom Sitz. Auf der Website ließen sich Listen von Spielern nie eintragen; das betraf den Alsaahir. Und ein Absturz: Ein Barbier-Tausch zwischen einem hingerichteten Dämon und der Scharlachroten Frau, die ihn schon beerbt hat, teilte beim Verteilen der Anteile durch null. Das ging auf jedem Skript mit Barbier und Scharlachroter Frau, also auf keinem Grundskript.

**Bekannte Grenzen:** Der Jinx Leviathan–Mönch ist nicht gebaut, weil niemand aufschreibt, wen der Mönch schützt. Einen falschen Claim des bösen Bürgers findet der Solver nur an einem Sitz, der als nicht vertrauenswürdig markiert ist. Große Bretter auf Skripten mit Kopfgeldjäger und Mezepheles rechnen lange (Stelle 52). Lesart R hatte ich mit „Nacht 5“ vorgelegt; gebaut ist die Karte: Die Partie endet nach Tag 5, also darf es keine Nacht 6 geben.

### Geschwindigkeit mit Kopfgeldjäger und Mezepheles · *erledigt am 12.10.2026*

Der volle Bericht steht in `claude/geschwindigkeit-kopfgeldjaeger-mezepheles.md`.

**Deine Entscheidung vom 11.10.2026:** Weg 3, zuerst die Geschwindigkeit (offene Stelle 52).

**Gemessen:** Auf einem Brett mit 9 Spielern und 6 Nächten erklärte der Solver 645.000 Erzählungen für 55.000 Welten. Fast alle unterschieden sich nur darin, welcher Bürger böse ist oder wen der Mezepheles gedreht hat, und 87 % scheiterten an einer Nacht, die nichts erklärt.

**Geändert, ohne dass sich eine Antwort ändert:** Der Solver schreibt mit, nach wessen Fraktion er beim Erklären einer Erzählung gefragt hat. Unterscheidet sich eine zweite Erzählung nur in Sitzen, nach denen nie gefragt wurde, kostet sie dasselbe und wird nicht noch einmal erklärt. Ein Wechsel des Mezepheles wird gar nicht erst erzählt, wenn die Erzählung ohne ihn nicht aufgeht und nach dem Gedrehten ab dieser Nacht nie gefragt wurde. Nächte ohne Erklärung werden zuerst geprüft. Auf Skripten ohne die beiden läuft alles wie vorher.

| JavaScript, dieselben Bretter | vorher | jetzt | langsamstes Brett vorher | jetzt |
|---|---|---|---|---|
| 58 gespielte, eigenes Skript, 7 Spieler, 4 Nächte | 29 s | 19 s | 2,4 s | 2,7 s |
| 30 gespielte, eigenes Skript, 9 Spieler, 6 Nächte | 317 s | 100 s | 109 s | 30 s |
| 80 gemischte mit den fünf, 7 Spieler, 4 Nächte | 114 s | 89 s | 26 s | 22 s |
| 16 gemischte mit den fünf, 9 Spieler, 6 Nächte | 650 s | 353 s | 232 s | 99 s |
| 126 Bretter der Grundskripte | 83 s | 84 s | 5,8 s | 5,5 s |

**Geprüft:** 336 gespielte Bretter geben in Python und JavaScript dieselben Antworten wie vor der Änderung. Im Prüfmodus hat der Solver jede abgekürzte Erzählung trotzdem erklärt und verglichen: keine Abweichung auf 229 Brettern mit den fünf. Das Tor misst dasselbe wie vorher, 1.545 Tests grün (18 neue).

**Bleibt offen:** Große gemischte Bretter, auf denen Werwolf, Kopfgeldjäger und Mezepheles zusammenkommen, brauchen im Browser weiter ein bis zwei Minuten (Stelle 52).

### Die neunten drei experimentellen Charaktere · *erledigt am 12.10.2026*

Der volle Bericht steht in `claude/experimentelle-charaktere-batch-9.md`.

**Deine Antwort vom 12.10.2026:** A bis F jeweils Weg 1. Zu C: Die ganze Nachtreihenfolge gehen wir ganz am Ende gemeinsam durch (Punkt 1b).

| Charakter | Zeile auf der Website | Was der Solver daraus macht |
|---|---|---|
| Hohepriesterin | „High Priestess shown“ (Nacht) | Aufgezeichnet, nicht gewogen. Wacht jede Nacht auf, auch in der ersten; die Kammerzofe zählt sie. Nachtplatz von Hand: der des Generals (50 / 69). |
| General | „General told“ (Nacht): Gut, Böse oder keine | Aufgezeichnet, nicht gewogen. Wacht jede Nacht auf, auch in der ersten. |
| Fischer | „Fisherman advice“ (Tag) | Aufgezeichnet, nicht gewogen. Wacht nie auf. Ein zweiter Rat wird aufgezeichnet, die Seite weist darauf hin. |

**Das Tor:** Eigene Skripte 1 von 12.000 Partien verworfen (Stelle 43, nicht wegen der drei). Grundskripte unverändert: Prüfsummen gleich, Bad Moon Rising 0 von 6.000, Sects & Violets dieselben 43 von 6.000 wie vorher, Skripte von Batch 8 0 von 6.000. Gemischte Partien mit den drei: 9 von 3.000 (4 Nächte), 12 von 3.000 (6 Nächte), keine wegen der drei (12 Charakterwechsel in derselben Nacht, 1 neue Stelle 55, 1 Stelle 49). Ohne Pflicht 5 von 3.000 wie vorher. Website im Browser geprüft, Seite und Python zählen dieselben Welten. Korpus 386 Bretter (17 neue), 1.571 Tests grün (26 neue), 2 übersprungen.

**Gegen falsche Namen:** `tools/check_wording.py` prüft jeden Bericht vor dem Hochladen auf Namen, die nicht die der App sind (Trunkenbold statt „Säufer“, Kammerzofe statt „Kammerzofe“, Grubenweib statt „Pit-Hag“ und weitere). Die Roadmap ist damit in 12 Zeilen berichtigt.

### Kultführer als Falsche Pfote (Stelle 55) · *erledigt am 12.10.2026*

Der volle Bericht steht in `claude/kultfuehrer-falsche-pfote.md`.

**Der Fehler:** Die Fraktion des Kultführers rechnet der Solver aus seinen Nachbarn. Dabei kehrte er zurück, bevor er fragte, ob der Kultführer die Falsche Pfote des Werwolfs ist. Ein guter Kultführer, der als Falsche Pfote böse registriert, war deshalb unmöglich, sobald ihn eine Fähigkeit als böse sah.

**Behoben in Python und JavaScript:** Erst die Fraktion aus den Nachbarn, dann wie bei jedem anderen guten Spieler die Falsche Pfote. Ein Kultführer als Falsche Pfote kostet jetzt genau so viel wie jeder andere gute Spieler als Falsche Pfote.

**Gemessen:** Die eine Partie vom Tor von Batch 9 (Seed 1238) behält ihre wahre Welt. Sonst ändert sich nichts: Prüfsummen gleich, eigene Skripte der Batches 7 bis 9 wie vorher, gemischte Partien mit Kultführer 12 von 3.000 und mit Werwolf 10 von 3.000, vor und nach der Änderung dieselben. Zwei neue Bretter im Korpus (388), kein altes geändert. 1.572 Tests grün.

### Stellen 56 und 57 · *untersucht am 12.10.2026, 57 behoben*

Der volle Bericht steht in `claude/stellen-56-und-57.md`.

**Stelle 57 behoben:** Eine Auskunft, die nur stimmt, weil die Falsche Pfote böse registriert, verlangte, dass der Werwolf arbeitet. Die andere Erklärung, dass die Auskunft falsch war und ihre Quelle gestört, prüfte der Solver nicht. Im Fund vergiftete ein Xaan in seiner Nacht den Werwolf und die Adlige zugleich. Jetzt wird je Nacht beides versucht, in Python und JavaScript. Die Partie (Seed 1177) behält ihre wahre Welt, sonst ändert sich nichts: Prüfsummen gleich, alle eigenen Skripte wie vorher, gemischte Partien mit Werwolf 10 von 3.000 (4 Nächte) und 15 von 3.000 (6 Nächte), dieselben wie vorher. 60 Bretter der Batches 7 und 8 geben in JavaScript dieselben Antworten in derselben Zeit. Korpus 390 Bretter (2 neue), 1.574 Tests grün.

**Stelle 56 ist größer als gedacht:** Nicht nur der Night-Walk, sondern auch Solver und Simulator geben einem Philosophen die genommene Fähigkeit meist nicht, wenn sie handelt statt zu lesen. Gebaut ist das nur für Schlangenbeschwörer, Glücksspieler, Nachtwächter, Banshee, Höfling und den Anspruch auf das Aufwachen. Gastwirt, Segler, Mönch, Teedame, Schwätzer, Bastler, Exorzist, Professor, Minnesänger, Mondkind, Pazifist und weitere schauen nur auf den, der das Plättchen hält. Simulator und Solver machen denselben Fehler, deshalb fiel er bei den Messungen nicht auf. In 3.000 gemischten Partien nimmt ein Philosoph 1.290-mal einen Charakter, 555-mal einen, der handelt. Das braucht deine Entscheidung (siehe Bericht).

### Philosoph mit genommener Fähigkeit, Schritt 1 · *erledigt am 13.10.2026*

Der volle Bericht steht in `claude/philosoph-schritt-1.md`.

**Deine Entscheidung vom 12.10.2026:** Stelle 56, Weg 1: Ein Philosoph hat jede genommene Fähigkeit, in zwei Schritten. **Deine Antworten vom 13.10.2026** zu Schritt 1 (Liebchen, Barbier, Tollpatsch, Mutant): A bis H jeweils Weg 1.

| Charakter | Was jetzt gilt |
|---|---|
| Liebchen | Ein Philosoph, der es genommen hat, macht beim Sterben ab dann einen Spieler betrunken. Das echte Liebchen, das er betrunken gemacht hat, löst beim Sterben nichts aus; stirbt es nach ihm, wieder. |
| Barbier | Ein eingetragener Philosoph-Barbier zählt wie ein Barbier-Anspruch, sein Tod erlaubt dem Dämon den Tausch. Der echte Barbier, betrunken durch ihn, löst nichts aus. |
| Tollpatsch | War im Solver schon gebaut. Der Simulator lässt ihn jetzt zeigen. |
| Mutant | Keine Änderung im Solver. Ein betrunkener echter Mutant versteckt sich weiter. |

**Das Tor:** Sects & Violets 17 von 3.000 Partien verworfen (vorher 19, keine neue) bei 4 Nächten, dieselben 24 bei 6 Nächten, Night-Walk 0 abweichend. Der Simulator spielt 123 von 3.000 Partien anders, die Prüfsumme von Sects & Violets ist deshalb neu (`1b9cc9c20f8cfedd`). Gemischte Partien mit Philosoph und den vier: dieselben verworfenen wie vorher. Korpus 400 Bretter (10 neue, kein altes geändert), 1.586 Tests grün.

### Philosoph mit genommener Fähigkeit, Schritt 2 · *erledigt am 14.10.2026 (Gruppen 1 bis 3 am 13.10., 4 bis 6 und I am 14.10.)*

**Deine Antworten vom 13.10.2026** zu Schritt 2: B bis M jeweils Weg 1. Bei I zeigt der Erzähler dem Philosophen ein Plättchen passend zur echten Fähigkeit: nimmt er die Verrückte, sieht er einen Dämon, nimmt er den Trunkenbold, einen Bürger. F (Einsiedler registriert auch tot) ist noch offen und kommt vor Gruppe 6. Gebaut wird Gruppe für Gruppe, jede durch das Tor (M).

**Gruppe 1, die Schützen:** Mönch, Soldat, Gastwirt, Segler, Teedame, Narr, Bürgermeister, Pazifist, Exorzist, Prinzessin. Ein Philosoph, der einen davon genommen hat, schützt wie der echte, in Solver (Python und JavaScript), Simulator und Night-Walk. Der echte, den er betrunken macht, schützt nicht. Wählen beide, werden beide Zeilen eingetragen, aber nur die Wahl des Philosophen wirkt (J).

**Am Tor gefunden und gleich behoben**, nicht wegen der Gruppe, aber durch sie sichtbar:

| Wo | Was |
|---|---|
| Simulator | Der Philosoph wählte in der ersten Nacht nach den frühen Wählern. Ein echter Höfling, den er betrunken gemacht hatte, machte trotzdem jemanden betrunken. Jetzt wählt er zuerst, wie am Tisch. Partien mit Philosoph laufen deshalb anders, die Prüfsumme von Sects & Violets ist neu. |
| Simulator | Was ein Gastwirt, Mönch, Exorzist oder Segler wählt, hängt wie bisher am Halter des Charakters am Ende der Nacht (ein Grubenweib kann den Wählenden danach verwandeln); nur die Wahl eines Philosophen hängt an ihm selbst. |
| Solver | Ein Philosoph, der beim Wählen betrunken war, hat nichts bekommen. Trotzdem durfte seine genommene Segler-Fähigkeit ihn selbst betrunken machen. Jetzt nicht mehr. |
| Solver | Ein toter Soldat, Segler, Narr oder Bürgermeister bot weiter kostenlos seinen Schutz an, obwohl Tote keine Fähigkeit haben. Jetzt bleibt nur „der Dämon traf einen Toten“, mit seinem Preis. |
| Solver | Erklärungen einer Nacht, die einen Sitz arbeitend brauchen, den eine unvermeidbare Quelle sicher stört (Minnesänger, Trunkenbold), fallen vor der Obergrenze von 400 Erklärungen heraus. Der Plan hätte sie ohnehin abgelehnt, aber sie nahmen die Plätze der richtigen weg (Seed 2413, 6 Nächte). Diese und die Zeile darüber ändern in 10 Brettern des Korpus die Prozente leicht, keine Zahl gültiger Welten. |
| Solver | Ein Trunkenbold mit dem Plättchen des Ritters, der etwas anderes behauptet, sagt, was er gezeigt bekam. Hatte ein Philosoph den Ritter genommen, wurde die Zeile dem Philosophen zugeschrieben, der dann in einer Nacht gestört sein musste, in der ihn nichts erreichen konnte. Jetzt gehört die Zeile dem, der sie sagt und sich für den Ritter hält (gemischte Partie 44 mit den ersten fünf). |

**Das Tor:**

| Was | vorher | nachher |
|---|---|---|
| Gemischt mit Philosoph und Gruppe 1, 3.000 Partien, 4 Nächte | 9 verworfen | dieselben 9. In 804 Partien nimmt ein Philosoph einen aus Gruppe 1 (327-mal neben dem echten), keine davon verworfen |
| dasselbe, 6 Nächte | 12 | 12: eine alte weniger (204), eine neue (1012, Barbier und Pukka; auch der alte Solver verwirft sie) |
| Night-Walk dort, 4 Nächte | 29 von 8.372 | 27 von 8.387. Zwei neue Nächte aus bekannten Klassen: Gift der Pukka aus der Vornacht (wie Stelle 47) und ein Giftmischer, der nach seiner Wahl betrunken wird (wie Stelle 49) |
| Gemischt ohne Pflicht | 5 | dieselben 5 |
| Sects & Violets, 3.000 Partien, 4 / 6 Nächte | 17 / 24 | 16 / 23. Die neuen Verworfenen sind Partien, die der Simulator jetzt anders spielt; der alte Solver verwirft sie auch (Barbier, Mathematiker) |
| Trouble Brewing, Bad Moon Rising | 0 | 0 |
| Batch 9, zweites Skript | 1 | 0 |
| Night-Walk TB, BMR, S&V (4 und 6 Nächte) | 0 | 0 |
| Night-Walk Batch 9, zweites Skript | 2 von 8.245 | 1 von 8.233 (Bastler gegen Mondkind, Stelle 51) |
| Prüfsummen | | TB und Oster-Skript gleich, S&V neu: `03f2299c74d793f5` |
| Gemischte Partien in der Testsammlung (600 je Liste) | | eine neue Verworfene, Seed 439: ein Barbier-Tausch, den niemand angesagt hat (bekannte Klasse, jetzt in der Liste) |
| Korpus | 400 Bretter | 418: 18 neue für Gruppe 1, ein gespieltes Brett ersetzt (`sv-played-981` heißt jetzt `sv-played-1143`, weil der Philosoph dort nicht mehr den Schlangenbeschwörer nimmt). Neue Seeds auch für `mixed-philosopher-gambler-dies` (735) und `sv-played-philosopher-klutz` (237). Python und JavaScript gleich |
| Testsammlung | 1.586 grün | 1.602 grün (16 neue Tests), 2 übersprungen |

**Gruppe 2, die Töter** · *erledigt am 13.10.2026:* Schwätzer, Bastler, Mondkind, Werwolf, Akrobatin. Ein Philosoph, der einen davon genommen hat, tötet wie der echte, in Solver (Python und JavaScript), Simulator und Night-Walk: nach einer wahren Aussage des Schwätzers stirbt jemand, als Bastler darf er jederzeit sterben, als Mondkind nimmt er beim Sterben jemanden mit, als Werwolf tötet er einen Guten (dann tötet der Dämon nicht) und hat eine Falsche Pfote, als Akrobatin stirbt er, wenn sein Gewählter gestört ist. Der echte, den er betrunken macht, tötet nicht.

Am Tor gefunden und behoben: Neben dem echten Werwolf zählte die Todes-Mechanik den Kill des Philosophen unter demselben Namen, also wie einen Werwolf, der zweimal tötet. Jetzt heißt er „Lycanthrope (Philosopher)“, ebenso beim Mondkind.

| Was | vorher | nachher |
|---|---|---|
| Gemischt mit Philosoph und Gruppe 2, 3.000 Partien, 4 / 6 Nächte | 8 / 8 verworfen | dieselben 8 / 8. In 410 Partien nimmt ein Philosoph einen aus Gruppe 2 (147-mal neben dem echten), keine davon verworfen |
| Night-Walk dort, 4 Nächte | 24 von 7.817 | 23 von 7.806. Eine neue Nacht aus Stelle 41 (Gastwirt schützt den springenden Fang Gu) |
| Gemischt ohne Pflicht | 5 | dieselben 5 |
| Bad Moon Rising, Batch 7 (beide Skripte), Batch 9 (zweites Skript) | 0 | 0, Night-Walk wie vorher |
| Prüfsummen | | TB, Oster-Skript und S&V gleich |
| Gemischte Partien in der Testsammlung | | eine neue Verworfene, Seed 204: ein Philosoph als Mondkind zeigt auf den Schlangenbeschwörer, der in derselben Nacht zum Dämon wird (Stelle 48 e) |
| Korpus | 418 | 434 (16 neue). Zwei alte Bretter geben andere Zahlen, weil ein Philosoph dort den Schwätzer genommen hat, der jetzt tötet (`mixed-undertaker-vortox` 3.297 → 3.519 Welten, `mixed-chambermaid-beside-a-philosopher` ist eine andere Partie) |
| Testsammlung | 1.602 grün | 1.611 grün |

**Gruppe 3, die Störer** · *erledigt am 13.10.2026:* Minnesänger, Prediger, Schläger, Puzzlemeister. Ein Philosoph, der einen davon genommen hat, stört wie der echte, in Solver (Python und JavaScript), Simulator und Night-Walk: als Minnesänger macht er nach der Hinrichtung eines Schergen alle anderen betrunken, als Prediger nimmt er gewählten Schergen die Fähigkeit, als Schläger macht er den Ersten betrunken, der ihn wählt, und wechselt dessen Fraktion (G), als Puzzlemeister hat er einen eigenen Betrunkenen. Der echte, den er betrunken macht, stört nicht.

Nebenbei im Simulator: Der Prediger handelt in Nacht 1 vor dem Philosophen. Hat der Philosoph ihn genommen, gilt die erste Predigt des echten Predigers jetzt nicht.

| Was | vorher | nachher |
|---|---|---|
| Gemischt mit Philosoph und Gruppe 3, 3.000 Partien, 4 / 6 Nächte | 5 / 7 verworfen | 4 / 6 (eine alte weniger, keine neue). In 296 Partien nimmt ein Philosoph einen aus Gruppe 3 (92-mal neben dem echten), keine davon verworfen |
| Night-Walk dort, 4 Nächte | 15 von 8.021 | 18 von 8.029. Die drei neuen Nächte sind Stelle 40: Ein Schlangenbeschwörer wählt den Philosophen mit dem Schläger, und der Simulator lässt den Schläger auf diese verdeckte Wahl nicht antworten |
| Gemischt ohne Pflicht | 5 | dieselben 5 |
| Bad Moon Rising, Batch 6 (beide Skripte), Batch 9 (zweites Skript) | 0 | 0, Night-Walk wie vorher |
| Prüfsummen | | gleich |
| Korpus | 434 | 458 (24 neue), kein altes Brett geändert |
| Testsammlung | 1.611 grün | 1.618 grün |

**Gruppe 4, Charakter und Fraktion** · *erledigt am 14.10.2026:* Farmer, Professor, Jäger, Feenkind, Kultführer, Oger. Ein Philosoph, der einen davon genommen hat, wirkt wie der echte, in Solver (Python und JavaScript), Simulator und Night-Walk. Als Farmer macht er bei seinem Tod in der Nacht einen Guten zum Farmer. Als Professor holt er einmal einen toten Bürger zurück. Als Jäger macht er die Unschuld zu einem Bürger, der nicht im Spiel ist. Als Feenkind erfährt er in der Nacht des Nehmens einen Bürger im Spiel (C). Als Oger wählt er in der Nacht des Nehmens und wechselt die Fraktion (G). Der Kultführer ging schon vorher und ist jetzt geprüft. Der echte, den er betrunken macht, wirkt nicht.

Am Tor gefunden und behoben:

| Wo | Was |
|---|---|
| Solver | Ein toter Philosoph mit der Fähigkeit des Professors, den der echte Professor zurückholt: Der echte war beim Wählen nüchtern, weil der Philosoph tot war, und ist erst ab dem Aufstehen wieder betrunken. Der Solver hielt ihn die ganze Nacht für betrunken und verwarf die Partie (Seed 2478 am Tor). Dieselbe Klasse machte das Korpus-Brett `x-nine-bmr-played-philosopher` unmöglich: jetzt 100 Welten statt 0. |
| Solver | Alle Auferstehungen zählten für einen einzigen Professor, „einmal im Spiel“ galt also für den echten und den Philosophen zusammen. Jetzt hat jeder sein eigenes Mal, in der Reihenfolge der Nächte, und ein neues nach der eigenen Auferstehung (neue Instanz, Regel vom 03.10.2026). |
| Solver | Wer von einem Professor zurückgeholt wird, schläft in dieser Nacht bei allen Charakteren vor dem Professor. Das galt nur für den echten Professor; beim Philosophen zählte die Kammerzofe den Zurückgeholten falsch (Batch 9, zweites Skript, Seed 881). |
| Simulator | Ein Philosoph, der das Feenkind nimmt, sagt jetzt den Bürger, den er erfährt (unter einem Vortox falsch). |

| Was | vorher | nachher |
|---|---|---|
| Gemischt mit Philosoph und Gruppe 4, 3.000 Partien, 4 / 6 Nächte | 12 / 14 verworfen | 8 / 11, vier alte weniger, keine neue. In 468 Partien nimmt ein Philosoph einen aus Gruppe 4 (154-mal neben dem echten), keine davon verworfen. Die eine Verworfene „wegen der neuen Zeilen“ (1523) hat keinen Philosophen: ein Jäger macht in Nacht 1 die Unschuld zum Feenkind |
| Night-Walk dort, 4 Nächte | 8 von 7.550 | dieselben 8 von 7.546 |
| Gemischt ohne Pflicht | 5 | dieselben 5 |
| Bad Moon Rising, Oster-Skript, Batch 6 und 7 (zweites Skript), Batch 8 (beide), Batch 9 (zweites Skript), je 3.000 Partien | 0 | 0, Night-Walk wie vorher. Batch 9 zeigte zuerst eine neue Verworfene (881), behoben, siehe oben |
| Sects & Violets, 3.000 Partien, 4 Nächte | 16 | dieselben 16 |
| Prüfsummen | | gleich |
| Korpus | 458 | 507 (49 neue, davon sechs gespielte Partien und die Partie 881 aus Batch 9). Ein altes Brett geändert: `x-nine-bmr-played-philosopher` 0 → 100 Welten (siehe oben). Python und JavaScript gleich |
| Testsammlung | 1.618 grün | 1.629 grün, 2 übersprungen |

**Gruppe 5, am Tag** · *erledigt am 14.10.2026:* Dämonenjäger, Jungfrau, Golem, Alsaahir, Eiferer, Butler. Was die Stadt am Tag sieht (ein Treffer, ein Nominierender, der stirbt, ein toter Nominierter des Golems, ein gewonnener Rateversuch), kommt jetzt auch von einem Philosophen, der den Charakter genommen hat, in Python und JavaScript. Der echte, den er betrunken macht, schafft es nicht. Ein Philosoph mit dem Eiferer muss abstimmen wie der echte. Der Butler ist für niemanden gebaut, auch nicht für den echten; für ihn gibt es nichts zu tun. Im Simulator nominiert ein Philosoph als Golem, rät als Alsaahir und stimmt als Eiferer ab.

**Unerwartet:** Der Simulator spielt Dämonenjäger und Jungfrau gar nicht, auch die echten nicht. Kein Schuss, keine Nominierung einer Jungfrau. Für diese zwei prüfen nur die Testbretter, nicht das Tor. Neue offene Stelle 59.

Am Tor gefunden und behoben:

| Wo | Was |
|---|---|
| Solver | Ein Treffer des Dämonenjägers legte das Ziel auf Imp oder Einsiedler fest, ein Wert aus Trouble Brewing. Ein Treffer auf einen anderen Dämon (Poe, Pukka, …) hatte über die Seite keine Welt. Jetzt jeder Dämon des Skripts oder der Einsiedler; neben einem Lleech wird nichts festgelegt, weil sein Wirt fallen kann. |
| Solver | Ein gewonnener Rateversuch des Alsaahir sollte eine Tatsache sein, wurde aber nie so gelesen: Kam er von einem Spieler, der kein Alsaahir sein konnte, kostete er nur 0,4. Jetzt fällt die Welt. JavaScript prüfte bei einem Sieg gar nicht, wer geraten hatte. Ein gespieltes Korpus-Brett mit Grubenweib und Alsaahir hat dadurch 12 statt 93 Welten. |

| Was | vorher | nachher |
|---|---|---|
| Gemischt mit Philosoph und Gruppe 5, 3.000 Partien, 4 / 6 Nächte | 5 / 6 verworfen | 4 / 5, eine alte weniger (873), keine neue. In 460 Partien nimmt ein Philosoph einen aus Gruppe 5 (137-mal neben dem echten), keine davon verworfen. Die eine „wegen der neuen Zeilen“ bei 6 Nächten (1947) ist auch vorher da: ein Golem, den der Schlangenbeschwörer aus dem Leviathan gemacht hat |
| Night-Walk dort, 4 Nächte | 5 von 7.543 | 4 von 7.520 |
| Trouble Brewing, Batch 2 (beide Skripte), Batch 5 (beide), 3.000 Partien | 0 | 0, Night-Walk gleich |
| Gemischt ohne Pflicht | 5 | dieselben 5 |
| Prüfsummen | | gleich |
| Korpus | 520 | 552 (32 neue, davon vier gespielte Partien), ein altes Brett geändert (siehe oben). Python und JavaScript gleich |
| Testsammlung | 1.644 grün | 1.654 grün, 2 übersprungen |

**Gruppe 6, Spielende und Registrieren, und I** · *erledigt am 14.10.2026.* Der Bericht zu ganz Schritt 2 steht in `claude/philosoph-schritt-2.md`. Deine Antworten vom 14.10.2026: F und N bis T jeweils Weg 1.

| Charakter | Was jetzt gilt |
|---|---|
| Heilige | Wird ein arbeitender Philosoph mit der Heiligen hingerichtet, verliert Gut (D). Läuft die Partie weiter, war er gestört. Der Simulator richtet ihn, wie die echte Heilige, nicht hin. |
| Einsiedler | Ein Philosoph mit dem Einsiedler kann für jede Auskunft wie der Einsiedler registrieren, auch tot (N, F). Gebaut als zweiter Blick: Hält eine Auskunft nicht, fragt der Solver sie noch einmal mit diesem Sitz als Einsiedler; dann war er nüchtern, oder die Quelle der Auskunft war gestört. Der Simulator lässt ihn nie falsch registrieren. |
| Unschuld | Rät ein Scherge auf den Philosophen mit der Unschuld, gewinnt Böse (O). Der Jäger macht ihn zu einem Bürger, der nicht im Spiel ist (P). |
| Großmutter | Er sieht in der Nacht des Nehmens einen Enkel und stirbt mit ihm, wenn der Dämon ihn tötet. |
| König, Chorknabe | Er erfährt als König einen lebenden Charakter wie der echte. Tötet der Dämon ihn, erfährt der Chorknabe den Dämon (Q). Was der Dämon über den König weiß, bildet der Solver nicht ab (R). |
| Ketzer, Politiker | Für niemanden gebaut, auch nicht für die echten. Nichts zu tun. |
| Trunkenbold (I, S) | Er sieht einen Bürger, der nicht im Spiel ist, wacht als dieser, bekommt erfundene Auskünfte und behauptet ihn. Die Suche nimmt für ihn den Philosophen als ausgeteilten Charakter. |
| Verrückte (I, T) | Er sieht den Dämon im Spiel, wacht wie dieser und wählt, ohne dass jemand stirbt. Eine Kammerzofe darf ihn wach gezählt haben. |

Am Tor gefunden und behoben: Der Night-Walk kannte nur eine Großmutter; ein Philosoph mit ihr starb dort nicht mit seinem Enkel.

| Was | vorher | nachher |
|---|---|---|
| Gemischt mit Philosoph, Heilige, Einsiedler, Unschuld, Großmutter, König, Chorknabe, 3.000 Partien, 4 / 6 Nächte | 4 / 4 verworfen | dieselben 4 / 4. In 452 Partien nimmt ein Philosoph einen davon (147-mal neben dem echten), keine davon verworfen |
| Gemischt mit Philosoph, Ketzer, Politiker, Trunkenbold, Verrückte, 4 / 6 Nächte | 3 / 3 | dieselben 3 / 3. In 312 Partien nimmt ein Philosoph einen davon |
| Night-Walk dort | 7 von 7.726 / 6 von 8.022 | 7 von 7.709 / 6 von 8.019 |
| Gemischt ohne Pflicht | 6 | dieselben 6 |
| Trouble Brewing, Bad Moon Rising, Oster-Skript, Sects & Violets, Batch 4, 5, 8, 9 | 0, S&V 16 | gleich, Night-Walk gleich |
| Prüfsummen | | gleich |
| Korpus | 564 | 627 (63 neue, davon neun gespielte Partien), kein altes Brett geändert. Python und JavaScript gleich |
| Testsammlung | 1.663 grün | 1.676 grün, 2 übersprungen |

### Stelle 59: Dämonenjäger und Jungfrau im Simulator · *erledigt am 14.10.2026*

Der Bericht steht in `claude/stelle-59-daemonenjaeger-jungfrau.md`.

**Deine Antwort vom 14.10.2026:** „ja baue 59“. Der Simulator spielt jetzt beide, die echten und einen Philosophen, der sie genommen hat:

| Charakter | Wie der Simulator ihn spielt |
|---|---|
| Dämonenjäger | Vor den Nominierungen schießt er an manchen Tagen (25 %), einmal pro Spiel, in einem Drittel der Fälle auf den Dämon, sonst auf irgendwen. Gestört schießt er, und nichts passiert. Ein arbeitender Einsiedler kann als Dämon registrieren (50 %). Trifft er den Dämon, übernimmt die Scharlachrote Frau bei fünf Lebenden, sonst hat Gut gewonnen. Auf einen Dämon, der davon nicht sterben würde (Zombuul, Lleech mit Wirt), schießt er nicht. |
| Jungfrau | Ihre erste Nominierung: Ist der Nominierende ein Bürger (oder der Spion), wird er sofort hingerichtet, und das ist die Hinrichtung des Tages. Gestört passiert nichts, die Fähigkeit ist trotzdem verbraucht. |
| Claims | Wer geschossen hat oder als Jungfrau ihren Nominierenden verloren hat, ist vor dem Dorf aufgedeckt und behauptet seinen Charakter. |

Am Tor gefunden und behoben:

| Wo | Was |
|---|---|
| Solver | Unter einem Vortox galten Schuss und Nominierung der Jungfrau als Auskunft und wurden umgedreht. Jetzt nicht mehr, aber sie werden weiter geprüft: Ein Fehlschuss auf den Dämon heißt, der Dämonenjäger war gestört. |
| Solver | Nach einer Übernahme durch die Scharlachrote Frau fragten Poe, Pukka, Shabaloth, Zombuul, Vortox, No Dashii und Vigormortis den toten alten Dämon, nicht den neuen. Ein Poe, den die Scharlachrote Frau erbte, tötete im Solver nie. Am Tisch genauso nach einer Hinrichtung. Jetzt gilt der Dämon, der ihn gerade hat. |
| Seite | Ein Treffer des Dämonenjägers legte das Ziel auf einen ausgeteilten Dämon fest. Hatte die Scharlachrote Frau übernommen oder ein Schlangenbeschwörer getauscht, gab es keine Welt. Das Ziel wird nicht mehr festgelegt; den Schützen und die Jungfrau legt die Seite nur noch fest, wenn auf dem Skript niemand Charaktere verändern kann. |
| Solver | Ein Philosoph mit dem Professor kann ihn ungesehen verbraucht haben, wie der echte. Die Kammerzofe neben ihm durfte das bisher nicht annehmen. |
| Solver | Ein Golem, der beim Nominieren durch die Yaggababble tot umfällt, hat keine Fähigkeit mehr. Sein Nominierter durfte trotzdem nicht überleben. |

**Das Tor** (3.000 Partien je Zeile):

| Was | vorher | nachher |
|---|---|---|
| Trouble Brewing, 4 / 6 Nächte | 0 / 0 verworfen, kein Schuss, keine Jungfrau | 0 / 0. 546 Schüsse, 219 Treffer, 131 Spiele enden durch einen Treffer; 574 Nominierungen der Jungfrau, 313 lösen aus |
| Oster-Skript | 0 | 0 (498 Schüsse, 578 Nominierungen) |
| Über die Seite, Trouble Brewing, 179 Partien mit Schuss oder Jungfrau | | 2 ohne Welt, beide mit einem guten Spieler, der grundlos lügt |
| Gemischt mit Philosoph, Dämonenjäger, Jungfrau, 4 / 6 Nächte | | 2 / 4 verworfen, alle aus bekannten Klassen (Barbier, Philosoph als Schlangenbeschwörer) oder Stelle 60. 33 Schüsse und 48 Nominierungen von Philosophen |
| Gemischt ohne Pflicht | 5 | 6: eine alte weniger, zwei neue mit Barbier (Stelle 4) |
| Gemischt mit Gruppe 5, 4 / 6 Nächte | 4 / 5 | 6 / 6. Die Partien laufen jetzt anders; die neuen sind Barbier (Stelle 4) oder Stelle 60 |
| Gemischt mit Gruppe 4 | 8 | dieselben 8 |
| Sects & Violets, Batch 4, 8, 9 (zweites Skript) | 16 / 0 / 0 / 0 | gleich |
| Night-Walk Trouble Brewing, Oster-Skript | 0 | 0 |
| Prüfsummen | | TB neu `6a929947cb5980b0`, Oster-Skript neu `c13863aafcc20af1`, S&V gleich |
| Korpus | 552 | 564 (12 neue). 13 gespielte Bretter auf Skripten mit Dämonenjäger oder Jungfrau sind jetzt andere Partien; 8 alte Bretter geben leicht andere Zahlen, meist ein paar Welten mehr, durch die Fehler oben. Python und JavaScript gleich |
| Testsammlung | 1.654 grün | 1.663 grün, 2 übersprungen. Drei alte Tests angepasst: das Ziel eines Treffers ist nicht mehr festgelegt, eine gemischte Partie hat einen neuen Seed (169 statt 140), und die Suche nach einer „sicher falschen“ Partie verlangt jetzt, dass die Wahrheit nichts kostet |

### Stelle 58: Wer einen Charakter bekommt, sagt es · *erledigt am 14.10.2026*

Der Bericht steht in `claude/stelle-58-farmer-erbe.md`.

**Deine Antworten vom 14.10.2026:** A, B, C, F Weg 1. D: Stirbt der Erbe in derselben Nacht, gibt es sofort einen neuen Erben; am nächsten Tag können zwei sagen, dass sie Farmer geworden sind, nur einer lebt. E: Der Spion kann es sagen oder nicht.

| | Was jetzt gilt |
|---|---|
| A | Der Erbe des Farmers sagt es immer, als Zeile „Claim changed“ (jetzt Farmer, vorher X), und behauptet danach den Farmer. |
| B | Die Suche liest die Zeile: Ein Spieler mit einer solchen Zeile wird als sein erstes „vorher“ gesucht, nicht als sein jetziger Claim. Das gilt für jede solche Zeile, also auch für Grubenweib, Barbier und die Unschuld, die der Jäger findet. Wer so einen Charakter bekommen hat, lügt nicht. Python und JavaScript. |
| C | „Wurde X“ erklärt der Solver mit einem Farmer, der in dieser Nacht starb, mit den Wegen, die es schon gab (Jinx mit dem Leviathan, Barbier, Jäger), oder neu mit einem Grubenweib, dessen Wahl niemand eingetragen hat: kostenlos, ab Nacht 2, das Grubenweib lebt, und nur für einen Charakter, der zu Beginn der Nacht nicht im Spiel war. |
| D | Ein Erbe, der in derselben Nacht stirbt, gibt den Farmer sofort weiter, in Simulator und Solver. Die Seite nimmt die Zeile „Claim changed“ auch von einem Spieler an, der in dieser Nacht starb. |
| E | Ein Spion, der Farmer wird, sagt es in der Hälfte der Partien (dann ohne „vorher“) und behauptet danach den Farmer; sonst behält er seine Tarnung. |
| F | Ein guter Spieler, den das Grubenweib verwandelt, sagt es mit derselben Zeile. Zwei solche Zeilen eines Spielers in einer Nacht werden eine. |

**Über die Seite gelöst** (7 Spieler, 4 Nächte, 3.000 Partien je Zeile):

| Partien | vorher ohne Welt | nachher |
|---|---|---|
| Batch 8, erstes Skript, 425 mit Farmer-Erben | 74 | 10 |
| gemischt mit Farmer, 312 mit Farmer-Erben | 50 und 2 Fehlermeldungen | 11 und 1 |
| gemischt mit Grubenweib, 197 mit einem guten Opfer | 15 und 1 | 7 und 1 |

Alle 10 übrigen auf Batch 8 haben einen guten Spieler, der grundlos einen anderen Charakter behauptet (Modell der Claims). Die Seite sucht solche Lügen nur, wenn man sie erlaubt. Die übrigen gemischten, die ich angesehen habe, sind dieselbe Klasse.

**Das Tor:**

| Was | vorher | nachher |
|---|---|---|
| Sects & Violets, 3.000 Partien | 16 verworfen | dieselben 16 |
| Batch 8, beide Skripte | 0 | 0 |
| Gemischt ohne Pflicht | 5 | dieselben 5 |
| Gemischt mit Grubenweib und Farmer | 14 | dieselben 14, Night-Walk gleich (11 von 7.998) |
| Night-Walk Sects & Violets, Batch 8 | 0 | 0 |
| Prüfsummen | | TB und Oster-Skript gleich, S&V neu (`2ecc6b64b260df86`), weil Opfer des Grubenweibs es jetzt sagen |
| Korpus | 507 | 520 (13 neue). Neun gespielte Bretter geben mehr Welten, weil dort jetzt die Zeile steht oder die Suche sie liest (Unschuld, die der Jäger findet; Jinx Leviathan–Farmer; Farmer-Erben). Python und JavaScript gleich |
| Testsammlung | 1.629 grün | 1.644 grün, 2 übersprungen |

### Stelle 60: Schlangenbeschwörer nach einer Übernahme, Savant am Tag eines Treffers · *erledigt am 19.10.2026*

Der Bericht steht in `claude/stelle-60.md`. **Deine Antwort zu (b) vom 19.10.2026:** Weg 2.

| | Was falsch war | Jetzt |
|---|---|---|
| (a) | Übernahm die Scharlachrote Frau am Tag und wählte sie später ein Schlangenbeschwörer, bot der Solver den Tausch nicht an. Er las die Partie in einem Durchgang, und darin kommt der Schlangenbeschwörer vor der Übernahme dran. | Ist der ausgeteilte Dämon vor dem Tausch gestorben, liest der Solver die Partie Nacht für Nacht. |
| (b) | Der Savant wurde am Ende des Tages geprüft, also nach Treffer und Übernahme. | Seine zwei Aussagen dürfen sich auf den Morgen oder den Abend beziehen. Das macht nur an Tagen einen Unterschied, an denen tagsüber ein neuer Dämon entsteht. Unter dem Vortox müssen beide zu einem dieser Zeitpunkte falsch sein. |
| (c) | Am Tor gefunden: Der Savant las die Fraktion eines Kultführers (auch eines Philosophen mit ihm) und eines Schlägers so, wie sie ausgeteilt war. | Wie alle anderen Auskünfte, auch unter dem Vortox. Die Falsche Pfote zählt für den Savant bewusst nicht; mit ihr verwarf das Tor mit Werwolf 18 statt 7 Partien, weil der Simulator dem Savant die echte Fraktion sagt. |

| Tor (3.000 Partien je Zeile) | vorher | nachher |
|---|---|---|
| Gemischt mit Schlangenbeschwörer, Scharlachroter Frau, Dämonenjäger, 4 / 6 Nächte | 13 / 15 | 7 / 9, die wegen neuer Zeilen alle mit Barbier (Stelle 4) |
| Gemischt mit Savant, Scharlachroter Frau, Dämonenjäger, 4 / 6 Nächte | 10 / 11 | 6 / 7, keine wegen neuer Zeilen |
| Gemischt mit Savant und Vortox / Kultführer und Philosoph / Werwolf und Schläger | 15 / 9 / 7 | 14 / 8 / 6 |
| Gemischt ohne Pflicht, Sects & Violets 4 / 6 Nächte | 6, 16 / 23 | gleich |
| Prüfsummen | | gleich |
| Korpus | 627 | 633 (6 gespielte Partien dieser Stelle). Ein altes Brett gibt mehr Welten (`mixed-gambler-right-before-a-swap`, 311 → 325), weil es jetzt Nacht für Nacht gelesen wird. Python und JavaScript gleich |
| Testsammlung | 1.676 grün | 1.684 grün, 2 übersprungen |

### Lord of Typhon, der erste große Charakter · *erledigt am 20.10.2026*

Der Bericht steht in `claude/lord-of-typhon.md`, die Lesarten in `claude/lord-of-typhon-lesarten.md`.

**Deine Antworten vom 19.10.2026:** A Weg 2, und der Einsiedler kann an jeder Stelle der Reihe als Scherge registrieren. B Weg 1. C Weg 1. D Weg 1, aber nicht ausschließlich.

| | Gebaut |
|---|---|
| Töten | Jede Nacht außer der ersten, wie ein gewöhnlicher Dämon, ohne Weitergabe. Nachtplatz vorerst der des Vortox. |
| Beutel | Ein Scherge mehr, Außenseiter zwischen vier weniger und vier mehr (wie beim Xaan). |
| Sitzregel | Alle Schergen und der Lord in einer lückenlosen Reihe, der Lord nicht an einem Ende. Ein Einsiedler darf an jeder Stelle mitstehen, mit Kopfgeldjäger auch ein Bürger. Nur beim Aufbau. Neues Feld `lines_up` im Katalog, geprüft in `worlds.seated_legally` und `worlds.mjs`. |
| Simulator | Teilt den Lord mit einem Schergen mehr aus, setzt die Bösen in eine Reihe (ein Einsiedler in einem Drittel der Partien darin), die Marionette neben den Lord. Seine Schergen behaupten in 70 % das gute Plättchen, das sie zuerst gesehen haben. |

| Tor (3.000 Partien je Zeile) | Partien mit Lord | verworfen | davon mit Lord |
|---|---|---|---|
| Lord of Typhon, 4 / 6 Nächte | 782 | 11 / 11 | 0 |
| mit Marionette und Einsiedler | 733 | 5 | 0 |
| mit Kopfgeldjäger | 773 | 10 | 0 |
| ohne Pflicht, Prüfsummen, feste Skripte | | gleich | |
| Über die Seite, 7 bis 9 Spieler | 175 | 0 durch den Lord; länger als 2 Minuten 8 % (mit No Dashii 5 %), Median 3 s (2 s) | |
| Korpus | | 633 → 638, kein altes Brett geändert | |
| Testsammlung | | 1.684 → 1.692 grün, 2 übersprungen | |

### Kazali, der zweite große Charakter, und Stelle 61 · *erledigt am 20.10.2026*

Der Bericht steht in `claude/kazali.md`, die Lesarten in `claude/kazali-lesarten.md`. **Deine Antworten vom 20.10.2026:** A bis D Weg 1, und „berichtige 61“.

| | Gebaut |
|---|---|
| Kazali | Tötet wie ein gewöhnlicher Dämon. Im Beutel die übliche Zahl Schergen und beliebig viele Außenseiter. Wacht in Nacht 1 als Erste auf (die Kammerzofe sieht es), sonst am Platz des Vortox. Der Simulator macht beliebige Spieler zu Schergen; sie behaupten in 70 % ihren alten Charakter. Die Jinxes mit Marionette und Kopfgeldjäger ergeben sich von selbst. |
| Stelle 61 | Stirbt ein Gastwirt oder Segler in der Nacht, in der er gewählt hat, ist sein Betrunkener am Tag nüchtern, im Simulator wie beim Schläger. Der Solver rechnete schon so. |

| Tor (3.000 Partien je Zeile) | verworfen | wegen der Kazali |
|---|---|---|
| Kazali, 4 / 6 Nächte | 11 / 9 | 0 |
| mit Kammerzofe und Marionette | 9 | 0; 2.530 Auskünfte der Kammerzofe wie im Night-Walk |
| mit Kopfgeldjäger | 7 | 0 (eine gehört zu Stelle 62) |
| Gastwirt, Psychopath, Segler | 13 → 13 | – |
| Ohne Pflicht, feste Skripte, Prüfsummen | gleich | – |
| Über die Seite, 7 bis 9 Spieler | 139 Partien, keine ohne Welt; länger als 2 Minuten 6 %, Median 4 s | |
| Korpus | 638 → 643, kein altes Brett geändert | |
| Testsammlung | 1.692 → 1.700 grün, 2 übersprungen | |

### Stellen 62 und 63 · *bearbeitet am 20.10.2026*

Der Bericht steht in `claude/stellen-62-63.md`.

| Stelle | Gebaut |
|---|---|
| 62 | Der Spieler, den der Kopfgeldjäger als böse gezeigt bekommt, wird als Falsche Pfote des Werwolfs probiert. Vorher nie, daher fand der Solver neben einem lügenden bösen Bürger keine Erklärung. |
| 63 | Unter dem Vortox gilt die Zahl des Mathematikers nur dann als sicher wahr, wenn keine andere möglich war. Vorher galt jede mögliche Zahl als wahr, und der Vortox oder der Mathematiker musste gestört sein. Die übrigen Fälle: zwei Barbier (Stelle 4), zwei offene Lesarten (J, K). |

| Tor (3.000 Partien je Zeile) | vorher (wegen der Zeilen) | nachher |
|---|---|---|
| Gastwirt, Psychopath, Segler | 13 (7) | 11 (5) |
| Kopfgeldjäger, Werwolf | 7 (2) | 5 (0) |
| Mathematiker, Vortox | 17 (5) | 13 (1) |
| Sects & Violets, 4 / 6 Nächte | 16 / 23 | 15 / 22 |
| Ohne Pflicht, Prüfsummen | | gleich |
| Korpus | 643 | 646 (3 neu; zwei alte mit etwas mehr Welten) |
| Testsammlung | 1.700 | 1.704 grün, 2 übersprungen |

**Deine Antworten vom 20.10.2026, gebaut im Simulator:** J Weg 3 (ein Fang Gu, der nicht sterben kann, springt nicht; der Außenseiter stirbt normal, der Sprung bleibt unverbraucht). K Weg 1, außer der neue Charakter ist eine Erste-Nacht-Rolle: dann erfährt er seine Information sofort (ein Feenkind aus der Unschuld in Nacht 1 sieht einen Bürger im Spiel; ein Philosoph wählt erst später).

| Tor (3.000 Partien je Zeile) | vorher (wegen der Zeilen) | nachher |
|---|---|---|
| Gastwirt, Psychopath, Segler | 11 (5) | 8 (2, beide Barbier) |
| Fang Gu, Gastwirt, Teedame, Mönch | 20 (15) | 5 (0) |
| Jäger, Unschuld, Feenkind | 12 (7) | 6 (1, Stelle 65) |
| Korpus | 646 | 649 |
| Testsammlung | 1.704 | 1.707 grün, 2 übersprungen |

### Al-Hadikhia, der dritte große Charakter · *erledigt am 21.10.2026*

Der Bericht steht in `claude/al-hadikhia.md`, die Lesarten in `claude/al-hadikhia-lesarten.md`. **Deine Antworten vom 21.10.2026:** A Weg 1, B ein Geschützter zählt als „Leben“ und bleibt, wenn die anderen sterben, C Weg 1, D Weg 2, E verbrauchte Rollen und schädliche Außenseiter wählen meistens Tod.

| | Gebaut |
|---|---|
| Al-Hadikhia | Eine Zeile pro Nacht mit den drei Gewählten. Im Solver ein eigener Tod: Einer der drei stirbt oder alle, außer einer war schon tot, war geschützt, oder sie selbst war betrunken oder vergiftet. Wer als Toter Leben wählt, kommt an ihrem Platz in der Nacht zurück (auch für die Kammerzofe). Im Simulator antworten die drei der Reihe nach; sterben alle drei, dann gleichzeitig. Jinxes mit Strippenzieher und Prinzessin gebaut, mit der Scharlachroten Frau nicht (im Simulator wählt sie sich nie selbst). |

| Tor (3.000 Partien je Zeile) | verworfen | wegen ihrer Zeilen |
|---|---|---|
| Al-Hadikhia, 4 / 6 Nächte | 13 / 10 | 0 (mit Al-Hadikhia nur Barbier) |
| mit Mönch, Gastwirt, Teedame, Schläger | 12 | 0; Stellen 66, 67 |
| mit Strippenzieher, Prinzessin, Scharlachroter Frau | 8 | 0; Stellen 66, 68 |
| mit Großmutter, Professor, Shabaloth | 6 | 0; Stelle 69 |
| ohne Pflicht, feste Skripte, Prüfsummen | gleich | – |
| Über die Seite, 7 bis 9 Spieler | 63 Partien, 0 ohne Welt durch die Al-Hadikhia (eine abgelehnt, weil ein Bastler in Nacht 1 stirbt, wie beim Lord of Typhon); länger als 2 Minuten 1, Median 1 s | |
| Korpus | 649 → 659, kein altes Brett geändert | |
| Testsammlung | 1.707 → 1.722 grün, 2 übersprungen | |

### Lil' Monsta, der vierte große Charakter · *erledigt am 21.10.2026*

Der Bericht steht in `claude/lil-monsta.md`, die Lesarten in `claude/lil-monsta-lesarten.md`. **Deine Antworten vom 21.10.2026:** A bis H Weg 1, I einverstanden.

| | Gebaut |
|---|---|
| Lil' Monsta | Kein Spieler ist der Dämon, dafür 1 Scherge mehr. Pro Nacht ein Babysitter, der als Dämon registriert, gesucht nur für Nächte, nach denen eine Information fragt (bis 64 Kombinationen alle, darüber Nacht für Nacht). Neue Zeile „hütet Lil' Monsta“. Ab Nacht 2 höchstens ein Toter, nie der Babysitter, als Tod durch den Dämon. Schlangenbeschwörer tauscht mit dem Babysitter der Nacht davor, Exorzist stoppt den Tod. Jinxes mit Scharlachroter Frau, Psychopath, Wesir, Magierin, Marionette gebaut; der Strippenzieher gibt einen Tag mehr, außer er hütet selbst. Nicht gebaut: Grubenweib erzeugt einen zweiten Dämon. |
| Nebenbei | Zwei Teedamen (der Philosoph nahm sie) neben einem Hingerichteten: Der Solver fragt jetzt beide, nicht nur die erste. Ein Babysitter gibt es nur in Geschichten, in denen jemand hütet, nicht wo das Grubenweib den Dämon zu etwas anderem machte. |

| Tor (3.000 Partien je Zeile) | verworfen | mit Lil' Monsta |
|---|---|---|
| Lil' Monsta, 4 / 6 Nächte | 10 / 9 | 0 / 1 (Stelle 36) |
| mit Schlangenbeschwörer, Exorzist, Kammerzofe | 11 | 1 (Stelle 36) |
| mit Scharlachroter Frau, Strippenzieher, Dämonenjäger | 9 | 1 (Barbier) |
| mit Magierin, Marionette, Psychopath, Wesir | 7 | 1 (Barbier) |
| mit Wahrsagerin, Uhrmacher, Blumenmädchen, Ritter | 9 | 2 (Barbier) |
| ohne Pflicht, feste Skripte, Prüfsummen | gleich | – |
| Über die Seite, 7 bis 9 Spieler | 65 Partien, 0 ohne Welt durch Lil' Monsta (eine braucht „gute Spieler dürfen lügen“); in Python 4 länger als 2 Minuten, Median 4 s; in JavaScript diese 4 geschätzt in 7 bis 15 s | |
| Korpus | 659 → 668, kein altes Brett geändert | |
| Testsammlung | 1.722 → 1.739 grün, 2 übersprungen | |

### Der Beschwörer, der fünfte große Charakter · *erledigt am 21.10.2026, berichtigt am 22.10.2026*

Der Bericht steht in `claude/beschwoerer.md`, die Lesarten in `claude/beschwoerer-lesarten.md`. **Deine Antworten vom 21.10.2026:** A bis E und G Weg 1; F: Der Uhrmacher zählt vom Beschwörer zum nächsten anderen Schergen, ohne einen erfährt er 0; H: Der Simulator macht einen bestätigten guten Spieler zum Dämon, sonst einen zufälligen guten; I einverstanden.

| | Gebaut |
|---|---|
| Beschwörer | Kein Dämon beim Aufbau, dafür ein Bürger mehr. Bis Nacht 3 gibt es keinen Dämon. Der Solver probiert in Nacht 3 (die Pukka auch in Nacht 2) jeden Spieler mit jedem Dämon des Skripts außer Lil' Monsta, Legion und Riot und behält jede Möglichkeit, die passt. Stirbt der Beschwörer vorher oder ist er in Nacht 3 gestört (nicht durch Höfling oder Prediger), kommt kein Dämon und Gut gewinnt dort. Jinxes mit Uhrmacher, Höfling, Prediger, Pukka, Zombuul, Marionette, Mohnzüchter und Lord of Typhon gebaut. |
| Marionette (22.10.2026) | Deine Korrektur: Sie wird erst festgelegt, wenn der Dämon kommt, als sein Nachbar, lebend oder tot. Bis dahin hält ihr Spieler wirklich seinen guten Charakter (Puzzlemeister, Kopfgeldjäger, Dorftrottel und roter Hering der Wahrsagerin zählen ihn so). Der Beschwörer wählt frei. Kommt kein Dämon, gibt es keine Marionette. Python, JavaScript und Simulator. |
| Marionette, zweite Korrektur (22.10.2026) | Auch eine Verrückte oder ein Trunkenbold können die Marionette werden. Der Solver erzählt für eine Marionette mit Bürger-Plättchen beide Geschichten (vorher dieser Bürger oder der Trunkenbold), eine Marionette, die sich für einen Dämon hält, war die Verrückte (nur mit ausgeteiltem Beschwörer). Python, JavaScript und Simulator. |
| Stellen 70 und 71 (22.10.2026) | Erledigt nach deinen Antworten: Betrunken wird der Charakter, der Simulator macht es jetzt wie der Solver. Und ein gestörter Kultführer behält seine Gesinnung, ohne dass der Solver verlangt, dass er arbeitet (beim Dorftrottel und Kopfgeldjäger, die sie erfahren). |
| Nebenbei | Ein Lleech, den niemand ausgeteilt bekam, kann im Solver jetzt mit seinem Wirt sterben. Im Simulator mehrere Fehler behoben (Lleech-Wirt, der zurückgeholt wurde; Lord of Typhon mit Beschwörer; ein Mondkind und ein Glücksspieler-Opfer in der Nacht der Beschwörung). |

| Tor (3.000 Partien je Zeile) | verworfen | mit Beschwörer |
|---|---|---|
| Beschwörer, 4 / 6 Nächte | 8 / 11, am 22.10. 7 / 10 | 1 / 1 (Stelle 48 e) |
| mit Marionette, Verrückter, Trunkenbold (22.10.) | 3 | 0 |
| mit Schlangenbeschwörer, Exorzist, Kammerzofe, nach Stelle 73 | 6 | 1 (Stelle 36); neu ohne Beschwörer Seed 1123 (Stelle 48 d) |
| mit Schlangenbeschwörer, Exorzist, Kammerzofe | 6, am 22.10. 5 | 1 (Stelle 36) |
| mit Uhrmacher, Höfling, Prediger, Marionette, Mohnzüchter | 9, am 22.10. 7 | 3 (Stellen 70, 71), am 22.10. 1 (Barbier, Stelle 4) |
| mit Pukka, Zombuul, Lord of Typhon, No Dashii | 3 | 0 |
| mit Scharlachroter Frau, Strippenzieher, Dämonenjäger, Professor | 4 | 1 (Stelle 48 b) |
| ohne Pflicht, feste Skripte, Prüfsummen | gleich | – |
| Über die Seite, 7 bis 9 Spieler, 4 Nächte | 85 Partien, 0 ohne Welt durch den Beschwörer (eine braucht „gute Spieler dürfen lügen“); in Python 4 länger als 2 Minuten, Median 2 bis 3 s; in JavaScript drei davon 5 bis 16 s, eine 213 s, davon gut ein Viertel in den Welten mit Beschwörer | |
| Korpus | 668 → 677, am 22.10. 678, dann 679; geändert nur ein Brett durch Stelle 72 (582 → 598 Welten) und das neue Zehn-Spieler-Brett durch Stelle 73 (5.154 → 6.658) | |
| Testsammlung | 1.739 → 1.751, am 22.10. 1.754, 1.758, dann 1.759 grün, 2 übersprungen | |

### Der Hutmacher, der sechste große Charakter, Stufe 1 · *erledigt am 23.10.2026*

Der Bericht steht in `claude/hutmacher.md`, die Lesarten und alle deine Antworten in `claude/hutmacher-lesarten.md`. **Deine Antworten vom 22.10.2026:** A, E bis G, J, M bis O, Q, R Weg 1; B Weg 2 (auch die optionale Regel); C: nach einem Tod am Tag am Anfang der Nacht, nach einem Tod in der Nacht direkt danach; D: jede Fähigkeit wirkt sofort, auch der Böse Zwilling bekommt sofort einen Zwilling; H wie beschrieben; I: Philosoph mit der Fähigkeit des Hutmachers gebaut; K und L Weg 2 (zwei lebendige Dämonen, geteilte Nacht); P Weg 2 (die Marionette wählt mit und darf gewählt werden); S Weg 1 (in Stufen); T wie beim Barbier (nur ein behaupteter Hutmacher); U Weg 2 (Lil' Monsta später); V vorläufig Weg 1 (meine Empfehlung, deine Antwort steht aus).

| | Gebaut |
|---|---|
| Teeparty | Stirbt ein behaupteter Hutmacher (oder ein Philosoph, der seine Fähigkeit nahm) am Tag mit Fähigkeit, wählen die lebenden Schergen und der Dämon am Anfang der nächsten Nacht neu, vor allen anderen. Der Solver probiert jede Möglichkeit, „niemand wählt“ zuerst: jeder behält seinen Charakter oder nimmt einen desselben Typs, den niemand hält; dazu der Tausch Dämon ↔ Scherge (gleich viele Dämonen). Wer neu wählt, verlangt einen Hutmacher, der beim Sterben arbeitete. |
| „Wie die Nacht begann“ | Ein eigener Moment nach der Teeparty („B“): Glücksspieler, Exorzist, Yaggababble, Jäger, Schlangenbeschwörer, Grubenweib und Banshee lesen ihn. |
| Neue Instanz | Witwe vergiftet und wird gemeldet, Böser Zwilling bekommt einen lebenden guten Zwilling, Pate erfährt die Außenseiter (und tötet in derselben Nacht, weil der Hutmacher ein Außenseiter ist), Yaggababble und andere Erste-Nacht-Charaktere wachen auf, ein neuer Lleech wählt einen Wirt. Klammern ändern nichts mehr. |
| Nicht gerechnet (Stufe 1) | Ein behaupteter Hutmacher stirbt nachts; ein zweiter Dämon über den Beschwörer; Lil' Monsta auf dem Skript. Die Seite zeigt dann „This board cannot be solved yet“ mit dem Grund statt Zahlen. |
| Rechenzeit | Höchstens 30.000 Geschichten mit Teeparty (100.000 beim vollständigen Zählen), danach schätzt die Seite. Die langsamsten gemessenen Bretter: 235 s → etwa 20 bis 35 s. |
| Simulator, Night-Walk | Der Simulator spielt die Teeparty (Dämon in der Hälfte, jeder Scherge in einem Drittel, ein Viertel davon als Tausch); nach einem Tod in der Nacht am Anfang der nächsten Nacht, markiert. Der Night-Walk wendet sie an ihrem Platz an. |
| Nebenbei, im Tor gefunden | Platz für jede Teeparty-Geschichte des Kopfgeldjägers (Seed 54); eine Teeparty macht nur beim Tausch einen anderen Sitz zum Dämon (Seed 852); der Dämon geht beim Tausch an den Schergen, nicht an den letzten Halter (Seed 1511). |

| Tor (3.000 Partien je Zeile) | verworfen | davon verdeckter Hutmacher (T) | sonst | nicht gerechnet |
|---|---|---|---|---|
| Hutmacher, 4 Nächte | 21 | 12 | 9, ohne Teeparty, auch ohne Hutmacher-Regeln verloren | 155 (Tod in der Nacht) |
| Hutmacher, 6 Nächte | 28 | 19 | 9, ohne Teeparty | 161 |
| + Witwe, Giftmischer, Kammerzofe | 18 | 13 | 5, ohne Teeparty (Stelle 36: Grubenweib und Kammerzofe in derselben Nacht) | 148 |
| + Leviathan, Beschwörer | 13 | 7 | 6, ohne Teeparty | 113 Nacht, 64 zwei Dämonen |
| + Böser Zwilling, Pate, Glücksspieler, Philosoph | 25 | 21 | 4, ohne Teeparty | 161 |
| + Marionette, Verrückte, Trunkenbold, Scharlachrote Frau | 13 | 10 | 3, ohne Teeparty | 138 |
| + Imp, Poe, No Dashii | 12 | 12 | 0 | 173 |
| ohne Pflicht, feste Skripte, Prüfsummen | gleich (6; TB, BMR, Oster, XNINEB 0, S&V 15) | | | |

Night-Walk: in keiner Nacht mit Teeparty eine Abweichung; sonst 4 bis 10 je Zeile, wie ohne Hutmacher (7 von 7.811).

### Der Hutmacher, Stufe 3: die Nacht in ihrer Reihenfolge · *erledigt am 23.10.2026*

Der Bericht steht in `claude/hutmacher-stufe-3.md`, die Lesarten und deine Antworten in `claude/hutmacher-stufe-3-lesarten.md`. **Deine Antworten vom 23.10.2026:** A bis E jeweils Weg 1. V Weg 1 (Rechenzeit mit Grenze); Stufe 3 vor Stufe 2.

| | Gebaut |
|---|---|
| 3a Nachtreihenfolge (Punkt 1b) | Das Nachtblatt des Herausgebers (`data/nightsheet.json`, 05.08.2026, 120 Charaktere, die nachts aufwachen), ein Platz ist zehnmal die Stelle. Ausnahmen: Hutmacher (C), Geist, Xaan, Prinzessin, Banshee, Riot, Wesir (Schritte des Erzählers), erste Nacht des Lord of Typhon. Die Akrobatin wählt jetzt früh; Night-Walk und Simulator entscheiden ihren Sturz nach dem Schwätzer. |
| 3b Geteilte Nacht (Stelle 36) | Jede Änderung trägt den Platz ihres Machers (`Change.slot`), jede Zeile, jede Regel und jede Todesursache liest an ihrem Platz (`worlds.READ_AT`). Gift und Trunkenheit plant der Solver weiter für ganze Nächte. |
| 3c Hutmacher in der Nacht (Stelle 74) | Die Bösen wählen direkt nach dem Tod, am Platz nach jedem möglichen Mörder. Ein Dämon tötet einmal pro Nacht (D); ein neuer Charakter, dessen Platz vorbei ist, handelt ab der nächsten Nacht (C). Simulator und Night-Walk spielen es genauso. |
| Rechenzeit | 20 gespielte Bretter mit Teeparty in der Nacht: 19 in 1 bis 49 s, eines etwa 150 s (Barbier und Hutmacher in derselben Nacht, geschätzt). Stelle 79. |
| Korpus | 695 Bretter (3 neu), 10 geändert: 3 mit Barbier-Tausch nach dem Kill (der Dämon von vor dem Tausch), 2 Hutmacher nachts, 5 um höchstens 0,1 Punkte. |
| Nebenbei | JavaScript: Der Farmer-Erbe zahlte für „Farmer“ den Preis einer Lüge (Korpus). Gift-Plan las die Quellen am Platz des ersten Fragers (Seed 722). Gift vor einer Teeparty (1242), Erwecker an ihrem Platz (2897), Platz für zwei Teepartys (1509). |

| Tor (3.000 Partien je Zeile) | verworfen | davon verdeckter Hutmacher (T) | sonst | nicht gerechnet |
|---|---|---|---|---|
| Hutmacher, 4 Nächte | 26 | 16 | 10 (eine neu sichtbar, 841) | 0 |
| Hutmacher, 6 Nächte | 40 | 30 | 10 (841) | 0 |
| + Witwe, Giftmischer, Kammerzofe | 21 | 16 | 5 | 0 |
| + Leviathan, Beschwörer | 14 | 9 | 5 | 110 (zwei Dämonen, Stufe 2) |
| + Böser Zwilling, Pate, Glücksspieler, Philosoph | 22 | 18 | 4 | 0 |
| + Marionette, Verrückte, Trunkenbold, Scharlachrote Frau | 13 | 11 | 2 | 0 |
| + Imp, Poe, No Dashii | 20 | 19 | 1 (2939, neu sichtbar) | 0 |
| ohne Pflicht; feste Skripte | 5; TB, BMR, Oster, XNINEB 0, S&V 14 (Seed 1457 gerettet), Prüfsummen gleich | | | |

### Der Hutmacher, Stufe 2: zwei lebendige Dämonen · *erledigt am 26.10.2026*

Der Bericht steht in `claude/hutmacher-stufe-2.md`, die Lesarten und deine Antworten in `claude/hutmacher-stufe-2-lesarten.md`. **Deine Antworten vom 25.10.2026:** A bis G jeweils Weg 1 (zu A: das Grubenweib, das einen zweiten Dämon erzeugt, später, Stelle 83); H wie beschrieben.

| | Gebaut |
|---|---|
| Solver | Eine Menge von Dämonen statt eines einzigen (`demons_at`, Linien in `Timeline`). Der Tee-Beschwörer beschwört jeden Lebenden zu jedem freien Dämon (`a_hatted_summoner_summons`); in dieser Nacht willkürliche Tode, danach tötet jeder Dämon selbst. Alles, was nach dem Dämon fragt, meint jeden der beiden (B); die Scharlachrote Frau ersetzt jeden (D); Gut gewinnt erst ohne Dämon. Nachgebaut am 26.10.2026 nach deinen Antworten: Der Exorzist hält nur den gewählten Dämon an, Weise und Chorknabe zeigen auf den, der getötet hat; die Scharlachrote Frau bleibt neben Fang Gu oder Al-Hadikhia, wo sonst zwei Dämonen lebten (Stelle 85); beim Schätzen erzählt jede Welt nur 8 Beschwörungen (Stelle 79). |
| Simulator, Night-Walk | Der Simulator spielt den Tee-Beschwörer (F); beide Dämonen töten an ihrem Platz. Der Night-Walk kennt beide (G). |
| Tor | Zeile mit Beschwörer: 110 → 0 nicht gerechnet, verworfen 14 → 18 (T 9 → 12, sonst 5 → 6, neu Seed 2777, Stelle 84). Alle anderen Zeilen, feste Skripte und Prüfsummen gleich. |
| Korpus | 699 Bretter (4 neu), eines geändert (`x-hatter-summoner`, jetzt gerechnet). |
| Rechenzeit | 20 gespielte Bretter mit zwei Dämonen: 16 unter 60 s, 2 bei 100 s, eines 200 s, eines 540 s (Stelle 79). |

### Der Ingenieur, der siebte große Charakter · *erledigt am 26.10.2026*

Der Bericht steht in `claude/ingenieur.md`, die Lesarten und deine Antworten in `claude/ingenieur-lesarten.md`. **Deine Antworten vom 26.10.2026:** A bis G jeweils Weg 1; H: Der Simulator lässt ihn in einer beliebigen Nacht wählen.

| | Gebaut |
|---|---|
| Solver | Nur mit seiner Zeile („Engineer chose“, Häkchen für Schergen oder einen Dämon). Wer einen gewählten Charakter hat, behält ihn; jede Verteilung der übrigen auf die übrigen Schergen ist eine Geschichte (`an_engineer_rebuilds_the_evil`, Änderung `Engineered`, eine Art Teeparty). Unverändert, obwohl es hätte, war er betrunken oder vergiftet. Gewählter Beschwörer beschwört neben dem Dämon; ein weggenommener lebender Beschwörer: der Erzähler beschwört. Lil' Monsta, Legion, Riot und ein Dämon bei zwei Dämonen: „not computed“. |
| Nebenbei | Eine neu gemachte Pukka tötet in ihrer ersten Nacht nicht; der Schlangenbeschwörer nimmt den Dämon, den der Ingenieur vorher gemacht hat; Uhrmacher ohne Dämon und ohne Beschwörer frei. |
| Simulator, Night-Walk | Ein Drittel jeder Nacht bis zur Wahl; der Night-Walk wendet die Änderung an ihrem Platz an. |
| Tor | Hutmacher-Satz unverändert; vier Ingenieur-Zeilen (`messung/tor_ingenieur.sh`) ohne Verlust durch den Ingenieur. |
| Korpus | 710 Bretter (11 neu), 3 Hutmacher-Bretter geändert (neue Pukka). |

### Die Laborratte, Stufe 1 · *erledigt am 27.10.2026*

Der Bericht steht in `claude/laborratte.md`, die Lesarten und deine Antworten in `claude/laborratte-lesarten.md`. **Deine Antworten vom 26.10.2026:** A Weg 3, B und C Weg 1, D Weg 2, E bis G Weg 1, H Weg 2, I und J Weg 1. Stufe 1 rechnet die 29 Fähigkeiten, die Tode, Hinrichtungen, Siege oder Trunkenheit ändern (`BOFFIN_SEEN`); E, G, H und die übrigen Fähigkeiten kommen in Stufe 2.

| | Gebaut |
|---|---|
| Solver | Die Gabe ist eine Markierung je Geschichte (`BoffinGift`): beim Aufbau für den ausgeteilten Dämon, für jeden neuen Dämon (C), bei einem zweiten lebenden Dämon beide Fälle (D), bei einer Laborratte mitten im Spiel (I). Jede sichtbare Fähigkeit ist eine Geschichte, der Rest „nichts Sichtbares“ (Kosten 1 und 1/k). Gehalten wie beim Philosophen; nüchtern über die Laborratte (`sober_seat`). Zeile „Boffin gave the Demon“: Nacht 1 für den Dämon aus dem Aufbau, später für den in dieser Nacht entstandenen. Neue Dämonen: je Geschichte höchstens eine sichtbare Abweichung. Lil' Monsta neben ihr: „not computed“. |
| Nebenbei | Ein Sitz, der in dieser Nacht vor dem Mondkind zum Dämon wurde (Schlangenbeschwörer-Tausch, Fang-Gu-Sprung), stirbt nicht am Mondkind, im Simulator und im Night-Walk wie im Solver. Rettet 5 alte Torpartien. |
| Simulator, Night-Walk | Gabe für den ausgeteilten Dämon (nur Stufe-1-Fähigkeiten, ohne Bastler und Akrobatin), Zeile in etwa der Hälfte; die Kammerzofe zählt das Aufwachen für die Gabe (F). Der Night-Walk lässt den Dämon am Platz der Gabe handeln und beendet sie bei einem Wechsel in der Nacht. |
| Tor | Ingenieur-Satz: Night-Walk überall wie vorher; verworfen gleich oder weniger (Hutmacher 26 → 25 und 40 → 39, ohne Pflicht 5 → 4, Ingenieur 6 → 4, mit Beschwörer 3 → 2: alles Mondkind-Fälle). Fünf Laborratten-Zeilen (`messung/tor_laborratte.sh`) ohne Verlust durch die Laborratte. |
| Korpus | 721 Bretter (11 neu), keines geändert. |

### Die Laborratte, Stufe 2 · *erledigt am 28.10.2026*

Der Bericht steht in `claude/laborratte-stufe-2.md`, die Lesarten und deine Antworten in `claude/laborratte-stufe-2-lesarten.md`. **Deine Antworten vom 27.10.2026:** K Weg 2, L Weg 1, M Weg 2, N Weg 1, O Weg 1, P Weg 2, Q Weg 1, R Weg 1 (dazu E, G, H vom 26.10.2026).

| | Gebaut |
|---|---|
| Solver | Klammern beim Aufbau (Ballonfahrer, Jäger als eigene Säcke `gift:`; Chorknabe/Jäger nur neben König/Unschuld; Kopfgeldjäger macht einen Bürger böse). Genannte Gaben gelten als sie selbst, außer den unsichtbaren aus O, P, Q (`BOFFIN_NAMED_UNSEEN`). Auskünfte auf dem Sitz des Dämons werden eine zusätzliche Geschichte. Philosophen-Gabe mit jeder Wahl (`Philosopher>X>Nn`), der Gewählte betrunken. Ingenieur, Nachtwächter, Feenkind, Professor, Jäger als Geschichten; Barbier und Hutmacher nur mit Zeile. |
| Nebenbei | Was ein Charakter mitbringt (Unschuld des Jägers), kann eine andere Klammer nicht entfernen (Vigormortis). Zeilen der 1. Nacht finden die Gabe. Zwei Merkzettel haben eine Obergrenze (Speicher, Seed 2189). |
| Simulator, Night-Walk | Spielen Stufe 2; Philosoph, Barbier, Hutmacher nur mit Zeile. |
| Tor | Zeilen ohne Laborratte wie in Stufe 1; acht Laborratten-Zeilen (`messung/tor_laborratte_2.sh`) ohne Verlust durch die Laborratte. |
| Korpus | 735 Bretter (14 neu), 3 geändert (gewollt). |

### Der Pestdoktor, Stufe 1 · *erledigt am 28.10.2026*

Der Bericht steht in `claude/pestdoktor.md`, die Lesarten und deine Antworten in `claude/pestdoktor-lesarten.md`. **Deine Antworten vom 28.10.2026:** A Weg 1, B Weg 3, C bis J Weg 1. Stufe 1 rechnet, was vergiftet, tötet oder eine Hinrichtung ändert, und die fünf Jinx-Schergen; Grubenweib, Mezepheles, Beschwörer, Laborratte und die vier Jinx-Spieler kommen in Stufe 2.

| | Gebaut |
|---|---|
| Solver | Bei jedem Tod eines Pestdoktors (auch eines Philosophen mit seiner Fähigkeit oder eines Dämons mit ihr von der Laborratte) eine Gabe an den Erzähler (`PlagueGift`, Sitz `STORYTELLER`), ab diesem Tod, bei einem Tod in der Nacht ab Nachtbeginn. Jede sichtbare Schergen-Fähigkeit des Skripts eine Geschichte, der Rest „nichts Sichtbares“ (Kosten 1 und 1/k); Zeile „Plague Doctor's death gave the Storyteller“. Giftmischer, Witwe, Xaan, Pate, Meuchelmörder, Hexe, Cerenovus, Teufelsadvokat, Strippenzieher des Erzählers; Scharlachrote Frau, Goblin, Angstmacher (und Spion, Geist) an einen lebendigen Schergen. Nur Scharlachrote Frau und Strippenzieher stehen in den Geschichten, der Rest wird beim Erklären verteilt (`PLAGUE_LATER`). Stufe-2-Fähigkeiten, die sichtbar werden können: „not computed“. |
| Nebenbei | Die Wendungen des Mezepheles werden für jede erzählte Geschichte einer Welt probiert, nicht nur für die erste. |
| Simulator, Night-Walk | Der Erzähler bekommt bei einem nüchternen Tod eine zufällige Stufe-1-Fähigkeit und setzt sie ein; der Night-Walk lässt Pate und Meuchelmörder des Erzählers an ihrem Platz töten. |
| Tor | Zeilen ohne Pestdoktor unverändert; sieben Pestdoktor-Zeilen (`messung/tor_pestdoktor.sh`) ohne Verlust durch den Pestdoktor, 3.070 Gaben. |
| Korpus | 752 Bretter (17 neu), keines geändert. |
| Tests | 1.894 Tests in 73 Dateien grün (13 neu). |

### Der Pestdoktor, Stufe 2 · *erledigt am 30.10.2026*

Der Bericht steht in `claude/pestdoktor-stufe-2.md`, die Lesarten und deine Antworten in `claude/pestdoktor-stufe-2-lesarten.md`. **Deine Antworten vom 29.10.2026:** A bis I Weg 1.

| | Gebaut |
|---|---|
| Solver | Grubenweib des Erzählers erklärt „wurde zu“-Zeilen ab der Gabe (ein Dämon macht die Tode beliebig), Mezepheles des Erzählers wendet einmal (neben einem echten zweimal), Beschwörer macht in Nacht 3 einen zweiten Dämon, Laborratte gibt dem Dämon eine Fähigkeit, die nie endet. Baron, Bombenleger, Böser Zwilling nur mit ihren Zeilen, Marionette mit jedem guten Nachbarn; die Fraktion bleibt, wirksam ab der Phase nach dem Tod (`PlagueMade`, `PlagueSummoned`). Ein Scherge mit der Fähigkeit des Spions registriert wie ein Spion (`registers_here`, `evil_registrations_here`). „Nicht gerechnet“ nur noch der Beschwörer des Erzählers in einer Welt mit ausgeteiltem Beschwörer. |
| Nebenbei | Nacht für Nacht bezahlte eine Regel ihre Kosten doppelt, wenn sie in einer späteren Nacht etwas hinzufügte. Eine Explosion des Bombenlegers zählt nach dem Galgen. Die Zeile eines tauschenden Schlangenbeschwörers gilt an ihrem Platz in der Nacht. |
| Simulator, Night-Walk | Der Erzähler wählt auch aus Stufe 2; der Night-Walk kennt sein Grubenweib und die Jinx-Wechsel. |
| Tor | Zeilen ohne Pestdoktor unverändert; elf Pestdoktor-Zeilen (`messung/tor_pestdoktor_2.sh`) ohne Verlust durch den Pestdoktor, 4.834 Partien mit Gabe, 1.773 Gaben aus Stufe 2. |
| Korpus | 772 Bretter (20 neu), 6 geändert (gewollt: 5 gespielte Partien sind andere Spiele, `sv-played-672` durch die Schlangenbeschwörer-Zeile). |
| Tests | 1.895 Tests in 73 Dateien grün (7 neu); eine Klasse in `test_js_sampling.py` bricht nach 600 s ab, auf main genauso (langsamere Maschine). |

### Stellen-Paket 1 · *erledigt am 30.10.2026*

Der Bericht steht in `claude/stellen-paket-1.md`. **Deine Entscheidung vom 30.10.2026:** erst die Stellen, in denen die wahre Welt verloren geht, in Paketen zu etwa fünf; Stelle 87 Weg 1.

| | Gebaut |
|---|---|
| Stellen | 78 (Lil' Monsta nur ohne Beschwörer, Simulator), 94 (Glücksspieler liest zu seiner Zeit), 95 (Philosoph, der noch nicht gewählt hat), 97 (Grenze mit dem Jäger), 87 (Großmutter trauert um den springenden Fang Gu). |
| Tor | `messung/tor_stellen_1.sh`: alle Zeilen des Pestdoktor-2-Tors unverändert bis auf drei gewonnene Seeds (2685, 2693, 2327); neu Ingenieur 4 → 3, Leviathan/Lil' Monsta/Beschwörer 762 → 9, Glücksspieler 5 → 5, Jäger-Zeile 19 → 18. |
| Korpus | 772 Bretter, 0 geändert. |
| Tests | 1.895 Tests in 73 Dateien grün; eine Klasse in `test_js_sampling.py` bricht nach 600 s ab, auf main genauso. |

### Stellen-Paket 2 · *erledigt am 30.10.2026*

Der Bericht steht in `claude/stellen-paket-2.md`. **Deine Antworten vom 30.10.2026:** 67 Weg 2, 69 Weg 1, Professor Weg 1.

| | Gebaut |
|---|---|
| Stellen | 64 und 65 (Mathematiker zählt Wirkungen mit einem Spieler dahinter nur als möglich), 67 (kurze Rückkehr zählt nicht), 69 (zurückgeholter Philosoph ist neu), 41 und 84 (geprüft, erledigt). |
| Tor | `messung/tor_stellen_2.sh`: Mathematiker/Vortox 10 → 9, Mathematiker/Höfling 7 → 3, Jäger/Unschuld/Feenkind 5 → 4, Al-Hadikhia/Teedame 12 → 11, Al-Hadikhia/Professor 6 → 5, Fang Gu/Gastwirt 6 → 6, Pestdoktor/Spion 11 → 9; alles andere gleich. |
| Korpus | 772 Bretter, 2 gespielte Partien mit Mathematiker haben mehr gültige Welten (gewollt). |
| Tests | 1.904 Tests in 74 Dateien grün; ein festgenagelter Mathematiker-Test (`test_sv`) auf die neue Spanne umgestellt. |

### Stellen-Paket 3 · *erledigt am 30.10.2026*

Der Bericht steht in `claude/stellen-paket-3.md`. **Deine Antwort vom 30.10.2026:** 48 e Weg 1.

| | Gebaut |
|---|---|
| Stellen | 48 a (zwei Tausche in einer Nacht, Tausch am Platz), 48 e (Mondkind: Fraktion beim Zeigen), 82 a (Minnesänger, der vor der Hinrichtung stirbt). Dazu: Zeile gehört dem Sprecher, der den Charakter hält (drei Dorftrottel, stiller Schlangenbeschwörer); Lleech stirbt mit dem gehängten Wirt im selben Moment; nur Lebende erben (Simulator); ein Fang-Gu-Sprung wird an der Fraktion zu Beginn der Nacht erkannt. |
| Tor | `messung/tor_stellen_3.sh`: 27 Partien gewinnen ihre wahre Welt zurück (Pestdoktor-Zeilen 63 → 49, Hutmacher 25 → 20, ohne Pflicht 4 → 3), keine neu verloren. |
| Korpus | 772 Bretter, 6 geändert; 3 mit weniger Welten durch die Sprecher-Zuordnung, wahre Welt geprüft. |
| Tests | 1.904 Tests in 74 Dateien grün. |

### Stellen-Paket 4 · *erledigt am 31.10.2026*

Der Bericht steht in `claude/stellen-paket-4.md`. **Deine Antwort vom 31.10.2026:** Unschuld des Philosophen Weg 1.

| | Gebaut |
|---|---|
| Stellen | 42 (Registrieren oder gestörte Quelle), 82 b (Vortox nimmt die echte Fraktion), Grubenweib prüft am Nachtanfang, verwandelte Akrobatin fällt nicht, Nachtwächter-Zeile gehört dem Wählenden, Schutz der Teedame am Nachtanfang, Tipp auf die Unschuld des Philosophen. |
| Tor | `messung/tor_stellen_4.sh`: 19 Zeilen besser (Vortox 36 → 3), 1 Partie neu mit Barbier-Tausch (Stelle 4); Night-Walk eine neue Abweichung, neue Stelle 103. |
| Korpus | 772 Bretter, 3 geändert (2 neu gespielt, 1 mit mehr Welten). |
| Tests | 1.904 Tests in 74 Dateien grün; das Korpus-Brett mit zwei lebenden Dämonen ist jetzt Seed 7822 (7050 wurde gestichprobt). |

### Stellen-Paket 5 · *erledigt am 31.10.2026*

Der Bericht steht in `claude/stellen-paket-5.md`. **Deine Antwort vom 31.10.2026:** Philosoph mit Großmutter erfährt in Nacht 1 am Platz der Großmutter (Weg 1).

| | Gebaut |
|---|---|
| Stellen | Reste aus 99 und 102 (418, 768, 885), dazu: Kultführer unter dem Vortox, Lesart K beim Wecken überall (Solver und Simulator: Grubenweib, Jäger, Barbier, Teeparty), Schläger am Nachtanfang, Grubenweib liest die Seite des Kultführers, Lleech bis zum Tausch, Minnesänger nur wer es schon war, Falsche Pfote der Beschwörer-Marionette, Gastwirt an seinem Platz, Philosophen-Trunkenheit, Absturz beim Verrückten (auch auf main). Neue Stellen 104 und 105. |
| Tor | `messung/tor_stellen_5.sh`: 220 → 204 verlorene Partien in allen Zeilen, keine neu verloren; Night-Walk eine neue Abweichung (Stelle 105). |
| Korpus | 772 Bretter, 4 geändert, alle mit gleich vielen oder mehr Welten, jede Ursache einzeln bestimmt. |
| Tests | 1.904 Tests in 74 Dateien grün. |

### Stelle 4 · Versteckter Barbier · *erledigt am 01.11.2026*

Der Bericht steht in `claude/stelle-4.md`. **Deine Antwort vom 01.11.2026:** Weg 1, ein versteckter Barbier bietet nur den Tausch Dämon ↔ Scherge an.

| | Gebaut |
|---|---|
| Solver | Python und JS: Angebote für jeden toten Barbier-Sitz; ohne Claim nur Dämon ↔ Scherge. |
| Tor | `messung/tor_stellen_5.sh`: 209 → 103 verlorene Partien, keine neu; Sects & Violets 13 → 2; Rechenzeit +5 %. |
| Korpus | 772 Bretter, 2 geändert, nur Anteile. |
| Tests | 1.904 Tests in 74 Dateien grün; zwei Tests in `test_sv` auf Weg 1 umgeschrieben. |

### Stelle 5 · Sitze, deren Charakter gewechselt hat · *erledigt am 01.11.2026*

Der Bericht steht in `claude/stelle-5.md`. **Deine Bestätigung vom 01.11.2026:** No Dashii vergiftet neue Nachbarn erst ab dem Wechsel; der Simulator tauscht keinen frischen Farmer-Erben (Stelle 106).

| | Gebaut |
|---|---|
| Solver | Python und JS: Jäger liest nur die Zeile „wurde …“ derselben Nacht und findet die Unschuld an seinem Platz; No Dashii fest nur auf den Nachbarn der ganzen Nacht; Barbier-Tausche Dämon ↔ Scherge zuerst; mehr Geschichten bei Barbier und Farmer. |
| Simulator | Werwolf tötet einen guten Dämon (Scharlachrote Frau oder Spielende); ein in der Nacht schon toter Dämon tötet nicht; Barbier tauscht keinen frischen Farmer-Erben. |
| Tor | `messung/tor_stelle_5.sh`: alte Zeilen 105 → 98, vier neue Zeilen 28 → 23 (auf main), keine neu verloren, Night-Walk gleich. Zeilen mit Barbier und Farmer rechnen länger (bis +36 %). |
| Korpus | 772 Bretter, 3 geändert (No Dashii), eines mit mehr Welten (247 → 258). |
| Tests | grün, 1.904 Tests in 74 Dateien |
| Wording | `tools/check_wording.py` kennt jetzt auch Bauer, Wolfsmensch, Faux Paw und Ermittler. |

### Stelle 53 · Barbier nach einer Übergabe am Tag · *erledigt am 01.11.2026*

Der Bericht steht in `claude/stelle-53.md`. **Deine Antwort vom 01.11.2026 (Weg 1):** Der tote alte Dämon zählt als „anderer Dämon“ und wird für den Barbier-Tausch nie gewählt.

| | Gebaut |
|---|---|
| Solver | Python und JS: Ein ausgeteilter Dämon, der bis zur Barbier-Nacht tot ist, zählt als zweiter Beweger, der Solver rechnet dann Nacht für Nacht. Ein Sitz mit Dämon-Charakter, der nicht der Dämon ist, wird nie getauscht (auch der tote alte Fang Gu nach seinem Sprung). |
| Tests | `tests/test_stelle_53.py`, 4 Tests; drei davon scheitern auf main; ein alter Test in `test_mixed_scripts` umgeschrieben. Testsuite grün, 1.908 Tests in 75 Dateien |
| Tor | Neue Zeile Barbier/Scharlachrote Frau/Dämonenjäger: 3 verloren auf main und jetzt, dieselben, keine davon ein Barbier-Fall. Die vier Barbier-Zeilen aus Stelle 5 unverändert. Von 34 Partien mit Barbier-Tod nach Dämon-Tod: 26 gleich, 1 geändert (1739, wahre Welt und Dämon bleiben), 7 auf beiden Ständen über 4 Minuten. |
| Korpus | 772 Bretter, 3 geändert (nur Anteile, bis 0,35 Prozentpunkte), alle vom toten Fang Gu. |

### Stelle 83 · Ein zweiter lebendiger Dämon durch das Grubenweib · *erledigt am 01.11.2026*

Der Bericht steht in `claude/stelle-83.md`, die Lesarten in `claude/stelle-83-lesarten.md`. **Deine Antworten vom 01.11.2026:** A Weg 1 (zwei Dämonen; meist tötet der Erzähler den alten und einen weiteren Spieler), B, C, D ohne Vorliebe, also die Empfehlungen (B Weg 1, C Weg 2, D Weg 1).

| | Gebaut |
|---|---|
| Solver | Python und JS: Dämon durch das Grubenweib als zweite Linie; willkürliche Nacht, in der nichts feuern muss (auch beim Beschwörer); Lleech in dieser Nacht tötbar; Übernahme der Scharlachroten Frau spätestens an Platz 545 (Leviathan); zwei Linien in beiden Reihenfolgen; No Dashii bis zur Verwandlung; zweiter Dämon zur Zeit des Grubenweibs. |
| Simulator | Schalter `SIM_PIT_HAG_DEMONS` (C Weg 2), Tode nach D Weg 1; Blumenmädchen und Chorknabe fragen beide Dämonen; kein Zombuul in der willkürlichen Nacht. |
| Night-Walk | Tode der willkürlichen Nacht; Gift des alten Charakters endet bei der Verwandlung. |
| Tor | `messung/tor_stelle_83.sh`: fünf Zeilen mit Schalter, verworfen 89/90/102/96/110 → 3/1/2/3/4 (nur Seed 729 mit Grubenweib-Dämon); drei Zeilen ohne Schalter wie main. |
| Korpus | 772 Bretter, 5 geändert: 1 mit mehr Welten (283 → 290, No Dashii), 4 nur Anteile (willkürliche Nacht, zwei Pestdoktor-Bretter bis 23,7 Prozentpunkte). |
| Tests | `tests/test_stelle_83.py`. Testsuite grün, 1.914 Tests in 76 Dateien. |

### Stelle 101 · Ein erschaffener Philosoph wählt · *erledigt am 02.11.2026*

Der Bericht steht in `claude/stelle-101.md`. **Deine Antwort vom 02.11.2026:** Ein vom Grubenweib erschaffener Philosoph darf in der nächsten Nacht aktiv werden. Dazu Stelle 100: Ein erschaffener Charakter wacht in derselben Nacht, wenn sein Platz später kommt.

| | Gebaut |
|---|---|
| Simulator | Ein erschaffener Philosoph (Grubenweib, Jäger, Barbier, Teeparty) wählt in seiner ersten möglichen Nacht und wacht dafür auf (Kammerzofe, Seed 171). |
| Tor | `messung/tor_stelle_101.sh`, vier Zeilen: gleich wie auf main; 45 Partien mit spät wählendem Philosoph, alle behalten. |
| Korpus | 1 gespielte Partie mit erschaffenem Philosophen spielt jetzt anders (`x-stelle-62-63-philosopher-made-on-night-one-229`). |
| Tests | `tests/test_stelle_101.py`. Testsuite grün, 1.915 Tests in 77 Dateien (`test_js_sampling` einzeln, er riss im Doppellauf seine Zeitgrenze von 600 Sekunden). |

### Stellen zu Weihnachten · *erledigt am 24.12.2026*

Deine Wahl vom 24.12.2026: „Andere Stellen“, in meiner Reihenfolge. Stelle 98 erledigt: Night-Walk im Tor Pestdoktor/Beschwörer 4 → 0, mit Grubenweib und Mezepheles 3 → 0; dabei sieben Lücken in Simulator und Night-Walk behoben und eine selbst eingebaute (die Rückkehr eines Sitzes, der später wieder starb) gleich wieder. Stelle 48 geschlossen, weil nicht mehr nachstellbar (40 und 50 am selben Tag wieder geöffnet). Die Spalte „Bereich“ steht bei allen erledigten Zeilen auf „erledigt“. Bericht `claude/stellen-weihnachten.md`. *Deine Antworten vom 24.12.2026:* A und D passen. B korrigiert: Wer durch das Liebchen betrunken ist, bleibt es, auch wenn sie zurückgeholt wird. C korrigiert: Das Grubenweib des Erzählers darf einen Sitz verwandeln, den ein Grubenweib in derselben Nacht schon verwandelt hat; der Solver nimmt beide Wechsel an. Beim neuen Tor Liebchen/Shabaloth/Professor dazu behoben: ein zurückgeholter Philosoph macht den echten Halter seiner alten Wahl nicht mehr betrunken (Solver, Seed 936), der Lleech mit totem Wirt (653), das Mondkind neben dem Liebchen (1157).

### Stellen 125, 40, 50 und 124 · *erledigt am 24.12.2026*

Alle vier gebaut, dazu fünf neue Tore, die gezielt nach Schläger, Liebchen, Einsiedler, Kannibale und Xaan fragen (15 abweichende Nächte, alle behoben). Night-Walk 0 in 18 Toren und in allen 21 Skripten. Drei Regelfragen habe ich selbst entschieden. Bericht `claude/stelle-125.md`. Neu: Stelle 126.

### Stellen-Paket Weihnachten 2 · *erledigt am 24.12.2026*

Dein Auftrag vom 24.12.2026: arbeiten, bis nur noch der Test am eigenen Tisch bleibt. 15 Stellen erledigt (2, 5, 6, 11, 19, 21, 22, 24, 29, 31, 36, 43, 80, 86, 126), 20 als bewusste Grenze geschlossen, jede mit Grund in der Tabelle. Offen sind nur noch 8 und 10, beide brauchen echte Partien. Night-Walk 0 in 24 Toren und allen 21 Skripten. Dämon bei drei Lebenden vorn: Trouble Brewing 74 % (99 Bretter), Sects & Violets 55 % (42), Bad Moon Rising 48 % (23; im größeren Lauf vom 13.12.2026 51,6 %). Bericht `claude/stellen-paket-weihnachten-2.md`. *Deine Antworten vom 24.12.2026:* A bis F und Stelle 16 passen; Stelle 86 korrigiert und gebaut, dabei neun ältere Fehler aus neuen Toren mit Ingenieur, Zombuul und Scharlachroter Frau behoben (drei davon im Solver).

### Als Nächstes

**0 · Stand 25.12.2026: der Test am eigenen Tisch.** Drei bis fünf echte Partien auswerten (Stelle 10), dabei die Idee aus Stelle 8 prüfen. Alles Weitere in diesem Abschnitt ist Verlauf.

**1 · Deine Reihenfolge vom 15.10.2026:** erst Stelle 60 (erledigt am 19.10.2026), dann die großen Charaktere einzeln (Lord of Typhon und Kazali erledigt am 20.10.2026, Al-Hadikhia, Lil' Monsta und Beschwörer am 21.10.2026, Korrekturen zum Beschwörer am 22.10.2026; Hutmacher Stufe 1 und Stufe 3 (die Nacht in ihrer Reihenfolge, mit Punkt 1b) am 23.10.2026, Stufe 2 (zwei lebendige Dämonen) am 26.10.2026, Ingenieur am 26.10.2026, Laborratte Stufe 1 am 27.10.2026, Stufe 2 am 28.10.2026, Pestdoktor Stufe 1 am 28.10.2026, Stufe 2 am 30.10.2026; davor nach deiner Entscheidung vom 30.10.2026 erst die Stellen-Pakete (Paket 1, 2 und 3 am 30.10.2026, Paket 4 und 5 am 31.10.2026, Stelle 4, 5, 53, 54 und 83 am 01.11.2026, Stelle 100, 101, 103 und 104 am 02.11.2026, Stelle 105 bis 115 am 03.11.2026), dann der Alchemist (Gruppe 1 am 04.11.2026, mit deinen Antworten zu Meuchelmörder, Teufelsadvokat und Philosoph-Alchemist, Bericht `claude/alchemist.md`; Gruppe 2 (Baron, Pate, Xaan) am 04.11.2026, Bericht `claude/alchemist-2.md`; Gruppe 3 (Wesir, Psychopath, Goblin, Bombenleger, Scharlachrote Frau, Böser Zwilling, Mezepheles, Grubenweib) am 05.11.2026, Bericht `claude/alchemist-3.md`; Gruppe 4 (Jinxes: Spion, Witwe, Geist mit dem Raten, Marionette, Strippenzieher, Drehorgelspieler, Laborratte) am 05.11.2026, Bericht `claude/alchemist-4.md`; Gruppe 4b mit deinen Antworten (alle Dämonen wählen den Geratenen, zwei Laborratten-Gaben, Philosoph-Alchemist mit Laborratte) am 05.11.2026, Bericht `claude/alchemist-4b.md`; der Alchemist mit dem Beschwörer (deine Antworten M, N, O) am 06.11.2026, Bericht `claude/alchemist-5.md`, mit den Stellen 118 und 119; Stufe 5b mit deinen Antworten dazu (Uhrmacher immer 0, ein Philosoph-Alchemist macht mit dem Beschwörer einen zweiten Dämon) am 06.11.2026, Bericht `claude/alchemist-5b.md`).

**1 · Die Reihenfolge ab dem 06.11.2026** (du hast sie mir am 06.11.2026 überlassen): erst der **Eremit** (Lesarten am 07.11.2026 beantwortet, `claude/eremit-lesarten.md`; Stufe 1 am 07.11.2026, Bericht `claude/eremit-1.md`; Stufe 2 mit Trunkenbold, Verrückter, den Jinxen und deiner Antwort zum Einsiedler am 08.11.2026, Bericht `claude/eremit-2.md`; Stufe 2b mit deinen Antworten dazu am 12.11.2026, Bericht `claude/eremit-2b.md`; der Eremit ist damit fertig), dann der **Kannibale** (Lesarten am 12.11.2026 beantwortet, `claude/kannibale-lesarten.md`; Stufe 1 am 12.11.2026, Bericht `claude/kannibale-1.md`; Stufe 2 mit Trunkenbold, Verrückter, Philosoph, Eremit und den vier Jinxen am 13.11.2026, Lesarten `claude/kannibale-2-lesarten.md`, Bericht `claude/kannibale-2.md`; Stufe 2b mit dem Alchemisten als Mahlzeit am 13.11.2026, Bericht `claude/kannibale-2b.md`; der Kannibale ist damit fertig), danach zurück zum Hauptziel: den Dämon in Trouble Brewing, Bad Moon Rising und Sects & Violets neu messen und angehen, was ihn am meisten nach unten zieht. Neu gemessen am 13.11.2026; der größte Hebel war das Gewicht der gezogenen Tasche (Lesarten am 13.11.2026 beantwortet, `claude/hauptziel-tasche-lesarten.md`; gebaut am 14.11.2026, Bericht `claude/hauptziel-tasche.md`): Der Dämon steht in Trouble Brewing in 66 % statt 63 % der Partien vorn, in Bad Moon Rising in 268 statt 259 von 450, in Sects & Violets in 108 statt 106 von 150. Offen bleiben die Wahrsagerin und der Empath, die zu selten verdächtigt werden, und deine Frage, ob unmögliche Aufbau-Möglichkeiten (Xaan, Kazali, Lord of Typhon) mitzählen. Am 15.11.2026 beantwortet (`claude/hauptziel-chaos-lesarten.md`): Nur mögliche zählen (D), gebaut am 15.11.2026, Bericht `claude/hauptziel-tasche-2.md`; Bad Moon Rising 269 statt 268 von 450. Seitdem misst dmeas getrennt nach grundlosen Lügen guter Spieler (B). Der größte Rest-Hebel sind diese Lügen: In Trouble Brewing steht der Dämon ohne sie in 73 %, mit ihnen in 56 % der Partien vorn. Versuch C (höchstens ein grundloser Lügner je Welt) am 15.11.2026 gemessen und verworfen (Lesarten `claude/hauptziel-ein-luegner-lesarten.md`, Bericht `claude/hauptziel-ein-luegner.md`): Sein Gewinn kam nur daher, dass der Lügner im Simulator die Zeilen seines wahren Charakters verriet. Seit deiner Antwort E schweigt er (in main), und dann bringt C nichts. Am 16.11.2026 beantwortet (`claude/hauptziel-bluff-lesarten.md`, alle Weg 1): Böse Bluffer erfinden immer Information zu ihrem Charakter, gebildet aus den Behauptungen am Tisch; der Solver bepreist Schweigen nicht; erst nur den Simulator ändern und messen. Gebaut am 16.11.2026 (d0a36ac), Bericht `claude/hauptziel-bluff.md`. Die Messung wird damit ehrlicher und deutlich schwerer: Trouble Brewing 344 statt 405 von 600, Bad Moon Rising 215 statt 270 von 450, Sects & Violets 98 statt 106 von 150; die wahre Welt geht nie durch einen Bluff verloren. **Nächster Hebel:** Der Solver kostet jede Zeile eines Spielers, der in einer Welt böse ist, den Faktor 0,4, und das multipliziert sich. Ein Bluffer mit drei Zeilen wird dadurch fast unverdächtig, auch bei erfundenen Entscheidungen (Exorzist, Segler, Höfling), die über die Welt nichts sagen. Erst die Lesarten dazu vorlegen. Am 17.11.2026 gemessen und beantwortet (`claude/hauptziel-bluff-preis-lesarten.md`, A bis C Weg 1): Ein milderer Preis allein half nicht, weil er die echten Info-Charaktere genauso entlastete. Gebaut am 17.11.2026, Bericht `claude/hauptziel-bluff-preis.md`: Eine erfundene Zeile kostet 0,7, wenn sie zu den Behauptungen am Tisch passt (die „Behauptungswelt“), sonst 0,2; eine erfundene Entscheidung nichts, außer „wurde zu X“ und „war besessen“. Trouble Brewing 375 statt 344 von 600, Bad Moon Rising 238 statt 215 von 450, Sects & Violets 98 von 150 wie vorher. **Nächster Hebel:** In Trouble Brewing wird der Dämon noch in 225 von 600 Partien verfehlt, 149-mal steht er auf Platz 2. Die größte Gruppe: Er spielt einen Info-Charakter vor, und vor ihm steht ein ehrlicher Charakter ohne Information (Heilige, Soldat, Butler, Jungfrau, Einsiedler, Bürgermeister), der nichts meldet und deshalb nichts zahlt. Zu messen: ob eine passende erfundene Zeile näher an 1,0 kosten sollte (eine echte und eine falsche Zeile sind dann gleich wahrscheinlich), und warum die Heilige zu oft verdächtigt wird. Erst messen, dann Lesarten. Am 17.11.2026 dein Ziel geschärft: Der Dämon soll Verdächtiger Nr. 1 sein, zumindest immer bei den letzten drei Lebenden; jeder Schritt wird ab jetzt auch an den Morgen mit genau drei Lebenden gemessen. Gemessen und beantwortet (`claude/hauptziel-final3-lesarten.md`, A bis C Weg 1); der Preis 0,85 oder 1,0 für passende erfundene Zeilen schadete. Gebaut am 17.11.2026, Bericht `claude/hauptziel-final3.md`: Das Simulator-Dorf darf die echte Heilige hinrichten (die Partie endet dann, der Solver akzeptiert das), und der grundlose Lügner erfindet passend wie ein Bluffer. Abstimmungen („wer stimmte für wen“) gemessen und verworfen (147 → 148 von 214). Neue Grundlage, andere Partien: letzte drei Trouble Brewing 147 von 214 (69 %), Bad Moon Rising 72 von 126 (57 %), Sects & Violets 38 von 65 (58 %); alle Partien 356 von 600, 234 von 450, 98 von 150. Partie 175 in Bad Moon Rising am 17.11.2026 beantwortet (`claude/eigene-wahl-lesarten.md`, A Weg 1) und gebaut, Bericht `claude/eigene-wahl.md`: Eine aufgeschriebene Wahl von Gastwirt, Segler oder Akrobatin bindet nur den, der den Charakter in der Welt hat, wie schon beim Schutz des Gastwirts, beim Exorzisten und beim Mondkind. Die Zeile eines Lügners bindet niemanden. Partie 175 behält ihre wahre Welt, der Dämon steht unverändert in 234 von 450 Partien vorn. Die Chaos-Lügen am 18.11.2026 gemessen und beantwortet (`claude/hauptziel-chaos-2-lesarten.md`, A und B Weg 1): Am Solver ist nichts zu holen, jede Suche nach grundlos lügenden Bürgern machte die letzten drei schlechter. Der Simulator ließ aber jede Lüge eines Bürgers grundlos sein, ein Drittel der Partien; gemeint und jetzt gebaut sind 2 % der guten Spieler (Bericht `claude/hauptziel-chaos-2.md`). Neue Grundlage 91c9e69: Trouble Brewing 376 von 600, letzte drei 153 von 214 (71 %); Bad Moon Rising 240 von 450, 77 von 126 (61 %); Sects & Violets 107 von 150, 46 von 65 (71 %). Die letzten drei am 19.11.2026 gemessen und beantwortet (`claude/hauptziel-letzte3-lesarten.md`, A und B Weg 1): Keine Stellschraube des Solvers half; der Simulator-Dämon tötete aber jeden sechsten Nachttod einen eigenen Schergen. Gebaut (A), Bericht `claude/hauptziel-letzte3.md`: Der Simulator-Dämon wählt nachts zu 95 % einen guten Spieler. Neue Grundlage 968d815, andere Partien: Trouble Brewing 365 von 600, letzte drei 129 von 198 (65 %); Bad Moon Rising 206 von 450, 48 von 112 (43 %); Sects & Violets 105 von 150, 42 von 67 (63 %). Damit ist B (Soldat und Wahrsagerin) hinfällig: Beide sind jetzt richtig verdächtigt (Verhältnis 0,94 und 0,98), die Abweichung kam von den getöteten Schergen. Deine Antworten vom 10.12.2026 (als Klick-Fragen): weiter mit Bad Moon Rising und Empath/Detektiv; Stelle 120 vorher beheben (erledigt, Bericht `claude/stelle-120.md`); alle Tests, die an Partien von vor dem 19.11.2026 hingen, mit neu gesuchten Partien statt Schalter (erledigt, gleicher Bericht); Hexe/Schläger und die Testgrenze bleiben. Bad Moon Rising bei den letzten drei am 10.12.2026 gemessen (`claude/hauptziel-bmr3-lesarten.md`): Steht der Dämon nicht vorn, steht meist ein Scherge vor ihm, weil es mehr Welten gibt, in denen der Info-Bluffer der Dämon ist (erfundene Zeilen schließen nichts aus). Detektiv und Koch in Trouble Brewing hängen am selben Hebel. Drei Versuche gemessen und verworfen: Preis einer erfundenen Zeile nach der Zahl möglicher Antworten (A Weg 1, Trouble Brewing letzte drei 129 → 118), „Mehrzahl ausgleichen“ (Mittel oder beste Welt je Sitz, überall schlechter), fester Preis 0,4 (Trouble Brewing 351,5 → 327,5). Seit dem 11.12.2026 zählt die Messung Gleichstände anteilig (Grundlage 968d815: 351,5 / 196,8 / 102,6; letzte drei 124,1 / 46,5 / 41,5). Deine Entscheidung vom 12.12.2026: das Hauptziel ruht, weiter mit anderen Stellen der Roadmap, alle nacheinander in meiner Reihenfolge, Regelfragen entscheide ich selbst und lege sie dir im Bericht zum Prüfen vor: Stelle 93 (erledigt am 12.12.2026, Bericht `claude/stelle-93.md`), die Hinrichtung wegen Besessenheit im Simulator (erledigt am 13.12.2026, Bericht `claude/cerenovus-hinrichtung.md`), Stelle 9 (erledigt am 13.12.2026, Bericht `claude/stelle-9.md`), die strenge Lesart für stille Nächte (erledigt am 13.12.2026, Bericht `claude/stille-streng.md`). Damit sind die vier Punkte abgearbeitet. Am 14.12.2026 zurück zum Hauptziel (deine Wahl „Neu messen, dann BMR“): Stille Nächte sind seitdem in jeder Messung eingetragen (Grundlage a1fcfd5: Trouble Brewing letzte drei 65 %, Bad Moon Rising 46 %, Sects & Violets 57 %). Dein Tischverhalten im Simulator (deine Antworten vom 14.12.2026): Das Dorf hängt einen Schergen etwa 1,5-mal so oft wie einen Guten, der Dämon blufft zu 70 % einen Charakter mit Information, wenn einer seiner Bluffs einen hat. Am 15.12.2026 behalten. Seit dem 16.12.2026 kennt der Solver diese Gewohnheit (gemessen, dann gebaut; Bericht `claude/daemon-info.md`): Ein lügender Dämon mit einem solchen Charakter macht die Welt wahrscheinlicher, jede andere Behauptung unwahrscheinlicher, wie stark folgt aus dem Anteil solcher Charaktere im Skript. Deine Entscheidung vom 16.12.2026: immer an, 70 %, für alle Skripte gleich. **Bei den letzten drei Lebenden steht der Dämon damit im Simulator in allen drei Skripten meistens vorn:** Trouble Brewing 77 %, Sects & Violets 63 %, Bad Moon Rising 55 %. Gegenprobe: Hat der Dämon die Gewohnheit nicht, kostet die Regel in Trouble Brewing bei den letzten drei 10 Punkte (70 % → 60 %); in der echten Stream-Partie (Dämon behauptete die Heilige) liegt an den Morgen 5 und 6 ein anderer vorn. **Nächster Schritt:** an echten Partien deines Tisches prüfen, ob die Gewohnheit stimmt; sonst deine Wahl. Gestrichen ist „dann Ketzer und Politiker für die echten, danach die Nachtreihenfolge aller Charaktere“: Ketzer und Politiker ändern nur, wer gewinnt, das sieht kein Brett, also gibt es nichts zu bauen (Batch 2 und 3). Die Nachtreihenfolge ist seit dem 23.10.2026 erledigt (Punkt 1b).

**1a · Experimentelle Charaktere, einzeln und in Batches von fünf** (deine Entscheidung vom 05.10.2026, offene Stelle 14). Welche fünf in einen Batch kommen, entscheidest du.

Stand des Katalogs: 137 Einträge (nachgezählt am 12.11.2026). Von den 138 Spielercharakteren der App sind 136 im Katalog (dazu der Wächter, ein Fabled), 2 fehlen: 1 Bürger (Vergessliche), 1 Scherge (Zauberer). Beide lassen sich gar nicht modellieren. Mittlere und nur aufzeichenbare gibt es keine mehr. Erledigt: Lord of Typhon und Kazali (20.10.2026), Al-Hadikhia, Lil' Monsta und Beschwörer (21.10.2026), Hutmacher Stufe 1 und 3 (23.10.2026), Stufe 2 und Ingenieur (26.10.2026), Laborratte Stufe 1 (27.10.2026), Stufe 2 und Pestdoktor Stufe 1 (28.10.2026), Pestdoktor Stufe 2 (30.10.2026), Alchemist Gruppe 1 (04.11.2026: im Katalog, Giftmischer, Hexe, Teufelsadvokat, Cerenovus, Meuchelmörder, Angstmacher; die übrigen Schergen „nichts, was die Stadt sieht“), Gruppen 2 bis 4 am 04./05.11.2026, der Alchemist mit dem Beschwörer am 06.11.2026, Stufe 5b am 06.11.2026; der Alchemist ist damit fertig; Eremit Stufe 1 am 07.11.2026, Stufe 2 am 08.11.2026, Stufe 2b am 12.11.2026, der Eremit ist damit fertig; Kannibale Stufe 1 am 12.11.2026). Deine Bemerkung vom 20.10.2026: Der Alchemist kommt erst, wenn alle Schergen gebaut sind. Die Reihenfolge, der du am 20.10.2026 zugestimmt hast, erst wer nichts leiht, dann wer leiht: Al-Hadikhia, Lil' Monsta, Beschwörer, Hutmacher, Ingenieur, Laborratte, Pestdoktor, Alchemist, Eremit, Kannibale. Der Zauberer (ein Scherge) lässt sich nicht modellieren. Sie kommen nur in ein zufälliges gemischtes Skript, wenn ein Lauf sie verlangt (`ONLY_WHEN_ASKED` in `tools/play_games.py`), damit alte Seeds ihre Partie behalten.

Ein Charakter gilt als fertig, wenn er durch das Tor ist: Solver in Python und JavaScript, Simulator, Night-Walk, vierzig gemischte Partien (`messung/tor.py`) ohne Brett, das wegen seiner Zeilen unmöglich wird, und eintragbar auf der Website.

**1b · Die Nachtreihenfolge erneuern** · *erledigt am 23.10.2026* mit Hutmacher Stufe 3 (vorgezogen, A Weg 1): das Nachtblatt des Herausgebers, wie es ist. Nichts mehr von Hand eingetragen außer den bewussten Ausnahmen in `_NOT_AS_IN_THE_SHEET`. *Gegengeprüft am 02.11.2026* mit deinem offiziellen Nachtblatt zum Skript „Alles“ (PDF, Seiten 11–17): Die Reihenfolge ist für jeden gemeinsamen Charakter identisch, und du hast sie samt den 8 Ausnahmen bestätigt. Abgelegt im Projekt als `claude/nachtreihenfolge.md`.

**2 · Zwei kleine Stellen in Sects & Violets,** die nebenher gehen:
- Wer früh in der Nacht handelt und in derselben Nacht vom Grubenweib verwandelt wird (offene Stelle 36): gebaut mit Hutmacher Stufe 3; offen bleiben die Stellen 80 und 81.
- ~~Der Simulator spielt die **Hinrichtung wegen Besessenheit** (Cerenovus) nicht.~~ · *erledigt am 13.12.2026* (Bericht `claude/cerenovus-hinrichtung.md`): Ein guter Spieler, der die Besessenheit offen bricht, wird in der Hälfte der Fälle dafür hingerichtet, wenn sie echt war; das ist die Hinrichtung des Tages. 24 von 400 Partien Sects & Violets, wahre Welt immer gehalten. Dazu im Solver: Eine solche Hinrichtung hat keinen Nominierenden (Leviathan-Jinxe). *Umgebaut am 14.12.2026 nach deiner Prüfung:* Der Besessene spielt zu 70 % mit (behauptet den Charakter), sonst bricht er, auch ohne Satz; Hinrichtung zu 80 %, auch Heilige und guter Zwilling, Überleben als Status B. Im Solver: Ein am letzten Tag hingerichteter guter Zwilling darf die Partie beendet haben. *Deine Prüfung vom 16.12.2026 (H, I, J):* Wer am letzten Tag mitspielt, erfindet zu dem behaupteten Charakter Angaben wie ein Bluffer; was er vorher erfahren hat, bleibt auf dem Tisch. Sects & Violets unverändert (100,2 von 150, letzte drei 42,5 von 67). *Deine Prüfung vom 17.12.2026 (K, L):* Auch ein besessenes Feenkind erfindet Angaben zu seinem Bürger, bis es die Fähigkeit selbst hat; 180 Partien mit besessenem Feenkind, wahre Welt immer gehalten.

**3 · Strenge Lesart für stille Nächte** · *erledigt am 13.12.2026* (Lesarten `claude/stille-streng-lesarten.md`, Bericht `claude/stille-streng.md`): Erst der große Lauf nach deiner Entscheidung vom 04.10.2026. Jeder Kill, den ein Shabaloth nicht macht, braucht einen eigenen Grund, und das Opfer der Pukka rettet sich nicht mit der eigenen Fähigkeit. Dazu zwei Regeln, ohne die sie wahre Welten verlor: ein Schläger als zweites Ziel des Shabaloth stoppt dessen zweiten Kill, und eine Großmutter, die zugleich mit ihrem Enkel getötet wird, braucht keine gestörte Trauer. Bad Moon Rising, 450 Partien, stille Nächte eingetragen: Dämon vorn 195,6 → 203,9 (anteilig), letzte drei 50,1 → 51,6; keine wahre Welt zusätzlich verloren (9.000 Partien). Python und JavaScript; 86 Korpus-Bretter mit neuen Zahlen.

**4 · Die Regeln an das Spiel zurückgeben.** Mehrere Funde (Teedame, Höfling, Glücksspieler, Vortox, Rückkehr mitten in der Nacht, Pukka eine Nacht später, Teedame neben dem Schläger, Gift auf einem Überlebenden, Höfling nennt den Schläger) betreffen auch das Regelwerk des Einzelspieler-Spiels. Das gehört in den anderen Chat.

### Offene Stellen

| Nr. | Bereich | Was offen ist |
|---|---|---|
| 1 | erledigt | *Erledigt am 04.10.2026:* Gestörter Dämon als Erklärung für eine ruhige Nacht, jetzt auch bei Zombuul, Pukka und Shabaloth. Mit eingetragenen stillen Nächten gingen 83 von 60.000 Partien verloren, jetzt 0. |
| 2 | erledigt | **„Jede Störung ruht, wenn ihre Quelle gestört ist“** (deine Entscheidung vom 02.10.2026). Abgebildet für Höfling und Philosoph (Tod, und Störung beim Wählen) und für die Pukka, seit dem 03.10. auch mit dem Kill, der dadurch später kommt. Nicht allgemein für eine Quelle, die erst später gestört wird. *Erledigt am 24.12.2026:* Jetzt allgemein: Das Gift des Giftmischers, des No Dashii und der Vigormortis ruht, solange ihr Spieler betrunken oder vergiftet ist, auch wenn das erst später in der Nacht geschieht. Simulator, Night-Walk und Solver (Python und JavaScript). |
| 3 | geschlossen | **Poe und Meuchelmörder bleiben locker:** drei Tote in zwei Nächten hintereinander, und ein Meuchelmörder ohne eingetragene Zeile kann in mehreren Nächten zuschlagen (jeder Schlag kostet 0,25). *Geschlossen am 24.12.2026:* Gemessen auf 43 Brettern aus Bad Moon Rising: „einmal pro Spiel“ streng zu nehmen ändert 8 Bretter um höchstens 0,19 Prozentpunkte und nie, wer vorn steht. Die lockere Regel behält eher eine Welt zu viel. |
| 4 | geschlossen | **Barbier-Tausch ohne gemeldeten Barbier** verliert die wahre Welt, in 40 von 6.000 Partien (4 Nächte, Stand 05.10.2026). Nach deiner Regel gewollt. *Am 01.11.2026 nach deinem Weg 1 teilweise geöffnet: Ein versteckter Barbier bietet den Tausch Dämon ↔ Scherge an. Tor 209 → 103 verlorene Partien, Sects & Violets 13 → 2 von 3.000. Offen und nach Weg 1 gewollt: 51 Partien mit anderem Paar. Die 7 mit behauptetem Barbier gehören zu Stelle 5. Bericht in `claude/stelle-4.md`.* *Geschlossen am 24.12.2026:* Deine Entscheidung (Weg 1): Ein versteckter Barbier bietet nur Dämon ↔ Scherge an. |
| 5 | erledigt | **Sitze, deren Rolle gewechselt hat,** werden nicht von ihrer ursprünglichen Rolle aus gesucht (halber Barbier-Tausch). 2 von 6.000 Partien. *Am 01.11.2026 dazu: 7 Partien im Tor mit behauptetem Barbier, z. B. Seed 77 der Zeile Jäger/Unschuld/Barbier/Philosoph/Kammerzofe: Aus „wurde Schlangenbeschwörer, war Schwätzer“ liest der Solver den neuen Charakter schon für den früheren Wechsel durch den Jäger.* *Am 01.11.2026 (Stelle 5): 5 der 7 erledigt (77, 447, 2442, 2799, 1931), 2507 ist nach einem Simulator-Fehler ein versteckter Barbier mit anderem Paar, 2955 wird Stelle 107. Bericht in `claude/stelle-5.md`.* *Erledigt am 24.12.2026:* Seit dem 01.11.2026 gebaut; in den Toren vom 24.12.2026 kommt keine verlorene Partie dieser Klasse vor. |
| 6 | erledigt | **Mathematiker unter einem Vortox:** Seine Zahl wird als Bereich geprüft, deshalb bleibt hier die alte, lockere Regel. *Erledigt am 24.12.2026:* Seit dem 20.10.2026 überholt (Stelle 63): Nur wenn genau eine Zahl möglich ist, gilt sie unter dem Vortox als wahr. Mehr lässt sich aus einem Bereich nicht sagen. |
| 7 | geschlossen | **Barbier-Bretter brauchen im Browser etwa 20 Sekunden.** Die Seite friert dabei nicht mehr ein. *Geschlossen am 24.12.2026:* Grenze der Rechenzeit. Die Seite friert nicht ein und schätzt, wo genau zählen zu lange dauert. |
| 8 | Echte Partien | **Ein Info-Claim, den alle kennen und der nie nachts stirbt,** deutet auf Trunkenbold, Marionette oder böse. Idee aus der ersten echten Partie, nicht gebaut. |
| 9 | erledigt | **Claims haben keinen Zeitpunkt.** Die Seite kennt einen Claim pro Sitz, der Rückblick sieht ihn schon am ersten Morgen. *Erledigt am 13.12.2026* (Bericht `claude/stelle-9.md`): Knopf „changed claim today“ unter dem Claim führt einen Verlauf je Sitz; der Rückblick nimmt je Morgen den Claim, der an dem Tag galt (ab Morgen *d*), und Angaben eines Charakters erst ab dem Claim dieses Charakters. Solve bleibt beim aktuellen Claim. Die echte Partie vom 01.10.2026 ist am 14.12.2026 nach deiner Antwort geschätzt nachgetragen (Ekken, Emily). |
| 10 | Echte Partien | **Mehr Partien.** Eine ausgewertete Partie ist ein Anfang, belastbar wird es mit drei bis fünf weiteren. |
| 11 | erledigt | **Die alte lokale Python-App lehnt einen Tod in Nacht 1 ab,** die Seite nicht. Ein Bastler kann in Nacht 1 sterben. Der Night-Walk kennt den Fall auch nicht. *Erledigt am 24.12.2026:* Die lokale App nimmt einen Tod in Nacht 1 an, wenn der Bastler auf dem Skript steht. Ein betrunkener oder vergifteter Bastler stirbt nicht durch seine Fähigkeit. |
| 12 | geschlossen | **Exakte Zählung früher Bretter auf der Website.** Der Barbier-Multiplikator und der Aufbau der Zeitleisten sind die Hauptkosten. *Geschlossen am 24.12.2026:* Grenze der Rechenzeit, siehe Stelle 7. |
| 13 | erledigt | **NEXT.md** in eine kurze Roadmap und ein Archiv aufteilen. *Am 22.12.2026 so entschieden (bitte prüfen): ROADMAP.md ist die kurze Roadmap, NEXT.md bleibt das Archiv. Nichts mehr zu bauen.* |
| 14 | geschlossen | **Experimentelle Charaktere,** einzeln und in Batches von fünf (deine Entscheidung vom 05.10.2026). Batch 1 ist am 05.10.2026 erledigt, Batch 2 am 07.10.2026, Batch 3 am 08.10.2026, Batch 4 bis 6 am 10.10.2026, Batch 7 und 8 am 11.10.2026. 2 offizielle Charaktere fehlen noch im Katalog (Stand 12.11.2026: Vergessliche, Zauberer; beide lassen sich nicht modellieren). *Geschlossen am 24.12.2026:* 136 von 138 Spielercharakteren sind im Katalog. Vergessliche und Zauberer haben keine feste Regel, die man rechnen könnte. |
| 15 | erledigt | *Erledigt am 03.10.2026:* Höfling nach einer Wiederbelebung. Deine Regel: Die Fähigkeit endet mit dem Tod, der Wiederbelebte ist eine neue Instanz. |
| 16 | geschlossen | **Kammerzofe und wer in derselben Nacht stirbt.** Simulator und Solver zählen einen Sitz als geweckt, auch wenn er vor seinem Platz in der Nacht getötet wurde (Professor an Platz 43, Dämon an 27). Beide machen es gleich, deshalb sieht es kein Messlauf. *Am 22.12.2026 geprüft, keine Änderung (bitte prüfen):* Die Kammerzofe wacht als Letzte auf (Platz 940) und wählt nur Lebende. Wer vorher in der Nacht getötet wurde, kann an einem echten Tisch nicht gewählt werden. Nur der Simulator lässt es zu, und das schadet nicht. *Geschlossen am 24.12.2026:* Kein Fehler am echten Tisch: Die Kammerzofe wählt nur Lebende. *Von dir bestätigt am 24.12.2026.* |
| 17 | erledigt | *Erledigt am 03.10.2026:* Meuchelmörder, der seine Fähigkeit unsichtbar verbraucht. Gemessen und behoben. |
| 18 | geschlossen | **Der Plan der Störungen geht Nacht für Nacht vor** und nimmt bei Gleichstand die erste Lösung. Über mehrere Nächte gesehen kann eine andere besser sein. Das kostet Gewicht, keine Welten. *Geschlossen am 24.12.2026:* Kostet Gewicht, keine Welten. |
| 19 | erledigt | **Der Mönch schützt in manchen Nächten zwei Spieler:** ein alter Münzwurf neben der eingetragenen Wahl. Ihn zu entfernen würde alle Trouble-Brewing-Partien neu austeilen, die Tests beim Namen nennen. Der Solver ist davon nicht betroffen. *Erledigt am 24.12.2026:* Der alte Münzwurf wird noch geworfen (damit keine Partie neu ausgeteilt wird), schützt aber niemanden mehr. |
| 20 | geschlossen | **Der Solver rechnet in ganzen Nächten.** Das Pukka-Gift auf einem Überlebenden gilt bei ihm für die ganze Nacht und den Tag danach, am Tisch nur bis zum Zug der Pukka. Das hält zu viele Welten, verliert aber keine. *Geschlossen am 24.12.2026:* Behält zu viele Welten, verliert keine. |
| 21 | erledigt | **Ein Seitenwechsel des Schlägers gilt für die ganze Nacht,** nicht erst ab dem Platz, an dem er gewählt wurde. Simulator und Night-Walk machen es gleich. *Erledigt am 24.12.2026:* Seit Stelle 125 antwortet der Schläger jeder Wahl an ihrem Platz in der Nacht; Night-Walk 0 im Tor Schläger/Giftmischer/Mönch/Hexe/Segler. |
| 22 | erledigt | **Grenze 400 für die Erzählungen der Nächte** bleibt eine Grenze (von dir bestätigt am 04.10.2026). Seit demselben Tag fallen Erzählungen, die das Brett ausschließt, vor dem Schnitt weg. In 60.000 Partien ging keine wahre Welt verloren, ausgeschlossen ist es bei sieben und mehr Nächten nicht. Sauber wäre, die Nächte einzeln statt als Produkt zu führen. **Erster gemessener Fall am 07.10.2026:** 1 von 3.000 Partien über 6 Nächte auf dem Skript „Second five, like Bad Moon Rising“ (Seed 2118). Mit einer Grenze von 2.000 hält der Solver sie. Seit dem Höfling vom 08.10.2026 ist es dort Seed 1073, weiter 1 von 3.000. *Erledigt am 24.12.2026:* 31.500 Partien über 6 Nächte auf 21 Skripten: Keine wahre Welt ging an der Grenze verloren. Die eine gefundene (Seed 622) hatte eine andere Ursache und ist behoben. |
| 23 | geschlossen | **Der Dämon-Typ wird aus stillen Nächten kaum erkannt.** Nach drei stillen Nächten ist es in 65 % ein Zombuul, der Solver sagt 38 %. Gemessen am 04.10.2026: Das zu ändern findet den Dämon nicht öfter. *Geschlossen am 24.12.2026:* Gemessen am 04.10.2026: Eine Änderung findet den Dämon nicht öfter. |
| 24 | erledigt | **Nicht gemessen:** wie früh der Solver den Dämon findet (nur der Stand nach vier Nächten), und ob ein Dämon am Morgen vor seiner Hinrichtung vorn stand. Der Solver weiß nicht, dass eine Partie zu Ende ist. *Erledigt am 24.12.2026:* Gemessen, siehe Abschnitt „Stellen-Paket Weihnachten 2“. |
| 25 | geschlossen | **Kleine Tische:** Bei 7 und 8 Spielern sind nach vier Nächten fast alle Partien entschieden. Die frühere Auffälligkeit „9 Spieler“ bei Sects & Violets war ein Artefakt davon. *Geschlossen am 24.12.2026:* Beobachtung, kein Fehler. |
| 26 | erledigt | *Erledigt am 04.10.2026:* Die Partie endet, wenn Böse gewonnen hat (zwei Lebende, Tag ohne Hinrichtung unter einem Vortox). |
| 27 | erledigt | *Erledigt am 04.10.2026:* Stille Nächte und Tage ohne Hinrichtung sind in jedem Messlauf und Test mit gespielten Partien eingetragen. |
| 31 | erledigt | **Die Dämon-Messung zeigt keinen Verlauf.** Sie wertet einen Morgen je Partie aus. Wie sich der Rang des Dämons von Morgen zu Morgen entwickelt, ist nicht gemessen. *Erledigt am 24.12.2026:* Gemessen, siehe Abschnitt „Stellen-Paket Weihnachten 2“. |
| 32 | erledigt | *Erledigt am 04.10.2026:* Schalter „the game is over“ unter Information. Ohne den Haken nimmt der Solver an, dass die Partie läuft. |
| 33 | geschlossen | **Bekannte Grenze:** Der Zombuul, der als tot gilt, steht bei drei oder mehr Lebenden auf dem Brett in 0 von 22 Partien vorn. Keine Regel fehlt. Stille Nächte zu bepreisen kostet mehr, als es findet (gemessen am 05.10.2026). Als Hilfe zeigt die Website seit dem 05.10.2026 den Kasten „Night pattern“. *Geschlossen am 24.12.2026:* Gemessen am 05.10.2026: keine Regel fehlt; stille Nächte zu bepreisen kostet mehr, als es findet. |
| 34 | geschlossen | *Entschieden am 05.10.2026, bleibt so:* Das Dorf stimmt nicht ab wie ein Tisch (die meisten Stimmen reichen, auch eine einzige). Es richtet an 97 bis 99 % der Tage hin, und das passt zu deinem Tisch. *Geschlossen am 24.12.2026:* Deine Entscheidung vom 05.10.2026. |
| 28 | geschlossen | **Das Dorf gewinnt im Simulator nie.** Es richtet den Dämon nur hin, wenn die Partie danach weitergeht (Scharlachrote Frau, Zombuul, Strippenzieher, Teufelsadvokat). Das ist Absicht, heißt aber: Alle gespielten Partien sind solche, in denen der Dämon überlebt. *Geschlossen am 24.12.2026:* Absicht: Gemessen werden Partien, die noch laufen. |
| 29 | erledigt | **`sv-played-1063` heißt „zwei Tausche hintereinander“ und enthält nur noch einen.** Der Seed ergab schon vor dem 04.10.2026 eine andere Partie als bei seiner Auswahl. Seed 183 hätte zwei. *Erledigt am 24.12.2026:* Neues Brett `sv-played-two-swaps-8307` mit zwei Tauschen hintereinander. |
| 30 | erledigt | *Erledigt am 05.10.2026:* Die 60 abweichenden Nächte in Sects & Violets waren zwei Lücken des Night-Walk, beide repariert. Jetzt 0 von 16.641. |
| 35 | erledigt | *Erledigt am 05.10.2026:* Die Reihenfolge der Nacht liest den aktuellen Charakter, nicht den ausgeteilten. |
| 36 | erledigt | **Wer früh in der Nacht handelt und in derselben Nacht verwandelt wird:** Ein Schlangenbeschwörer wählt an Platz 11, das Grubenweib macht ihn an Platz 16 zu etwas anderem. Der Solver rechnet in ganzen Nächten und verwirft die Wahl. 1 von 6.000 Partien (Seed 1078, 4 Nächte). Gefunden am 05.10.2026, nicht gebaut. Am 08.10.2026 dieselbe Klasse in einer gemischten Partie: Ein Glücksspieler wählt den Schläger und wird betrunken, später in derselben Nacht springt ein Fang Gu in den Schläger. Der Solver sieht ab dem Sprung keinen Schläger mehr und hält den Glücksspieler für nüchtern, der Mathematiker zählt ihn aber (Tor, Seed 55). Am Tor von Batch 8 dieselbe Klasse dreimal: ein Schlangenbeschwörer tauscht, und der Barbier-Tausch folgt in derselben Nacht (Seed 1450, wahre Welt verloren); und im Night-Walk ein Mönch, der schützt und in derselben Nacht vom Grubenweib verwandelt wird (Seeds 1499 und 2295): Der Night-Walk hält den Schutz, der Simulator nicht. Am Tor von Lil' Monsta (21.10.2026) zweimal mit der Kammerzofe: Sie zählt im Simulator nach dem Charakter am Ende der Nacht und lässt einen Segler weg, den das Grubenweib danach zum Philosophen machte (Seed 73, 6 Nächte), und einen Schlangenbeschwörer, der mit einem guten Babysitter tauschte (Seed 2934). **Gebaut am 23.10.2026 mit Hutmacher Stufe 3** (die Nacht in ihrer Reihenfolge, E Weg 1): Jede Wahl und jede Auskunft gehört zum Stand an ihrem Platz; im Tor ist keine verlorene Partie dieser Klasse übrig, Sects & Violets Seed 1457 gerettet. Offen: Stellen 80 und 81. *Erledigt am 24.12.2026:* Gebaut am 23.10.2026; die beiden offenen Reste (Stellen 80 und 81) sind auch erledigt. |
| 37 | erledigt | *Erledigt am 07.10.2026:* Der Solver verlor in 3,2 % der gemischten Partien die wahre Welt (96 von 3.000), jetzt in 0,4 % (11 von 3.000). Der Rest steht in den Stellen 4, 6, 36, 41 und 42. |
| 38 | erledigt | *Erledigt am 07.10.2026:* Vortox und Registrieren. Deine Entscheidung: Die Wirklichkeit zählt, auch bei der Adligen. Gebaut für Koch, Empath, Orakel, Schneiderin, Wahrsagerin, Jongleur, Großmutter und Adlige. |
| 39 | erledigt | **Die Nachtreihenfolge im Repo ist veraltet** (130 von 181 Charakteren). Für Gutsverwalter, Ritter und Shugenja sind die Plätze von Hand eingetragen. *Am 22.12.2026 als überholt geschlossen: Seit dem 23.10.2026 kommt die Reihenfolge aus dem Nachtblatt des Herausgebers (`data/nightsheet.json`).* |
| 40 | erledigt | **Der Schläger antwortet nicht auf verdeckte Wahlen.** Giftmischer, Mönch, Hexe, Grubenweib und Schlangenbeschwörer wählen im Simulator, ohne dass der Schläger reagiert. Der Night-Walk macht es richtig, deshalb weichen 9 von 8.316 Nächten ab. Kommt nur auf gemischten Skripten vor. Sauber wäre, diese Wahlen in die Reihenfolge der Nacht einzuordnen. Das teilt alle Partien mit einem Giftmischer neu aus. *Am 24.12.2026 zu früh geschlossen und wieder geöffnet:* Im Tor Dorftrottel/Lleech/Prediger wählt der Giftmischer den Schläger, und im Simulator reagiert der nicht (Seed 772, Nacht 2: die Akrobatin stirbt deshalb zu Unrecht). Der Night-Walk hat recht. *Erledigt am 24.12.2026:* Der Schläger antwortet dem Giftmischer (und einem Alchemisten mit dessen Fähigkeit); der wird betrunken und vergiftet niemanden. Neues Tor Schläger/Giftmischer/Mönch/Hexe/Segler: Night-Walk 0. Bericht `claude/stelle-125.md`. |
| 41 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 2):* Schon durch deine Lesart J (Weg 3, 20.10.2026) gelöst; die Tor-Zeile „Fang Gu, Gastwirt, Mutant“ verliert keine Partie mehr daran. Bericht in `claude/stellen-paket-2.md`. |
| 42 | erledigt | *Erledigt am 31.10.2026 (Stellen-Paket 4):* Stimmt eine eigene Zeile nur durch Registrieren, wirkt der Registrierende **oder** die Quelle war gestört. Bericht in `claude/stellen-paket-4.md`. |
| 43 | erledigt | **Ein Philosoph nimmt einen Charakter, der echte Halter nennt seine Rolle nicht.** Dann rechnet der Solver die Auskunft des echten Halters dem Philosophen zu. 1 von 3.000 Partien in Sects & Violets (Seed 1698). Am 08.10.2026 dasselbe mit einem Trunkenbold, der glaubt, Träumer zu sein, und etwas anderes angibt: Seine Auskunft als Träumer wird dem Philosophen zugerechnet, der den Träumer genommen hat (Tor, Seed 2461). Am Tor von Batch 8 eine dritte Form: Ein Dorftrottel gibt einen anderen Charakter an und nennt trotzdem seine Auskunft. Bei zwei weiteren Dorftrottel-Claims rechnet der Solver sie dem ersten Dorftrottel zu, und zwei falsche Auskünfte brauchen dann zwei Störungen (gemischt, Seed 91). *Die Form mit dem Trunkenbold ist am 13.10.2026 behoben:* Hält niemand den Charakter, gehört die Zeile dem, der sie sagt und sich für ihn hält. *Erledigt am 24.12.2026:* Gelöst am 30.10.2026: Eine Zeile gehört zuerst dem, der sie sagt. |
| 44 | erledigt | **Akrobatin neben getauschten oder betrunkenen Sitzen:** Simulator und Night-Walk sind sich in etwa 12 von 8.316 Nächten nicht einig, ob das Ziel der Akrobatin gestört ist. Der Simulator vergiftet einen getauschten Dämon erst ab der nächsten Nacht, der Night-Walk sofort. *Am 22.12.2026 im Night-Walk-Durchlauf aller 21 Skripte (je 3.000 Partien, 4 und 6 Nächte) und im gemischten Tor nicht mehr gesehen.* |
| 45 | erledigt | **Ein Höfling nennt den Schläger.** Deine Entscheidung vom 08.10.2026: Weg 1, wie im Wiki. Das zählt als Wahl des Schlägers. Gebaut in Solver, Simulator und Night-Walk. Die Abweichung für das Einzelspieler-Spiel steht in `claude/handover-hoefling-schlaeger.md`. |
| 46 | erledigt | **Ein Segler wählt den Schläger zuerst, und der Gastwirt macht den Schläger in derselben Nacht betrunken.** Der Night-Walk bekommt den Schläger als von Anfang an betrunken gesagt und lässt ihn nicht antworten. 1 von 8.219 Nächten. *Behoben am 22.12.2026 (Stelle 121): Einen Schläger, den Segler oder Gastwirt in dieser Nacht betrunken machen, setzt der Night-Walk selbst an deren Platz, er ist nicht mehr von Anfang an betrunken (Seed 2084 des sechsten Skripts auf Bad Moon Rising).* |
| 47 | erledigt | **Gift der Pukka aus der Vornacht, und die Pukka wird in dieser Nacht vom Schläger betrunken.** Ein Glücksspieler, den die Pukka in der Nacht davor gewählt hat, ist an seinem frühen Platz noch vergiftet und überlebt einen falschen Tipp. Der Night-Walk weiß das nicht und lässt ihn sterben. 1 von 8.617 Nächten auf dem eigenen Skript aus Batch 3 (Seed 1571), nicht wegen der fünf. Auf dem Skript aus Batch 4 dasselbe einmal in 7.827 Nächten (Seed 2824). Auf dem zweiten Skript aus Batch 7 dreimal in 7.975 Nächten, dort trifft das Gift aus der Vornacht einen Gastwirt, einen Segler und einen Werwolf (Seeds 971, 1702, 1857). *Am 22.12.2026 im Night-Walk-Durchlauf aller 21 Skripte (je 3.000 Partien, 4 und 6 Nächte) und im gemischten Tor nicht mehr gesehen.* |
| 48 | erledigt | **Drei kleine Klassen aus dem Tor von Batch 4, nicht wegen der vier.** (a) Ein Philosoph nimmt die Fähigkeit des Schlangenbeschwörers: 2 von 3.000 gemischten Partien (Seeds 535, 1393), noch nicht untersucht. (b) Ein vergifteter Höfling nennt einen Charakter, und der Mathematiker zählt dessen Trunkenheit vermutlich trotzdem mit: 1 Partie (Seed 1408). (c) Ein Farmer gibt seinen Charakter weiter, danach erschafft das Grubenweib einen Charakter, und der Solver hält die Erschaffung für unmöglich: 1 Partie (Seed 2009). (b) und (c) sind noch nicht im Einzelnen untersucht. Drei weitere aus dem Tor von Batch 5, nicht wegen der fünf: (d) ein Philosoph mit der Fähigkeit des Professors, der selbst hingerichtet und zurückgeholt wurde (Seed 2099, mit den fünf); (e) ein Mondkind, dessen Ziel in derselben Nacht durch einen Tausch mit dem Shabaloth zum Dämon wurde (Seed 2027); (f) ein Farmer gibt an einen Sitz weiter, der in derselben Nacht getauscht wurde (Seed 2264). Je 1 von 3.000 gemischten Partien, noch nicht untersucht. Am Tor von Batch 6 kam (e) dreimal vor, mit einem Schlangenbeschwörer, der mit dem Dämon tauscht, während das Mondkind auf ihn zeigt (Seeds 1312, 1638 und bei 6 Nächten 1769). Am Tor von Batch 8 kam (e) zweimal vor (Seeds 256 und 481, ohne Pflicht): Das Mondkind zeigt am Tag auf einen guten Spieler, der in der Nacht durch Tausch oder Sprung zum Dämon wird. Im Simulator stirbt er, weil er beim Zeigen gut war, und die Partie läuft ohne Dämon weiter. Der Solver und der Night-Walk lesen die Fraktion in der Nacht. Zu entscheiden wäre, welcher Moment zählt. *Am 30.10.2026 (Stellen-Paket 3) erledigt: (a) zwei Tausche in einer Nacht, Tausch am Platz des Schlangenbeschwörers; (e) nach deiner Antwort Weg 1 (Fraktion beim Zeigen zählt).* Offen: (b), (c), (d), (f). Bericht in `claude/stellen-paket-3.md`. *Am 31.10.2026 (Paket 5) geprüft: In den Tor-Zeilen Mathematiker/Höfling, Grubenweib/Farmer und Al-Hadikhia/Professor sind alle übrigen verlorenen Partien Barbier-Fälle (Stelle 4). (b), (c), (d), (f) lassen sich nicht mehr nachstellen.* *Am 24.12.2026 geschlossen:* (b), (c), (d), (f) lassen sich seit dem 31.10.2026 nicht mehr nachstellen; in den Toren vom 24.12.2026 kommt keine der Klassen vor. |
| 49 | erledigt | **Ein Tausch mitten in der Nacht verschiebt Gift, und der Night-Walk merkt es erst am Platz des Liebchens.** Ein Philosoph mit der Fähigkeit des Schlangenbeschwörers tauscht an Platz 11 mit dem No Dashii, dessen Gift wandert mit. Der Night-Walk ändert die Störungen aus solchen Gründen erst an Platz 41, die Prinzessin galt beim Dämon an Platz 30 also noch als vergiftet. 1 von 8.246 Nächten im Tor von Batch 5 (Seed 879). Am Tor von Batch 7 dieselbe Klasse dreimal: ein Schlangenbeschwörer verschiebt das Gift des No Dashii (Seed 1801), ein Liebchen stirbt durch den Shabaloth und seine Trunkenheit trifft die Großmutter, die im selben Moment trauert (Seed 2031), und ein Mondkind tötet das Liebchen, dessen Trunkenheit es selbst trifft (Seed 1112, 6 Nächte). Zwei Fälle davon sind seither eng behoben: ein Tausch mit dem Lleech und ein Trunkenbold, den das Grubenweib verwandelt. *Am 22.12.2026 (Stelle 121): Das Gift des No Dashii wandert jetzt im Night-Walk mit dem Tausch des Schlangenbeschwörers und nach einer Verwandlung durch das Grubenweib, das Liebchen macht im Night-Walk sofort beim Tod betrunken (deine Regel vom 22.12.2026). Am 22.12.2026 im Night-Walk-Durchlauf aller 21 Skripte (je 3.000 Partien, 4 und 6 Nächte) und im gemischten Tor nicht mehr gesehen.* |
| 50 | erledigt | **Der Mönch wählt vor dem Gastwirt.** Im Simulator schützt der Mönch vor allen frühen Wahlen, am Tisch handelt der Gastwirt (Platz 9) vor ihm (Platz 12). Macht der Gastwirt die Witwe betrunken, ruht ihr Gift auf dem Mönch schon, der Simulator lässt den Mönch aber vergiftet wählen. 3 von 8.246 Nächten im Tor von Batch 5 (Seed 2053). Das zu ändern teilt alle Partien mit einem Mönch neu aus, wie Stelle 19. Am Tor von Batch 6 dasselbe mit einer Witwe, die das Grubenweib in derselben Nacht erschafft (Platz 16 und 18): Ihr Gift auf dem Mönch zählt im Simulator schon an Platz 12. Am Tor von Batch 8: Der Simulator lässt den Giftmischer vor dem Segler handeln, der ihn gerade betrunken gemacht hat (Seed 2263), und schreibt die Wahl des Mönchs nicht auf, wenn der Dämon in dieser Nacht nicht handelt (Seed 1424, die Toten stimmen). *Am 22.12.2026 teilweise behoben (Stelle 121): Der Giftmischer, den der Segler vorher betrunken macht, vergiftet niemanden (Seed 7870 im gemischten Tor). Mönch vor Gastwirt ist im Simulator weiter vertauscht, im Durchlauf aller Skripte aber nicht mehr gesehen.* *Am 24.12.2026 zu früh geschlossen und wieder geöffnet:* Im Simulator wählt der Mönch auch vor dem Segler. Im Tor Minnesänger/Harpyie/Professor gilt er deshalb als Erster, der den Schläger wählt, und sein Schutz fällt aus (Seed 1361, Nacht 3). Der Night-Walk hat recht. *Erledigt am 24.12.2026:* Mönch, Hexe und Giftmischer werden vom Schläger erst an ihrem Platz beantwortet, und ein Mönch, der an seinem Platz betrunken ist, schützt niemanden. Bericht `claude/stelle-125.md`. |
| 51 | erledigt | **Der Bastler stirbt nach dem Mondkind.** Am Tisch handelt der Bastler an Platz 49, das Mondkind an Platz 50. Im Simulator ist es umgekehrt: Tötet das Mondkind den Gastwirt, der den Bastler schützt, stirbt der Bastler danach doch. 1 von 8.511 Nächten auf dem zweiten Skript aus Batch 8 (Seed 1361). Der Solver hält die Partie. *Behoben am 22.12.2026 (Stelle 121): Im Simulator geht der Bastler jetzt vor dem Mondkind (Seeds 1361 des achten und 2322 des neunten Skripts).* |
| 52 | geschlossen | **Skripte mit Kopfgeldjäger und Mezepheles rechnen lange.** *Verbessert am 12.10.2026:* Erzählungen, die sich nur in ungefragten Sitzen unterscheiden, werden nicht mehr einzeln erklärt. Auf den eigenen Skripten ist JavaScript bei 9 Spielern und 6 Nächten dreimal so schnell (langsamstes Brett 109 → 30 Sekunden), auf gemischten knapp doppelt so schnell. Offen bleibt: Große gemischte Bretter, auf denen Werwolf (Falsche Pfote), Kopfgeldjäger und Mezepheles zusammenkommen, brauchen im Browser ein bis zwei Minuten (langsamstes 99 Sekunden), weil dort fast jede Erzählung nach fast jedem Sitz fragt. *Geschlossen am 24.12.2026:* Grenze der Rechenzeit auf großen gemischten Brettern. |
| 53 | erledigt | **Die Barbier-Regel sieht eine Übergabe am Tag nicht.** *Erledigt am 01.11.2026* (Abschnitt „Stelle 53“): Ein ausgeteilter Dämon, der bis zur Barbier-Nacht tot ist, lässt den Solver Nacht für Nacht rechnen, wie beim Schlangenbeschwörer (Stelle 60). Nach deinem Weg 1 wird ein Sitz, der noch einen Dämon-Charakter hält, aber nicht der Dämon ist, nie getauscht. |
| 55 | erledigt | **Kultführer als Falsche Pfote des Werwolfs.** *Behoben am 12.10.2026* in Python und JavaScript: Erst die Fraktion aus den Nachbarn, dann die Falsche Pfote wie bei jedem guten Spieler. War 1 von 3.000 gemischten Partien am Tor von Batch 9 (Seed 1238). |
| 56 | erledigt | **Ein Philosoph hat eine genommene Fähigkeit, die handelt, meist nicht.** *Erledigt am 14.10.2026* in zwei Schritten: Schritt 1 am 13.10.2026 (Liebchen, Barbier, Tollpatsch, Mutant), Schritt 2 in sechs Gruppen und I am 13. und 14.10.2026. Bericht `claude/philosoph-schritt-2.md`. |
| 57 | erledigt | **Werwolf, Xaan und Adlige.** *Behoben am 12.10.2026:* Eine Auskunft, die nur mit der Falschen Pfote stimmt, darf auch falsch gewesen sein, weil ihre Quelle gestört war; je Nacht werden beide Wege versucht. War 1 von 3.000 gemischten Partien mit Werwolf (Seed 1177). |
| 54 | geschlossen | **Der böse Bürger des Kopfgeldjägers mit falschem Claim** wird nur an einem Sitz gefunden, der als nicht vertrauenswürdig markiert ist. Sonst nimmt die Suche an, dass er seinen echten Charakter nennt. *Am 01.11.2026 nach deinem Weg 1 so gelassen:* Ihn überall zuzulassen gäbe 14- bis 50-mal so viele Aufstellungen. Die Website sagt jetzt beim Kopfgeldjäger, dass man einen solchen Sitz als nicht vertrauenswürdig markiert (Bericht `claude/stelle-54.md`). Offen bleibt: Der Jinx Leviathan–Mönch ist nicht gebaut, weil die Wahl des Mönchs nirgends steht. *Geschlossen am 24.12.2026:* Deine Entscheidung vom 01.11.2026 (Weg 1). Der Jinx Leviathan–Mönch bleibt ungebaut, weil die Wahl des Mönchs nirgends eingetragen wird. |
| 58 | erledigt | **Der Erbe des Farmers sagt nur „Farmer“.** *Behoben am 14.10.2026* (A bis F, siehe Abschnitt „Stelle 58“). Die Seite nimmt bei einem guten Spieler an, dass er seinen ausgeteilten Charakter nennt. War der alte Charakter des Erben wichtig (gemischte Partie 693 mit 7 Spielern: als Teedame hatte er am Vortag seinen Nachbarn vor der Hinrichtung bewahrt), findet sie keine Welt. Gilt genauso beim echten Farmer. Aufgefallen am 14.10.2026 bei Gruppe 4 des Philosophen, nicht gebaut. |
| 59 | erledigt | **Dämonenjäger und Jungfrau spielt der Simulator nicht.** *Gebaut am 14.10.2026*, siehe Abschnitt „Stelle 59“. |
| 60 | erledigt | **Schlangenbeschwörer nach einer Übernahme, Savant am Tag eines Treffers.** *Behoben am 19.10.2026*, siehe Abschnitt „Stelle 60“. Dabei gefunden und behoben: Der Savant las Kultführer und Schläger mit ihrer ausgeteilten Fraktion. |
| 61 | erledigt | **Der Gastwirt stirbt in der Nacht, seine Trunkenheit bleibt.** *Berichtigt am 20.10.2026*: Am Tag danach ist sein Betrunkener nüchtern, beim Segler genauso. |
| 62 | erledigt | **Kopfgeldjäger und Werwolf zusammen.** *Behoben am 20.10.2026*: Der Spieler des Kopfgeldjägers wird als Falsche Pfote probiert. |
| 63 | erledigt | **Gastwirt und Segler im Tor.** *Erledigt am 21.10.2026*: Mathematiker unter dem Vortox behoben, Lesarten J und K gebaut. Übrig nur Barbier (Stelle 4). |
| 64 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 2):* Der Mathematiker zählte einen vom Höfling Betrunkenen sicher mit, obwohl der Höfling selbst gestört sein kann. Jede Wirkung mit einem Spieler dahinter zählt jetzt nur als möglich. Bericht in `claude/stellen-paket-2.md`. |
| 65 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 2):* Dieselbe Ursache wie Stelle 64 (Höfling vom Xaan vergiftet, Seed 1988). Bericht in `claude/stellen-paket-2.md`. |
| 66 | erledigt | **Xaan mit Segler oder Gastwirt.** Ein Segler oder Gastwirt, den der Xaan in seiner Nacht vergiftet, macht im Simulator trotzdem jemanden betrunken. Betrifft jeden Dämon (Tor der Al-Hadikhia, Seeds 243 und 584). *Geprüft am 22.12.2026: schon mit Stelle 114 (03.11.2026) behoben.* In 1.500 gemischten Partien mit Xaan, Segler und Gastwirt war ihr Gewählter in der Nacht des Xaan in 347 Fällen dran, und keiner wurde durch die Wahl betrunken. |
| 67 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 2, Weg 2):* Die kurze Rückkehr bei „alle drei leben“ zählt nicht; der Schutz der Teedame hält. Bericht in `claude/stellen-paket-2.md`. |
| 68 | erledigt | **Toter Scherge, den die Al-Hadikhia zurückholt** (Xaan, Witwe): Der Simulator lässt seine Wirkung schon ab Beginn der Nacht gelten (Seeds 1245, 446). *Behoben am 23.12.2026* (Bericht `claude/al-hadikhia-tor.md`, von dir am 23.12.2026 bestätigt): Ein zurückgeholter Scherge wirkt erst nach dem Zug der Al-Hadikhia, im Simulator und im Night-Walk. Ein zurückgeholter Xaan vergiftet also nicht den Mönch und den Gastwirt, die die anderen Gewählten schützen (Seed 2526), und eine zurückgeholte Witwe vergiftet die Al-Hadikhia nicht von Beginn der Nacht an (Seed 2162). |
| 69 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 2, Weg 1):* Ein zurückgeholter Philosoph ist eine neue Instanz und hat seine alte Wahl verloren. Ein echter Professor, den die Al-Hadikhia vor seinem Platz zurückholt, darf noch in derselben Nacht zurückholen (Weg 1, war schon so). Bericht in `claude/stellen-paket-2.md`. |
| 70 | erledigt | **Höfling und Charakterwechsel.** *Erledigt am 22.10.2026* nach deiner Antwort: Betrunken wird der Charakter, nicht der Spieler. Wird der Spieler ein anderer Charakter oder der Höfling selbst, ist er nüchtern. Der Solver hatte es schon so, der Simulator jetzt auch. |
| 71 | erledigt | **Gestörter Kultführer.** *Erledigt am 22.10.2026* nach deiner Antwort („dann passiert halt nichts“). Meine Beschreibung vom 21.10. war falsch: Ein Dorftrottel erfuhr die Gesinnung des Kultführers, und der Solver verlangte dafür, dass der Kultführer arbeitet. Jetzt verlangt er nichts mehr, beim Kopfgeldjäger genauso. |
| 72 | erledigt | **Kultführer unter dem Vortox.** *Erledigt am 22.10.2026.* Unter dem Vortox muss eine Auskunft falsch sein; beim Prüfen „war sie wahr?“ nahm der Solver nur die ausgeteilte Gesinnung des Kultführers, obwohl er offen lässt, ob dieser böse geworden ist (Seed 864, Orakel). Jetzt gilt sie nur als wahr, wenn sie bei jeder offenen Gesinnung stimmt (Kultführer, Schläger). Ein Korpusbrett mit Kultführer, Vortox und Orakel hat dadurch 598 statt 582 Welten. |
| 73 | erledigt | **Aufbau mit Beschwörer und Marionette.** *Erledigt am 22.10.2026* nach deiner Antwort A: Der Schergen-Platz der Marionette wird beim Austeilen ein beliebiger guter Charakter. Der Solver zählt dafür zwei Aufbauten mehr (ein Bürger mehr und ein Außenseiter weniger oder umgekehrt, je nachdem, was der Marionetten-Spieler vorher hielt). Die Suche findet die wahre Verteilung jetzt in 219 von 220 Partien mit Beschwörer und Marionette, vorher in 147. |
| 74 | erledigt | ~~**Ein behaupteter Hutmacher stirbt in der Nacht**~~ · *erledigt am 23.10.2026* (Stufe 3): Die Bösen wählen direkt nach dem Tod, am Platz nach jedem möglichen Mörder. |
| 75 | erledigt | ~~**Zwei lebendige Dämonen**~~ · *erledigt am 26.10.2026* (Stufe 2): Ein Scherge wählt beim neuen Wählen bis zu seiner 3. Nacht den Beschwörer; dieser beschwört jeden Lebenden zu jedem freien Dämon. Bericht: `claude/hutmacher-stufe-2.md`. |
| 76 | geschlossen | **Lil' Monsta mitten im Spiel** (U Weg 2, Jinx mit dem Hutmacher): Ist Lil' Monsta auf dem Skript und lebt beim neuen Wählen ein Dämon, zeigt die Seite keine Zahlen. *Geschlossen am 24.12.2026:* Deine Entscheidung (U Weg 2): Die Seite zeigt dann keine Zahlen, statt falsche zu zeigen. |
| 77 | geschlossen | **Ein Hutmacher, den niemand behauptet hat** (T, wie beim Barbier, gewollt): Seine Teeparty sucht der Solver nicht; wählten die Bösen neu, kann die wahre Welt fehlen. Im Tor 7 bis 21 von 3.000 je Zeile. *Geschlossen am 24.12.2026:* Deine Entscheidung (T), wie beim Barbier. |
| 78 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 1):* Der Simulator brachte Lil' Monsta auch neben einem ausgeteilten Beschwörer ins Spiel. Jetzt 9 statt 762 verlorene Partien in der Zeile. Bericht in `claude/stellen-paket-1.md`. |
| 79 | geschlossen | **Rechenzeit** (V Weg 1, deine Entscheidung vom 23.10.2026): mit Grenze und Schätzen. Genaues Zusammenfassen von Charakteren, die auf einem Brett nichts bewirken können (V Weg 2), wäre die genaue Lösung. Mit Stufe 2 (26.10.2026): Bretter mit zwei Dämonen brauchen auf der Seite bis zu 9 Minuten, weil jede Wahl des Beschwörers in eine Geschichte je Spieler und Dämon zerfällt. Deine Antwort vom 26.10.2026 (Weg 2): Beim Schätzen erzählt jede Welt nur eine feste Auswahl von 8 Beschwörungen (`SUMMON_SAMPLE`). *Geschlossen am 24.12.2026:* Deine Entscheidungen vom 23. und 26.10.2026: Grenze und Schätzen. |
| 80 | erledigt | **Gift, das mitten in der Nacht anfängt oder endet.** Der Plan für Gift und Trunkenheit kennt nur ganze Nächte. In einer Nacht mit Teeparty zählt jede Quelle an ihrem Platz und am Ende (großzügig); sonst am Ende. Ein Giftmischer, der den Stern fängt, vergiftet in dieser Nacht niemanden, obwohl er es vorher tat. Gefunden am 23.10.2026 (Stufe 3). *Erledigt am 24.12.2026:* Eine Quelle, deren Spieler ein sterbendes Liebchen in der Nacht betrunken macht, hat bis dahin gearbeitet; ebenso endet der Schutz der Teedame mitten in der Nacht. Night-Walk 0 in allen 21 Skripten. |
| 81 | erledigt | ~~**Regelfrage: Hält der Schutz eines Mönchs, den das Grubenweib später in der Nacht verwandelt?**~~ · *entschieden am 26.10.2026*: Nein. Was ein Charakter früh in der Nacht tat (Schutz, Trunkenheit), endet, wenn er später in derselben Nacht ein anderer wird, für jede Rolle. Simulator und Solver rechneten schon so; der Night-Walk jetzt auch (`Night.lets_go`). |
| 82 | erledigt | **Zwei Fehlerarten, sichtbar geworden mit Stufe 3:** ein Minnesänger, der am Tag einer Scherge-Hinrichtung stirbt (wer zuerst? Seed 841), und eine Schneiderin unter dem Vortox (Seed 2939). Beide Partien waren vorher ungerechnet. *(Minnesänger) erledigt am 30.10.2026 (Stellen-Paket 3): Stirbt er am Tag vor der Hinrichtung, wirkt er nicht.* Offen: Schneiderin unter dem Vortox. Bericht in `claude/stellen-paket-3.md`. *Schneiderin unter dem Vortox erledigt am 31.10.2026 (Stellen-Paket 4): Der Simulator nimmt unter dem Vortox die echte Fraktion, nicht die Registrierung.* Bericht in `claude/stellen-paket-4.md`. |
| 83 | erledigt | **Ein zweiter lebendiger Dämon durch das Grubenweib.** *Erledigt am 01.11.2026* (Abschnitt „Stelle 83“, Bericht `claude/stelle-83.md`): Nach deinen Antworten A Weg 1, B Weg 1, C Weg 2, D Weg 1 rechnet der Solver mit zwei Dämonen, der Simulator erschafft sie mit dem Schalter `SIM_PIT_HAG_DEMONS`. Offen bleibt Seed 729. |
| 84 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 2):* Nicht mehr nachstellbar; der Simulator spielt Seed 2777 anders, und auf allen Beschwörer-Zeilen bleibt die wahre Welt. Bericht in `claude/stellen-paket-2.md`. |
| 85 | erledigt | ~~**Zwei Jinxes zur Scharlachroten Frau bei zwei Dämonen**~~ · *erledigt am 26.10.2026* (Weg 2): Mit Fang Gu oder Al-Hadikhia im Spiel bleibt sie Scharlachrote Frau, wenn danach zwei Dämonen lebten. |
| 86 | erledigt | **Regelfrage: Ein Zombuul, der schon einmal starb, und der Ingenieur wählt einen Dämon.** Lebt der neue Dämon, oder ist er tot, wie das Brett es zeigt? Heute bleibt er Zombuul; „not computed“ hätte jedes Brett mit einer Hinrichtung ohne Zahlen gelassen. Gefunden am 26.10.2026. *Am 22.12.2026 so entschieden (bitte prüfen): bleibt so, der Zombuul bleibt Zombuul.* *Deine Antwort vom 24.12.2026, gebaut am 25.12.2026:* Er wird der gewählte Dämon und ist wirklich tot; kein Dämon lebt, Gut gewinnt. Läuft die Partie weiter, war der Ingenieur betrunken oder vergiftet. Tests in `tests/test_stelle_86.py`. |
| 87 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 1, Weg 1):* Der Sprung des Fang Gu zählt als Tötung durch den Dämon; die Großmutter des Springers stirbt mit, jetzt auch im Simulator und im Night-Walk. Bericht in `claude/stellen-paket-1.md`. |
| 88 | erledigt | ~~**Stufe 2**~~ · *erledigt am 28.10.2026*. Bericht: `claude/laborratte-stufe-2.md`. |
| 89 | geschlossen | **Zwei neue Dämonen, die beide ihre Gabe sichtbar nutzen,** rechnet der Solver nicht: je Geschichte höchstens eine sichtbare Abweichung, sonst bis zu 4.072 Geschichten je Welt (Tor, Seed 444). *Geschlossen am 24.12.2026:* Grenze der Rechenzeit: Zwei sichtbare Abweichungen gäben bis zu 4.072 Geschichten je Welt. |
| 90 | geschlossen | **Mehrere Laborratten** (durch Grubenweib, Teeparty oder Ingenieur) und **Lil' Monsta neben einer Laborratte** („not computed“) sind nicht gerechnet. *Geschlossen am 24.12.2026:* Die Seite sagt „not computed“, statt falsche Zahlen zu zeigen. |
| 91 | erledigt | ~~**Rechenzeit auf schweren Brettern**~~ · *entschieden und gebaut am 27.10.2026* (Weg 2, Auswahl 1): Beim Schätzen erzählt jeder Moment „nichts Sichtbares“, die Gabe einer Zeile und genau eine sichtbare Gabe, je Welt eine andere (`BOFFIN_SAMPLE_SIZE`). Seed 164 auf der Seite im Mittel etwa 300 statt 640 Sekunden (je Lauf 206 bis 414 statt 546 bis 806), ohne Laborratte 104. Die Schätzung findet dabei etwa ein Fünftel weniger Welten. Genau gerechnete Bretter sind unverändert. Bericht: `claude/stelle-91.md`. |
| 92 | erledigt | ~~**Rechenzeit der Philosophen-Gabe (M Weg 2)**~~ · *entschieden am 28.10.2026* (Weg 1): So lassen. Jede Wahl bleibt eine Geschichte, weil Wahlen nur mit Zeile oder nur im Spiel wahre Welten verlieren können. Selten (im Tor eine von 24.000 Partien, Seed 2189: 2,6 Stunden in Python); die Seite schätzt solche Bretter. Die Torzeile mit Beschwörer, Ingenieur und Hutmacher läuft in Stücken (`messung/tor_laborratte_2.sh`). |
| 93 | erledigt | **Ein guter Außenseiter, der einen Bürger behauptet,** macht ein gespieltes Brett für die Seite leer, weil die Seite gute Spieler nicht lügen lässt (Seed 47 der Klammer-Zeile). Gefunden am 28.10.2026. *Behoben am 12.12.2026* (Bericht `claude/stelle-93.md`): Passt ehrlich nichts, fragt die Seite von selbst noch einmal mit erlaubten Lügen guter Spieler und sagt das über den Zahlen, mit den Einträgen, die das ehrliche Brett leer machen (Python und JS). Fünf leere Korpus-Bretter haben dadurch jetzt Welten, zwei zufällige (random-16, random-21) wären so zu groß zum Zählen und sind aus dem Korpus genommen. |
| 94 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 1):* Der Glücksspieler las den Charakter seines Ziels vom Ende der Nacht; jetzt zu seiner eigenen Zeit, nach einem Ingenieur oder Schlangenbeschwörer davor. Bericht in `claude/stellen-paket-1.md`. |
| 95 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 1, Nachtrag mit deinen Antworten A, B, C Weg 1):* Ein Philosoph, der noch nicht gewählt hat, wird jede Nacht geweckt. Wird er erst nach seinem Platz gemacht, entscheidet der Erzähler, ob er ihn in dieser Nacht noch weckt (für die Kammerzofe offen); die gewählte Fähigkeit wirkt an ihrem Platz, falls der noch kommt. Bericht in `claude/stellen-paket-1.md`. |
| 96 | erledigt | *Erledigt am 30.10.2026:* Stufe 2 (Grubenweib, Mezepheles, Beschwörer und Laborratte des Erzählers, die vier Jinx-Spieler, Registrierung eines Schergen mit der Fähigkeit des Spions). Bericht in `claude/pestdoktor-stufe-2.md`. |
| 97 | erledigt | *Erledigt am 30.10.2026 (Stellen-Paket 1):* Die Grenze wächst mit der Zahl der Geschichten des Jägers in der Welt (Seed 2327: 1.208 statt 256). Bericht in `claude/stellen-paket-1.md`. |
| 98 | erledigt | **Night-Walk in der Nacht, in der der Beschwörer des Erzählers einen zweiten Dämon macht:** Die beliebigen Tode dieser Nacht kennt der Night-Walk nicht (4 Nächte in 3.000 Partien). Der Solver rechnet sie. | *Erledigt am 24.12.2026* (Bericht `claude/stellen-weihnachten.md`): Night-Walk im Tor Pestdoktor/Beschwörer 4 → 0 Abweichungen, im Tor Pestdoktor/Grubenweib/Mezepheles/Beschwörer 3 → 0. Die Toten der Beschwörungsnacht neben einer Pukka sind die des Erzählers; der Mezepheles des Erzählers ist eine eigene Zeile für den Walk; ein Lleech des Erzählers tötet nicht mehr für den ersten Dämon mit; der Solver nimmt an, dass das Grubenweib des Erzählers einen Sitz verwandelt, den ein Grubenweib in derselben Nacht schon verwandelt hat (verlorene wahre Welten 10 → 8, alle mit Lügnern „ohne Grund“). |
| 99 | erledigt | **Rest in den neuen Zeilen des Stellen-Tors** (`messung/tor_stellen_1.sh`): 9 verlorene Partien in der Zeile mit Leviathan, Lil' Monsta und Beschwörer, 18 in der Zeile mit Jäger, Unschuld, Barbier, Philosoph und Kammerzofe (dort vermutlich Stelle 4). Nicht einzeln angesehen. Gefunden am 30.10.2026. Am 31.10.2026: in der Lil’-Monsta-Zeile 8 → 5; offen u. a. 418 (der Solver findet den echten Beschworenen nicht). *Am 31.10.2026 (Paket 5) ist 418 erledigt: Die Marionette des Beschwörers hält bis zum Dämon den Werwolf, den sie glaubt, und dessen Falsche Pfote zählt.* *Am 24.12.2026 alle einzeln angesehen:* Leviathan/Lil’ Monsta/Beschwörer 9, alle mit einem Lügner „ohne Grund“. Jäger/Unschuld/Barbier/Philosoph/Kammerzofe 11: 7 mit einem solchen Lügner, 4 mit verstecktem Barbier und anderem Paar (Stelle 4, gewollt). Eine Night-Walk-Nacht wird Stelle 125. |
| 100 | erledigt | **Wer spät in der Nacht zu einem Charakter wird, der aufwacht** (z. B. das Grubenweib macht nach dem Platz der Empathin jemanden zur Empathin). *Geklärt am 02.11.2026, deine Antwort:* Es kommt auf die Nachtreihenfolge an. Liegt der Platz des neuen Charakters nach dem Grubenweib (oder wer ihn sonst erschafft), wacht er in derselben Nacht auf, sonst erst in der nächsten. Beim Philosophen ist es immer dieselbe Nacht, weil er selbst ganz vorn in der Reihenfolge steht. So ist es seit deiner Lesart K vom 20.10.2026 in Solver und Simulator gebaut (`waking.woke`); nichts zu ändern. |
| 101 | erledigt | **Ein gemachter Philosoph wählt im Simulator nie.** *Erledigt am 02.11.2026* (Bericht `claude/stelle-101.md`): Nach deiner Antwort wählt ein erschaffener Philosoph in seiner ersten möglichen Nacht, beim Grubenweib also in der nächsten. Solver und Night-Walk hatten nichts zu ändern; im Simulator zählt die Kammerzofe ihn jetzt in der Nacht seiner Wahl. |
| 102 | erledigt | **Rest in den neuen Zeilen des Stellen-Tors 3** (`messung/tor_stellen_3.sh`): 19 verlorene Partien in der Zeile mit Philosoph, Schlangenbeschwörer und Hutmacher, 9 mit Dämonenjäger, Scharlachroter Frau und Psychopath, 8 mit Dorftrottel, Lleech und Prediger, 5 mit Minnesänger, Harpyie und Professor. Nicht einzeln angesehen. Gefunden am 30.10.2026. Am 31.10.2026 (Paket 4) teils gelöst; offen: 885, 2303 (Philosoph-Zeile), 768 (Jäger macht die Unschuld zum Minnesänger). *Am 31.10.2026 (Paket 5): 768 und 885 erledigt; 2303 ist eine Teeparty, deren neue Charaktere niemand behauptet, nach Lesart T gewollt.* *Am 24.12.2026 einzeln angesehen, außer den 20 gewollten nach T:* Philosoph/Schlangenbeschwörer/Hutmacher 29, davon 20 gewollt (T), 9 mit einem Lügner „ohne Grund“. Dämonenjäger/Scharlachrote Frau/Psychopath 9, Dorftrottel/Lleech/Prediger 6, Minnesänger/Harpyie/Professor 11: Lügner „ohne Grund“ oder versteckter Barbier (Stelle 4), bis auf Seed 2814. Der und die Night-Walk-Nächte werden Stelle 125, 40 und 50. |
| 103 | erledigt | **Reihenfolge Mönch, Schläger, Al-Hadikhia.** *Behoben am 02.11.2026* (Bericht `claude/stelle-103.md`): Der Mönch des Simulators meldete seine Wahl dem Schläger nicht, ein späterer Wähler galt als erster. Jetzt antwortet der Schläger auch ihm. Zeile Al-Hadikhia/Mönch/Gastwirt/Teedame/Schläger: verworfen 3 → 2, Night-Walk 27 → 21 Nächte. |
| 104 | erledigt | **Eine Störquelle stirbt in der Nacht.** *Behoben am 02.11.2026* (Bericht `claude/stelle-104.md`): Der Solver führt die Forderungen der Tage (Hinrichtung, Abstimmung, Tag ohne Hinrichtung) jetzt getrennt. Stirbt der Träger einer Quelle in der Nacht, deckt sie die Nacht und nicht den Tag (deine Regel v3.1.4). Im Simulator fehlte dieselbe Regel für Giftmischer, Höfling, Philosoph, Xaan und Minnesänger (Seed 1800). Zeile Teedame/Schlangenbeschwörer/Glücksspieler: verworfen 1 → 0 (Seed 2517). Korpus: 2 Bretter, beide nach der Regel. |
| 105 | erledigt | **Halter am Ende der Nacht statt an seinem Platz.** *Behoben am 03.11.2026* (Bericht `claude/stelle-105.md`): Beide offenen Fälle waren der Simulator. Seed 1439: Ein vergifteter Sitz, den das Grubenweib nach seinem Platz zum Gastwirt gemacht hatte, wählte trotzdem noch in derselben Nacht; Lesart K gilt im Simulator jetzt auch für gestörte Sitze. Damit ist die großzügige Gastwirt-Lesart aus Paket 5 entfernt, der Solver liest den Gastwirt nur an seinem Platz (Python und JS). Der No Dashii zählt tote Bürger richtig mit (offizielles Wiki). Seed 1107: Der Schläger hat im Simulator dem Schlangenbeschwörer nie geantwortet; behoben. Night-Walk in den vier Tor-Zeilen seltener abweichend, kein neuer Verlust, Korpus unverändert. |
| 106 | erledigt | **Farmer-Erbe und Barbier in derselben Nacht.** *Behoben am 03.11.2026* (Bericht `claude/stelle-106.md`): Nach dem Nachtbogen wird der Erbe erst an Platz 690 bestimmt, also nach dem Tausch des Barbiers (590) und nach dem Jäger (660). Der Simulator macht es jetzt so; die Ausnahme, die den frischen Erben vom Tausch ausnahm (Stelle 5), ist entfernt. Der Solver setzt den Erben schon zur Morgendämmerung und blieb unverändert. Tor `messung/tor_stelle_106.sh`: verworfene Partien gleich bis auf Seed 1931 (jetzt ein versteckter Barbier mit Tausch Dämon ↔ gut, nach Weg 1 gewollt). Korpus unverändert, Suite 1.930 Tests grün. Bitte prüfen: Erbe ab Platz 690 statt ab dem Tod; Jäger vor Farmer. Gefunden am 01.11.2026 (Seed 1931). |
| 107 | erledigt | **Barbier, den die Al-Hadikhia zurückholt und der erneut stirbt.** *Behoben am 03.11.2026* (Bericht `claude/stelle-107.md`): Die Tausche des Barbiers werden Nacht für Nacht als Geschichten erzählt (Python und JS); eine Nacht bekommt einen Tausch, wenn ein Barbier in ihr stirbt oder ein toter Barbier in der Reihe der Al-Hadikhia steht. Der zweite Tausch ist nie Pflicht. Tor `messung/tor_stelle_107.sh`: Zeile Al-Hadikhia/Mönch/Gastwirt/Teedame/Schläger verworfen 2 → 1 (Seed 2955 behalten), Zeile Al-Hadikhia/Barbier/Mönch 9 → 8 (Seed 1079), Night-Walk und Korpus unverändert, Suite grün. Bitte prüfen: Tausch ohne Prüfung, ob die Al-Hadikhia gestört war; weiterer Tausch nur für Dämon ↔ eigener Scherge oder ein belegtes Paar; zwei Barbiere in derselben Nacht nur einmal. |
| 108 | erledigt | **Po, Chorknabe und ein König nach einem Barbier-Tausch.** *Untersucht am 03.11.2026* (Bericht `claude/stelle-108.md`): kein Fehler. Der Barbier (Seed 1832) ist verdeckt, und der Dämon tauscht zwei gute Spieler. Für einen verdeckten Barbier bietet der Solver nach Weg 1 (Stelle 4) nur Dämon ↔ eigener Scherge an, die Welt geht gewollt verloren wie Seed 1931 (Stelle 106). Mit offenem Barbier bleibt sie erhalten. Vier Tests in `tests/test_stelle_108.py`. Bitte prüfen: Weg 1 bleibt so. |
| 109 | erledigt | **Python und JavaScript zählen auf einem Brett verschieden.** *Untersucht am 03.11.2026* (Bericht `claude/stelle-109.md`): kein Solver-Fehler. Beide finden für Seed 1593 dieselben 47.248 Aufstellungen. Der Test verglich `solveBoard` (exakt bis 40.000, darüber geschätzt) mit `app.run_solve` (exakt bis 600.000). Der Vergleich in `tests/test_stelle_83.py` löst JS jetzt mit `app.MAX_WORLDS`, Seed 1593 ist wieder dabei. Bitte prüfen: Die Webseite behält ihre Grenze von 40.000. |
| 110 | erledigt | **Die Grubenweib-Regel liest die Seite des verwandelten Spielers zu Beginn der Nacht.** *Behoben am 03.11.2026* (Bericht `claude/stelle-110.md`): Beide Grubenweib-Regeln lesen die Fraktion jetzt am Platz des Grubenweibs (Python und JS). Seed 1466: Der gute Imp auf Platz 1 ist in 4,7 % statt 100 % der Welten böse. Tor `messung/tor_stelle_110.sh`: vier Zeilen unverändert, Korpus unverändert, Suite grün. Seed 729 rettet erst Stelle 111. Bitte prüfen: Kultführer bleibt bei der alten Lesart. |
| 111 | erledigt | **Grubenweib-Nächte mit zweitem Dämon.** *Behoben am 03.11.2026* (Bericht `claude/stelle-111.md`): Seed 729 behalten – die Linie des ersten Dämons folgt dem Stern, wenn das Grubenweib (oder ein Beschwörer) den verlassenen Platz später zum zweiten Dämon macht (Python und JS). Simulator: Das Grubenweib fragt den Schläger (Seed 1506), die Akrobatin zählt die Tausch-Vergiftung derselben Nacht (Seed 2064). Night-Walk: Ein Lleech vom Grubenweib wählt sofort seinen Wirt (Seed 1341). Tor `messung/tor_stelle_111.sh`: Zeile Grubenweib/Scharlachrote Frau/Fang Gu verworfen 1 → 0, Night-Walk in allen sechs Zeilen seltener abweichend; Korpus: drei Hutmacher-Bretter nur in den Anteilen; Suite grün. Bitte prüfen: keine Zeile für ein Grubenweib, das den Schläger wählt; Reihenfolge Grubenweib/Dämon beim Schläger im Simulator; Lleech-Wirt in der Grubenweib-Nacht. |
| 112 | erledigt | **Ein betrunkener oder vergifteter Mönch wählt den Schläger.** *Behoben am 03.11.2026* (Bericht `claude/stelle-112.md`): Im Simulator wählt ein gestörter Mönch jetzt trotzdem, schützt niemanden, und der Schläger antwortet ihm (Seed 390 der Zeile Mönch/Schläger/Giftmischer). Tor `messung/tor_stelle_112.sh`: Night-Walk seltener abweichend (15 → 11, 10 → 8, 16 → 9); neu verloren nur Seed 2467 (verdeckter Barbier, Weg 1). Korpus: drei gespielte Bretter mit Mönch anders ausgespielt. Suite grün. Bitte prüfen: von mehreren gestörten Mönchen wählt nur der erste. |
| 113 | erledigt | **Quellen ohne bekannten Träger, die in der Nacht sterben.** *Behoben am 03.11.2026* (Bericht `claude/stelle-113.md`): No Dashii, Vigormortis, Pukka und Schläger nennen jetzt den Platz, dessen Tod ihre Quelle beendet (`Source.holder`, Python und JS). Stirbt er in der Nacht, deckt die Quelle die Nacht und nicht den Tag danach, wie bei Stelle 104. Tor `messung/tor_stelle_113.sh`: vier Zeilen unverändert, Korpus unverändert, Suite grün. Bitte prüfen: Schlangenbeschwörer-Gift bleibt bis Spielende; Schläger endet mit dem eigenen Tod; Ruhen nicht angefasst. |
| 114 | erledigt | **Zwei Verluste in der Tor-Zeile Gastwirt, Giftmischer, Teedame, Segler, Heilige.** *Behoben am 03.11.2026* (Bericht `claude/stelle-114.md`): Simulator-Fehler. Ein Gastwirt oder Segler, der vor seiner Wahl schon vergiftet war (Nacht des Xaan, Wirt eines Lleech, Witwe …), machte trotzdem jemanden betrunken (Seeds 2320, 2509, dazu 254). `droisoned_at` fragt jetzt zuerst, wer vor ihnen gestört ist; was später in der Nacht landet (Pukka-Wahl der Nacht), zählt nicht. Tor `messung/tor_stelle_114.sh`: 3 → 1, 6 → 1, 4 → 2, Zeile von 115: 4 → 2. Korpus: drei Hutmacher-Partien anders ausgespielt. Suite grün. Bitte prüfen: nur was vor ihrer Wahl liegt, zählt; Folgen zweiter Ordnung nicht nachgerechnet. |
| 115 | erledigt | **Vier Verluste in der Tor-Zeile Gastwirt, Grubenweib, No Dashii.** *Erledigt am 03.11.2026 mit Stelle 114* (Bericht `claude/stelle-114.md`): Seeds 379 und 2470 hatten dieselbe Ursache wie 114 und sind behoben. Seeds 266 und 1907 sind verdeckte Barbiere (Weg 1, gewollt). |
| 116 | erledigt | **Baron und Xaan zusammen: dem Solver fehlen Verteilungen.** *Gefunden am 04.11.2026* (Bericht `claude/alchemist-2.md`, Seed 2704 der Tor-Zeile Alchemist/Pestdoktor): `_bags` rechnet die Verschiebungen der Aufbau-Charaktere nacheinander und lässt keine Zwischenzahl unter null zu. Mit Xaan vor Baron fehlt so „Baron +2, Xaan −2“, also die unveränderte Verteilung mit beiden. Echte Welten können in der Suche fehlen; das Tor merkt es nicht, weil es die wahre Welt direkt prüft. Beim Alchemisten umgangen. Betrifft nur Skripte mit Baron (oder Pate) und Xaan. **Behoben:** jede Verschiebung wird am Endstand beurteilt (`worlds._shift_picks`, Python + JS); Bericht `claude/stelle-116.md`. |
| 117 | erledigt | **Die Laborratte gibt dem Dämon den Schlangenbeschwörer, neben Jäger und Unschuld: wahre Welt verloren.** *Gefunden am 05.11.2026* (`claude/alchemist-4b.md`, Seeds 414 und 909). *Behoben am 05.11.2026* (`claude/stelle-117.md`): Beim Aufbau zählt, wie ausgeteilt wurde, nicht wer am Ende von Nacht 1 was hält. Ein Jäger, der die Unschuld zum Schlangenbeschwörer macht, nimmt die Gabe nicht mehr weg. Beide Partien werden wieder gefunden, sonst ändert sich im Tor nichts. |
| 118 | erledigt | **Alchemist neben Lil' Monsta: wahre Welt verloren.** *Gefunden und behoben am 06.11.2026* (`claude/alchemist-5.md`). Der Aufbau des Alchemisten verlangte Lil' Monsta unter den ausgeteilten Rollen, die aber niemand bekommt. Dann hatte der Alchemist gar keine Fähigkeit. In der Zeile Alchemist/Lil' Monsta verwarf main 145 von 3.000 Partien, jetzt 3, und die verliert auch main. |
| 119 | erledigt | **Ein beschworener Pukka tötete schon in seiner ersten Nacht.** *Gefunden und behoben am 06.11.2026* (`claude/alchemist-5.md`). Das Opfer eines Giftmischers aus der Nacht davor galt als sein Opfer. Jetzt tötet er in dieser Nacht niemanden, wie im Simulator. Der Solver war hier nur zu großzügig. Ein Brett im Korpus ist neu geschrieben, der Dämon steht weiter am selben Platz oben. |
| 120 | erledigt | **No Dashii wird beim Tee zur Vigormortis, Professor in derselben Nacht.** *Gefunden am 19.11.2026, behoben am 10.12.2026* nach deiner Antwort „jetzt beheben“ (Bericht `claude/stelle-120.md`): Quellen, die nur ein Zug vor der Teeparty sah, galten im Plan für die ganze Nacht als Pflicht. Jetzt sind sie nur ein Angebot (Python und JS). Hutmacher-Seed 92 behält die wahre Welt, `KNOWN_LOST` ist aus `tests/test_hatter.py` entfernt. |
| 121 | erledigt | **Tor: Night-Walk und Simulator.** *Am 22.12.2026:* Das Tor gab dem Night-Walk die Zeilen, die der Tisch hörte, statt der Zeilen im Grimoire. Ein Lügner „ohne Grund“ verschweigt seine eigenen Wahlen, und der Walk zählte sie als nicht erzählt (45 falsche Abweichungen in 3.000 Partien). Behoben in `messung/tor.py`. Danach blieben 8 echte Abweichungen in 6.000 Partien, alle behoben: Liebchen macht sofort beim Tod betrunken, nach deiner Prüfung vom 22.12.2026 (Seed 207: die Assassine neben einem Liebchen, das der Imp gerade getötet hat, ist bei ihrem Zug betrunken). Simulator und Night-Walk rechnen jetzt beide so, der Solver lässt beide Lesarten zu. Ein Giftmischer, den nur eine Predigt stumm machte, vergiftet, wenn der Segler den Prediger vorher betrunken macht (60). Eine Akrobatin, die beim Wählen gestört ist, tut nichts, zählt aber für den Schläger als Erste (3558, 5689). Lebende werden am eigenen Platz gezählt, nicht mit später Zurückgeholten (Hexe, 4424, 4720, 4936). Das Gift des No Dashii wandert mit dem Tausch des Schlangenbeschwörers (3229). Ein Philosoph, den das Grubenweib zu etwas anderem macht, gibt seinen Betrunkenen frei (3264). Danach 0 Abweichungen in 15.410 Nächten. Die 20 Partien, die die wahre Welt verlieren, haben alle einen Lügner „ohne Grund“ (Stelle 93). *Danach am selben Tag der Night-Walk-Durchlauf über alle 21 Skripte (Trouble Brewing, Bad Moon Rising, Sects & Violets und die eigenen), je 3.000 Partien: 13 Abweichungen bei 4 Nächten, alle behoben, dazu 6 bei 6 Nächten (gemischt und eigene). Behoben im Simulator: Gastwirt nach dem Segler, Bastler vor dem Mondkind, ein ausgetriebener Dämon wählt niemanden (auch nicht den Schläger), Giftmischer nach dem Segler. Im Night-Walk: was eine spätere Trunkenheit durch den Schläger ruhen lässt, gilt bis zum Zug des Wählers; die Wahl des Höflings und ein Philosoph mit der Fähigkeit der Verrückten wählen den Schläger; ein Giftmischer, der verwandelt wird, gibt sein Opfer frei. Und in der Messung: Erzählte Zeilen enden mit der letzten gespielten Nacht (Alsaahir oder Mondkind beenden manche gemischte Partie früher, die Bluffer erzählten weiter). Offen: Ein Philosoph, den der Barbier gemacht hat und der die Teedame nimmt, schützt im Simulator erst nach den Kills (1 von 6.215 Nächten bei 6 Nächten, Seed 6472).* |
| 122 | erledigt | **Gastwirt neben dem No Dashii vor einem Tausch des Schlangenbeschwörers.** Der No Dashii vergiftet den Gastwirt, bis der Schlangenbeschwörer an Platz 220 mit ihm tauscht. Der Gastwirt wählt an Platz 180, also vergiftet. Der Simulator beurteilte ihn mit den Plätzen nach dem Tausch und ließ seinen Schutz gelten (Seed 1817 im Tor der Al-Hadikhia). *Behoben am 23.12.2026 nach deiner Wahl:* Der Simulator schreibt die Tausche einer Nacht mit und fragt Segler und Gastwirt nach dem Stand vor ihnen. Ein Gastwirt, der beim Wählen gestört war, schützt niemanden. Night-Walk danach 0 Abweichungen im Tor der Al-Hadikhia und im Durchlauf aller Skripte (4 und 6 Nächte). |
| 123 | erledigt | **Ein gemachter Philosoph wählt erst nach den Kills.** Ein Philosoph, den Barbier, Grubenweib, Jäger oder Teeparty erst später machen, wählte im Simulator nach den Kills der Nacht. Nahm er die Teedame, schützte er ihre Nachbarn in dieser Nacht nicht (Seed 6472 im gemischten Tor mit 6 Nächten). *Behoben am 24.12.2026 nach deiner Wahl:* Er wählt jetzt vorn in der Nacht, wie in Nacht 1. Partien mit einem solchen Philosophen sind neu ausgeteilt. Gemischtes Tor mit 6 Nächten: Night-Walk 1 → 0 Abweichungen, verlorene wahre Welten 9 → 8. Mit 4 Nächten 9 → 10, die neue (Seed 2178) hat einen Lügner „ohne Grund“. Dabei im Solver (Python und JS) gefunden und behoben: Ein Philosoph, der in dieser Nacht den Schlangenbeschwörer nimmt, tauscht schon in derselben Nacht an dessen Platz (Stelle 95; Seed 116, neuer Gleichheitstest). Im Night-Walk: Die Wahl der Akrobatin bleibt bis zum Ende der Nacht offen (Seed 177, ein Leviathan, der um 980 durch den Schläger betrunken wird). |
| 124 | erledigt | **Ein Liebchen stirbt ein zweites Mal.** Wird sie zurückgeholt und stirbt wieder, macht sie am Tisch einen zweiten Spieler betrunken. Der Solver erlaubt je Liebchen nur einen. Der Simulator wählt immer denselben Sitz und zeigt es deshalb nicht. Gefunden am 24.12.2026, nicht gebaut. *Erledigt am 24.12.2026:* ein Betrunkener je Tod, Solver (Python und JavaScript) und Simulator. Ein Liebchen, das beim Sterben selbst betrunken oder vergiftet ist, macht niemanden betrunken. |
| 125 | erledigt | **Rest aus den Stellen 99 und 102,** gefunden am 24.12.2026, nicht gebaut. (a) Seed 1136 (HD), Simulator: Ein Po tötet erst das Liebchen, dadurch wird der Philosoph mit der Fähigkeit des Mönchs betrunken, sein Schutz hält im Simulator trotzdem gegen den nächsten Kill. (b) Seed 326 (VL), Night-Walk und Simulator: Ein Liebchen, das beim Sterben selbst betrunken ist, macht im Night-Walk trotzdem jemanden betrunken. (c) Seed 81 (PS), Night-Walk: Ein Lleech wird bei der Teeparty zum Po, sein Wirt ist ab da nüchtern; der Night-Walk merkt es zu spät. (d) Seed 2814 (SW), Solver: Der Barbier stirbt offen, der Dämon tauscht mit der Banshee. Der Solver bietet den Tausch an, hält das Brett ab Nacht 3 aber für unmöglich. Ursache noch offen. *Erledigt am 24.12.2026,* Bericht `claude/stelle-125.md`. (d) lag am Xaan: Wer in seiner Nacht erst durch einen Tausch Bürger wurde, galt die ganze Nacht als vergiftet; jetzt lässt der Solver beides zu (Python und JavaScript). |
| 126 | erledigt | **Vier verlorene wahre Welten aus den neuen Toren vom 24.12.2026,** ohne Lügner „ohne Grund“ und ohne versteckten Barbier: 529 im Tor Kannibale/Liebchen; 1414, 1801 und 1909 im Tor Xaan/Barbier/Grubenweib. Nicht untersucht. *Erledigt am 24.12.2026:* Alle vier Seeds behoben (529 Simulator, 1414 und 1801 Solver, 1909 Simulator). Tests in `tests/test_stelle_126.py`. |

**Berichtigt:** Die frühere Stelle 6 („der direkte Messlauf verwirft 20 von 1.500, der Lauf über das Brett nicht“) war falsch. Beide Wege verwerfen etwa gleich viel, und es ist die Barbier-Klasse aus Stelle 4. Die frühere Stelle 4 (Philosoph und Schlangenbeschwörer, Seeds 836 und 181) lässt sich nicht mehr nachstellen, weil der Simulator seither anders spielt. Im neuen Lauf über 3.000 Partien gibt es keine verworfene Partie ohne Barbier-Tausch.

---

## Was gestrichen ist

- **Night-Walk als Filter:** gemessen und abgeschlossen. 3.580 verworfene Geschichten, keine einzige Zahl bewegt, elfmal langsamer. Er bleibt als zweite unabhängige Umsetzung der Nacht.
- **Preacher, Nightwatchman, Poppy Grower** als nächste Charaktere: auf keinem deiner Skripte.
- **„43 Charaktere übrig":** falsch gezählt, siehe Befund 3.
