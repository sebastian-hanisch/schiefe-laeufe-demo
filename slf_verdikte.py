"""Verdikte als reine Funktionen: aus gerechneten Werten werden (Art, Text). Art ist "success", "info", "warning" oder "error"; die App ruft
`getattr(st, Art)(Text)`. Jeder erreichbare Ausgang hat einen eigenen Zweig.

Maß für "unter der Zusage": Quote < 0,95 - 3 Standardfehler. Eine Quote zwischen dieser Grenze und 0,95 heißt "an der Marke".
Die Urteile über Zusagen stützen sich auf die **vorgerechneten** Zellen (mindestens 20 000 Wiederholungen); Live-Quoten bekommen kein Urteil."""

from slf_constants import ZIEL
from slf_format import (
    anteil,
    anteil_neben_marke,
    faktor,
    ganz,
    kurz,
    quote_se,
    stellen_neben_marke,
    zahl,
    zahl_neben_marke,
)


def grenze(se: float) -> float:
    return ZIEL - 3.0 * se


def unter(p: float, se: float) -> bool:
    """Liegt die Quote unter der Zusage (mehr als 3 Standardfehler unter 95 %)?"""
    return p < grenze(se)


def an_der_marke(p: float, se: float) -> bool:
    """Nominell unter 95 %, aber nicht um mehr als 3 Standardfehler."""
    return not unter(p, se) and p < ZIEL


def verdict_nicht_vorgerechnet(m_live: int) -> tuple[str, str]:
    return ("info", f"Diese Einstellung ist nicht vorgerechnet: Es gibt **kein Urteil**. Die Live-Quote aus {ganz(m_live)} Wiederholungen ist zu "
                    "ungenau, um Werte nahe 95 % sicher zu trennen.")


# --- Experiment 1 ------------------------------------------------------------------------------------------------------------------------------
def verdict_schiefe(schiefe: float, mittel: float, median: float, n: int) -> tuple[str, str]:
    kern = (f"Schiefe eines Laufs in dieser Einstellung: **{zahl(schiefe, 1)}** (bei einer Normalverteilung 0), aus {ganz(n)} simulierten Läufen. "
            f"Mittelwert {zahl(mittel, 2)}, Median {zahl(median, 2)}.")
    if schiefe > 0.5:
        folge = " Die langen Wartezeiten einzelner Läufe heben den Mittelwert über den Median." if mittel > median else ""
        return ("info", kern + " Die Ergebnisse eines Laufs sind rechtsschief." + folge)
    if schiefe < -0.5:
        return ("info", kern + " Die Ergebnisse eines Laufs sind hier linksschief.")
    return ("info", kern + " Die Verteilung eines Laufs ist hier nur wenig schief.")


def verdict_kopplung(r: float, schwelle: float, s_unten: float, s_oben: float, beide_unten: float, stufen: int, n0: int) -> tuple[str, str]:
    werte = (f"Bei der Hälfte der ersten Stufen mit dem kleineren Mittel liegt die Streuung S im Median bei {zahl(s_unten, 2)}, bei der anderen "
             f"Hälfte bei {zahl(s_oben, 2)} ({ganz(stufen)} erste Stufen zu je {n0} Läufen).")
    if r >= schwelle:
        return ("warning", f"Mittel und Streuung der ersten Stufe **hängen deutlich zusammen** (Rangkorrelation {zahl(r, 2)}, gesetzte Schwelle "
                           f"{kurz(schwelle)}). " + werte + f" Von den Stufen mit Mittel höchstens beim Median haben {anteil(beide_unten, 0)} auch eine "
                           "Streuung höchstens beim Median.")
    return ("info", f"**Kein deutlicher Zusammenhang** zwischen Mittel und Streuung der ersten Stufe nach der gesetzten Schwelle (Rangkorrelation "
                    f"{zahl(r, 2)}, Schwelle {kurz(schwelle)}). " + werte)


