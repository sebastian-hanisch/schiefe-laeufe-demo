# Wenn die Ergebnisse schief sind – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-schiefe-laeufe-demo.streamlit.app/)**

Eine Demo der Reihe „Die beste Variante wählen erklärt“ (Teilgebiet der Simulationsoptimierung: Auswahl aus endlich vielen Varianten) für die Website
„Sebastian Hanisch – Operations Research und Machine Learning“. Die Frage der Reihe: **Welche Variante nimmt man, und was ist die Zusage „das ist die beste“ wert?**
Hier fehlt eine Voraussetzung der Zusage: Die Ergebnisse eines Simulationslaufs sind **nicht normalverteilt**. Das Beispiel ist ein einzelnes Abfertigungstor (M/M/1),
dessen mittlere Wartezeit je Lauf rechtsschief ist und dessen wahrer Erwartungswert **exakt** bekannt ist. Angewendet werden **Rinotts zweistufiges Verfahren** und das
fortlaufend aussiebende Verfahren **KN** (Kim und Nelson). Die Verfahren sind bekannt (Ranking and Selection); eine Neuheit wird nicht behauptet.

## Warum dieses Problem

Rinott und KN sagen zu, mit mindestens 95 % die beste Variante zu wählen, wenn sie mindestens δ vorn liegt – bewiesen für normalverteilte Läufe. Kim und Nelson halten bei
Mitteln über viele Rohwerte je Lauf Nichtnormalität für meist unproblematisch (Winter Simulation Conference 2007, Abschnitt 3.1). Am Tor ist jeder Lauf ein Mittel über
100 Lkw und trotzdem deutlich schief. Wo liegt die Quote dann darunter, wo nicht, was hilft, und was kostet die Hilfe?

## Kernaussage

**Sind die Läufe schief, folgt die Zusage nicht mehr aus dem Satz, und sie kann deutlich verfehlt werden: Am M/M/1-Tor (N = 100, ρ = 0,7, k = 10, δ = 20 %, n0 = 10) trifft
in der ungünstigsten Lage Rinott 81,9 % und KN 89,3 % statt 95 %. In den gemessenen gestreuten Lagen lag mit n0 = 10 jede zugesagte Quote höher als in der ungünstigsten
Lage derselben Einstellung, und eine Verletzung einer Zusage wurde nur in nachträglich ausgewählten Lagen nachgewiesen (in den vorab festgelegten zählen für die PCS
teils nur 103 bzw. 188 Aufgaben; dort wären nur große Fehlbeträge erkennbar). n0 = 160 oder Mittel aus 10 Läufen halfen in der ungünstigsten Lage dieser Beispielzelle
deutlich, sind aber keine Zusage.**

Gilt nur mit:

* **Aufbau:** Ein Lauf ist die mittlere Wartezeit der ersten N Lkw ab leerem Tor; Eingabemodell richtig, Läufe unabhängig. **Unter der Zusage** heißt: Quote unter 95 % minus
  3 Standardfehler; eine Quote zwischen dieser Grenze und 95 % heißt **an der Marke**. Je Zelle 20 000 Wiederholungen (wo anders, genannt), alle aus frisch simulierten Läufen.
  Normaldaten mit gleichen Mitteln und Streuungen liegen in der Beispielzelle bei 96,4 % (Rinott) und 96,0 % (KN).
* **Ungünstigste Lage, n0 = 10** (alle anderen genau δ zurück): In allen sieben geprüften Tor-Einstellungen liegen Rinott (76,2 % bis 90,4 %) und KN (87,8 % bis 94,2 %)
  unter der Zusage – auch mit nur einem Gegner (k = 2: 90,4 % und 93,2 %).
* **Größeres n0 in der Beispielzelle:** Rinott liegt auch mit n0 = 20 bis 80 darunter (85,7 % bis 92,2 %), KN mit n0 = 80 nicht mehr (95,4 %).
* **Gestreut, vorab festgelegt** (acht Lagen: Treppen und zufällige Abstände; nach den Aufzeichnungen zu einer früheren Rechnung vor deren erstem Messlauf festgelegt,
  was aus diesem Repo nicht nachprüfbar ist): keine zugesagte Quote nachweisbar darunter. Für die PCS gilt die Zusage in fünf davon nur in einem Teil der Aufgaben (103 bis
  3 544 von 20 000 Wiederholungen); bei nur 103 bzw. 188 gültigen Aufgaben wären nur große Fehlbeträge erkennbar. In zwei Zellen liegt eine zugesagte Quote nominell unter
  95 % (kleinste 92,0 %), aber nicht um mehr als 3 Standardfehler. Über **alle** Aufgaben gerechnet (ohne Zusage, weil dort manche Gegner näher als δ liegen) liegt die PCS
  zum Teil weit darunter (kleinste 56,6 %).
* **Gestreut, nachträglich ausgewählt** (nach Sicht eines ersten Messlaufs, nur Aufgaben mit gültiger Zusage), k = 10, alle Gegner δ bis 2δ zurück im **Achtelraster**:
  Rinott mit n0 = 10 in zwei von drei Tor-Zellen darunter (92,8 % und 93,8 %; mit neu gezogenen Aufgaben und Läufen 93,0 % und 93,1 %), bei ρ = 0,9 nicht (95,5 %);
  KN in keiner. δ bis 5δ mit k = 25: nicht darunter (96,9 %).
* **Stufenlos δ bis 2δ** (nachträglich nach dem Raster, ohne Punktmasse bei δ; fünf Zellen): Rinott mit n0 = 10 in drei darunter (92,1 % bis 94,2 %; N = 100, ρ = 0,7:
  93,5 %, auch mit neuem Satz 93,5 %), bei ρ = 0,9 und bei k = 2 nicht (96,1 % und 95,8 %). Mit n0 = 20 in keiner der fünf (95,2 % bis 97,9 %), KN mit n0 = 10 in keiner.
* **Hilfen sind gemessen, nicht zugesagt.** Über die sieben Tor-Einstellungen der ungünstigsten Lage liegt Rinott mit n0 = 160 in einer darunter (N = 20: 94,5 % bei
  100 000 Wiederholungen); bei k = 25 ist es an der Marke (94,98 % bei 40 000, nominell darunter). Rinott mit Mitteln aus 10 Läufen liegt in keiner darunter (kleinste
  Quote 94,95 %, N = 20), KN mit beiden Hilfen in keiner. In einer **konstruierten** Form (keine Warteschlange für die beste; N = 20) liegt KN aber mit **beiden** Hilfen
  darunter (n0 = 160: 93,6 %, Mittel aus 10: 94,2 %, je 40 000 Wiederholungen).
* **Preis, gezählt nur für n0 = 160 und Mittel aus 10 Läufen:** Wo n0 = 10 die Zusage verfehlt und die Hilfe nach dem Maß nicht darunter liegt, kosten diese zwei Hilfen
  in den sieben Tor-Einstellungen das 0,67-Fache bis **4,5-Fache** der Läufe von n0 = 10 (die übrigen Stufen der Leiter sind darin nicht gezählt). Das 4,5-Fache: KN,
  n0 = 160, 50 % Abstand, 36 → 160 Läufe je Variante. Das 0,67-Fache: Rinott, n0 = 160, k = 25; dort liegt die Quote an der Marke, nominell unter 95 % (94,98 %). In den
  zwei nachträglich gewählten Rasterzellen, in denen Rinott mit n0 = 10 darunter lag, kosteten n0 = 160 das 0,71- bis 0,72-Fache, Mittel aus 10 das 1,01- bis 1,02-Fache.
* Für eine Anlage mit mehreren Stufen und Kosten je 8-Stunden-Schicht ist die PCS **nicht gemessen**.

## Modell

* **Tor (M/M/1):** Ankunftsrate 1, Abfertigungsdauer exponentiell mit Mittel ρ (gleich der Auslastung), Bedienung in Ankunftsreihenfolge, leeres Tor zu Beginn.
  Ein **Lauf** ist die mittlere Wartezeit (vor Beginn der Abfertigung) der ersten N Lkw; **kleiner ist besser**. Eine **Variante** ist eine mittlere Abfertigungsdauer.