# --- Experiment 2 ------------------------------------------------------------------------------------------------------------------------------
def satz_nachtraeglich(vorab: dict) -> str:
    """Fester Zusatz bei nachträglich ausgewählten Lagen, gebildet aus den vorgerechneten, vorab festgelegten Lagen."""
    r, kn = vorab["wenige_R"], vorab["wenige_KN"]
    werte = f"je {ganz(r[0])} bis {ganz(r[1])} bei Rinott und KN" if r == kn else \
        f"Rinott {ganz(r[0])} bis {ganz(r[1])}, KN {ganz(kn[0])} bis {ganz(kn[1])}"
    spanne = (f"für die PCS gilt die Zusage in {vorab['teilgueltig']} davon nur in einem Teil der Aufgaben ({werte} von "
              f"{ganz(vorab['wiederholungen'])} Wiederholungen)")
    if not vorab["verletzungen"]:
        befund = f"die {vorab['zellen']} vorab festgelegten gestreuten Lagen zeigten keine Verletzung, {spanne}"
    else:
        befund = (f"von den {vorab['zellen']} vorab festgelegten gestreuten Lagen lagen {len(vorab['verletzte_zellen'])} unter der Zusage, "
                  f"{spanne}")
    return f" **Diese Lage wurde nachträglich ausgewählt**, nach Sicht eines ersten Messlaufs; {befund}."


def verdict_zusage(verfahren_name: str, z: dict | None, normal: dict | None, ist_rinott: bool, m_live: int = 0,
                   zusatz: str = "") -> tuple[str, str]:
    """z, normal: Kennzahlen der vorgerechneten Zelle (slf_zellen.kennzahlen) und ihrer Normal-Kontrolle; None, wenn nicht vorgerechnet."""
    if z is None or normal is None:
        art, text = verdict_nicht_vorgerechnet(m_live)
        return art, text + zusatz
    if z["n_gueltig"] < z["M"]:
        art, text = _verdict_teilweise_gueltig(verfahren_name, z, normal, ist_rinott)
        return art, text + zusatz
    p, se = z["pcs"], z["pcs_se"]
    # Die Normal-Kontrolle ist immer mit n0 = 10 und einzelnen Läufen gerechnet, auch wenn die Zelle ein anderes n0 hat.
    kontrolle = f"Normaldaten gleicher Mittel und Streuungen, n0 = 10 mit einzelnen Läufen: {anteil_neben_marke(normal['pcs'])}"
    messung = f"{verfahren_name}, {ganz(z['M'])} Wiederholungen: gemessen {quote_se(p, se, stellen_neben_marke(p))}"
    if unter(normal["pcs"], normal["pcs_se"]):
        art, text = "error", (f"Auch mit Normaldaten (n0 = 10 mit einzelnen Läufen) liegt die Quote unter der Zusage "
                              f"({anteil_neben_marke(normal['pcs'])}). Dann liegt es nicht an der Abweichung von der Normalverteilung; hier "
                              "stimmt etwas nicht.")
    elif unter(p, se):
        art, text = "warning", (f"Zugesagt sind 95 %, **gemessen {anteil_neben_marke(p)}** (± {zahl(100 * se, 2)}; {verfahren_name}, {ganz(z['M'])} "
                                f"Wiederholungen; {kontrolle}). Die Quote liegt unter der Zusage.")
    elif an_der_marke(p, se):
        art, text = "info", (f"**An der Marke:** {messung}. Das ist nominell unter 95 %, aber nicht um mehr als 3 Standardfehler "
                             f"({kontrolle}). Das ist keine Zusage.")
    else:
        art, text = "info", f"**In dieser Zelle nicht unter der Zusage gemessen** ({messung}; {kontrolle}). Das ist keine Zusage."
    return art, text + zusatz