* **Ziel** ist der Erwartungswert dieses endlichen Laufs, nicht das Gleichgewicht: Bei N = 100 und ρ = 0,7 sind es 1,453, im Gleichgewicht 1,633.
* **Wahrheit, exakt:** Rekursion über die Zahl der Lkw, die ein ankommender vorfindet (`slf_mm1.py`). δ ist 20 % (in zwei Einstellungen 50 %) der wahren Wartezeit
  der besten; in der Beispielzelle 0,2906. Die übrigen Varianten werden über ihre wahre Wartezeit (beste + Vielfaches von δ) festgelegt; die Auslastung folgt daraus.
  Eine Auslastung über 1 ist bei endlich vielen Lkw definiert (in den Treppen bis über 1).
* **Ein Lauf ist rechtsschief:** N = 100, ρ = 0,7, 20 000 Läufe mit Zufalls-Seed 4711: Schiefe 2,7, Mittel 1,453, Median 1,200, Streuung 0,961.
* **PCS** (probability of correct selection): Wahrscheinlichkeit, die beste zu wählen. **PGS(δ)** (probability of good selection): eine Variante **weniger als** δ hinter
  der besten zu wählen. Liegen alle anderen mindestens δ zurück, sind beide dieselbe Zahl. Rinott sagt unter Normalverteilung PCS (beste mindestens δ vorn) **und** PGS(δ)
  (jede Lage) zu, KN **nur** die PCS.
* **Zähleinheit:** rohe Läufe **je Variante** (im Mittel über die Wiederholungen), bei Mitteln aus b Läufen zählen alle b.
* **Vorzeichen:** Alle Verfahrensmodule maximieren Erträge; der Ertrag ist minus die Wartezeit (gedreht nur in `slf_mm1.ertrag`).
* **Zufall:** SplitMix64 (`slf_rng.py`, Kopie mit vektorisierter Fassung; Herkunft im Modulkopf). Die Simulation braucht je Lkw nur **eine** Zahl: Abfertigungsdauer minus Zwischenankunftszeit lässt sich aus
  einer Gleichverteilung erzeugen. Je 64-Bit-Ausgabe gibt es zwei Lkw (je 23 Bit), gerechnet in float32. Lauf j eines Teilstroms hängt nur an (Zufalls-Seed, Wiederholung,
  Variante, j). Für gemeinsame Zufallszahlen mit getrennten Strömen ist diese Simulation nicht geeignet. Mess-, Lagen- und Streuungs-Seeds sind getrennt.

## Methodik

* **Rinott** (Kopie, `slf_rinott.py`): n0 Läufe, Stichprobenvarianz S², N = max(n0, ⌈(h·S/δ)²⌉), Wahl nach dem Mittel aller Läufe; h selbst integriert (`slf_konstanten.py`).
* **KN** (Kopie, `slf_kn.py`): streicht fortlaufend, mit den Differenzvarianzen der ersten Stufe. Beide Kopien unterscheiden sich von ihrer Quelle nur im Präfix.
* **Hilfen:** größeres n0 (20, 40, 80, 160) und **Mittel aus b Läufen** (b = 5, 10, 20; n0 = 10 solcher Mittel). **Stichprobenteilung:** Die erste Stufe bestimmt nur N,
  gewählt wird mit N neuen Läufen. **Fester Umfang:** Rinotts mittlerer Umfang, auf ganze Läufe gerundet, für alle gleich (ohne Zusage).
* **Normal-Kontrolle:** dieselben Aufgaben mit normalverteilten Läufen gleicher Mittel (exakt) und Streuungen (je 400 000 bzw. 2 000 000 Läufe mit eigenem Seed gemessen,
  dazwischen linear interpoliert). **Konstruierte Form:** Die beste ist normal mit ihrem wahren Mittel und einem Viertel der Streuung eines Gegners, die anderen sind Tor-Läufe.
* **Lagen:** ungünstigste Lage (alle genau δ zurück); Treppe (δ, 2δ, 3δ, …); „weit“ und „eng“ je Aufgabe aus den Achteln δ/8 bis 5δ bzw. 2δ (manche Gegner näher als δ);
  nachträglich: Achtelraster δ bis 2δ bzw. 5δ (jeder Gegner liegt mit 1/9 bzw. 1/33 genau δ zurück) und stufenlos δ bis 2δ.
* **Vorgerechnet:** 264 Zellen in `data/slf_tabellen.json` (Erzeuger `tools/slf_make_tables.py`, `--check`). Zellen nahe an der Grenze mit mehr Wiederholungen
  (40 000 bis 100 000). Verfahren und Hilfen derselben Zelle sehen dieselben Läufe (gepaart). Die Läufe sind frisch simuliert, kein Vorrat mit Zurücklegen.