def _verdict_teilweise_gueltig(verfahren_name, z, normal, ist_rinott):
    anteil_naeher = 1.0 - z["gueltig_anteil"] if "gueltig_anteil" in z else 1.0 - z["n_gueltig"] / z["M"]
    kopf = (f"In {anteil(anteil_naeher)} der Aufgaben liegt **ein Gegner näher als δ: Die PCS ist dort gar nicht zugesagt.** ")
    schlecht = False
    if z["n_gueltig"] == 0:
        teil = "Keine einzige der vorgerechneten Aufgaben hat eine gültige Zusage. "
    else:
        g, gse = z["pcs_gueltig"], z["pcs_gueltig_se"]
        if unter(g, gse):
            urteil, schlecht = "unter der Zusage", True
        elif g < ZIEL:
            urteil = "an der Marke (nominell unter 95 %, nicht um mehr als 3 Standardfehler)"
        else:
            urteil = "nicht unter der Zusage"
        teil = (f"In den {ganz(z['n_gueltig'])} Aufgaben mit gültiger Zusage wählt {verfahren_name} in {quote_se(g, gse, stellen_neben_marke(g))} "
                f"die beste: {urteil}")
        if z["n_gueltig"] < 1_000:
            teil += " (bei so wenigen Wiederholungen kann die Messung nur große Fehlbeträge erkennen)"
        teil += ". "
    if ist_rinott:
        pgs, pse = z["pgs"], z["pgs_se"]
        if unter(pgs, pse):
            schlecht = True
            urteil = "**unter** der Zusage"
        elif pgs < ZIEL:
            urteil = "an der Marke"
        else:
            urteil = "nicht darunter"
        teil += f"Zugesagt ist bei Rinott außerdem die PGS(δ) über alle Aufgaben: gemessen {anteil_neben_marke(pgs)}, {urteil}."
    else:
        teil += f"Die gute Wahl (PGS(δ) {anteil_neben_marke(z['pgs'])}) ist bei KN nicht zugesagt."
    return ("warning" if schlecht else "info"), kopf + teil


# --- Experiment 3 ------------------------------------------------------------------------------------------------------------------------------
def verdict_falle(basis: dict, teil: dict) -> tuple[str, str]:
    """basis, teil: Kennzahlen von Rinott (n0 = 10) ohne und mit Stichprobenteilung in derselben Zelle."""
    a, b = basis["pcs"], teil["pcs"]
    if not unter(a, basis["pcs_se"]):
        return ("info", f"Hier gibt es nichts zu reparieren: Rinott liegt mit {anteil_neben_marke(a)} nicht unter der Zusage (mit Stichprobenteilung "
                        f"{anteil_neben_marke(b)}).")
    se_diff = (basis["pcs_se"] ** 2 + teil["pcs_se"] ** 2) ** 0.5
    if not unter(b, teil["pcs_se"]):
        return ("success", f"Hier reicht die Stichprobenteilung nach dem Maß: {zahl_neben_marke(a, ZIEL, 2)} wird zu "
                           f"{zahl_neben_marke(b, ZIEL, 2)}. Eine Zusage ist das nicht.")
    if b <= a + 3.0 * se_diff:
        return ("warning", f"Die Stichprobenteilung hilft hier nicht messbar: {zahl_neben_marke(a, ZIEL, 2)} ohne, {zahl_neben_marke(b, ZIEL, 2)} mit.")
    verschwunden = (b - a) / (ZIEL - a)
    return ("warning", f"**Hilft, reicht nicht: {zahl_neben_marke(a, ZIEL, 2)} → {zahl_neben_marke(b, ZIEL, 2)}.** Vom Fehlbetrag gegen 95 % "
                       f"verschwinden {zahl(100 * verschwunden, 0)} %. "
                       "Auch mit frischen Wahlmitteln entscheidet die schiefe erste Stufe, wie viel nachsimuliert wird (Deutung, nicht einzeln gemessen).")