* **Live:** In Experiment 2 rechnet die App je nach Aufwand 100 bis 1 000 frische Wiederholungen; die Urteile kommen aus den vorgerechneten Zellen.
  Nicht vorgerechnete Einstellungen bekommen **kein Urteil**.

## Befunde (gemessen, keine Behauptungen)

„Gemessen“ heißt: Anteil über die genannten Wiederholungen der ganzen Auswahl; ± ist ein Standardfehler in Prozentpunkten. Wo nichts anderes steht: 20 000 Wiederholungen.

### Ungünstigste Lage: sieben Tor-Einstellungen, n0 = 10 (`test_sieben_einstellungen`)

| Einstellung | Rinott | KN | Läufe je Variante Rinott / KN |
|---|---|---|---|
| N = 100, ρ = 0,7, δ = 20 %, k = 10 (Beispielzelle) | 81,9 % ± 0,27 | 89,3 % ± 0,22 | 302 / 150 |
| N = 20, ρ = 0,7, δ = 20 %, k = 10 | 83,5 % ± 0,26 | 89,8 % ± 0,21 | 532 / 263 |
| N = 100, ρ = 0,9, δ = 20 %, k = 10 | 87,3 % ± 0,24 | 92,4 % ± 0,19 | 310 / 150 |
| N = 100, ρ = 0,7, δ = 50 %, k = 10 | 84,1 % ± 0,26 | 93,1 % ± 0,18 | 78 / 36 |
| N = 100, ρ = 0,7, δ = 20 %, k = 2 | 90,4 % ± 0,21 | 93,2 % ± 0,18 | 97 / 58 |
| N = 100, ρ = 0,7, δ = 20 %, k = 25 | 76,2 % ± 0,30 | 87,8 % ± 0,23 | 418 / 183 |
| N = 20, ρ = 0,9, δ = 50 %, k = 10 | 88,6 % ± 0,22 | 94,2 % ± 0,12 (40 000) | 91 / 41 |

Die Normal-Kontrolle liegt in allen sieben nicht unter der Zusage. In der Beispielzelle (ungünstigste Lage) wuchs der Fehlbetrag mit der Zahl der Varianten, gemessen bei
k = 2 / 10 / 25 (Rinott 90,4 % / 81,9 % / 76,2 %; KN 93,2 % / 89,3 % / 87,8 %); für andere Einstellungen ist das nicht gemessen.

### Beispielzelle: Leiter n0 und Blockmittel, ungünstigste Lage (`test_leiter_beispielzelle`)

Quote und rohe Läufe je Variante.

| Einstellung | Rinott | KN |
|---|---|---|
| n0 = 10 | 81,9 % / 302 | 89,3 % / 150 |
| n0 = 20 | 85,7 % / 247 | 91,2 % / 109 |
| n0 = 40 | 89,3 % / 226 | 93,6 % / 95 |
| n0 = 80 | 92,2 % / 218 | 95,4 % / 98 |
| n0 = 160 | 96,5 % / 219 | 97,4 % / 161 |
| Mittel aus 5 | 92,6 % / 304 | 96,2 % / 146 |
| Mittel aus 10 | 95,9 % / 307 | 97,7 % / 158 |
| Mittel aus 20 | 98,8 % / 325 | 99,2 % / 218 |

Bei Rinott ist hier n0 = 160 billiger **und** nicht unter dem Maß. Das gilt nicht allgemein: Wo n0 = 10 wenige Läufe nimmt, ist n0 = 160 teurer (siehe Preis). In der
konstruierten Beispielzelle liegt KN mit n0 = 10 bei 70,2 % und noch mit n0 = 80 bei 91,8 % (`test_konstruierte_form`).

### Gestreut, vorab festgelegt (`test_vorab_festgelegte_lagen`)

PCS in den Aufgaben mit gültiger Zusage (alle Gegner mindestens δ zurück); dahinter deren Anzahl.

| Zelle | Rinott | KN | Rinotts PGS(δ), alle Aufgaben |
|---|---|---|---|
| N = 100, ρ = 0,7, k = 10, Treppe | 97,1 % (20 000) | 98,2 % (20 000) | 97,1 % |
| N = 100, ρ = 0,7, k = 10, weit | 97,8 % (3 513) | 98,5 % (3 513) | 98,8 % |
| N = 100, ρ = 0,7, k = 10, eng | 93,2 % (103) | 94,2 % (103) | 97,6 % |
| N = 20, ρ = 0,7, k = 10, Treppe | 97,4 % (20 000) | 98,4 % (20 000) | 97,4 % |
| N = 20, ρ = 0,7, k = 10, weit | 97,7 % (3 544) | 98,3 % (3 544) | 98,7 % |
| N = 100, ρ = 0,9, k = 10, Treppe | 98,1 % (20 000) | 98,9 % (20 000) | 98,1 % |
| N = 100, ρ = 0,9, k = 10, weit | 98,6 % (3 497) | 99,1 % (3 497) | 99,2 % |
| N = 100, ρ = 0,7, k = 25, weit | 92,0 % (188) | 97,9 % (188) | 98,6 % |

In den Lagen „weit“ und „eng“ ist Rinotts PCS über **alle** Aufgaben nicht zugesagt (in den Treppen schon: dort hat jede Aufgabe eine gültige Zusage). Über alle
Aufgaben gerechnet liegt sie in den acht Lagen 1,3 bis 9,2 Prozentpunkte unter der Normal-Kontrolle (am größten bei „eng“: 56,6 % gegen 65,7 %).

### Gestreut, nachträglich ausgewählt (`test_nachtraegliche_lagen`)

n0 = 10, nur Aufgaben mit gültiger Zusage. „Neuer Satz“: neu gezogene Aufgaben und Läufe.

| Zelle (δ = 20 %) | Lage | Rinott | Rinott, neuer Satz | KN | Rinott, n0 = 20 | Normaldaten Rinott |
|---|---|---|---|---|---|---|
| N = 100, ρ = 0,7, k = 10 | Raster δ bis 2δ | 92,8 % | 93,0 % | 95,8 % | – | 99,1 % |
| N = 20, ρ = 0,7, k = 10 | Raster δ bis 2δ | 93,8 % | 93,1 % | 95,8 % | – | 99,0 % |
| N = 100, ρ = 0,9, k = 10 | Raster δ bis 2δ | 95,5 % | 95,6 % | 97,1 % | – | 99,0 % |
| N = 100, ρ = 0,7, k = 25 | Raster δ bis 5δ | 96,9 % | – | 98,3 % | – | 99,8 % |
| N = 100, ρ = 0,7, k = 10 | stufenlos δ bis 2δ | 93,5 % | 93,5 % | 95,7 % | 95,7 % | 99,3 % |
| N = 20, ρ = 0,7, k = 10 | stufenlos δ bis 2δ | 94,2 % | – | 95,9 % | 96,9 % | 99,2 % |
| N = 100, ρ = 0,9, k = 10 | stufenlos δ bis 2δ | 96,1 % | – | 97,5 % | 97,9 % | 99,2 % |
| N = 100, ρ = 0,7, k = 2 | stufenlos δ bis 2δ | 95,8 % | – | 97,1 % | 96,9 % | 98,6 % |
| N = 100, ρ = 0,7, k = 25 | stufenlos δ bis 2δ | 92,1 % | – | 95,6 % | 95,2 % | 99,3 % |

Im Raster der ersten Zeile zählt „weniger als δ“ einen Gegner genau bei δ als falsche Wahl (PGS(δ) 92,8 %); mit „höchstens δ“ wären es 95,3 %. Die PCS ist davon nicht
berührt. Im stufenlosen Fall gibt es diese Punktmasse nicht. Alle gestreuten Quoten mit n0 = 10, in denen die
Zusage gilt, liegen bei Rinott und bei KN über der ungünstigsten Lage derselben Einstellung, ebenso Rinotts PGS(δ) (`test_gestreut_ist_kleiner_als_unguenstig`).

### Falle: Stichprobenteilung (`test_falle_teilung`)

Beispielzelle, ungünstigste Lage, Rinott, n0 = 10: **81,9 % → 87,7 %** mit Stichprobenteilung (302 → 312 Läufe je Variante). Vom Fehlbetrag gegen 95 % verschwinden 44 %.
Ein fester Umfang von 302 (Rinotts Mittel) träfe 99,7 %; diese Zahl kennt man vorher nicht, und er sagt nichts zu. Dass der Rest daran liegt, dass die schiefe erste Stufe
den Umfang bestimmt, ist eine **Deutung**, nicht einzeln gemessen. Andere Einstellungen sind nicht gemessen.