# --- Experiment 4 ------------------------------------------------------------------------------------------------------------------------------
def verdict_hilfe(hilfe_name: str, ref: dict, hilfe: dict) -> tuple[str, str]:
    """ref: n0 = 10 mit einzelnen Läufen, hilfe: dieselbe Zelle mit der Hilfe (beide Kennzahlen mit pcs, pcs_se, laeufe_je_variante, M)."""
    f = hilfe["laeufe_je_variante"] / ref["laeufe_je_variante"]
    q, se = hilfe["pcs"], hilfe["pcs_se"]
    ref_verfehlt = unter(ref["pcs"], ref["pcs_se"])
    messung = f"{quote_se(q, se, stellen_neben_marke(q))}, {ganz(hilfe['M'])} Wiederholungen"
    preis = f"{ganz(hilfe['laeufe_je_variante'])} statt {ganz(ref['laeufe_je_variante'])} Läufe je Variante"
    if unter(q, se):
        zusatz = "" if ref_verfehlt else " n0 = 10 liegt dort nach dem Maß nicht darunter."
        return ("warning", f"**Auch mit {hilfe_name} darunter: {messung}** (n0 = 10: {anteil_neben_marke(ref['pcs'])}; {preis}, {faktor(f)}-fach)."
                           f"{zusatz}")
    marke = f" Die Quote liegt nominell unter 95 % ({messung}): an der Marke." if q < ZIEL else ""
    if not ref_verfehlt:
        return ("info", f"**Hilft hier nichts, weil nach dem Maß nichts fehlt:** n0 = 10 liegt mit {anteil_neben_marke(ref['pcs'])} nicht darunter. "
                        f"Mit {hilfe_name}: {anteil_neben_marke(q)} bei {faktor(f)}-fachem Aufwand ({preis}).{marke}")
    verfehlt = f" n0 = 10 verfehlt hier die Zusage ({anteil_neben_marke(ref['pcs'])})."
    if f <= 1.0:
        return ("success", f"**Nicht unter dem Maß, bei {faktor(f)}-fachem Aufwand gegen n0 = 10** ({messung}; {preis}).{verfehlt}{marke} "
                           "Gemessen, keine Zusage.")
    return ("info", f"**Nicht unter dem Maß, aber {faktor(f)}-mal so teuer wie n0 = 10** ({messung}; {preis}).{verfehlt}{marke} Gemessen, keine Zusage.")


# --- Experiment 5 ------------------------------------------------------------------------------------------------------------------------------
def verdict_zweipunkt(pcs: float, schranke: float, n0: int, mit_rinotts_h: bool) -> tuple[str, str]:
    name = "mit Rinotts h" if mit_rinotts_h else "mit dem gewählten h"
    wert = zahl_neben_marke(pcs, ZIEL)                  # nahe an 0,95 mehr Stellen: nie "0,950 ... unter 95 %"
    if pcs >= ZIEL:
        return ("info", f"Hier liegt die Wahl {name} **exakt bei {wert}**, also nicht unter 95 %. Die Normalannahme ist trotzdem verletzt: "
                        "Die Rechnung ist keine Zusage.")
    if schranke < ZIEL:
        return ("warning", f"**Exakt {wert}** ({name}); mehr als {zahl_neben_marke(schranke, ZIEL)} ist mit n0 = {n0} **unmöglich**, ohne "
                           "Stichprobenteilung für jedes h und jedes δ.")
    return ("warning", f"**Exakt {wert}** ({name}), unter 95 %. Die Schranke liegt hier bei {zahl_neben_marke(schranke, ZIEL)}, also "
                       f"{'über' if schranke > ZIEL else 'bei'} 95 %; sie allein erklärt den Fehlbetrag nicht.")


# --- ein Lauf ----------------------------------------------------------------------------------------------------------------------------------
def verdict_lauf(wahl_name: str, ist_beste: bool, ist_gut: bool, abstand_in_delta: float, erste_name: str) -> tuple[str, str]:
    anfang = f"Nach der ersten Stufe sah **{erste_name}** am besten aus. "
    if ist_beste:
        return ("success", anfang + f"Gewählt wird **{wahl_name}**, die wahre beste. Eine einzelne Auswahl sagt nichts darüber, wie oft das gelingt.")
    if ist_gut:
        return ("info", anfang + f"Gewählt wird **{wahl_name}**: nicht die beste, aber weniger als δ dahinter (eine gute Wahl). Eine einzelne "
                                 "Auswahl belegt keine Quote.")
    return ("warning", anfang + f"Gewählt wird **{wahl_name}**, {zahl(abstand_in_delta, 2)}·δ hinter der besten: eine falsche Wahl. Eine einzelne "
                                "Auswahl belegt keine Quote; die Quoten stehen in Experiment 2.")