### Wie schief ist ein Lauf, und hängen Mittel und Streuung zusammen? (`test_einzellauf_und_kopplung`)

20 000 Läufe, erste Stufen zu je 10 aufeinanderfolgenden Läufen (2 000 Stufen), Zufalls-Seed 4711. Schwelle für „hängen deutlich zusammen“: Spearman-Rangkorrelation 0,5
(eine Setzung). Beispielzelle: Rangkorrelation 0,76; die Streuung S liegt im Median bei 0,59 in der Hälfte mit dem kleineren Mittel und
bei 1,00 in der anderen. Über die 30 Einstellungen der Regler (N = 20 bis 500, ρ = 0,5 bis 0,95) liegt die Korrelation in 29 über der Schwelle, bei N = 500 und ρ = 0,5
darunter (0,48). Dass diese Kopplung die verfehlten Quoten erklärt, ist damit **nicht** gezeigt.

### Zwei Werte, exakt (konstruiert, nicht das Tor; `test_zwei_werte`)

Ein Lauf ist 0 oder 10 (Stau). A: Stau mit 10 %, B: mit 20 %, δ = 1, k = 2. Exakt abgezählt:

| Einstellung | PCS | Läufe je Variante |
|---|---|---|
| n0 = 10, Rinott (h = 2,6141) | 0,895 | 88,2 |
| n0 = 10, h = 8 | 0,911 | 802 |
| n0 = 20 / 40 / 80 | 0,938 / 0,946 / 0,964 | 76,9 / 73,6 / 85,9 |
| n0 = 10, Stichprobenteilung | 0,906 | 98,2 |
| fester Umfang 88 (keine Zusage) | 0,970 | 88 |

Sieht B in der ersten Stufe keinen Stau (mit 10,7 %), ist S² = 0 und B behält das Mittel 0. Daraus folgt für **jedes h und jedes δ** ohne Stichprobenteilung
PCS ≤ 1 − 0,8¹⁰·(1 − 0,9¹⁰/2) = 0,911 bei n0 = 10. Der kleinste feste Umfang mit PCS ≥ 95 % wäre 68; den findet man nur mit Kenntnis der Wahrheit.

## Befunde und Korrekturen gegenüber früheren Rechnungen

Frühere eigene Rechnungen mit anderen Zufallsgeneratoren (PCG64) dienten als Erwartung. Hier ist alles mit SplitMix64 und den Verfahren dieses Repos neu gemessen; wo
sich Zahlen unterscheiden, gilt die neue. Die früheren Rechnungen liegen nicht in diesem Repo: Alles, was unten mit „früher“ bezeichnet ist, ist hier **nicht
nachprüfbar** und dient nur der Einordnung. Nachprüfbar sind die neuen Werte.

* **KN in der ungünstigsten Lage:** Beispielzelle 89,3 % (früher 89,5 %). KN liegt in **allen sieben** Tor-Einstellungen darunter (früher sechs): N = 20, ρ = 0,9, 50 %
  ist mit 40 000 Wiederholungen 94,2 % (früher 94,4 % mit 10 000, knapp nicht darunter).
* **KN mit Mitteln aus 10 in der konstruierten Form (N = 20):** jetzt klar darunter (94,2 %, früher nur 0,3 Standardfehler jenseits der Grenze).
* **Rinott, n0 = 160, k = 25:** mit 40 000 Wiederholungen 94,98 %, an der Marke (früher 94,7 % mit weniger Wiederholungen, nicht nachgeprüft).
* **Stufenlos δ bis 2δ:** Früher war nur eine Zelle gemessen (93,7 %). Jetzt fünf Zellen; Rinott liegt auch bei N = 20 und bei k = 25 darunter.
* **Wie viele gültige Wiederholungen die vorab festgelegten Lagen hatten:** Hier haben Rinott und KN je 20 000 Wiederholungen auf denselben Aufgaben; die früher für KN
  genannten kleineren Zahlen entstanden aus weniger Wiederholungen.
* **Preis der Hilfen gestreut:** Hier nur für die zwei nachträglich gewählten Zellen mit Verfehlung angegeben. Eine frühere Spanne über zwölf gestreute Zellen (auch für KN)
  wurde nicht neu zusammengefasst.
* **Nicht übernommen:** eine frühere Zählung über 21 Zellen mit einer dritten, verschobenen Form (diese Form ist hier nicht gebaut), ein Preis bis zum 9-Fachen aus
  künstlichen Formen, die Messungen zum Bootstrap-Verfahren (Lee und Nelson erscheint nur mit Quelle) und ein Beispiel, in dem kurze Läufe die stationär schlechtere
  Variante wählen. Stattdessen nennt die Demo den Unterschied zwischen endlichem Lauf und Gleichgewicht.

## Ehrliche Grenzen

* Gemessen ist **ein** Warteschlangenmodell (M/M/1) mit einer Kennzahl, richtigem Eingabemodell, unabhängigen Läufen und 95 %. Verteilungen mit schweren Tails,
  andere Lasten und Verfahren, die die Streuung nachschätzen, sind nicht gemessen.
* Die gestreuten Lagen sind Treppen oder gleichverteilte Abstände; andere Verteilungen der Abstände sind nicht gemessen. Mittel aus 10 Läufen ist gestreut nur in den
  vorab festgelegten Zellen und im Raster gerechnet, n0 = 160 dort und außerdem stufenlos in der Beispielzelle. Stufenlos sind sonst nur n0 = 20 (alle fünf Zellen) und
  n0 = 40 (nur Beispielzelle) gerechnet.
* Die Stichprobenteilung ist nur in der ungünstigsten Lage der Beispielzelle gemessen.
* Für eine Anlage mit mehreren Stufen und Kosten je 8-Stunden-Schicht ist die PCS-Zusage **nicht gemessen**.
* Die Originalarbeiten von Rinott (1978) und Kim und Nelson (2001) sind nicht eingesehen; die Regeln folgen dem Tutorial von Kim und Nelson (Winter Simulation
  Conference 2007), die Zusage der guten Wahl für Rinott Eckman und Henderson (Winter Simulation Conference 2018, Abschnitt 3.2). Ohne einschränkende Annahme über die
  Verteilungsklasse gibt es keine Zusage der besten Wahl mit endlichem erwarteten Aufwand: Glynn und Juneja (arXiv 1507.04564, in Teilen eingesehen) zeigen das, auch mit
  Indifferenzzone, für Klassen, in denen es zu jeder Verteilung bei beliebig kleinem Kullback-Leibler-Abstand eine mit beliebig höherem Mittel in derselben Klasse gibt
  („KL right dense“); als Beispiel nennen sie Verteilungen mit nach oben unbeschränktem Träger und endlichem p-ten Moment (p ≥ 1). Der unbeschränkte Träger allein genügt
  dafür nicht: Für Normalverteilungen mit unbekannter Streuung gibt Rinott genau eine solche Zusage. Zusagen bei endlichem Umfang ohne Normalannahme gibt es mit
  Zusatzwissen, etwa wenn die Werte in bekannten Grenzen liegen (Eckman und Henderson, Abschnitt 3.1). Das Bootstrap-Verfahren von Lee und Nelson (Winter Simulation
  Conference 2014, in Teilen eingesehen) ist nur asymptotisch zugesagt.

## Bewusst nicht umgesetzt

* Bootstrap-Verfahren und andere verteilungsfreie Wege als eigenes Experiment (nur der Verweis).
* Transformationen der Läufe (etwa Wurzel): Sie ändern das Ziel.
* Ein Reiter für eine mehrstufige Anlage, falsche Eingabemodelle, Nebenbedingungen, Budgetverfahren, gemeinsame Zufallszahlen.

## Verifikation

* **Kern:** je Einheit ein Mini-Test von Hand (`tests/test_mm1.py`, `tests/test_kern.py`): Wahrheit für zwei Lkw, Lindley mit drei Lkw, Rinott und KN an festen
  Beobachtungen, Umfänge, Blockmittel, Teilung, Lagen, Zähler, Zwei-Werte-Schranke. Die vektorisierte Simulation wird gegen eine eigene Schleife mit der skalaren
  SplitMix64-Klasse geprüft.
* **Orakel gegen die Definition** (`tests/test_oracle_schiefe_laeufe.py`): Wahrheit gegen frische Läufe aus getrennten Ankunfts- und Abfertigungszeiten (anderer
  Generator, eigene Schleife); h gegen seine Definition per Monte Carlo; Rinott und KN gegen Schleifen über Einzelbeobachtungen; Normal-Kontrolle; PCS und PGS aus den
  wahren Wartezeiten neu gezählt; Zwei-Werte-Abzählung gegen eine eigene Aufzählung und gegen das Verfahren.
* **Eigenschaften, Randfälle und Zweige** (`tests/test_eigenschaften_schiefe.py`): Skalieren, Umnummerieren, Gleichstände, n0 = 2, k = 2, S² = 0, jede Variante weicht auf
  einer Instanz ab; kürzeres Vorauslesen bei KN ändert kein Ergebnis.
* **Zahlen dieser README** (`tests/test_claims.py`): exakte Werte werden neu gerechnet, gemessene gegen die eingefrorene Tabelle geprüft, deren Prüflauf kleine
  Teilmengen neu simuliert (als Band, `tests/test_daten.py`). Der Zwischenspeicher des Erzeugers ändert keine Zahl.
* **Verdikte** an den Schwellen (`tests/test_verdicts.py`), **Oberfläche** per AppTest über Presets, Lagen, Reglerränder, PDF, Layout, Permalink, ausgeblendeten Regler,
  Footer, Laufzeit-Importe und Nachladen geänderter Module.

## Das Tor-Modul zum Weiterverwenden

`slf_mm1.py` (braucht nur `slf_rng.py` und numpy) liefert die exakte Wahrheit (`systemverteilung`, `mittlere_wartezeit`, `anteil_laenger`, `rho_zu_mittel`), die
Simulation (`laeufe(start, j, rho, N, tau=None)`: mittlere Wartezeit je Lauf, mit `tau` zusätzlich der Anteil der Lkw, die länger warten) und eine Beobachtungsquelle
für die Verfahren (`TorQuelle`, Erträge = minus Wartezeit).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `app.py` | Streamlit-App |
| `slf_mm1.py` | Das Tor: exakte Wahrheit, vektorisierte Simulation, Beobachtungsquelle |
| `slf_rng.py`, `slf_konstanten.py`, `slf_quellen.py`, `slf_rinott.py`, `slf_kn.py` | Kopien (Herkunft im Modulkopf): Zufall, Rinotts h, Quellen, Rinott, KN |
| `slf_hilfen.py` | Blockmittel, Stichprobenteilung, fester Umfang |
| `slf_kontrolle.py` | Normal-Kontrolle je Wiederholung, konstruierte Form |
| `slf_lagen.py` | Lagen, gültige Zusage, Auslastungen zu vorgegebenen Abständen |
| `slf_zellen.py` | Messzellen: Rechnen, Zählen, Kennzahlen |
| `slf_zweipunkt.py` | Zwei Werte: exakte Abzählung |
| `slf_evaluation.py` | Rechnungen der App, vorgerechnete Werte, Befund-Sätze |
| `slf_verdikte.py` | Verdikte als reine Funktionen |
| `slf_constants.py`, `slf_presets.py`, `slf_layout.py`, `slf_visualization.py`, `slf_pdf_export.py`, `slf_format.py` | Konstanten, Presets und Permalink, fester Kopf, Diagramme, PDF, Zahlenformat |
| `modul_frisch.py` | Geänderte Hilfsmodule nach einem Update neu laden |
| `data/slf_tabellen.json` | Vorgerechnete Zellen |
| `tools/slf_make_tables.py` | Erzeuger mit `--check` |
| `tests/` | Tests |

Der Erzeuger rechnet in Teilen (`--budget` Sekunden, mehrfach aufrufen), danach `--merge`; auf einem Kern dauert alles zusammen etwa zwei Stunden. Er hält die
Läufe einer Zellgruppe im Speicher, damit Verfahren und Hilfen sie nicht mehrfach simulieren. `--check` prüft Form, Zähler, h und Prüfsumme und simuliert kleine
Teilmengen nach.

## Lokal ausführen

```bash
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Die Suite hat 266 Tests und dauert wenige Minuten.

Gebaut mit Streamlit, Plotly, NumPy, pandas und fpdf2.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
